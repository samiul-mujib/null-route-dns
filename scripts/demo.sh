#!/usr/bin/env bash
# demo.sh - Sami
# Runs our demo step by step. Press Enter to go to the next step.
#
#   ./scripts/demo.sh        -> all steps
#   ./scripts/demo.sh 4      -> only step 4 (for re-recording one part)
#
# Start the lab first: docker compose up -d --build
# Steps:
#   1 uncached vs cached lookup
#   2 UDP reply cut off -> TCP retry
#   3 encrypted lookup (DoT), and what someone on the network can see
#   4 fake reply rejected
#   5 measured comparison: plain DNS vs DoT on a WiFi-like link
#   6 extension: stale answer while the DNS server is down

only="$1"

# temporary files go in logs/ (git ignores that folder)

# ---------- helpers ----------

# dig from inside the lab (works on Windows too)
dig_lab() {
    docker compose exec -T netem dig @172.28.0.20 -p 5353 "$@"
}

# start a fresh resolver (empty cache). $1 = udp or dot, $2 = upstream IP (optional)
fresh_resolver() {
    UPSTREAM_IP="${2:-172.28.0.10}" TRANSPORT="$1" \
        docker compose up -d --force-recreate resolver >/dev/null 2>&1
    sleep 3
}

# print the last N lines of the resolver log, only the fields we care about
show_log() {
    python - "$1" <<'EOF'
import json, sys
n = int(sys.argv[1])
try:
    lines = open("logs/resolver.jsonl").read().splitlines()[-n:]
except FileNotFoundError:
    lines = []
print("  resolver log:")
for line in lines:
    d = json.loads(line)
    parts = [d.get("name", "?"), "cache=" + str(d.get("cache"))]
    if "transport" in d:
        parts.append("upstream=" + d["transport"])
    if d.get("tcp_fallback"):
        parts.append("tcp_fallback=true")
    if d.get("rejected"):
        parts.append("rejected=%s %s" % (d["rejected"], sorted(set(d.get("reject_reasons", [])))))
    parts.append("rcode=" + str(d.get("rcode")))
    parts.append("%.2f ms" % d.get("delay_ms", 0))
    print("    " + "  ".join(parts))
EOF
}

heading() {
    echo
    echo "=================================================="
    echo "  $1"
    echo "=================================================="
}

pause() {
    echo
    read -r -p "  [Enter] $1 " _
}

# clean starting point: normal network, plain DNS, empty cache and log
reset_lab() {
    docker compose --profile attack stop fake >/dev/null 2>&1
    ./scripts/netem.sh off >/dev/null 2>&1
    fresh_resolver udp
    : > logs/resolver.jsonl 2>/dev/null
}

# ---------- steps ----------

step1() {
    heading "Step 1: Uncached vs cached lookup"
    echo "First lookup of test.lab (cache is empty, so the resolver asks Unbound):"
    dig_lab test.lab +noall +answer
    pause "second lookup"
    echo "Same lookup again (now it comes from our cache, TTL is counting down):"
    sleep 2
    dig_lab test.lab +noall +answer
    echo
    # dig's own time includes Docker overhead on Windows, so we show the
    # resolver's time from the log instead (miss vs hit)
    show_log 2
}

step2() {
    heading "Step 2: UDP reply too big -> TCP retry"
    echo "big.lab is about 3 KB. Asking over UDP (and telling dig not to retry):"
    dig_lab big.lab TXT +noedns +ignore | grep -E "flags:|ANSWER SECTION|SERVER"
    echo "  -> 'tc' flag = truncated: too big for UDP, ask again over TCP"
    pause "let dig retry over TCP"
    dig_lab big.lab TXT +noedns | grep -E "Truncated|flags:|SERVER"
    echo
    show_log 3
}

