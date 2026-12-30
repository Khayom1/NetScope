"""Local hostname codec failures aren't evidence of DNS records or TCP reachability."""
import io
import json
import socket
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch

from netscope.cli import main, ipv6_check


class HostnameEncodingFailureTests(unittest.TestCase):
    def test_cli_dns_and_tcp_return_explicit_local_failure_without_retry(self):
        failure = UnicodeError("private native codec diagnostic")
        for args, operation, expected, result_key in (
            (["dns", "fixture.invalid"], "getaddrinfo",
             "DNS lookup could not process the hostname encoding", "ok"),
            (["dns", "fixture.invalid", "--ipv6"], "getaddrinfo",
             "IPv6 DNS lookup could not process the hostname encoding", "ok"),
            (["port", "fixture.invalid", "443"], "create_connection",
             "TCP connection could not process the hostname encoding", "open"),
        ):
            with (
                self.subTest(args=args),
                patch("sys.argv", ["netscope", *args, "--json"]),
                patch("netscope.cli.socket." + operation, side_effect=failure) as native,
                redirect_stdout(io.StringIO()) as out,
                redirect_stderr(io.StringIO()) as err,
            ):
                main()
                native.assert_called_once()
                result = json.loads(out.getvalue())
                self.assertFalse(result[result_key])
                self.assertEqual(result["error"], expected)
                self.assertEqual(err.getvalue(), "")
                self.assertNotIn("private native", out.getvalue())
                self.assertGreaterEqual(result["elapsed_ms"], 0)

    def test_ipv6_local_hostname_encoding_failure_does_not_connect(self):
        with (
            patch("netscope.cli.socket.getaddrinfo",
                  side_effect=UnicodeEncodeError("idna", "x", 0, 1, "synthetic")) as resolve,
            patch("netscope.cli.socket.create_connection") as connect,
        ):
            result = ipv6_check("fixture.invalid")
        resolve.assert_called_once_with("fixture.invalid", None, socket.AF_INET6, socket.SOCK_STREAM)
        connect.assert_not_called()
        self.assertEqual(result, {
            "host": "fixture.invalid", "dns_available": False, "connectivity_available": False,
            "ipv6_addresses": [], "dns_error": "IPv6 DNS lookup could not process the hostname encoding",
        })

    def test_https_local_encoding_failure_is_bounded_and_preserves_other_checks(self):
        from urllib.error import URLError

        failure = UnicodeEncodeError("idna", "private native codec diagnostic", 0, 1, "synthetic")
        for lang, title in (
            ("en", "HTTPS reported a local text encoding error"),
            ("ru", "HTTPS сообщил о локальной ошибке кодировки текста"),
            ("tg", "HTTPS хатои рамзгузории матни маҳаллиро хабар дод"),
        ):
            for dns_ok, tcp_open in ((True, True), (True, False), (False, False)):
                for error in (failure, URLError(failure)):
                    with (
                        self.subTest(lang=lang, dns_ok=dns_ok, tcp_open=tcp_open, error=type(error)),
                        patch("sys.argv", ["netscope", "diagnose", "fixture.invalid",
                                          "--lang", lang, "--json"]),
                        patch("netscope.smart.cli._dns_lookup_with_reason",
                              return_value=({"ok": dns_ok}, None)),
                        patch("netscope.smart.cli.check_port", return_value={"open": tcp_open}),
                        patch("netscope.smart.cli.ping_host",
                              return_value={"ok": True, "statistics": {"packet_loss_percent": 0}}),
                        patch("netscope.smart.urlopen", side_effect=error) as native,
                        redirect_stdout(io.StringIO()) as out,
                        redirect_stderr(io.StringIO()) as err,
                    ):
                        main()
                        result = json.loads(out.getvalue())
                        self.assertEqual(result["status"], "limited" if dns_ok else "problem")
                        self.assertEqual(result["checks"]["https"], {
                            "checked": True, "ok": False,
                            "error": "HTTPS request could not process local text encoding",
                        })
                        self.assertEqual(result["checks"]["dns"], {"ok": dns_ok})
                        self.assertEqual(result["checks"]["tcp_443"], {"open": tcp_open})
                        self.assertEqual(sum(item["title"] == title for item in result["findings"]), 1)
                        self.assertNotIn("private native", out.getvalue())
                        self.assertEqual(err.getvalue(), "")
                        native.assert_called_once()
