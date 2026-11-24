# cache.py - Zoya
# Saves answers until their TTL runs out. Expired answers are kept so they can be
# used as a backup (stale) answer for STALE_GRACE seconds if Unbound is down.
# main.py uses these function names so please keep them.
import threading
import time

from resolver import config

_store = {}  # (name, qtype) -> {"reply": dns.message.Message, "expires": float}
_lock = threading.Lock()  # every request has its own thread, hold this to use _store


def _key(name, qtype):
    return name.lower(), qtype  # DNS names are case insensitive


def _lookup(name, qtype):
    # returns (reply, seconds left) even if expired (then seconds left is <= 0), or None
    with _lock:
        entry = _store.get(_key(name, qtype))
    if entry is None:
        return None
    return entry["reply"], entry["expires"] - time.time()


def put(name, qtype, reply, ttl):
    # save the reply for ttl seconds
    entry = {"reply": reply, "expires": time.time() + ttl}
    with _lock:
        _store[_key(name, qtype)] = entry


def get(name, qtype):
    # returns (reply, seconds left) or None
    found = _lookup(name, qtype)
    if found is None:
        return None
    reply, remaining = found
    if remaining <= 0:
        return None  # expired, but leave it in _store for get_stale()
    return reply, int(remaining)


def get_stale(name, qtype):
    # extension: old answer when Unbound is down
    # returns the reply if it expired less than STALE_GRACE seconds ago, or None
    found = _lookup(name, qtype)
    if found is None:
        return None
    reply, remaining = found
    if 0 <= -remaining < config.STALE_GRACE:
        return reply
    return None


def clear():
    # for tests
    with _lock:
        _store.clear()
