"""Version-aware direct and IPv6 refusal guidance, using offline mocks."""
import inspect
import os
import socket
import unittest
from pathlib import Path
from unittest.mock import MagicMock, call, patch

from netscope.cli import check_port, ipv6_check


class RefusalGuideTests(unittest.TestCase):
    def test_guide_limits_refusal_to_adapter_evidence(self):
        doc = (Path(__file__).resolve().parents[1] / "docs/report-workflow.md").read_text("utf-8")
        section = " ".join(doc.split("### Distinguish an adapter-reported TCP refusal", 1)[1]
                           .split("### Read a direct TCP adapter", 1)[0].split())
        for phrase in ("TCP connection reported a refusal", "IPv6 TCP connection reported a refusal",
                       "last failed existing address attempt", "address order remain unchanged",
                       "later successful connection still records success",
                       "not a universal closed-port verdict or a service outage",
                       "Ordinary untyped socket errors retain",
                       "Older versions may preserve native exception text",
                       "No extra connection, retry or target is added"):
            self.assertIn(phrase, section)

    def test_direct_refusal_version_specific_outcome(self):
        source = inspect.getsource(check_port)
        supported = 'except ConnectionRefusedError:' in source
        if "NETSCOPE_REFUSAL_DOCS_EXPECT" in os.environ:
            self.assertEqual(supported, os.environ["NETSCOPE_REFUSAL_DOCS_EXPECT"] == "1")
        blank = "TCP connection failed without an error description" if "failed without an error description" in source else ""
        for failure, expected in ((ConnectionRefusedError("fixture native"), "TCP connection reported a refusal" if supported else "fixture native"),
                                  (ConnectionRefusedError(), "TCP connection reported a refusal" if supported else blank),
                                  (OSError("fixture control"), "fixture control")):
            with self.subTest(failure=failure), patch("netscope.cli.socket.create_connection", side_effect=failure) as connect:
                result = check_port("fixture.invalid", 443)
                self.assertFalse(result["open"])
                self.assertEqual(result["error"], expected)
                connect.assert_called_once_with(("fixture.invalid", 443), timeout=3.0)

    def test_ipv6_last_failure_and_later_success(self):
        source = inspect.getsource(ipv6_check)
        supported = 'except ConnectionRefusedError:' in source
        if "NETSCOPE_REFUSAL_DOCS_EXPECT" in os.environ:
            self.assertEqual(supported, os.environ["NETSCOPE_REFUSAL_DOCS_EXPECT"] == "1")
        addresses = ["2001:db8::1", "2001:db8::2"]
        failure = ConnectionRefusedError("fixture native")
        for errors, expected in (([OSError("first"), failure], "IPv6 TCP connection reported a refusal" if supported else "fixture native"),
                                 ([failure, OSError("last")], "last"),
                                 ([failure, MagicMock()], None)):
            with self.subTest(expected=expected), patch("netscope.cli.dns_lookup", return_value={"ok": True, "addresses": addresses}) as resolve, patch("netscope.cli.socket.create_connection", side_effect=errors) as connect:
                result = ipv6_check("fixture.invalid")
                resolve.assert_called_once_with("fixture.invalid", socket.AF_INET6)
                self.assertEqual(connect.call_args_list, [call((a, 443), timeout=3.0) for a in addresses])
                self.assertEqual(result["ipv6_addresses"], addresses)
                self.assertTrue(result["dns_available"])
                self.assertEqual(result["connectivity_available"], expected is None)
                if expected is None:
                    self.assertEqual(result["tested_address"], addresses[-1])
                    self.assertNotIn("error", result)
                else:
                    self.assertEqual(result["error"], expected)
