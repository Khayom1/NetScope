"""Local hostname encoding failures retain separate connection evidence."""
import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import MagicMock, patch
from urllib.error import URLError

from netscope.cli import main


class DnsEncodingFindingTests(unittest.TestCase):
    def test_diagnosis_preserves_local_encoding_failure_in_all_languages(self):
        for lang, title in (
            ("en", "DNS: local hostname encoding failed"),
            ("ru", "DNS: локальная ошибка кодировки имени узла"),
            ("tg", "DNS: хатои маҳаллии рамзгузории номи мизбон"),
        ):
            for tcp_open in (True, False):
                for https_ok in (True, False):
                    response = MagicMock()
                    response.__enter__.return_value.status = 200
                    with (
                        self.subTest(lang=lang, tcp=tcp_open, https=https_ok),
                        patch("sys.argv", ["netscope", "diagnose", "fixture.invalid", "--lang", lang, "--json"]),
                        patch("netscope.cli.socket.getaddrinfo", side_effect=UnicodeError("private synthetic detail")) as dns,
                        patch("netscope.smart.cli.check_port", return_value={"open": tcp_open}) as tcp,
                        patch("netscope.smart.cli.ping_host", return_value={"ok": True, "statistics": {"packet_loss_percent": 0}}) as ping,
                        patch("netscope.smart.urlopen", return_value=response,
                              side_effect=None if https_ok else URLError("synthetic failure")) as https,
                        redirect_stdout(io.StringIO()) as out,
                        redirect_stderr(io.StringIO()) as err,
                    ):
                        main()
                        result = json.loads(out.getvalue())
                        self.assertEqual(result["status"], "limited" if https_ok else "problem")
                        check = result["checks"]["dns"]
                        self.assertEqual(check["error"], "DNS lookup could not process the hostname encoding")
                        self.assertFalse(check["ok"])
                        self.assertGreaterEqual(check["elapsed_ms"], 0)
                        self.assertNotIn("reason", check)
                        self.assertEqual(result["checks"]["tcp_443"], {"open": tcp_open})
                        self.assertEqual(result["checks"]["https"]["ok"], https_ok)
                        self.assertEqual(sum(f["title"] == title for f in result["findings"]), 1)
                        self.assertNotIn("private synthetic detail", out.getvalue())
                        self.assertEqual(err.getvalue(), "")
                        for operation in (dns, tcp, ping, https):
                            operation.assert_called_once()
