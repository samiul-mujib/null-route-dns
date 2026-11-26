# client.py - Bradley
# Sends queries to our resolver and prints how long each one took.
#
# Examples:
# python tests/client.py test.lab
# python tests/client.py test.lab -n 10 --tcp
# python tests/client.py w1.lab --csv results/e1.csv
# python tests/client.py w1.lab w2.lab -n 10 --workers 10
# python tests/client.py w1.lab --csv results/e4.csv --tag transport=udp --tag run=1
#
# Supports lists of names (E1) and parallel queries (E5).
# --tag adds extra columns to the CSV so we can tell runs apart (Sami, Nov 26).
# A lookup that times out is saved as TIMEOUT instead of crashing (Sami, Nov 26).

import argparse
import csv
import os
import time
from concurrent.futures import ThreadPoolExecutor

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


def run_query(task, args, tags):
    name, number = task

    try:
        ms, rcode, ttl, answers = lookup(
            name,
            args.server,
            args.port,
            args.tcp,
            args.type
        )
        ms = round(ms, 2)
    except Exception as err:
        # timeout or connection error: save it and keep going
        ms, rcode, ttl, answers = None, "TIMEOUT", None, []
        print(f"{name} lookup {number}: failed ({err.__class__.__name__})")

    row = dict(tags)
    row.update({
        "name": name,
        "n": number,
        "ms": ms,
        "rcode": rcode,
        "ttl": ttl,
        "answers": len(answers)
    })

    return row, answers


def parse_tags(tag_list):
    # "--tag condition=wifi --tag run=2" -> {"condition": "wifi", "run": "2"}
    tags = {}
    for tag in tag_list:
        key, _, value = tag.partition("=")
        tags[key] = value
    return tags


def main():
    p = argparse.ArgumentParser()

    p.add_argument("name", nargs="+", help="one or more DNS names")
    p.add_argument("--type", default="A")
    p.add_argument("-n", type=int, default=3, help="lookups per name")
    p.add_argument("--workers", type=int, default=1,
                   help="number of parallel workers")
    p.add_argument("--server", default="127.0.0.1")
    p.add_argument("--port", type=int, default=5300)
    p.add_argument("--tcp", action="store_true")
    p.add_argument("--csv", help="append results to this CSV file")
    p.add_argument("--tag", action="append", default=[],
                   help="extra CSV column, like condition=wifi (can repeat)")

    args = p.parse_args()

    if args.n < 1 or args.workers < 1:
        p.error("-n and --workers must be at least 1")

    tags = parse_tags(args.tag)

    tasks = [
        (name, i + 1)
        for name in args.name
        for i in range(args.n)
    ]

    rows = []

    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        results = executor.map(lambda task: run_query(task, args, tags), tasks)

        for row, answers in results:
            if row["ms"] is not None:
                print(
                    f"{row['name']} lookup {row['n']}: "
                    f"{row['ms']:7.2f} ms  "
                    f"{row['rcode']:8}  "
                    f"ttl={row['ttl']}  {answers[:2]}"
                )
            rows.append(row)

    if args.csv and rows:
        directory = os.path.dirname(args.csv)
        if directory:
            os.makedirs(directory, exist_ok=True)

        with open(args.csv, "a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=rows[0].keys())

            if f.tell() == 0:
                w.writeheader()

            w.writerows(rows)


if __name__ == "__main__":
    main()
