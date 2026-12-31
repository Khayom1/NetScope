"""Typed IPv6 connection timeout is not a remote refusal or missing DNS."""
import io
import json
import socket
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import MagicMock, call, patch

from netscope.cli import main


class IPv6ConnectionTimeoutTests(unittest.TestCase):
    def test_preserve_dns_and_last_attempt_with_fixed_typed_diagnostic(self):
        addresses = ["2001:db8::1", "2001:db8::2"]
        class DerivedTimeout(TimeoutError):
            pass

        message = "IPv6 TCP connection timed out"
        for error in (TimeoutError(), TimeoutError("synthetic marker"),
                      DerivedTimeout("synthetic marker")):
            for failures, expected in (
                ([OSError("native control"), error], message),
                ([error, error], message),
                ([error, OSError("native control")], "native control"),
            ):
                with (
                    self.subTest(error=type(error), expected=expected),
                    patch("sys.argv", ["netscope", "ipv6", "--host", "fixture.invalid", "--json"]),
                    patch("netscope.cli.dns_lookup", return_value={"ok": True, "addresses": addresses}) as dns,
                    patch("netscope.cli.socket.create_connection", side_effect=failures) as connect,
                    redirect_stdout(io.StringIO()) as out,
                    redirect_stderr(io.StringIO()) as err,
                ):
                    main()
                    self.assertEqual(json.loads(out.getvalue()), {
                        "host": "fixture.invalid", "dns_available": True,
                        "connectivity_available": False, "ipv6_addresses": addresses,
                        "tcp_443_reachable": False, "error": expected,
                    })
                    self.assertNotIn("synthetic marker", out.getvalue())
                    self.assertEqual(err.getvalue(), "")
                    dns.assert_called_once_with("fixture.invalid", socket.AF_INET6)
                    self.assertEqual(connect.call_args_list, [call((a, 443), timeout=3.0) for a in addresses])

    def test_later_existing_address_can_connect(self):
        addresses = ["2001:db8::1", "2001:db8::2", "2001:db8::3"]
        with (
            patch("sys.argv", ["netscope", "ipv6", "--host", "fixture.invalid", "--json"]),
            patch("netscope.cli.dns_lookup", return_value={"ok": True, "addresses": addresses}),
            patch("netscope.cli.socket.create_connection", side_effect=[
                TimeoutError("synthetic marker"), MagicMock()]) as connect,
            redirect_stdout(io.StringIO()) as out,
        ):
            main()
        result = json.loads(out.getvalue())
        self.assertTrue(result["dns_available"])
        self.assertTrue(result["connectivity_available"])
        self.assertTrue(result["tcp_443_reachable"])
        self.assertEqual(result["tested_address"], addresses[1])
        self.assertNotIn("error", result)
        self.assertEqual(connect.call_args_list, [call((a, 443), timeout=3.0) for a in addresses[:2]])

    def test_cleanup_timeout_does_not_reclassify_connected_address(self):
        addresses = ["2001:db8::1", "2001:db8::2"]
        connected = MagicMock()
        connected.__exit__.side_effect = TimeoutError("synthetic cleanup")
        with (
            patch("sys.argv", ["netscope", "ipv6", "--host", "fixture.invalid", "--json"]),
            patch("netscope.cli.dns_lookup", return_value={"ok": True, "addresses": addresses}),
            patch("netscope.cli.socket.create_connection", return_value=connected) as connect,
            redirect_stdout(io.StringIO()) as out,
        ):
            main()
        result = json.loads(out.getvalue())
        self.assertTrue(result["dns_available"])
        self.assertTrue(result["connectivity_available"])
        self.assertEqual(result["tested_address"], addresses[0])
        self.assertNotIn("error", result)
        connect.assert_called_once_with((addresses[0], 443), timeout=3.0)
