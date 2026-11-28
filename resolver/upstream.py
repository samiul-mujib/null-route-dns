# upstream.py - Ugo
# Sends our query to Unbound and waits for the answer.
# Plain UDP works for now. We wrote our own socket loop instead of using
# dns.query.udp so every packet goes through validate.check() first, and
# fake ones get counted in the log.
#
# TODO Ugo:
#   - TCP fallback: if the reply has the TC flag, ask again with dns.query.tcp
#     and set info["tcp_fallback"] = True
#   - DNS over TLS when TRANSPORT is "dot" (dns.query.tls, port 853,
#     our lab cert is self-signed)
#   - count bytes for TCP and DoT too (needed for E3/E4)
import socket
import time

import dns.message
import dns.rdatatype
import dns.flags
import dns.query
import ssl

from resolver import config, validate


class UpstreamTimeout(Exception):
    pass  # no valid reply even after retrying

def _dot_once(msg, info):
    """Send one DNS query over DNS-over-TLS and return the response."""

    context = ssl.create_default_context(cafile="/app/server.pem")

    reply = dns.query.tls(
        msg,
        config.UPSTREAM_IP,
        port=config.UPSTREAM_TLS_PORT,
        timeout=config.TIMEOUT,
        ssl_context=context,
        server_hostname="unbound.lab"
    )

    info["upstream_bytes"] += len(msg.to_wire())
    info["upstream_bytes"] += len(reply.to_wire())

    ok, reason = validate.check(
        msg,
        reply.to_wire(),
        (config.UPSTREAM_IP, config.UPSTREAM_PORT)
    )

    if not ok:
        info["rejected"] += 1
        info.setdefault("reject_reasons", []).append(reason)
        return None

    return reply

def query(name, qtype):
    # returns (reply, info) or raises UpstreamTimeout
    # info = extra stuff for the log line (transport, retries, bytes...)
    msg = dns.message.make_query(name, dns.rdatatype.from_text(qtype))  # new random ID every time
    info = {"transport": "udp", "retries": 0, "rejected": 0,
            "upstream_bytes": 0, "tcp_fallback": False}

    if config.TRANSPORT.lower() == "dot":
        info["transport"] = "dot"

        for attempt in range(config.RETRIES + 1):
            info["retries"] = attempt

            try:
                reply = _dot_once(msg, info)

                if reply is not None:
                    return reply, info

            except Exception as exc:
                info.setdefault("dot_errors", []).append(str(exc))

        err = UpstreamTimeout(
            f"no valid DoT reply after {config.RETRIES + 1} tries"
        )
        err.info = info  # so the log still shows how many fakes were rejected
        raise err

    for attempt in range(config.RETRIES + 1):
        info["retries"] = attempt
        reply = _udp_once(msg, info)
        if reply is not None:
            if reply.flags & dns.flags.TC:
                info["transport"] = "tcp"
                info["tcp_fallback"] = True

                try:
                    tcp_reply = dns.query.tcp(
                        msg,
                        config.UPSTREAM_IP,
                        port=config.UPSTREAM_PORT,
                        timeout=config.TIMEOUT
                    )
                    info["upstream_bytes"] += len(msg.to_wire())
                    info["upstream_bytes"] += len(tcp_reply.to_wire())
                    ok, reason = validate.check(
                       msg,
                       tcp_reply.to_wire(),
                       (config.UPSTREAM_IP, config.UPSTREAM_PORT)
                    )

                    if ok:
                       return tcp_reply, info

                    info["rejected"] += 1
                    info.setdefault("reject_reasons", []).append(reason)

                except Exception as exc:
                   info.setdefault("tcp_errors", []).append(str(exc))

            else:
               return reply, info

    err = UpstreamTimeout(f"no valid reply after {config.RETRIES + 1} tries")
    err.info = info  # so the log still shows how many fakes were rejected
    raise err


def _udp_once(msg, info):
    # send once and wait up to TIMEOUT seconds for a reply that passes the checks
    server = (config.UPSTREAM_IP, config.UPSTREAM_PORT)
    wire = msg.to_wire()
    deadline = time.time() + config.TIMEOUT

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.sendto(wire, server)
        info["upstream_bytes"] += len(wire)

        while True:
            remaining = deadline - time.time()
            if remaining <= 0:
                return None  # timed out
            sock.settimeout(remaining)
            try:
                data, addr = sock.recvfrom(65535)
            except socket.timeout:
                return None
            info["upstream_bytes"] += len(data)

            ok, reason = validate.check(msg, data, addr)
            if ok:
                return dns.message.from_wire(data)
            info["rejected"] += 1
            info.setdefault("reject_reasons", []).append(reason)
            # fake/broken packet, ignore it and keep waiting for the real one
