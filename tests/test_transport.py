
import unittest
from unittest.mock import patch

import dns.message
import dns.flags
import dns.rdatatype

from resolver import upstream
class TestTCPFallback(unittest.TestCase):

    @patch("resolver.upstream.validate.check", return_value=(True, "ok"))
    @patch("resolver.upstream.dns.query.tcp")
    @patch("resolver.upstream._udp_once")
    def test_truncated_udp_uses_tcp(
        self, mock_udp, mock_tcp, mock_validate
    ):
        # Create the original DNS query
        query = dns.message.make_query(
            "example.com",
            dns.rdatatype.A
        )

        # Simulate a truncated UDP response
        udp_reply = dns.message.make_response(query)
        udp_reply.flags |= dns.flags.TC

        # Simulate a successful TCP response
        tcp_reply = dns.message.make_response(query)

        mock_udp.return_value = udp_reply
        mock_tcp.return_value = tcp_reply

        # Run the upstream query
        reply, info = upstream.query("example.com", "A")

        # Check that TCP fallback happened
        self.assertTrue(info["tcp_fallback"])
        self.assertEqual(info["transport"], "tcp")

        # Check that the TCP response was returned
        self.assertEqual(reply.id, tcp_reply.id)

        # Check that TCP was actually called
        mock_tcp.assert_called_once()

class TestDNSOverTLS(unittest.TestCase):

    @patch("resolver.upstream.config.TRANSPORT", "dot")
    @patch("resolver.upstream.ssl.create_default_context")
    @patch("resolver.upstream.validate.check", return_value=(True, "ok"))
    @patch("resolver.upstream.dns.query.tls")
    def test_dot_query_uses_tls(
        self, mock_tls, mock_validate, mock_ssl
    ):
        query = dns.message.make_query(
            "example.com",
            dns.rdatatype.A
        )

        tls_reply = dns.message.make_response(query)
        mock_tls.return_value = tls_reply

        reply, info = upstream.query("example.com", "A")

        self.assertEqual(info["transport"], "dot")
        self.assertEqual(reply.id, tls_reply.id)
        mock_tls.assert_called_once()