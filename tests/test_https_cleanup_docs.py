"""Version-aware documentation for cleanup after recorded local HEAD responses."""
import inspect
import io
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.error import HTTPError

from netscope.smart import diagnose


class HttpsCleanupGuideTests(unittest.TestCase):
    def test_guide_distinguishes_response_cleanup_from_new_probe(self):
        doc = (Path(__file__).resolve().parents[1] / "docs/report-workflow.md").read_text("utf-8")
        section = " ".join(doc.split("### Read a usable final HTTP status", 1)[1]
                           .split("### Distinguish an HTTP response", 1)[0].split())
        for phrase in (
            "raised HTTP response object is closed without reading the response body",
            "does not turn that already received response into an HTTPS failure",
            "Older reports may contain both an affirmative outcome and a cleanup error",
            "keep that original evidence",
            "recorded status is not evidence that a complete page loads",
            "No new check or automatic retry is added",
        ):
            self.assertIn(phrase, section)

    def test_mocked_cleanup_boundaries_do_not_change_independent_checks(self):
        newer = "exc.close()" in inspect.getsource(diagnose)
        for status in (200, 404):
            for raised in (False, True):
                with self.subTest(status=status, raised=raised):
                    stream = io.BytesIO(b"synthetic fixture")
                    error = HTTPError("https://fixture.invalid/", status, "fixture", {}, stream)
                    error.close = Mock(wraps=error.close)
                    error.read = Mock()
                    with (
                        patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)) as dns,
                        patch("netscope.smart.cli.check_port", return_value={"open": True}) as tcp,
                        patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                        patch("netscope.smart.urlopen") as request,
                    ):
                        if raised:
                            request.side_effect = error
                        else:
                            request.return_value.__enter__.return_value.status = status
                            request.return_value.__exit__.side_effect = OSError("fixture cleanup")
                        report = diagnose("fixture.invalid")
                    expected = {"checked": True, "ok": True, "status_code": status}
                    if raised:
                        expected["note"] = (
                            "The HTTP adapter reported this response through an HTTPError exception."
                            if 200 <= status < 400 and "through an HTTPError exception" in inspect.getsource(diagnose)
                            else "The server returned an HTTP error status."
                        )
                        self.assertEqual(error.close.call_count, int(newer))
                        error.read.assert_not_called()
                        if newer:
                            self.assertTrue(stream.closed)
                    elif not newer:
                        expected["error"] = "fixture cleanup"
                    self.assertEqual(report["checks"]["https"], expected)
                    self.assertEqual(report["checks"]["dns"], {"ok": True})
                    self.assertEqual(report["checks"]["tcp_443"], {"open": True})
                    self.assertEqual(report["status"], "healthy")
                    for attempt in (dns, tcp, ping, request):
                        attempt.assert_called_once()
                    self.assertEqual(request.call_args.args[0].get_method(), "HEAD")
                    stream.close()

    def test_guide_preserves_unusable_status_through_cleanup(self):
        doc = (Path(__file__).resolve().parents[1] / "docs/report-workflow.md").read_text("utf-8")
        section = " ".join(doc.split("When the adapter returns an unusable status", 1)[1]
                           .split("### Distinguish an HTTP response", 1)[0].split())
        for phrase in (
            "preserve the recorded protocol outcome",
            "no `status_code`, fixed protocol-failure message",
            "or a local timeout",
            "native cleanup text is not substituted",
            "Earlier revisions could report the cleanup error instead",
            "Keep older evidence unchanged",
            "not a retry, another HEAD request, or a successful page load",
        ):
            self.assertIn(phrase, section)

    def test_mocked_invalid_status_cleanup_has_version_aware_evidence(self):
        source = inspect.getsource(diagnose)
        modern = 'not https["ok"] and not https_protocol_failed' in source
        for status in (101, 600):
            for error in (OSError("synthetic cleanup marker"), TimeoutError("synthetic cleanup marker")):
                with (
                    self.subTest(status=status, error=type(error).__name__),
                    patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)) as dns,
                    patch("netscope.smart.cli.check_port", return_value={"open": True}) as tcp,
                    patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                    patch("netscope.smart.urlopen") as request,
                ):
                    response = request.return_value
                    response.__enter__.return_value.status = status
                    response.__exit__.side_effect = error
                    report = diagnose("fixture.invalid")
                    actual = report["checks"]["https"]
                    if modern:
                        self.assertEqual(actual, {"checked": True, "ok": False,
                            "error": "HTTPS exchange did not produce a usable HTTP response"})
                        self.assertNotIn("synthetic cleanup marker", str(report))
                        self.assertTrue(any(f["title"] == "HTTPS did not produce a usable HTTP response"
                                            for f in report["findings"]))
                    else:
                        self.assertEqual(actual["error"], "synthetic cleanup marker")
                    self.assertEqual(report["checks"]["dns"], {"ok": True})
                    self.assertEqual(report["checks"]["tcp_443"], {"open": True})
                    for attempt in (dns, tcp, ping, request):
                        attempt.assert_called_once()
                    self.assertEqual(request.call_args.args[0].get_method(), "HEAD")
                    response.__exit__.assert_called_once()
                    response.__enter__.return_value.read.assert_not_called()
