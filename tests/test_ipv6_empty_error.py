"""Keep native IPv6 failure diagnostics usable when an exception has no text."""
import io
import json
import socket
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from netscope.cli import main


class IPv6EmptyErrorTests(unittest.TestCase):
    def test_cli_reports_a_bounded_reason_for_empty_connection_errors(self):
        for failure, expected in (
            (TimeoutError(), "IPv6 TCP connection timed out"),
            (OSError(), "IPv6 TCP connection failed"),
            (OSError(" \t"), "IPv6 TCP connection failed"),
            (OSError(101, "Network is unreachable"), "[Errno 101] Network is unreachable"),
        ):
            with (
                self.subTest(failure=failure),
                patch("sys.argv", ["netscope", "ipv6", "--host", "fixture.test", "--json"]),
                patch("netscope.cli.dns_lookup", return_value={
                    "ok": True, "addresses": ["2001:db8::1", "2001:db8::2"],
                }) as dns,
                patch("netscope.cli.socket.create_connection", side_effect=failure) as connect,
                redirect_stdout(io.StringIO()) as out,
            ):
                main()
                result = json.loads(out.getvalue())
                dns.assert_called_once_with("fixture.test", socket.AF_INET6)
                self.assertEqual(connect.call_count, 2)
                self.assertEqual(result, {
                    "host": "fixture.test", "dns_available": True,
                    "connectivity_available": False,
                    "ipv6_addresses": ["2001:db8::1", "2001:db8::2"],
                    "tcp_443_reachable": False, "error": expected,
                })

    def test_cli_reports_missing_resolver_error_without_claiming_no_records(self):
        for error in ("", " \t", None):
            with (
                self.subTest(error=error),
                patch("sys.argv", ["netscope", "ipv6", "--host", "fixture.test", "--json"]),
                patch("netscope.cli.dns_lookup", return_value={"ok": False, "error": error}),
                patch("netscope.cli.socket.create_connection") as connect,
                redirect_stdout(io.StringIO()) as out,
            ):
                main()
                connect.assert_not_called()
                self.assertEqual(json.loads(out.getvalue())["dns_error"],
                                 "IPv6 DNS lookup failed without an error description")
