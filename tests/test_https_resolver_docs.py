"""Version-aware interpretation of name resolution in the separate HTTPS path."""
import inspect
import os
import socket
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError

from netscope.smart import diagnose


class HttpsResolverGuideTests(unittest.TestCase):
    def test_guide_preserves_independent_checks(self):
        doc = (Path(__file__).resolve().parents[1] / "docs/report-workflow.md").read_text("utf-8")
        section = " ".join(doc.split("### Read an HTTPS adapter name-resolution error separately", 1)[1]
                           .split("If the browser cannot contact", 1)[0].split())
        for phrase in ("HTTPS reported a name-resolution error",
                       "not a replacement for the recorded standalone DNS lookup or direct TCP result",
                       "does not identify which name failed",
                       "A successful standalone lookup may coexist with that error",
                       "does not establish missing DNS records",
                       "primary diagnosis status remains unchanged",
                       "Earlier revisions may retain generic HTTPS guidance",
                       "does not establish a typed name-resolution error",
                       "No new lookup, request, retry, or target is added"):
            self.assertIn(phrase, section)

    def test_version_aware_mocked_examples(self):
        modern = "https_resolver_failed" in inspect.getsource(diagnose)
        if "NETSCOPE_HTTPS_RESOLVER_DOCS_EXPECT" in os.environ:
            self.assertEqual(modern, os.environ["NETSCOPE_HTTPS_RESOLVER_DOCS_EXPECT"] == "1")
        for failure, typed in ((socket.gaierror(socket.EAI_AGAIN, "synthetic resolver text"), True),
                               (OSError("synthetic resolver text"), False)):
            for error in (failure, URLError(failure)):
                for dns_ok, tcp_open in ((True, True), (True, False), (False, True), (False, False)):
                    with (
                        self.subTest(error=type(failure), dns=dns_ok, tcp=tcp_open),
                        patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": dns_ok}, None)) as dns,
                        patch("netscope.smart.cli.check_port", return_value={"open": tcp_open}) as tcp,
                        patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                        patch("netscope.smart.urlopen", side_effect=error) as request,
                    ):
                        result = diagnose("fixture.invalid")
                        self.assertEqual(result["checks"]["dns"], {"ok": dns_ok})
                        self.assertEqual(result["checks"]["tcp_443"], {"open": tcp_open})
                        self.assertEqual(result["checks"]["https"], {"checked": True, "ok": False, "error": str(failure)})
                        self.assertEqual(result["status"], "limited" if dns_ok else "problem")
                        findings = [f for f in result["findings"] if f["title"] == "HTTPS reported a name-resolution error"]
                        self.assertEqual(len(findings), int(modern and typed))
                        for attempt in (dns, tcp, ping, request):
                            attempt.assert_called_once()
                        self.assertEqual(request.call_args.args[0].get_method(), "HEAD")
