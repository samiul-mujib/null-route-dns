# make_graphs.py - Sami
# Turns the raw results of one run_all.sh run into the charts and tables
# we used in the report.
#
#   python scripts/make_graphs.py results/1128-0035
#
# Needs: pip install matplotlib
# Output goes to <results folder>/graphs/:
#   e1_cache.png         cache miss vs hit (resolver time from the logs)
#   e4_udp_vs_dot.png    plain DNS vs DNS over TLS (client time)
#   summary.md           every table and number from the Results section
#
# We report medians because a few lookups lost a packet to the emulated
# loss and took about 2 s after a retry.
import csv
import json
import os
import statistics
import sys

import matplotlib
matplotlib.use("Agg")  # no window, just save the files
import matplotlib.pyplot as plt

CONDITIONS = ["fast", "wifi", "cellular"]
LABELS = {"fast": "Fast (2 ms)", "wifi": "WiFi-like (15 ms)", "cellular": "Cellular-like (60 ms)"}
ATTACKS = ["wrong_id", "wrong_question", "malformed", "unrelated", "wrong_source"]


def read_csv(folder, name):
    with open(os.path.join(folder, name)) as f:
        return list(csv.DictReader(f))


def read_log(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def median(values):
    return statistics.median(values) if values else float("nan")


def p95(values):
    # 95th percentile with linear interpolation between the two closest values
    values = sorted(values)
    pos = 0.95 * (len(values) - 1)
    low = int(pos)
    high = min(low + 1, len(values) - 1)
    return values[low] + (values[high] - values[low]) * (pos - low)


def split_by_warmup(lines):
    # run_all.sh does one test.lab warm-up lookup after every resolver restart,
    # so the log of one run is: warm-up, E1, warm-up, E2, warm-up, E3, ...
    # Splitting on those warm-up lines gives one block per experiment.
    blocks = []
    for d in lines:
        if d.get("name") == "test.lab.":
            blocks.append([])
        elif blocks:
            blocks[-1].append(d)
    return blocks


def main():
    if len(sys.argv) != 2:
        print("usage: python scripts/make_graphs.py results/<folder>")
        sys.exit(1)
    folder = sys.argv[1]
    out = os.path.join(folder, "graphs")
    os.makedirs(out, exist_ok=True)
    md = ["# Results summary: " + os.path.basename(folder.rstrip("/\\")), "",
          "Made by `scripts/make_graphs.py` from the CSVs and logs in this folder. Times are medians.", ""]

    # ---------- E1: cache miss vs hit (resolver's own time) ----------
    e1 = {}
    for c in CONDITIONS:
        miss, hit = [], []
        for run in (1, 2, 3):
            path = os.path.join(folder, "logs", f"{c}_run{run}.jsonl")
            if not os.path.exists(path):
                continue
            block = split_by_warmup(read_log(path))[0]   # first block = E1
            miss += [d["delay_ms"] for d in block if d["cache"] == "miss"]
            hit += [d["delay_ms"] for d in block if d["cache"] == "hit"]
        e1[c] = (median(miss), median(hit), len(miss), len(hit))

    rows = read_csv(folder, "e1.csv")
    hits = sum(1 for r in rows if r["ttl"] and int(r["ttl"]) < 300)
    md += ["## E1: Cache", "",
           f"Cache hit rate: {hits} of {len(rows)} queries answered from the cache ({100 * hits / len(rows):.0f}%).", "",
           "| Condition | Miss (resolver ms) | Hit (resolver ms) |", "| --- | --- | --- |"]
    for c in CONDITIONS:
        md.append(f"| {LABELS[c]} | {e1[c][0]:.2f} | {e1[c][1]:.2f} |")
    md.append("")

    x = range(len(CONDITIONS))
    plt.figure(figsize=(7, 4))
    plt.bar([i - 0.2 for i in x], [e1[c][0] for c in CONDITIONS], 0.4, label="Cache miss", color="#555555")
    plt.bar([i + 0.2 for i in x], [e1[c][1] for c in CONDITIONS], 0.4, label="Cache hit", color="#bbbbbb")
    plt.xticks(list(x), [LABELS[c] for c in CONDITIONS])
    plt.ylabel("Time inside the resolver (ms, median)")
    plt.title("E1: Cache miss vs cache hit")
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(out, "e1_cache.png"), dpi=150)
    plt.close()

    # ---------- E2: TTL expiry ----------
    rows = read_csv(folder, "e2.csv")
    md += ["## E2: TTL expiry", "", "TTL seen at each time, runs 1 / 2 / 3.", "",
           "| Lookup at | " + " | ".join(LABELS[c] for c in CONDITIONS) + " |", "| --- | --- | --- | --- |"]
    for t in ("0", "5", "8", "12"):
        cells = []
        for c in CONDITIONS:
            ttls = [r["ttl"] for r in rows if r["condition"] == c and r["at_s"] == t]
            cells.append(", ".join(ttls))
        md.append(f"| {t} s | " + " | ".join(cells) + " |")
    md.append("")

    # ---------- E3: TCP fallback ----------
    rows = read_csv(folder, "e3.csv")
    md += ["## E3: TCP fallback (big.lab)", "",
           "| Condition | Client ms (3 runs) | Resolver ms (median) | Records | Bytes to/from Unbound |",
           "| --- | --- | --- | --- | --- |"]
    for c in CONDITIONS:
        client = [float(r["ms"]) for r in rows if r["condition"] == c]
        res, byts, fb = [], [], 0
        for run in (1, 2, 3):
            path = os.path.join(folder, "logs", f"{c}_run{run}.jsonl")
            if os.path.exists(path):
                for d in read_log(path):
                    if d.get("name") == "big.lab.":
                        res.append(d["delay_ms"])
                        byts.append(d.get("upstream_bytes", 0))
                        fb += bool(d.get("tcp_fallback"))
        recs = ", ".join(sorted({r["answers"] for r in rows if r["condition"] == c}))
        md.append(f"| {LABELS[c]} | {min(client):.0f} to {max(client):.0f} | {median(res):.1f} | {recs} | "
                  f"{median(byts):,.0f} (TCP fallback {fb} of {len(res)}) |")
    md.append("")

    # ---------- E4: plain DNS vs DoT ----------
    rows = read_csv(folder, "e4.csv")
    e4 = {}
    for c in CONDITIONS:
        u = [float(r["ms"]) for r in rows if r["condition"] == c and r["transport"] == "udp" and r["ms"]]
        d = [float(r["ms"]) for r in rows if r["condition"] == c and r["transport"] == "dot" and r["ms"]]
        e4[c] = (median(u), median(d))
    ok = sum(1 for r in rows if r["rcode"] == "NOERROR")
    md += ["## E4: Plain DNS vs DNS over TLS", "", f"{ok} of {len(rows)} lookups correct.", "",
           "| Condition | Plain DNS (ms) | DoT (ms) | DoT slower by |", "| --- | --- | --- | --- |"]
    for c in CONDITIONS:
        md.append(f"| {LABELS[c]} | {e4[c][0]:.0f} | {e4[c][1]:.0f} | {e4[c][1] / e4[c][0]:.1f}x |")
    md.append("")

    plt.figure(figsize=(7, 4))
    plt.bar([i - 0.2 for i in x], [e4[c][0] for c in CONDITIONS], 0.4, label="Plain DNS (UDP)", color="#bbbbbb")
    plt.bar([i + 0.2 for i in x], [e4[c][1] for c in CONDITIONS], 0.4, label="DNS over TLS", color="#555555")
    plt.xticks(list(x), [LABELS[c] for c in CONDITIONS])
    plt.ylabel("Uncached lookup time (ms, median)")
    plt.title("E4: Plain DNS vs DNS over TLS")
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(out, "e4_udp_vs_dot.png"), dpi=150)
    plt.close()

    # ---------- E5: 50 lookups at once ----------
    rows = read_csv(folder, "e5.csv")
    md += ["## E5: 50 lookups at the same time", "",
           "| Condition | Correct | Median ms | 95th percentile ms | Slowest ms |", "| --- | --- | --- | --- | --- |"]
    for c in CONDITIONS:
        ms = [float(r["ms"]) for r in rows if r["condition"] == c and r["ms"]]
        good = sum(1 for r in rows if r["condition"] == c and r["rcode"] == "NOERROR")
        total = sum(1 for r in rows if r["condition"] == c)
        md.append(f"| {LABELS[c]} | {good} of {total} | {median(ms):.0f} | {p95(ms):.0f} | {max(ms):,.0f} |")
    md.append("")

    # ---------- E6: fake replies ----------
    rows = read_csv(folder, "e6.csv")
    rejected = {a: [0, set()] for a in ATTACKS}
    log6 = os.path.join(folder, "logs", "e6.jsonl")
    if os.path.exists(log6):
        # the log has the failed lookups in the same order as the CSV rows
        order = [(r["attack"], r["name"] + ".") for r in rows if r["attack"] in ATTACKS]
        i = 0
        for d in read_log(log6):
            if i < len(order) and d.get("name") == order[i][1] and d.get("rcode") == "SERVFAIL":
                a = order[i][0]
                rejected[a][0] += d.get("rejected", 0)
                rejected[a][1].update(d.get("reject_reasons", []))
                i += 1
    md += ["## E6: Fake replies", "",
           "| Attack | Lookups | Result | Fake replies rejected | Reason in log |", "| --- | --- | --- | --- | --- |"]
    total_rej = 0
    for a in ATTACKS:
        rs = [r for r in rows if r["attack"] == a]
        res = ", ".join(sorted({r["rcode"] for r in rs}))
        total_rej += rejected[a][0]
        md.append(f"| {a} | {len(rs)} | {res} after {median([float(r['ms']) for r in rs]) / 1000:.1f} s | "
                  f"{rejected[a][0]} | {', '.join(sorted(rejected[a][1]))} |")
    after = [r for r in rows if r["attack"] == "none"]
    md += ["", f"Total fake replies rejected: {total_rej}."]
    if after:
        md.append(f"Back on Unbound afterwards: {after[0]['name']} {after[0]['rcode']} in {float(after[0]['ms']):.0f} ms.")
    md.append("")

    # ---------- E7: stale answer during an outage ----------
    rows = read_csv(folder, "e7.csv")
    md += ["## E7: Stale answer during an outage (extension)", "",
           "Average of the 3 runs.", "",
           "| Condition | Before the outage | During the outage | Stale answers |", "| --- | --- | --- | --- |"]
    for c in CONDITIONS:
        b = [r for r in rows if r["condition"] == c and r["step"] == "before"]
        o = [r for r in rows if r["condition"] == c and r["step"] == "outage"]
        stale = sum(1 for r in o if r["rcode"] == "NOERROR" and r["ttl"] == "30")
        md.append(f"| {LABELS[c]} | {statistics.mean([float(r['ms']) for r in b]):.0f} ms, TTL {b[0]['ttl']} | "
                  f"{statistics.mean([float(r['ms']) for r in o]):,.0f} ms, TTL {o[0]['ttl']} | {stale} of {len(o)} |")
    md.append("")

    # ---------- failed lookups and retries ----------
    normal = []
    for name in ("e1.csv", "e2.csv", "e3.csv", "e4.csv", "e5.csv"):
        normal += read_csv(folder, name)
    normal += read_csv(folder, "e7.csv")   # the outage lookups got stale answers, not failures
    failed = sum(1 for r in normal if r["rcode"] != "NOERROR")
    udp_q = retried = 0
    for c in CONDITIONS:
        for run in (1, 2, 3):
            path = os.path.join(folder, "logs", f"{c}_run{run}.jsonl")
            if os.path.exists(path):
                for d in read_log(path):
                    if d.get("cache") == "miss" and d.get("transport") == "udp":
                        udp_q += 1
                        retried += d.get("retries", 0) > 0
    md += ["## Failed lookups", "",
           f"Normal lookups that failed: {failed} of {len(normal)}.",
           f"Plain UDP queries to Unbound that needed a retry: {retried} of {udp_q}.", ""]

    with open(os.path.join(out, "summary.md"), "w") as f:
        f.write("\n".join(md))
    print("Saved to " + out + ": e1_cache.png, e4_udp_vs_dot.png, summary.md")


if __name__ == "__main__":
    main()