step3() {
    heading "Step 3: Encrypted lookup (DNS over TLS)"
    echo "Plain DNS: what someone watching the link to Unbound can see"
    fresh_resolver udp
    docker compose exec -T netem timeout 5 tcpdump -i eth0 -nn -l -A 'port 53' > logs/demo_plain.txt 2>/dev/null &
    sleep 1.5
    dig_lab w6.lab +short
    wait
    if grep -qF "w6.lab" logs/demo_plain.txt; then echo "  name 'w6.lab' visible in the captured packets: YES"; else echo "  name visible: no"; fi
    pause "switch the resolver to DNS over TLS"
    fresh_resolver dot
    docker compose exec -T netem timeout 6 tcpdump -i eth0 -nn -l -A 'port 853' > logs/demo_dot.txt 2>/dev/null &
    sleep 1.5
    dig_lab w7.lab +noall +answer
    wait
    echo "  packets captured on port 853: $(grep -c 'IP ' logs/demo_dot.txt)"
    if grep -qF "w7.lab" logs/demo_dot.txt; then echo "  name 'w7.lab' visible in the captured packets: YES"; else echo "  name 'w7.lab' visible in the captured packets: NO (encrypted)"; fi
    echo
    show_log 1
}

step4() {
    heading "Step 4: Fake reply rejected"
    echo "Starting the fake DNS server (sends replies with the wrong request ID)"
    echo "and pointing our resolver at it instead of Unbound..."
    FAKE_MODE=wrong_id docker compose --profile attack up -d --force-recreate fake >/dev/null 2>&1
    fresh_resolver udp 172.28.0.30
    echo
    echo "Lookup of w8.lab while only fake replies come back:"
    dig_lab w8.lab +tries=1 +timeout=8 | grep -E "status:|Query time"
    echo
    show_log 1
    pause "switch back to the real server"
    docker compose --profile attack stop fake >/dev/null 2>&1
    fresh_resolver udp
    echo "Same lookup with the real Unbound server:"
    dig_lab w8.lab +noall +answer +stats | grep -E "w8.lab|Query time"
}

step5() {
    heading "Step 5: Measured comparison - plain DNS vs DNS over TLS (WiFi-like link)"
    ./scripts/netem.sh wifi > /dev/null 2>&1
    echo "Network condition: WiFi-like (15 ms delay, 1% packet loss, 30 Mbit/s)"
    rm -f logs/demo_udp.csv logs/demo_dot.csv
    echo
    echo "5 uncached lookups over plain DNS:"
    fresh_resolver udp
    python tests/client.py w21.lab w22.lab w23.lab w24.lab w25.lab -n 1 --csv logs/demo_udp.csv
    echo
    echo "5 uncached lookups over DNS over TLS:"
    fresh_resolver dot
    python tests/client.py w26.lab w27.lab w28.lab w29.lab w30.lab -n 1 --csv logs/demo_dot.csv
    python - <<'EOF'
import csv, statistics
def med(path):
    return statistics.median(float(r["ms"]) for r in csv.DictReader(open(path)) if r["ms"])
u, d = med("logs/demo_udp.csv"), med("logs/demo_dot.csv")
print()
print("  median plain DNS:     %6.1f ms" % u)
print("  median DNS over TLS:  %6.1f ms  (%.1fx slower)" % (d, d / u))
EOF
    ./scripts/netem.sh off > /dev/null
}

step6() {
    heading "Step 6: Extension - stale answer while the DNS server is down"
    fresh_resolver udp
    echo "Caching short.lab (TTL 10 s):"
    python tests/client.py short.lab -n 1
    echo "Waiting 11 s so the answer expires..."
    sleep 11
    ./scripts/netem.sh outage > /dev/null 2>&1
    echo "Network condition: outage (100% packet loss to Unbound)"
    echo "Unbound is now unreachable. Looking up short.lab again:"
    python tests/client.py short.lab -n 1
    ./scripts/netem.sh off > /dev/null
    echo
    show_log 1
}

# ---------- run ----------

# put everything back to normal when the demo ends (even with Ctrl+C)
trap 'docker compose --profile attack stop fake >/dev/null 2>&1; ./scripts/netem.sh off >/dev/null 2>&1; docker compose up -d --force-recreate resolver >/dev/null 2>&1' EXIT

echo "Preparing the lab (normal network, plain DNS, empty cache)..."
reset_lab

if [ -n "$only" ]; then
    "step$only"
else
    step1; pause "next: step 2"
    step2; pause "next: step 3"
    step3; pause "next: step 4"
    step4; pause "next: step 5"
    step5; pause "next: step 6"
    step6
fi

echo
echo "Demo done."
