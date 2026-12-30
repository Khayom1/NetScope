"""Local TCP text encoding failures are not evidence of a closed port."""
import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import MagicMock, patch
from urllib.error import URLError

from netscope.cli import main


class TcpEncodingFindingTests(unittest.TestCase):
    def test_actual_tcp_codec_failure_preserves_dns_and_https_evidence(self):
        for lang, title in (
            ("en", "TCP: local hostname encoding failed"),
            ("ru", "TCP: локальная ошибка кодировки имени узла"),
            ("tg", "TCP: хатои маҳаллии рамзгузории номи мизбон"),
        ):
            for dns_ok in (True, False):
                for https_ok in (True, False):
                    response = MagicMock()
                    response.__enter__.return_value.status = 200
                    with (
                        self.subTest(lang=lang, dns=dns_ok, https=https_ok),
                        patch("sys.argv", ["netscope", "diagnose", "fixture.invalid", "--lang", lang, "--json"]),
                        patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": dns_ok}, None)) as dns,
                        patch("netscope.cli.socket.create_connection", side_effect=UnicodeError("private fixture")) as tcp,
                        patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                        patch("netscope.smart.urlopen", return_value=response,
                              side_effect=None if https_ok else URLError("synthetic failure")) as https,
                        redirect_stdout(io.StringIO()) as out,
                        redirect_stderr(io.StringIO()) as err,
                    ):
                        main()
                        report = json.loads(out.getvalue())
                        self.assertEqual(report["status"], "healthy" if dns_ok and https_ok else
                                         "limited" if dns_ok or https_ok else "problem")
                        self.assertEqual(report["checks"]["dns"], {"ok": dns_ok})
                        self.assertFalse(report["checks"]["tcp_443"]["open"])
                        self.assertEqual(report["checks"]["tcp_443"]["error"],
                                         "TCP connection could not process the hostname encoding")
                        self.assertEqual(report["checks"]["https"]["ok"], https_ok)
                        self.assertEqual(sum(f["title"] == title for f in report["findings"]), 1)
                        self.assertNotIn("private fixture", out.getvalue())
                        self.assertEqual(err.getvalue(), "")
                        for operation in (dns, tcp, ping, https):
                            operation.assert_called_once()
