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
