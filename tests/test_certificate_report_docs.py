"""Verify certificate guidance against the unchanged mocked report, not live TLS."""
import ssl
import unittest
from pathlib import Path
from urllib.error import URLError
from unittest.mock import patch

from netscope.smart import diagnose


class CertificateReportDocsTests(unittest.TestCase):
    def test_certificate_documentation_retains_recorded_evidence(self):
        doc = (Path(__file__).resolve().parents[1] / "docs/report-workflow.md").read_text(encoding="utf-8")
        section = doc.split("### Read a certificate verification failure")[1].split("### When a local response")[0]
        for text in (
            "English, Russian\nand Tajik",
            "Older revisions may retain only generic HTTPS failure guidance",
            "`checked: true`, `ok: false`, with\n`error` and no `status_code`",
            "a phrase in that string\nalone does not establish the typed certificate error",
            "Keep certificate verification enabled",
            "does not downgrade\nto unverified HTTPS or retry",
        ):
            self.assertIn(text, section)
        phrase = "synthetic certificate verification failed"
        for lang in ("en", "ru", "tg"):
            for err in (URLError(ssl.SSLCertVerificationError(phrase)), URLError(phrase)):
                with (
                    self.subTest(lang=lang, error_type=type(err.reason).__name__),
                    patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)) as dns,
                    patch("netscope.smart.cli.check_port", return_value={"open": True}) as tcp,
                    patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                    patch("netscope.smart.urlopen", side_effect=err) as fetch,
                ):
                    report = diagnose("fixture.invalid", lang=lang)
                    self.assertEqual(report["status"], "limited")
                    self.assertEqual(report["checks"]["https"], {"checked": True, "ok": False, "error": str(err.reason)})
                    for attempt in (dns, tcp, ping, fetch):
                        attempt.assert_called_once()
                    self.assertEqual(fetch.call_args.kwargs, {"timeout": 3.0})
                    self.assertEqual(fetch.call_args.args[0].get_method(), "HEAD")
