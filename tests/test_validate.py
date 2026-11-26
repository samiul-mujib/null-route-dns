# test_validate.py - Sami (testing Ugo's validate.py)
# Feeds validate.check() real replies and forged ones, and checks that
# only the real ones get through.   run: python -m pytest -q
import dns.message
import dns.rcode
import dns.rrset

from resolver import config, validate

UNBOUND = (config.UPSTREAM_IP, config.UPSTREAM_PORT)


def make_query(name="test.lab", qtype="A"):
    return dns.message.make_query(name, qtype)


def make_reply(query, *records):
    # records like ("test.lab.", "A", "10.0.0.1")
    reply = dns.message.make_response(query)
    for name, rtype, value in records:
        reply.answer.append(dns.rrset.from_text(name, 300, "IN", rtype, value))
    return reply


def test_real_reply_is_accepted():
    q = make_query()
    r = make_reply(q, ("test.lab.", "A", "10.0.0.1"))
    assert validate.check(q, r.to_wire(), UNBOUND) == (True, "ok")


def test_nxdomain_with_no_answer_is_accepted():
    q = make_query("nope.lab")
    r = make_reply(q)
    r.set_rcode(dns.rcode.NXDOMAIN)
    assert validate.check(q, r.to_wire(), UNBOUND) == (True, "ok")


def test_reply_from_wrong_address_is_rejected():
    q = make_query()
    r = make_reply(q, ("test.lab.", "A", "10.0.0.1"))
    assert validate.check(q, r.to_wire(), ("172.28.0.30", 53)) == (False, "wrong_source")


def test_reply_from_wrong_port_is_rejected():
    q = make_query()
    r = make_reply(q, ("test.lab.", "A", "10.0.0.1"))
    assert validate.check(q, r.to_wire(), (config.UPSTREAM_IP, 5555)) == (False, "wrong_source")


def test_wrong_id_is_rejected():
    q = make_query()
    r = make_reply(q, ("test.lab.", "A", "10.0.0.1"))
    r.id = (q.id + 1) % 65536
    assert validate.check(q, r.to_wire(), UNBOUND) == (False, "wrong_id")


def test_answer_to_a_different_question_is_rejected():
    q = make_query("test.lab")
    other = make_query("evil.lab")
    other.id = q.id                          # attacker guessed the ID
    r = make_reply(other, ("evil.lab.", "A", "6.6.6.6"))
    assert validate.check(q, r.to_wire(), UNBOUND) == (False, "wrong_question")


def test_garbage_bytes_are_rejected():
    q = make_query()
    assert validate.check(q, b"\x12\x34not a dns packet", UNBOUND) == (False, "malformed")


def test_query_sent_back_is_rejected():
    q = make_query()                         # same ID and question, but QR flag not set
    assert validate.check(q, q.to_wire(), UNBOUND) == (False, "not_response")


def test_extra_record_for_another_name_is_rejected():
    # cache poisoning try: real answer plus a fake record for bank.lab
    q = make_query()
    r = make_reply(q, ("test.lab.", "A", "10.0.0.1"), ("bank.lab.", "A", "6.6.6.6"))
    assert validate.check(q, r.to_wire(), UNBOUND) == (False, "unrelated_answer")


def test_cname_chain_is_accepted():
    q = make_query("www.lab")
    r = make_reply(q, ("www.lab.", "CNAME", "test.lab."), ("test.lab.", "A", "10.0.0.1"))
    assert validate.check(q, r.to_wire(), UNBOUND) == (True, "ok")
