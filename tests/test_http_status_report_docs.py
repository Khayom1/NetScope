"""Verify the documented distinction using native adapter fixtures only."""
import unittest
from pathlib import Path
from urllib.error import HTTPError, URLError
from unittest.mock import patch

from netscope.smart import diagnose


class HttpStatusReportDocsTests(unittest.TestCase):
    def test_received_http_errors_and_local_timeout_have_distinct_raw_fields(self):
        text = (Path(__file__).resolve().parents[1] / "docs/report-workflow.md").read_text(encoding="utf-8")
        section = text.split("### Distinguish an HTTP response from a local timeout")[1].split(
            "### Read a certificate verification failure")[0]
        for phrase in (
            "did not receive a complete request in time",
            "proxy reported an invalid upstream response",
            "`checks.https.status_code: 408` or `502`",
            "do not recompute it from the code alone",
            "has `ok: false`, an `error` and no `status_code`",
            "English, Russian and Tajik",
            "`Passed · HTTP 408`",
            "Older Web interfaces may omit",
        ):
            self.assertIn(phrase, section)
        for lang in ("en", "ru", "tg"):
            for code in (408, 502, 504, None):
                with (
                    self.subTest(lang=lang, code=code),
                    patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)) as dns,
                    patch("netscope.smart.cli.check_port", return_value={"open": True}) as tcp,
                    patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                    patch("netscope.smart.urlopen") as fetch,
                ):
                    fetch.side_effect = (HTTPError("https://fixture.test/", code, "fixture", {}, None)
                                         if code else URLError(TimeoutError("fixture timeout")))
                    report = diagnose("fixture.test", lang=lang)
                    raw = report["checks"]["https"]
                    if code:
                        self.assertEqual(raw, {"checked": True, "ok": True, "status_code": code,
                                               "note": "The server returned an HTTP error status."})
                        self.assertEqual(report["status"], "healthy")
                    else:
                        self.assertEqual(raw, {"checked": True, "ok": False, "error": "fixture timeout"})
                        self.assertEqual(report["status"], "limited")
                    for attempt in (dns, tcp, ping, fetch):
                        attempt.assert_called_once()
                    self.assertEqual(fetch.call_args.args[0].get_method(), "HEAD")
