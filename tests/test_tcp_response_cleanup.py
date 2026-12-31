"""A connected TCP socket is evidence even when native cleanup fails (mock only)."""
import unittest
from unittest.mock import Mock, patch

from netscope.cli import check_port, ipv6_check


class TcpCleanupTests(unittest.TestCase):
    def test_direct_tcp_cleanup_failure_does_not_erase_connection_evidence(self):
        for failure in (None, OSError("synthetic cleanup"), TimeoutError("synthetic cleanup")):
            with self.subTest(failure=failure), patch("netscope.cli.socket.create_connection") as connect:
                connect.return_value.__exit__.side_effect = failure
                result = check_port("fixture.invalid", 443)
                self.assertTrue(result["open"])
                self.assertNotIn("error", result)
                self.assertIn("elapsed_ms", result)
                connect.assert_called_once_with(("fixture.invalid", 443), timeout=3.0)
                connect.return_value.__exit__.assert_called_once()

    def test_ipv6_cleanup_failure_does_not_trigger_another_address_attempt(self):
        addresses = ["2001:db8::1", "2001:db8::2"]
        connection = Mock()
        connection.__enter__ = Mock(return_value=connection)
        connection.__exit__ = Mock(side_effect=OSError("synthetic cleanup"))
        with (
            patch("netscope.cli.dns_lookup", return_value={"ok": True, "addresses": addresses}) as dns,
            patch("netscope.cli.socket.create_connection", return_value=connection) as connect,
        ):
            result = ipv6_check("fixture.invalid")
        self.assertTrue(result["dns_available"])
        self.assertTrue(result["connectivity_available"])
        self.assertTrue(result["tcp_443_reachable"])
        self.assertEqual(result["tested_address"], addresses[0])
        self.assertEqual(result["ipv6_addresses"], addresses)
        self.assertNotIn("error", result)
        dns.assert_called_once()
        connect.assert_called_once_with((addresses[0], 443), timeout=3.0)
        connection.__exit__.assert_called_once()

    def test_actual_connect_error_remains_failure_without_success_inference(self):
        with patch("netscope.cli.socket.create_connection", side_effect=OSError("synthetic refused")) as connect:
            result = check_port("fixture.invalid", 443)
            self.assertFalse(result["open"])
            self.assertEqual(result["error"], "synthetic refused")
            connect.assert_called_once()
        with patch("netscope.cli.socket.create_connection") as connect:
            connect.return_value.__enter__.side_effect = OSError("synthetic entry failure")
            result = check_port("fixture.invalid", 443)
            self.assertFalse(result["open"])
            self.assertEqual(result["error"], "synthetic entry failure")
            connect.return_value.__exit__.assert_not_called()
            connect.assert_called_once()
        with (
            patch("netscope.cli.dns_lookup", return_value={"ok": True, "addresses": ["2001:db8::1"]}),
            patch("netscope.cli.socket.create_connection", side_effect=OSError("synthetic refused")) as connect,
        ):
            result = ipv6_check("fixture.invalid")
            self.assertFalse(result["connectivity_available"])
            self.assertFalse(result["tcp_443_reachable"])
            self.assertEqual(result["error"], "synthetic refused")
            connect.assert_called_once()
