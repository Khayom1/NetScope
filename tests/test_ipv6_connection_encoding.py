"""Local codec failures must not abort an existing IPv6 address sequence."""
import io
import json
import socket
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import MagicMock, call, patch

from netscope.cli import main


class IPv6ConnectionEncodingTests(unittest.TestCase):
    def test_connection_encoding_preserves_dns_and_existing_last_error(self):
        address_list = ["2001:db8::1", "2001:db8::2"]
        local = UnicodeError("synthetic private codec detail")
        message = "IPv6 TCP connection could not process local address encoding"
        for failures, expected in (
            ([local, local], message),
            ([OSError("native failure"), local], message),
            ([local, TimeoutError()], "IPv6 TCP connection timed out"),
        ):
            with (
                self.subTest(expected=expected),
                patch("sys.argv", ["netscope", "ipv6", "--host", "fixture.invalid", "--json"]),
                patch("netscope.cli.dns_lookup", return_value={"ok": True, "addresses": address_list}) as dns,
                patch("netscope.cli.socket.create_connection", side_effect=failures) as connect,
                redirect_stdout(io.StringIO()) as out,
                redirect_stderr(io.StringIO()) as err,
            ):
                main()
                self.assertEqual(json.loads(out.getvalue()), {
                    "host": "fixture.invalid", "dns_available": True,
                    "connectivity_available": False, "ipv6_addresses": address_list,
                    "tcp_443_reachable": False, "error": expected,
                })
                self.assertNotIn("private codec", out.getvalue())
                self.assertEqual(err.getvalue(), "")
                dns.assert_called_once_with("fixture.invalid", socket.AF_INET6)
                self.assertEqual(connect.call_args_list, [call((address, 443), timeout=3.0)
                                                          for address in address_list])

    def test_a_later_already_returned_address_can_connect(self):
        addresses = ["2001:db8::1", "2001:db8::2", "2001:db8::3"]
        with (
            patch("sys.argv", ["netscope", "ipv6", "--host", "fixture.invalid", "--json"]),
            patch("netscope.cli.dns_lookup", return_value={"ok": True, "addresses": addresses}),
            patch("netscope.cli.socket.create_connection",
                  side_effect=[UnicodeError("synthetic private codec"), MagicMock()]) as connect,
            redirect_stdout(io.StringIO()) as out,
        ):
            main()
        result = json.loads(out.getvalue())
        self.assertTrue(result["dns_available"])
        self.assertTrue(result["tcp_443_reachable"])
        self.assertTrue(result["connectivity_available"])
        self.assertEqual(result["ipv6_addresses"], addresses)
        self.assertEqual(result["tested_address"], addresses[1])
        self.assertNotIn("error", result)
        self.assertEqual(connect.call_args_list, [call((a, 443), timeout=3.0) for a in addresses[:2]])
