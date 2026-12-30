"""Verify the documented, version-aware local TCP encoding outcome."""
import inspect
import io
import json
import socket
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import MagicMock, patch
from urllib.error import URLError

from netscope import cli, smart


class TcpEncodingGuideTests(unittest.TestCase):
    def test_guide_distinguishes_local_failure_from_remote_port_state(self):
        guide = (Path(__file__).resolve().parents[1] / "docs/report-workflow.md").read_text("utf-8")
        section = " ".join(guide.split("In the combined diagnosis, a revision with localized TCP findings", 1)[1]
                           .split("### Read a standalone IPv6 result", 1)[0].split())
        for phrase in (
            "TCP: local hostname encoding failed", "English, Russian or Tajik",
            "does not add a reason field to the JSON",
            "may show a generic TCP finding instead",
            "does not establish that port 443 is closed or unreachable",
            "A received HTTPS response can still coexist with this direct TCP failure",
            "existing headline remains `healthy` if HTTPS succeeds and `limited` if HTTPS fails",
            "No additional request, retry or target substitution is made",
        ):
            self.assertIn(phrase, section)

    def test_version_aware_cli_report_preserves_independent_checks(self):
        message = "TCP connection could not process the hostname encoding"
        raw_supported = message in inspect.getsource(cli.check_port)
        finding_supported = "TCP: local hostname encoding failed" in inspect.getsource(smart.diagnose)
        for lang, title in (
            ("en", "TCP: local hostname encoding failed"),
            ("ru", "TCP: локальная ошибка кодировки имени узла"),
            ("tg", "TCP: хатои маҳаллии рамзгузории номи мизбон"),
        ):
            for https_ok in (True, False):
                response = MagicMock()
                response.__enter__.return_value.status = 200
                with (
                    self.subTest(lang=lang, https_ok=https_ok),
                    patch("sys.argv", ["netscope", "diagnose", "fixture.invalid", "--lang", lang, "--json"]),
                    patch("netscope.cli.socket.getaddrinfo", return_value=[
                        (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("192.0.2.1", 0))
                    ]) as dns,
                    patch("netscope.cli.socket.create_connection", side_effect=UnicodeError("private fixture")) as tcp,
                    patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                    patch("netscope.smart.urlopen", return_value=response,
                          side_effect=None if https_ok else URLError("synthetic error")) as https,
                    redirect_stdout(io.StringIO()) as out,
                ):
                    if not raw_supported:
                        with self.assertRaises(UnicodeError):
                            cli.main()
                        self.assertEqual(out.getvalue(), "")
                        https.assert_not_called()
                        ping.assert_not_called()
                    else:
                        cli.main()
                        report = json.loads(out.getvalue())
                        self.assertEqual(report["status"], "healthy" if https_ok else "limited")
                        self.assertTrue(report["checks"]["dns"]["ok"])
                        self.assertEqual(report["checks"]["dns"]["addresses"], ["192.0.2.1"])
                        raw = report["checks"]["tcp_443"]
                        self.assertIs(raw["open"], False)
                        self.assertEqual(raw["error"], message)
                        self.assertNotIn("reason", raw)
                        self.assertGreaterEqual(raw["elapsed_ms"], 0)
                        self.assertEqual(report["checks"]["https"]["ok"], https_ok)
                        self.assertEqual(sum(f["title"] == title for f in report["findings"]),
                                         1 if finding_supported else 0)
                        self.assertNotIn("private fixture", out.getvalue())
                        https.assert_called_once()
                        ping.assert_called_once()
                    dns.assert_called_once()
                    tcp.assert_called_once()
