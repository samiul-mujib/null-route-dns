# fake_server.py - Ugo
# The "attacker" for E6. Only runs inside our docker network:
#   docker compose --profile attack up fake
#
# TODO Ugo: send our 5 fake reply types to the resolver (172.28.0.20):
#   wrong ID, wrong question, wrong source, random bytes,
#   real looking reply with an extra record for another name.
# Easiest way: set the resolver's UPSTREAM_IP to this container and
# answer every query with a fake reply.

import os
import socket

import dns.message
import dns.name
import dns.rdatatype
import dns.rrset


HOST = "0.0.0.0"
PORT = 53

# Select the attack through an environment variable.
FAKE_MODE = os.getenv("FAKE_MODE", "wrong_id").lower()


def create_fake_reply(query):
    """Create a DNS response containing the selected fake behavior."""

    reply = dns.message.make_response(query)

    if FAKE_MODE == "wrong_id":
        # change the transaction ID.
        reply.id = (query.id + 1) % 65536

    elif FAKE_MODE == "wrong_question":
                # build a reply for a different name, but keep the same ID
        original = query.question[0]
        other = dns.message.make_query("wrong.example.", original.rdtype)
        other.id = query.id
        reply = dns.message.make_response(other)
        

    elif FAKE_MODE == "malformed":
        # malformed bytes are sent separately in the server loop.
        return b"\x01\x02\x03\x04\x05"

    elif FAKE_MODE == "unrelated":
        # add an answer for a completely different domain.
        unrelated = dns.rrset.from_text(
            "unrelated.example.",
            60,
            "IN",
            "A",
            "203.0.113.7"
        )
        reply.answer.append(unrelated)

    elif FAKE_MODE == "wrong_source":
        # the response itself is valid.
        # the server loop will send it from the wrong source port.
        pass

    else:
        raise ValueError(f"Unknown FAKE_MODE: {FAKE_MODE}")

    return reply.to_wire()


def main():
    print(f"Fake DNS server starting on {HOST}:{PORT}")
    print(f"Attack mode: {FAKE_MODE}")

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as server:
        server.bind((HOST, PORT))

        while True:
            data, client_addr = server.recvfrom(65535)

            try:
                query = dns.message.from_wire(data)
                print(
                    f"Received query from {client_addr}: "
                    f"{query.question}"
                )

                fake_data = create_fake_reply(query)

                if FAKE_MODE == "wrong_source":
                    # Send from a different source port.
                    with socket.socket(
                        socket.AF_INET, socket.SOCK_DGRAM
                    ) as attacker:
                        attacker.sendto(fake_data, client_addr)
                else:
                    server.sendto(fake_data, client_addr)

                print(f"Sent fake response: {FAKE_MODE}")

            except Exception as exc:
                print(f"Error handling query: {exc}")


if __name__ == "__main__":
    main()

