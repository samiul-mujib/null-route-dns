# validate.py - Ugo
# Decides if a reply from upstream is real. Returns (True, "ok") or (False, reason).
# Right now it only checks that the packet can be parsed.
#
# TODO Ugo - our 5 checks:
#   1. it came from Unbound's IP and port
#   2. same ID as our query
#   3. same question (name, type, class)   (query.is_response(reply) does 2 and 3)
#   4. it parses and has the QR flag (it's a response)
#   5. all answer records are for the name we asked
import dns.message


def check(query, data, addr):
    # query = what we sent, data = reply bytes, addr = (ip, port) it came from
    try:
        dns.message.from_wire(data)
    except Exception:
        return False, "malformed"
    return True, "ok"
