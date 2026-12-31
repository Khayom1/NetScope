"""Version-aware direct and IPv6 refusal guidance, using offline mocks."""
import inspect
import os
import socket
import unittest
from pathlib import Path
from unittest.mock import MagicMock, call, patch

from urllib.error import URLError

from netscope.cli import check_port, ipv6_check
from netscope.smart import diagnose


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
                       "No extra connection, retry or target is added",
                       "TCP: the direct connection reported a refusal",
                       "Intermediate revisions may already record the fixed adapter error",
                       "cannot establish which component refused the attempt",
                       "does not alter the recorded primary status"):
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


    def test_combined_diagnosis_explanation_is_version_aware(self):
        supported = 'except ConnectionRefusedError:' in inspect.getsource(check_port)
        modern = '"tcp_refusal_title"' in inspect.getsource(diagnose)
        if "NETSCOPE_REFUSAL_FINDING_DOCS_EXPECT" in os.environ:
            self.assertEqual(modern, os.environ["NETSCOPE_REFUSAL_FINDING_DOCS_EXPECT"] == "1")
        for lang, title in (
            ("en", "TCP: the direct connection reported a refusal"),
            ("ru", "TCP: прямое подключение сообщило об отказе"),
            ("tg", "TCP: пайвасти мустақим рад шуд"),
        ):
            for dns_ok in (False, True):
                for https_ok in (False, True):
                    for failure, typed in ((ConnectionRefusedError("fixture refusal"), True),
                                           (OSError("fixture refusal"), False)):
                        with (
                            self.subTest(lang=lang, dns=dns_ok, https=https_ok, typed=typed),
                            patch("netscope.smart.cli._dns_lookup_with_reason",
                                  return_value=({"ok": dns_ok}, None)) as dns,
                            patch("netscope.cli.socket.create_connection", side_effect=failure) as tcp,
                            patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                            patch("netscope.smart.urlopen", side_effect=None if https_ok else URLError("fixture")) as https,
                        ):
                            https.return_value.__enter__.return_value.status = 200
                            result = diagnose("fixture.invalid", lang=lang)
                        self.assertEqual(result["status"], "healthy" if dns_ok and https_ok else
                                         "limited" if dns_ok or https_ok else "problem")
                        self.assertEqual(result["checks"]["dns"], {"ok": dns_ok})
                        self.assertEqual(result["checks"]["https"]["ok"], https_ok)
                        self.assertIs(result["checks"]["tcp_443"]["open"], False)
                        self.assertEqual(result["checks"]["tcp_443"]["error"],
                                         "TCP connection reported a refusal" if typed and supported else "fixture refusal")
                        self.assertEqual(sum(f["title"] == title for f in result["findings"]),
                                         int(modern and supported and typed))
                        for operation in (dns, tcp, ping, https):
                            operation.assert_called_once()
