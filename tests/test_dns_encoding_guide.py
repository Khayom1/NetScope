"""Verify version-aware DNS diagnosis guidance from local scripted fixtures."""
import inspect
import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import MagicMock, patch
from urllib.error import URLError

from netscope import cli, smart


class DnsEncodingGuideTests(unittest.TestCase):
    def test_newer_and_older_diagnoses_preserve_independent_https_observation(self):
        guide = (Path(__file__).resolve().parents[1] / "docs/report-workflow.md").read_text("utf-8")
        section = " ".join(guide.split("In the combined `diagnose` report", 1)[1]
                           .split("### Read a standalone IPv6 result", 1)[0].split())
        for phrase in (
            "DNS: local hostname encoding failed", "English, Russian or Tajik",
            "does not add a reason field to the JSON", "may show a generic DNS finding instead",
            "does not establish that DNS records are missing or that the network is unavailable",
            "an HTTPS response can still be received on a different path",
            "No additional request, retry or target substitution is made",
        ):
            self.assertIn(phrase, section)
        raw_supported = "could not process the hostname encoding" in inspect.getsource(cli._dns_lookup_with_reason)
        finding_supported = "DNS: local hostname encoding failed" in inspect.getsource(smart.diagnose)
        for lang, title in (
            ("en", "DNS: local hostname encoding failed"),
            ("ru", "DNS: локальная ошибка кодировки имени узла"),
            ("tg", "DNS: хатои маҳаллии рамзгузории номи мизбон"),
        ):
            for https_ok in (True, False):
                response = MagicMock()
                response.__enter__.return_value.status = 200
                with (
                    self.subTest(lang=lang, https_ok=https_ok),
                    patch("sys.argv", ["netscope", "diagnose", "fixture.invalid", "--lang", lang, "--json"]),
                    patch("netscope.cli.socket.getaddrinfo", side_effect=UnicodeError("private fixture")) as dns,
                    patch("netscope.smart.cli.check_port", return_value={"open": True}) as tcp,
                    patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                    patch("netscope.smart.urlopen", return_value=response,
                          side_effect=None if https_ok else URLError("synthetic error")) as https,
                    redirect_stdout(io.StringIO()) as out,
                ):
                    if not raw_supported:
                        with self.assertRaises(UnicodeError):
                            cli.main()
                        self.assertEqual(out.getvalue(), "")
                        tcp.assert_not_called()
                        https.assert_not_called()
                        ping.assert_not_called()
                    else:
                        cli.main()
                        report = json.loads(out.getvalue())
                        self.assertEqual(report["status"], "limited" if https_ok else "problem")
                        self.assertEqual(report["checks"]["dns"]["error"], "DNS lookup could not process the hostname encoding")
                        self.assertNotIn("reason", report["checks"]["dns"])
                        self.assertEqual(report["checks"]["tcp_443"], {"open": True})
                        self.assertEqual(report["checks"]["https"]["ok"], https_ok)
                        self.assertEqual(sum(f["title"] == title for f in report["findings"]),
                                         1 if finding_supported else 0)
                        self.assertNotIn("private fixture", out.getvalue())
                        for operation in (tcp, ping, https):
                            operation.assert_called_once()
                    dns.assert_called_once()
