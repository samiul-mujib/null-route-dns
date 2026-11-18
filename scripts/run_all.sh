#!/usr/bin/env bash
# run_all.sh - Bradley
# Runs all experiments (E1-E7) 3 times for each network condition, saves to results/
# TODO Bradley: only part of E1 is here so far, add the rest from our test plan
set -e

for condition in fast wifi cellular; do
  for run in 1 2 3; do
    ./scripts/netem.sh "$condition"
    docker compose restart resolver   # restart = empty cache for each run
    sleep 2
    echo "== $condition, run $run =="
    python tests/client.py test.lab -n 2 --csv "results/e1_${condition}.csv"
    # TODO: E2 ... E7
  done
done
./scripts/netem.sh off
