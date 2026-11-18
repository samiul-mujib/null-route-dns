# cache.py - Zoya
# Basic version for now: saves answers and gives back the remaining TTL,
# but nothing expires yet. main.py uses these function names so please keep them.
#
# TODO Zoya:
#   - get(): return None after the TTL runs out
#   - get_stale(): return an expired answer if it expired less than
#     STALE_GRACE seconds ago (our extension), else None
#   - add a threading.Lock since lots of requests run at the same time
#   - tests in tests/test_cache.py
import time

_store = {}  # (name, qtype) -> {"reply": dns.message.Message, "expires": float}


def put(name, qtype, reply, ttl):
    # save the reply for ttl seconds
    _store[(name.lower(), qtype)] = {"reply": reply, "expires": time.time() + ttl}


def get(name, qtype):
    # returns (reply, seconds left) or None
    entry = _store.get((name.lower(), qtype))
    if entry is None:
        return None
    remaining = int(entry["expires"] - time.time())
    return entry["reply"], max(remaining, 0)


def get_stale(name, qtype):
    # extension: old answer when Unbound is down (not done yet)
    return None


def clear():
    # for tests
    _store.clear()
