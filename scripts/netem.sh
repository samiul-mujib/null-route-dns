#!/usr/bin/env bash
# netem.sh - Bradley
# Sets one of the 3 network conditions from the assignment on the link to Unbound.
# usage: ./scripts/netem.sh fast|wifi|cellular|outage|off
# (the netem container shares Unbound's network, so tc here slows down Unbound's traffic)
set -e

run() { docker compose exec -T netem "$@"; }

run tc qdisc del dev eth0 root 2>/dev/null || true   # remove old rules first

case "$1" in
  fast)     run tc qdisc add dev eth0 root netem rate 100mbit delay 2ms  loss 0.1% ;;
  wifi)     run tc qdisc add dev eth0 root netem rate 30mbit  delay 15ms loss 1%   ;;
  cellular) run tc qdisc add dev eth0 root netem rate 10mbit  delay 60ms loss 1.5% ;;
  outage)   run tc qdisc add dev eth0 root netem loss 100% ;;  # Unbound "down" for E7
  off)      ;;                                               # already removed above
  *) echo "usage: $0 fast|wifi|cellular|outage|off"; exit 1 ;;
esac

echo "network condition: ${1}"
run tc qdisc show dev eth0
