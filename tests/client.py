# client.py - Bradley
# Sends queries to our resolver and prints how long each one took.
#   python tests/client.py test.lab              -> 3 lookups
#   python tests/client.py test.lab -n 10 --tcp  -> 10 lookups over TCP
#   python tests/client.py w1.lab --csv results/e1.csv
#
# TODO Bradley: parallel queries (E5), list of names (E1), whatever run_all.sh needs
import argparse
import csv
import time

import dns.message
import dns.query
import dns.rcode


def lookup(name, server, port, use_tcp, qtype="A"):
    q = dns.message.make_query(name, qtype)
    start = time.time()
    if use_tcp:
        r = dns.query.tcp(q, server, port=port, timeout=5)
    else:
        r = dns.query.udp(q, server, port=port, timeout=5)
    ms = (time.time() - start) * 1000
    answers = [rd.to_text() for rrset in r.answer for rd in rrset]
    ttl = r.answer[0].ttl if r.answer else None
    return ms, dns.rcode.to_text(r.rcode()), ttl, answers


def main():
    p = argparse.ArgumentParser()
    p.add_argument("name")
    p.add_argument("--type", default="A")
    p.add_argument("-n", type=int, default=3, help="how many lookups")
    p.add_argument("--server", default="127.0.0.1")
    p.add_argument("--port", type=int, default=5353)
    p.add_argument("--tcp", action="store_true")
    p.add_argument("--csv", help="append results to this CSV file")
    args = p.parse_args()

    rows = []
    for i in range(args.n):
        ms, rcode, ttl, answers = lookup(args.name, args.server, args.port, args.tcp, args.type)
        print(f"lookup {i + 1}: {ms:7.2f} ms  {rcode:8}  ttl={ttl}  {answers[:2]}")
        rows.append({"name": args.name, "n": i + 1, "ms": round(ms, 2), "rcode": rcode, "ttl": ttl})

    if args.csv:
        with open(args.csv, "a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=rows[0].keys())
            if f.tell() == 0:
                w.writeheader()
            w.writerows(rows)


if __name__ == "__main__":
    main()
