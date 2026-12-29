"""Keep standalone DNS/TCP failures readable without adding network attempts."""
import io
import json
import socket
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from netscope.cli import _dns_lookup_with_reason, main


class EmptyNativeErrorTests(unittest.TestCase):
    def test_dns_cli_keeps_an_explicit_failure_and_one_resolver_call(self):
        for failure, expected in (
            (OSError(), "DNS lookup failed without an error description"),
            (OSError(" \t"), "DNS lookup failed without an error description"),
            (TimeoutError(), "DNS lookup timed out"),
            (OSError("native resolver error"), "native resolver error"),
        ):
            with (
                self.subTest(failure=failure),
                patch("sys.argv", ["netscope", "dns", "fixture.test", "--json"]),
                patch("netscope.cli.socket.getaddrinfo", side_effect=failure) as resolve,
                redirect_stdout(io.StringIO()) as out,
            ):
                main()
                result = json.loads(out.getvalue())
                resolve.assert_called_once_with("fixture.test", None, socket.AF_UNSPEC, socket.SOCK_STREAM)
                self.assertEqual(set(result), {"host", "ok", "error", "elapsed_ms"})
                self.assertFalse(result["ok"])
                self.assertEqual(result["error"], expected)

    def test_dns_timeout_reason_and_ipv6_context_are_preserved(self):
        with patch("netscope.cli.socket.getaddrinfo", side_effect=TimeoutError()):
            data, reason = _dns_lookup_with_reason("fixture.test", socket.AF_INET6)
        self.assertEqual(reason, "dns_timeout")
        self.assertEqual(data["error"], "IPv6 DNS lookup timed out")
        with patch("netscope.cli.socket.getaddrinfo", side_effect=OSError()):
            data, reason = _dns_lookup_with_reason("fixture.test", socket.AF_INET6)
        self.assertIsNone(reason)
        self.assertEqual(data["error"], "IPv6 DNS lookup failed without an error description")

    def test_empty_resolver_result_is_distinct_from_an_exception(self):
        for flags, family, expected in (
            ([], socket.AF_UNSPEC, "DNS lookup returned no addresses"),
            (["--ipv6"], socket.AF_INET6, "IPv6 DNS lookup returned no addresses"),
        ):
            with (
                self.subTest(family=family),
                patch("sys.argv", ["netscope", "dns", "fixture.test", "--json", *flags]),
                patch("netscope.cli.socket.getaddrinfo", return_value=[]) as resolve,
                redirect_stdout(io.StringIO()) as out,
            ):
                main()
                resolve.assert_called_once_with("fixture.test", None, family, socket.SOCK_STREAM)
                result = json.loads(out.getvalue())
                self.assertEqual(set(result), {"host", "ok", "addresses", "error", "elapsed_ms"})
                self.assertFalse(result["ok"])
                self.assertEqual(result["addresses"], [])
                self.assertEqual(result["error"], expected)

    def test_empty_ipv6_result_does_not_attempt_a_tcp_connection(self):
        from netscope.cli import ipv6_check

        with (
            patch("netscope.cli.socket.getaddrinfo", return_value=[]) as resolve,
            patch("netscope.cli.socket.create_connection") as connect,
        ):
            result = ipv6_check("fixture.test")
        resolve.assert_called_once_with("fixture.test", None, socket.AF_INET6, socket.SOCK_STREAM)
        connect.assert_not_called()
        self.assertFalse(result["dns_available"])
        self.assertFalse(result["connectivity_available"])
        self.assertEqual(result["ipv6_addresses"], [])
        self.assertEqual(result["dns_error"], "IPv6 DNS lookup returned no addresses")

    def test_tcp_cli_keeps_an_explicit_failure_and_one_connection_attempt(self):
        for failure, expected in (
            (OSError(), "TCP connection failed without an error description"),
            (OSError(" \t"), "TCP connection failed without an error description"),
            (TimeoutError(), "TCP connection timed out"),
            (OSError("native connection error"), "native connection error"),
        ):
            with (
                self.subTest(failure=failure),
                patch("sys.argv", ["netscope", "port", "fixture.test", "443", "--json"]),
                patch("netscope.cli.socket.create_connection", side_effect=failure) as connect,
                redirect_stdout(io.StringIO()) as out,
            ):
                main()
                result = json.loads(out.getvalue())
                connect.assert_called_once_with(("fixture.test", 443), timeout=3.0)
                self.assertEqual(set(result), {"host", "port", "open", "error", "elapsed_ms"})
                self.assertFalse(result["open"])
                self.assertEqual(result["error"], expected)
