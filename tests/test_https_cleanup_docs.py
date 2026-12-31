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
            "HEAD status is not evidence that a complete page loads",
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
                        expected["note"] = "The server returned an HTTP error status."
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
