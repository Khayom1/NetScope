"""A local TCP access denial is not a remote port verdict (mock only)."""
import errno
import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import MagicMock, patch
from urllib.error import URLError

from netscope.cli import check_port, ipv6_check, main


class TcpPermissionTests(unittest.TestCase):
    def test_diagnose_keeps_independent_local_denial_in_all_languages(self):
        for lang, title in (
            ("en", "TCP: local connection access was denied"),
            ("ru", "TCP: локальный доступ к соединению запрещён"),
            ("tg", "TCP: иҷозати пайвасти маҳаллӣ дода нашуд"),
        ):
            for dns_ok in (True, False):
                for https_ok in (True, False):
                    for code in (errno.EACCES, errno.EPERM):
                        with (
                            self.subTest(lang=lang, dns=dns_ok, https=https_ok, code=code),
                            patch("sys.argv", ["netscope", "diagnose", "fixture.invalid", "--lang", lang, "--json"]),
                            patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": dns_ok}, None)) as dns,
                            patch("netscope.cli.socket.create_connection",
                                  side_effect=PermissionError(code, "synthetic-private-denial")) as tcp,
                            patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                            patch("netscope.smart.urlopen", side_effect=None if https_ok else URLError("fixture")) as fetch,
                            redirect_stdout(io.StringIO()) as out,
                        ):
                            response = MagicMock()
                            response.__enter__.return_value.status = 200
                            fetch.return_value = response
                            main()
                            result = json.loads(out.getvalue())
                        self.assertEqual(result["status"], "healthy" if dns_ok and https_ok else
                                         "limited" if dns_ok or https_ok else "problem")
                        self.assertEqual(result["checks"]["dns"], {"ok": dns_ok})
                        self.assertEqual(result["checks"]["https"]["ok"], https_ok)
                        self.assertFalse(result["checks"]["tcp_443"]["open"])
                        self.assertEqual(result["checks"]["tcp_443"]["error"],
                                         "TCP connection access was denied locally")
                        self.assertEqual(sum(f["title"] == title for f in result["findings"]), 1)
                        self.assertNotIn("synthetic-private-denial", out.getvalue())
                        for operation in (dns, tcp, ping, fetch):
                            operation.assert_called_once()
                        self.assertEqual(fetch.call_args.args[0].get_method(), "HEAD")

    def test_ipv6_preserves_existing_address_attempts_and_bounded_denial(self):
        addresses = ["2001:db8::1", "2001:db8::2"]
        for succeeds in (True, False):
            with (
                self.subTest(succeeds=succeeds),
                patch("netscope.cli.dns_lookup", return_value={"ok": True, "addresses": addresses}) as dns,
                patch("netscope.cli.socket.create_connection") as connect,
            ):
                connect.side_effect = [
                    PermissionError(errno.EACCES, "synthetic-private-denial"),
                    MagicMock() if succeeds else PermissionError(errno.EPERM, "synthetic-private-denial"),
                ]
                result = ipv6_check("fixture.invalid")
            self.assertTrue(result["dns_available"])
            self.assertEqual(result["ipv6_addresses"], addresses)
            self.assertEqual(result["connectivity_available"], succeeds)
            if succeeds:
                self.assertEqual(result["tested_address"], addresses[1])
                self.assertNotIn("error", result)
            else:
                self.assertEqual(result["error"], "IPv6 TCP connection access was denied locally")
            self.assertNotIn("synthetic-private-denial", str(result))
            dns.assert_called_once()
            self.assertEqual(connect.call_count, 2)

    def test_existing_connection_evidence_survives_denied_cleanup(self):
        with patch("netscope.cli.socket.create_connection") as connect:
            connect.return_value.__exit__.side_effect = PermissionError(errno.EPERM, "synthetic-private-denial")
            result = check_port("fixture.invalid", 443)
        self.assertTrue(result["open"])
        self.assertNotIn("error", result)
        connect.assert_called_once()
