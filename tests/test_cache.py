# cache tests - Zoya
# run: python -m pytest -q
import dns.message

from resolver import cache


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

# TODO Zoya: test that an answer is gone after its TTL (try a 1 second TTL)
# and that get_stale() still gives it back during the grace time
