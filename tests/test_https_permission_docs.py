"""Version-aware documentation for local HTTPS permission denial."""
import inspect
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError

from netscope.smart import diagnose


class HttpsPermissionGuideTests(unittest.TestCase):
    def test_documented_permission_boundary_and_recovery(self):
        doc = (Path(__file__).resolve().parents[1] / "docs/report-workflow.md").read_text("utf-8")
        section = " ".join(doc.split("In a supporting revision, a typed local HTTPS request permission denial", 1)[1]
                           .split("### Read a standalone IPv6 result", 1)[0].split())
        for phrase in (
            "`HTTPS request access was denied locally`",
            "without a usable HTTP status",
            "HTTPS: local request access was denied",
            "not evidence of a remote outage or certificate failure",
            "Earlier revisions may retain native exception text",
            "rather than weakening them",
            "no new request, retry or target is added",
            "untyped error do not establish a typed permission denial",
        ):
            self.assertIn(phrase, section)

    def test_version_aware_direct_and_wrapped_mocked_errors(self):
        supported = "https_permission_failed" in inspect.getsource(diagnose)
        failure = PermissionError("synthetic local denial")
        for error in (failure, URLError(failure)):
            for dns_ok in (True, False):
                with (
                    self.subTest(error=type(error), dns=dns_ok),
                    patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": dns_ok}, None)) as dns,
                    patch("netscope.smart.cli.check_port", return_value={"open": True}) as tcp,
                    patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                    patch("netscope.smart.urlopen", side_effect=error) as request,
                ):
                    report = diagnose("fixture.invalid")
                self.assertEqual(report["checks"]["https"], {"checked": True, "ok": False,
                    "error": "HTTPS request access was denied locally" if supported else str(failure)})
                self.assertEqual(report["checks"]["dns"], {"ok": dns_ok})
                self.assertEqual(report["checks"]["tcp_443"], {"open": True})
                self.assertEqual(report["status"], "limited" if dns_ok else "problem")
                self.assertEqual(sum(f["title"] == "HTTPS: local request access was denied"
                                     for f in report["findings"]), int(supported))
                for attempt in (dns, tcp, ping, request):
                    attempt.assert_called_once()
                self.assertEqual(request.call_args.args[0].get_method(), "HEAD")
