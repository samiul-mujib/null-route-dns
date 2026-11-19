# check_all.py - Sami
# Quick health check for the whole resolver. Run it after every merge:
#   python tests/check_all.py            -> all checks (takes about 15 s)
#   python tests/check_all.py --quick    -> skips the 11 s TTL expiry wait
# The lab has to be running first (docker compose up -d).
# Some checks will FAIL until everyone's part is done, that's expected.
import argparse
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import dns.flags
import dns.message
import dns.query
import dns.rcode

SERVER = "127.0.0.1"
PORT = 5300  # the resolver's port on our laptops (see docker-compose.yml)
results = []


def ask(name, qtype="A", tcp=False):
    q = dns.message.make_query(name, qtype)
    if tcp:
        return dns.query.tcp(q, SERVER, port=PORT, timeout=5)
    return dns.query.udp(q, SERVER, port=PORT, timeout=5)


def first_ip(reply):
    if not reply.answer:
        return None
    return reply.answer[0][0].to_text()


def ttl_of(reply):
    return reply.answer[0].ttl if reply.answer else None


def check(title, owner, func):
    # runs one check and saves PASS/FAIL, a crash or timeout counts as FAIL
    try:
        ok, detail = func()
    except Exception as err:
        ok, detail = False, f"error: {err.__class__.__name__}: {err}"
    results.append(ok)
    tag = "PASS" if ok else "FAIL"
    print(f"[{tag}] {title}  ({owner})")
    if detail:
        print(f"       {detail}")


# ---- the checks ----

def normal_lookup():
    ip = first_ip(ask("test.lab"))
    return ip == "10.0.0.1", f"got {ip}"


def cache_hit():
    # look up twice, 1 s apart. If the second one came from our cache,
    # its TTL is lower than the first (Unbound always says 300)
    ttl1 = ttl_of(ask("test.lab"))
    time.sleep(1.1)
    ttl2 = ttl_of(ask("test.lab"))
    return ttl2 is not None and ttl2 < ttl1, f"TTL {ttl1} -> {ttl2}"


def nxdomain():
    rcode = dns.rcode.to_text(ask("nope.lab").rcode())
    return rcode == "NXDOMAIN", f"got {rcode}"


def tcp_client():
    ip = first_ip(ask("w1.lab", tcp=True))
    return ip == "10.0.1.1", f"got {ip} over TCP"


def big_reply():
    # UDP first. The reply should be cut off (TC flag) and then retried over TCP,
    # and in the end we should have all 12 TXT records of big.lab
    q = dns.message.make_query("big.lab", "TXT")
    reply, used_tcp = dns.query.udp_with_fallback(q, SERVER, port=PORT, timeout=5)
    count = len(reply.answer[0]) if reply.answer else 0
    return count == 12, f"{count} TXT records, client switched to TCP: {used_tcp}"


def many_at_once():
    def one(i):
        return first_ip(ask(f"w{i}.lab")) == f"10.0.1.{i}"
    with ThreadPoolExecutor(max_workers=50) as pool:
        good = sum(pool.map(one, range(1, 51)))
    return good == 50, f"{good} of 50 correct"


def ttl_expiry():
    # short.lab has a 10 s TTL. Wait until it runs out, then ask again.
    # If the cache expired it, the answer is fresh from Unbound (TTL back near 10).
    ttl1 = ttl_of(ask("short.lab"))
    if ttl1 is None:
        return False, "short.lab had no answer"
    wait = ttl1 + 1
    print(f"       waiting {wait} s for short.lab to expire...")
    time.sleep(wait)
    ttl2 = ttl_of(ask("short.lab"))
    return ttl2 is not None and ttl2 >= 9, f"TTL {ttl1}, then {ttl2} after {wait} s (want 9 or 10)"


def main():
    global SERVER, PORT
    p = argparse.ArgumentParser()
    p.add_argument("--server", default=SERVER)
    p.add_argument("--port", type=int, default=PORT)
    p.add_argument("--quick", action="store_true", help="skip the TTL expiry check")
    args = p.parse_args()
    SERVER, PORT = args.server, args.port

    print(f"Checking resolver at {SERVER}:{PORT}\n")
    check("test.lab answers 10.0.0.1", "Sami", normal_lookup)
    check("second lookup comes from the cache", "Sami + Zoya", cache_hit)
    check("nope.lab gives NXDOMAIN", "Sami", nxdomain)
    check("TCP client works", "Sami", tcp_client)
    check("50 lookups at the same time", "Sami + Zoya", many_at_once)
    check("big.lab comes back in full over TCP", "Ugo", big_reply)
    if not args.quick:
        check("short.lab expires after 10 s", "Zoya", ttl_expiry)

    passed = sum(results)
    print(f"\n{passed} of {len(results)} passed")
    sys.exit(0 if passed == len(results) else 1)


if __name__ == "__main__":
    main()
