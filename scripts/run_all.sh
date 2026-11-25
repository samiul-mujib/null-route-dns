
#!/usr/bin/env bash
# run_all.sh - Bradley
# Runs supported DNS experiments 3 times under each network condition.

set -e

mkdir -p results

cleanup() {
    docker compose start unbound >/dev/null 2>&1 || true
    ./scripts/netem.sh off >/dev/null 2>&1 || true
}

trap cleanup EXIT

# Generate w1.lab through w50.lab
names=()
for i in $(seq 1 50); do
    names+=("w${i}.lab")
done

for condition in fast wifi cellular; do
    for run in 1 2 3; do

        echo "===================================="
        echo "Condition: $condition | Run: $run"
        echo "===================================="

        ./scripts/netem.sh "$condition"
        docker compose restart resolver
        sleep 2

        # E1: Cache hit rate - 50 names, each queried twice
        echo "Running E1: Cache"
        python tests/client.py "${names[@]}" -n 2 \
            --csv "results/e1_${condition}.csv"

        # E2: TTL expiry - query at 0, 5, 9 and 11 seconds
        echo "Running E2: TTL expiry"
        docker compose restart resolver
        sleep 2
        python tests/client.py short.lab -n 1 \
            --csv "results/e2_${condition}.csv"
        sleep 5
        python tests/client.py short.lab -n 1 \
            --csv "results/e2_${condition}.csv"
        sleep 4
        python tests/client.py short.lab -n 1 \
            --csv "results/e2_${condition}.csv"
        sleep 2
        python tests/client.py short.lab -n 1 \
            --csv "results/e2_${condition}.csv"

        # E3: Large TXT response - TCP fallback still depends on Ugo
        echo "Running E3: Large TXT response"
        docker compose restart resolver
        sleep 2
        python tests/client.py big.lab --type TXT -n 1 \
            --csv "results/e3_${condition}.csv"

        # E4: DoT - waiting for upstream DoT implementation
        echo "Skipping E4: DoT implementation is not ready yet."

        # E5: 50 parallel clients
        echo "Running E5: Concurrency"
        docker compose restart resolver
        sleep 2
        python tests/client.py "${names[@]}" -n 1 --workers 50 \
            --csv "results/e5_${condition}.csv"

        # E6: Fake replies - waiting for Ugo's fake server
        echo "Skipping E6: Fake server is not ready yet."

        # E7: Stale answer during a 30-second Unbound outage
        echo "Running E7: Outage"
        docker compose restart resolver
        sleep 2
        python tests/client.py short.lab -n 1 \
            --csv "results/e7_${condition}.csv"
        sleep 11
       docker compose stop unbound
python tests/client.py short.lab -n 1 \
    --csv "results/e7_${condition}.csv"
sleep 29
docker compose start unbound
        sleep 2

    done
done

echo "Experiment runs finished."
echo "E4 and E6 were skipped because their dependencies are unfinished."
