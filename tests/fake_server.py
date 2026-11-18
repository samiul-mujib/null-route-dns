# fake_server.py - Ugo
# The "attacker" for E6. Only runs inside our docker network:
#   docker compose --profile attack up fake
#
# TODO Ugo: send our 5 fake reply types to the resolver (172.28.0.20):
#   wrong ID, wrong question, wrong source, random bytes,
#   real looking reply with an extra record for another name.
# Easiest way: set the resolver's UPSTREAM_IP to this container and
# answer every query with a fake reply.

print("fake_server.py not done yet")
