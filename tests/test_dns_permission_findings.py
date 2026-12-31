"""Local name-resolution access denial is not authoritative DNS evidence."""
import errno
import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import MagicMock, patch
from urllib.error import URLError

from netscope.cli import dns_lookup, ipv6_check, main


class DnsPermissionTests(unittest.TestCase):
    def test_local_dns_denial_keeps_independent_checks_in_all_languages(self):
        for lang, title in (
            ("en", "DNS: local lookup access was denied"),
            ("ru", "DNS: локальный доступ к разрешению имени запрещён"),
            ("tg", "DNS: иҷозати ҷустуҷӯи маҳаллӣ дода нашуд"),
        ):
            for tcp_open in (True, False):
                for https_ok in (True, False):
                    for code in (errno.EACCES, errno.EPERM):
                        with (
                            self.subTest(lang=lang, tcp=tcp_open, https=https_ok, code=code),
                            patch("sys.argv", ["netscope", "diagnose", "fixture.invalid", "--lang", lang, "--json"]),
                            patch("netscope.cli.socket.getaddrinfo",
                                  side_effect=PermissionError(code, "synthetic-private-denial")) as dns,
                            patch("netscope.smart.cli.check_port", return_value={"open": tcp_open}) as tcp,
                            patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                            patch("netscope.smart.urlopen", side_effect=None if https_ok else URLError("fixture")) as fetch,
                            redirect_stdout(io.StringIO()) as out,
                        ):
                            response = MagicMock()
                            response.__enter__.return_value.status = 200
                            fetch.return_value = response
                            main()
                            result = json.loads(out.getvalue())
                        self.assertEqual(result["status"], "limited" if https_ok else "problem")
                        raw = result["checks"]["dns"]
                        self.assertIs(raw["ok"], False)
                        self.assertEqual(raw["error"], "DNS lookup access was denied locally")
                        self.assertGreaterEqual(raw["elapsed_ms"], 0)
                        self.assertNotIn("reason", raw)
                        self.assertEqual(result["checks"]["tcp_443"], {"open": tcp_open})
                        self.assertEqual(result["checks"]["https"]["ok"], https_ok)
                        self.assertEqual(sum(f["title"] == title for f in result["findings"]), 1)
                        self.assertNotIn("synthetic-private-denial", out.getvalue())
                        for operation in (dns, tcp, ping, fetch):
                            operation.assert_called_once()
                        self.assertEqual(fetch.call_args.args[0].get_method(), "HEAD")

    def test_standalone_ipv6_denial_does_not_start_tcp_attempt(self):
        for code in (errno.EACCES, errno.EPERM):
            with (
                self.subTest(code=code),
                patch("netscope.cli.socket.getaddrinfo",
                      side_effect=PermissionError(code, "synthetic-private-denial")) as dns,
                patch("netscope.cli.socket.create_connection") as connect,
            ):
                result = dns_lookup("fixture.invalid")
                self.assertIs(result["ok"], False)
                self.assertEqual(result["error"], "DNS lookup access was denied locally")
                ipv6 = ipv6_check("fixture.invalid")
                self.assertIs(ipv6["dns_available"], False)
                self.assertEqual(ipv6["dns_error"], "IPv6 DNS lookup access was denied locally")
                self.assertNotIn("synthetic-private-denial", str(ipv6))
                self.assertEqual(dns.call_count, 2)
                connect.assert_not_called()
