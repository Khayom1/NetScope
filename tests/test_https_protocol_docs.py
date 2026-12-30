"""Verify the documented HTTP transport failure boundary using only fixtures."""
import inspect
import io
import json
import unittest
from contextlib import redirect_stdout
from http.client import BadStatusLine, IncompleteRead
from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError

from netscope import cli, smart


class HttpsProtocolDocsTests(unittest.TestCase):
    def test_unusable_response_guidance_matches_installed_revision(self):
        guide = (Path(__file__).resolve().parents[1] / "docs/report-workflow.md").read_text("utf-8")
        section = guide.split("An HTTP transport failure during the HTTPS exchange",1)[1]
        section = section.split("### Distinguish an HTTP response",1)[0]
        diagnostic = "HTTPS exchange did not produce a usable HTTP response"
        normalized = " ".join(section.split())
        for phrase in (
            diagnostic, "`checked: true`", "`ok: false`", "no `status_code`",
            "including exceptions wrapped by the local URL library",
            "English, Russian and Tajik", "Older revisions",
            "DNS, TCP and ping observations remain independent",
            "does not establish that the remote service is offline",
            "keep certificate verification enabled",
            "does not issue an automatic retry, change the HEAD request, or fetch an alternative target",
        ):
            self.assertIn(phrase, normalized)
        newer = diagnostic in inspect.getsource(smart.diagnose)
        for failure in (BadStatusLine("private synthetic line"), IncompleteRead(b"private synthetic part", 4)):
            for error in (failure, URLError(failure)):
                with (
                    self.subTest(error=type(error), failure=type(failure)),
                    patch("sys.argv", ["netscope", "diagnose", "fixture.invalid", "--json"]),
                    patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)) as dns,
                    patch("netscope.smart.cli.check_port", return_value={"open": True}) as tcp,
                    patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                    patch("netscope.smart.urlopen", side_effect=error) as fetch,
                    redirect_stdout(io.StringIO()) as out,
                ):
                    if not newer and not isinstance(error, URLError):
                        with self.assertRaises(type(failure)):
                            cli.main()
                        self.assertEqual(out.getvalue(), "")
                    else:
                        cli.main()
                        report = json.loads(out.getvalue())
                        self.assertEqual(report["status"], "limited")
                        self.assertEqual(report["checks"]["dns"], {"ok": True})
                        self.assertEqual(report["checks"]["tcp_443"], {"open": True})
                        self.assertEqual(report["checks"]["ping"], {"ok": True})
                        https = report["checks"]["https"]
                        self.assertEqual(https["checked"], True)
                        self.assertEqual(https["ok"], False)
                        self.assertNotIn("status_code", https)
                        if newer:
                            self.assertEqual(https["error"], diagnostic)
                            self.assertNotIn("private synthetic", out.getvalue())
                    dns.assert_called_once()
                    tcp.assert_called_once()
                    fetch.assert_called_once()
                    self.assertEqual(fetch.call_args.args[0].get_method(), "HEAD")
                    if newer or isinstance(error, URLError):
                        ping.assert_called_once()
                    else:
                        ping.assert_not_called()
