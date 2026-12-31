"""Version-aware documentation of typed non-certificate TLS errors."""
import inspect
import os
import ssl
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError

from netscope.smart import diagnose


class HttpsTlsGuideTests(unittest.TestCase):
    def test_documented_boundaries_and_preserved_error(self):
        doc = (Path(__file__).resolve().parents[1] / "docs/report-workflow.md").read_text("utf-8")
        section = " ".join(doc.split("### Read a typed TLS error that is not a certificate-verification error", 1)[1]
                           .split("If the browser cannot contact", 1)[0].split())
        for phrase in (
            "HTTPS reported a TLS error",
            "also available in Russian and Tajik",
            "without a usable HTTP status",
            "does not establish certificate verification failure, a remote outage, or a particular cause",
            "does not establish a typed TLS error",
            "Earlier revisions may retain generic HTTPS guidance",
            "Keep certificate verification enabled",
            "no additional request, retry, or target is added",
            "The primary diagnosis status remains unchanged",
            "raw local error may include private details",
        ):
            self.assertIn(phrase, section)

    def test_version_aware_mocked_examples(self):
        modern = "https_tls_failed" in inspect.getsource(diagnose)
        if "NETSCOPE_TLS_DOCS_EXPECT" in os.environ:
            self.assertEqual(modern, os.environ["NETSCOPE_TLS_DOCS_EXPECT"] == "1")
        for failure, typed in ((ssl.SSLError("synthetic TLS text"), True),
                               (ssl.SSLCertVerificationError("synthetic TLS text"), False),
                               (OSError("synthetic TLS text"), False)):
            for error in (failure, URLError(failure)):
                for dns_ok, tcp_open in ((True, True), (True, False), (False, True), (False, False)):
                    with (
                        self.subTest(error=type(failure), dns=dns_ok, tcp=tcp_open),
                        patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": dns_ok}, None)) as dns,
                        patch("netscope.smart.cli.check_port", return_value={"open": tcp_open}) as tcp,
                        patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                        patch("netscope.smart.urlopen", side_effect=error) as request,
                    ):
                        report = diagnose("fixture.invalid")
                        self.assertEqual(report["checks"]["https"], {"checked": True, "ok": False, "error": str(failure)})
                        self.assertEqual(report["checks"]["dns"], {"ok": dns_ok})
                        self.assertEqual(report["checks"]["tcp_443"], {"open": tcp_open})
                        self.assertEqual(report["status"], "limited" if dns_ok else "problem")
                        findings = [f for f in report["findings"] if f["title"] == "HTTPS reported a TLS error"]
                        self.assertEqual(len(findings), int(modern and typed))
                        if findings:
                            self.assertIn("Keep certificate verification enabled", findings[0]["action"])
                        for attempt in (dns, tcp, ping, request):
                            attempt.assert_called_once()
                        self.assertEqual(request.call_args.args[0].get_method(), "HEAD")
