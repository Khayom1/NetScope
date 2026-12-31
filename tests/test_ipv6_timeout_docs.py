"""Version-aware, offline standalone IPv6 connection timeout guidance."""
import inspect
import os
import unittest
from pathlib import Path
from unittest.mock import MagicMock, call, patch

from netscope.cli import ipv6_check


class IPv6TimeoutGuideTests(unittest.TestCase):
    def test_guide_preserves_lookup_and_connection_roles(self):
        doc = (Path(__file__).resolve().parents[1] / "docs/report-workflow.md").read_text("utf-8")
        section = " ".join(doc.split("A typed IPv6 TCP connection timeout", 1)[1]
                           .split("After successful resolution", 1)[0].split())
        for phrase in ("IPv6 TCP connection timed out",
                       "even when the native exception contains text",
                       "not proof of a remote refusal or outage",
                       "successful preceding DNS lookup remains recorded",
                       "existing address order and last-error rule are unchanged",
                       "A later connected address remains successful",
                       "No extra probes or retries are added"):
            self.assertIn(phrase, section)

    def test_existing_address_attempts_and_last_error(self):
        source = inspect.getsource(ipv6_check)
        supported = 'errors.append("IPv6 TCP connection timed out")' in source
        empty_supported = "IPv6 TCP connection timed out" in source
        if "NETSCOPE_IPV6_TIMEOUT_DOCS_EXPECT" in os.environ:
            self.assertEqual(supported, os.environ["NETSCOPE_IPV6_TIMEOUT_DOCS_EXPECT"] == "1")
        addresses = ["2001:db8::1", "2001:db8::2"]
        typed = TimeoutError("synthetic timeout")
        empty = TimeoutError()
        message = "IPv6 TCP connection timed out"
        for failures, expected in (
            ([typed, typed], message if supported else str(typed)),
            ([typed, empty], message if supported else (message if empty_supported else str(empty))),
            ([typed, OSError("native control")], "native control"),
            ([typed, MagicMock()], None),
        ):
            with (
                self.subTest(expected=expected),
                patch("netscope.cli.dns_lookup", return_value={"ok": True, "addresses": addresses}) as dns,
                patch("netscope.cli.socket.create_connection", side_effect=failures) as attempts,
            ):
                result = ipv6_check("fixture.invalid")
                self.assertTrue(result["dns_available"])
                self.assertEqual(result["ipv6_addresses"], addresses)
                self.assertEqual(result["connectivity_available"], expected is None)
                self.assertEqual(result["tcp_443_reachable"], expected is None)
                if expected is None:
                    self.assertNotIn("error", result)
                    self.assertEqual(result["tested_address"], addresses[1])
                else:
                    self.assertEqual(result["error"], expected)
                dns.assert_called_once()
                self.assertEqual(attempts.call_args_list, [call((a, 443), timeout=3.0) for a in addresses])
