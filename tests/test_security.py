
import unittest

import dns.message
import dns.rrset

from resolver import config, validate


class TestDNSValidation(unittest.TestCase):

    def setUp(self):
        # Create a DNS query for example.com
        self.query = dns.message.make_query("example.com.", "A")

        # Create a valid response to that query
        self.response = dns.message.make_response(self.query)

        # Expected address of our upstream DNS server
        self.valid_addr = (config.UPSTREAM_IP, config.UPSTREAM_PORT)

    def test_valid_response(self):
        # A legitimate answer should be accepted
        self.response.answer.append(
            dns.rrset.from_text(
                "example.com.", 300, "IN", "A", "192.0.2.1"
            )
        )

        ok, reason = validate.check(
            self.query, self.response.to_wire(), self.valid_addr
        )

        self.assertTrue(ok)
        self.assertEqual(reason, "ok")

    def test_wrong_transaction_id(self):
        # Change the response ID so it does not match our query
        self.response.id = (self.query.id + 1) % 65536

        ok, reason = validate.check(
            self.query, self.response.to_wire(), self.valid_addr
        )

        self.assertFalse(ok)
        self.assertEqual(reason, "wrong_id")

    def test_wrong_source(self):
        # Use the correct IP but the wrong port
        wrong_addr = (config.UPSTREAM_IP, config.UPSTREAM_PORT + 1)

        ok, reason = validate.check(
            self.query, self.response.to_wire(), wrong_addr
        )

        self.assertFalse(ok)
        self.assertEqual(reason, "wrong_source")

    def test_malformed_response(self):
        # Send data that is not a valid DNS packet
        ok, reason = validate.check(
            self.query, b"not a DNS packet", self.valid_addr
        )

        self.assertFalse(ok)
        self.assertEqual(reason, "malformed")

    def test_valid_cname_response(self):
        # example.com points to another domain through a CNAME
        self.response.answer.append(
            dns.rrset.from_text(
                "example.com.", 300, "IN", "CNAME", "alias.example.net."
            )
        )

        # The final A record belongs to the CNAME target
        self.response.answer.append(
            dns.rrset.from_text(
                "alias.example.net.", 300, "IN", "A", "192.0.2.2"
            )
        )

        ok, reason = validate.check(
            self.query, self.response.to_wire(), self.valid_addr
        )

        self.assertTrue(ok)
        self.assertEqual(reason, "ok")

    def test_unrelated_answer_rejected(self):
        # Add an answer for a domain that was never requested
        self.response.answer.append(
            dns.rrset.from_text(
                "unrelated.com.", 300, "IN", "A", "192.0.2.3"
            )
        )

        ok, reason = validate.check(
            self.query, self.response.to_wire(), self.valid_addr
        )

        self.assertFalse(ok)
        self.assertEqual(reason, "unrelated_answer")


if __name__ == "__main__":
    unittest.main()

