"""Typed refusal is distinct from generic socket failure (offline adapters)."""
import socket
import unittest
from unittest.mock import MagicMock, call, patch

from netscope.cli import check_port, ipv6_check


class ConnectionRefusalTests(unittest.TestCase):
    def test_direct_refusal_is_explicit_without_native_prose(self):
        for failure in (ConnectionRefusedError(), ConnectionRefusedError("synthetic native detail")):
            with self.subTest(failure=failure), patch(
                "netscope.cli.socket.create_connection", side_effect=failure
            ) as connect:
                result = check_port("fixture.test", 443)
                connect.assert_called_once_with(("fixture.test", 443), timeout=3.0)
                self.assertFalse(result["open"])
                self.assertEqual(result["error"], "TCP connection reported a refusal")
                self.assertEqual(set(result), {"host", "port", "open", "elapsed_ms", "error"})

    def test_generic_native_failure_keeps_existing_detail(self):
        with patch("netscope.cli.socket.create_connection", side_effect=OSError("fixture refused")):
            self.assertEqual(check_port("fixture.test", 443)["error"], "fixture refused")

    def test_ipv6_last_error_and_later_success_keep_existing_iteration(self):
        addresses = ["2001:db8::1", "2001:db8::2"]
        dns = {"ok": True, "addresses": addresses}
        for failures, expected in (
            ([TimeoutError(), ConnectionRefusedError("synthetic detail")], False),
            ([ConnectionRefusedError(), MagicMock()], True),
        ):
            with self.subTest(expected=expected), patch(
                "netscope.cli.dns_lookup", return_value=dns
            ) as resolve, patch(
                "netscope.cli.socket.create_connection", side_effect=failures
            ) as connect:
                report = ipv6_check("fixture.test")
                resolve.assert_called_once_with("fixture.test", socket.AF_INET6)
                self.assertEqual(connect.call_args_list, [
                    call((address, 443), timeout=3.0) for address in addresses
                ])
                self.assertEqual(report["tcp_443_reachable"], expected)
                self.assertEqual(report["ipv6_addresses"], addresses)
                if expected:
                    self.assertEqual(report["tested_address"], addresses[-1])
                    self.assertNotIn("error", report)
                else:
                    self.assertEqual(report["error"], "IPv6 TCP connection reported a refusal")
