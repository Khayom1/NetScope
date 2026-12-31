"""A connection-adapter resolver error does not erase the preceding IPv6 DNS result."""
import io
import json
import socket
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import MagicMock, call, patch

from netscope.cli import main


class IPv6ConnectionResolverTests(unittest.TestCase):
    def test_preserve_dns_and_last_attempt_with_fixed_typed_diagnostic(self):
        addresses = ["2001:db8::1", "2001:db8::2"]
        class DerivedResolverError(socket.gaierror):
            pass

        message = "IPv6 TCP connection reported a name-resolution error"
        for error in (socket.gaierror(), socket.gaierror(socket.EAI_AGAIN, "synthetic marker"),
                      DerivedResolverError(socket.EAI_FAIL, "synthetic marker")):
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
                socket.gaierror(socket.EAI_AGAIN, "synthetic marker"), MagicMock()]) as connect,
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
