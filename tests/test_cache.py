# cache tests - Zoya
# run: python -m pytest -q
import threading

import dns.message
import pytest

from resolver import cache, config


class FakeClock:
    # stands in for the time module inside cache.py so tests don't have to sleep
    def __init__(self):
        self.now = 1000.0

    def time(self):
        return self.now


@pytest.fixture
def clock(monkeypatch):
    fake = FakeClock()
    monkeypatch.setattr(cache, "time", fake)
    cache.clear()
    yield fake
    cache.clear()


def make_reply():
    return dns.message.make_response(dns.message.make_query("test.lab", "A"))


def test_miss_then_hit():
    cache.clear()
    assert cache.get("test.lab.", "A") is None
    cache.put("test.lab.", "A", make_reply(), 300)
    reply, remaining = cache.get("test.lab.", "A")
    assert 299 <= remaining <= 300


def test_names_are_case_insensitive():
    cache.clear()
    cache.put("TEST.lab.", "A", make_reply(), 300)
    assert cache.get("test.lab.", "A") is not None


def test_answer_is_gone_after_ttl(clock):
    cache.put("short.lab.", "A", make_reply(), 1)
    clock.now += 0.9
    assert cache.get("short.lab.", "A") is not None
    clock.now = 1001.0  # exactly at the TTL counts as expired
    assert cache.get("short.lab.", "A") is None


def test_stale_answer_only_during_grace(clock, monkeypatch):
    monkeypatch.setattr(config, "STALE_GRACE", 60)
    reply = make_reply()
    cache.put("test.lab.", "A", reply, 1)
    assert cache.get_stale("test.lab.", "A") is None  # still fresh, so not stale
    clock.now = 1001.0  # just expired
    assert cache.get("test.lab.", "A") is None
    assert cache.get_stale("test.lab.", "A") is reply  # get() must not delete it
    clock.now = 1060.9
    assert cache.get_stale("TEST.lab.", "A") is reply
    clock.now = 1061.0  # grace time is over
    assert cache.get_stale("test.lab.", "A") is None
    assert cache.get_stale("never.lab.", "A") is None


@pytest.mark.parametrize("operation", [
    lambda: cache.put("test.lab.", "A", make_reply(), 300),
    lambda: cache.get("test.lab.", "A"),
    lambda: cache.get_stale("test.lab.", "A"),
    cache.clear,
], ids=["put", "get", "get_stale", "clear"])
def test_operations_wait_for_the_lock(operation):
    # hold the lock ourselves: the operation must wait, then finish after release
    finished = threading.Event()

    def run():
        operation()
        finished.set()

    with cache._lock:
        threading.Thread(target=run, daemon=True).start()
        assert not finished.wait(0.1)
    assert finished.wait(2)
