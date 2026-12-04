#!/usr/bin/env bash
# run_all.sh - Bradley (fixes by Sami, Nov 26)
# Runs our DNS experiments 3 times under each network condition.
#
#   ./scripts/run_all.sh              -> fast, wifi, cellular, 3 runs each (~15 - 25 min)
#   ./scripts/run_all.sh wifi 1       -> just wifi, 1 run (quick try)
#
# Everything goes into a new folder like results/1126-1530/ so old results
# never get mixed in. Each CSV has condition, run and transport columns.
# The resolver's log lines for each run are copied to that folder too
# (they have cache hit/miss, bytes, retries, tcp_fallback, rejected).
#
# Fixes (Nov 26):
#  - E7 used to stop/start the unbound container. netem shares Unbound's
#    network, so after that netem.sh stopped working for every later run.
#    Now the outage is done with netem.sh outage instead.
#  - E4 (plain vs DoT) added. Each experiment picks udp or dot itself.
#  - E3 runs with udp, because over DoT replies never get cut off,
#    so the TCP fallback would never happen.
#  - One failed lookup doesn't stop the whole run anymore (no set -e).
#  - E2 waits by the clock instead of fixed sleeps.
#  - One warm-up lookup after every resolver restart (the first lookup
#    after a restart is slower because of ARP).
#  - E6 added (Nov 28): all 5 fake reply types from fake_server.py.

conditions="${1:-fast wifi cellular}"
runs="${2:-3}"

out="results/$(date +%m%d-%H%M)"
mkdir -p "$out/logs"
echo "Saving results to $out"

# w1.lab ... w50.lab
names=()
for i in $(seq 1 50); do
    names+=("w${i}.lab")
done

# start a fresh resolver (empty cache) using udp or dot
fresh_resolver() {
    TRANSPORT="$1" docker compose up -d --force-recreate resolver >/dev/null 2>&1
    sleep 3
    python tests/client.py test.lab -n 1 >/dev/null 2>&1   # warm-up
}

# milliseconds since $clock_start (for E2)
clock_ms() {
    echo $(( ($(date +%s%N) - clock_start) / 1000000 ))
}

# wait until $1 seconds after $clock_start
wait_until() {
    while [ "$(clock_ms)" -lt $(( $1 * 1000 )) ]; do
        sleep 0.1
    done
}

cleanup() {
    docker compose --profile attack stop fake >/dev/null 2>&1
    ./scripts/netem.sh off >/dev/null 2>&1
    docker compose up -d --force-recreate resolver >/dev/null 2>&1   # back to the default transport
    echo "Network back to normal, resolver back to default."
}
trap cleanup EXIT

for condition in $conditions; do
    for run in $(seq 1 "$runs"); do

        echo "===================================="
        echo "Condition: $condition | Run: $run"
        echo "===================================="

        ./scripts/netem.sh "$condition"
        : > logs/resolver.jsonl 2>/dev/null   # start a clean log for this run
        tags=(--tag "condition=$condition" --tag "run=$run")

        # E1: cache hit rate - 50 names, each asked twice (miss, then hit)
        echo "E1: cache"
        fresh_resolver udp
        python tests/client.py "${names[@]}" -n 2 "${tags[@]}" --tag transport=udp \
            --csv "$out/e1.csv" > /dev/null

        # E2: TTL expiry - short.lab (TTL 10) at about 0, 5, 8 and 12 s
        # (not 9 and 11: too close to the 10 s edge, python start-up time can push them over)
        echo "E2: TTL expiry"
        fresh_resolver udp
        clock_start=$(date +%s%N)
        for t in 0 5 8 12; do
            wait_until "$t"
            python tests/client.py short.lab -n 1 "${tags[@]}" --tag transport=udp \
                --tag "at_s=$t" --csv "$out/e2.csv"
        done

        # E3: big.lab (~3 KB) - too big for UDP, resolver has to retry over TCP
        echo "E3: TCP fallback"
        fresh_resolver udp
        python tests/client.py big.lab --type TXT -n 1 --tcp "${tags[@]}" --tag transport=udp \
            --csv "$out/e3.csv"

        # E4: plain DNS vs DNS over TLS - 10 uncached names each
        echo "E4: udp vs dot"
        for transport in udp dot; do
            fresh_resolver "$transport"
            python tests/client.py w1.lab w2.lab w3.lab w4.lab w5.lab \
                w6.lab w7.lab w8.lab w9.lab w10.lab -n 1 \
                "${tags[@]}" --tag "transport=$transport" --csv "$out/e4.csv" > /dev/null
        done

        # E5: 50 lookups at the same time
        echo "E5: concurrency"
        fresh_resolver udp
        python tests/client.py "${names[@]}" -n 1 --workers 50 "${tags[@]}" --tag transport=udp \
            --csv "$out/e5.csv" > /dev/null

        # E6: fake replies - runs once at the end (the fake server isn't behind netem)

        # E7: Unbound unreachable - should get a stale answer instead of SERVFAIL
        echo "E7: outage"
        fresh_resolver udp
        python tests/client.py short.lab -n 1 "${tags[@]}" --tag transport=udp \
            --tag "step=before" --csv "$out/e7.csv"
        sleep 11                              # let the 10 s TTL run out
        ./scripts/netem.sh outage > /dev/null
        python tests/client.py short.lab -n 1 "${tags[@]}" --tag transport=udp \
            --tag "step=outage" --csv "$out/e7.csv"
        ./scripts/netem.sh "$condition" > /dev/null   # put the condition back

        cp logs/resolver.jsonl "$out/logs/${condition}_run${run}.jsonl" 2>/dev/null
    done
done

# E6: fake replies (Ugo's fake_server.py)
# The resolver is pointed at the fake server (172.28.0.30) over plain UDP.
# Every reply it gets is fake, so each lookup should end in SERVFAIL after
# about 4 s, and the log shows how many fakes were rejected and why.
# The fake server isn't behind netem, so this runs once, not per condition.
./scripts/netem.sh off > /dev/null
: > logs/resolver.jsonl 2>/dev/null
echo "===================================="
echo "E6: fake replies"
echo "===================================="
for mode in wrong_id wrong_question malformed unrelated wrong_source; do
    echo "attack: $mode"
    FAKE_MODE="$mode" docker compose --profile attack up -d --force-recreate fake >/dev/null 2>&1
    UPSTREAM_IP=172.28.0.30 TRANSPORT=udp docker compose up -d --force-recreate resolver >/dev/null 2>&1
    sleep 3
    python tests/client.py test.lab w1.lab w2.lab -n 1 --tag "attack=$mode" --csv "$out/e6.csv"
done
docker compose --profile attack stop fake >/dev/null 2>&1

# back to the real server: a normal lookup should still work fine
echo "attack: none (back to Unbound)"
fresh_resolver udp
python tests/client.py w3.lab -n 1 --tag "attack=none" --csv "$out/e6.csv"
cp logs/resolver.jsonl "$out/logs/e6.jsonl" 2>/dev/null

echo
echo "Done. Results are in $out"
