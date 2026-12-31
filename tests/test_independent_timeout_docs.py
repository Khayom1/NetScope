"""Guide distinguishes local typed timeout, text-only error and HTTP response."""
import inspect
import unittest
from pathlib import Path
from urllib.error import HTTPError, URLError
from unittest.mock import patch

from netscope.smart import diagnose


class IndependentTimeoutDocsTests(unittest.TestCase):
    def test_guide_preserves_separate_evidence_and_no_retry(self):
        doc = (Path(__file__).resolve().parents[1] / "docs/report-workflow.md").read_text("utf-8")
        section = " ".join(doc.split("### Distinguish an HTTP response from a local timeout")[1]
                           .split("### Read a certificate verification failure")[0].split())
        for phrase in (
            "retain a typed local timeout finding when the independent DNS or direct TCP check failed",
            "The separate HTTPS request timed out",
            "does not claim that the direct TCP check connected",
            "generic error whose text merely contains the word timeout",
            "different from HTTP 408",
            "absence of that finding does not prove there was no timeout",
            "No additional probe or automatic retry is performed",
        ):
            self.assertIn(phrase, section)

    def test_old_and_new_report_timeout_boundaries(self):
        newer = "https_timeout_independent_title" in inspect.getsource(diagnose)
        labels = {
            "en": "The separate HTTPS request timed out",
            "ru": "Истекло время ожидания отдельного запроса HTTPS",
            "tg": "Муҳлати интизории дархости ҷудогонаи HTTPS ба охир расид",
        }
        for lang, label in labels.items():
            for dns_ok, tcp_open in ((False, True), (True, False), (False, False), (True, True)):
                for error, typed, http_reply in (
                    (TimeoutError("fixture timeout"), True, False),
                    (URLError(TimeoutError("fixture timeout")), True, False),
                    (URLError("fixture timeout"), False, False),
                    (HTTPError("https://fixture.invalid/", 408, "fixture", {}, None), False, True),
                ):
                    with (
                        self.subTest(lang=lang, dns=dns_ok, tcp=tcp_open, typed=typed, http_reply=http_reply),
                        patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": dns_ok}, None)) as dns,
                        patch("netscope.smart.cli.check_port", return_value={"open": tcp_open}) as tcp,
                        patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                        patch("netscope.smart.urlopen", side_effect=error) as request,
                    ):
                        report = diagnose("fixture.invalid", lang=lang)
                        self.assertEqual(report["checks"]["dns"], {"ok": dns_ok})
                        self.assertEqual(report["checks"]["tcp_443"], {"open": tcp_open})
                        expected = {"checked": True, "ok": http_reply}
                        if http_reply:
                            expected.update(status_code=408, note="The server returned an HTTP error status.")
                        else:
                            expected["error"] = "fixture timeout"
                        self.assertEqual(report["checks"]["https"], expected)
                        self.assertEqual(report["status"], ("healthy" if dns_ok else "limited") if http_reply
                                         else ("limited" if dns_ok else "problem"))
                        self.assertEqual(sum(f["title"] == label for f in report["findings"]),
                                         int(newer and typed and not (dns_ok and tcp_open)))
                        for attempt in (dns, tcp, ping, request):
                            attempt.assert_called_once()
                        self.assertEqual(request.call_args.kwargs, {"timeout": 3.0})
                        self.assertEqual(request.call_args.args[0].get_method(), "HEAD")
