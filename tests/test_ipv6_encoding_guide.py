"""Verify the version-aware standalone IPv6 encoding guide without probes."""
import inspect
import io
import json
import socket
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest.mock import MagicMock, call, patch

from netscope import cli


class IPv6EncodingGuideTests(unittest.TestCase):
    def test_documentation_distinguishes_lookup_from_connection(self):
        guide = (Path(__file__).resolve().parents[1] / "docs/report-workflow.md").read_text("utf-8")
        section = " ".join(guide.split("### Read a standalone IPv6 result", 1)[1]
                           .split("### Browser report handling", 1)[0].split())
        for phrase in (
            "IPv6 lookup that cannot process hostname encoding",
            "it does not reach the TCP stage",
            "IPv6 TCP connection could not process local address encoding",
            "recorded resolver result and returned IPv6 addresses remain available",
            "if a later address connects",
            "if all fail, the last error is shown",
            "does not establish a closed remote port",
            "no native codec exception text, additional target or retry is added",
            "Earlier revisions may raise a local encoding exception",
        ):
            self.assertIn(phrase, section)

    def test_actual_cli_preserves_existing_address_sequence_on_supporting_revisions(self):
        message = "IPv6 TCP connection could not process local address encoding"
        supported = message in inspect.getsource(cli.ipv6_check)
        addresses = ["2001:db8::1", "2001:db8::2", "2001:db8::3"]
        for success in (False, True):
            error = UnicodeError("private synthetic native error")
            sequence = [error, MagicMock()] if success else [error, error, error]
            with (
                self.subTest(success=success),
                patch("sys.argv", ["netscope", "ipv6", "--host", "fixture.invalid", "--json"]),
                patch("netscope.cli.dns_lookup", return_value={"ok": True, "addresses": addresses}) as dns,
                patch("netscope.cli.socket.create_connection", side_effect=sequence) as connect,
                redirect_stdout(io.StringIO()) as out,
                redirect_stderr(io.StringIO()) as err,
            ):
                if not supported:
                    with self.assertRaises(UnicodeError):
                        cli.main()
                    self.assertEqual(out.getvalue(), "")
                    connect.assert_called_once_with((addresses[0], 443), timeout=3.0)
                else:
                    cli.main()
                    report = json.loads(out.getvalue())
                    self.assertTrue(report["dns_available"])
                    self.assertEqual(report["ipv6_addresses"], addresses)
                    self.assertEqual(report["connectivity_available"], success)
                    self.assertEqual(report["tcp_443_reachable"], success)
                    expected = addresses[:2] if success else addresses
                    self.assertEqual(connect.call_args_list, [call((a, 443), timeout=3.0) for a in expected])
                    if success:
                        self.assertEqual(report["tested_address"], addresses[1])
                        self.assertNotIn("error", report)
                    else:
                        self.assertEqual(report["error"], message)
                    self.assertNotIn("private synthetic", out.getvalue())
                    self.assertEqual(err.getvalue(), "")
                dns.assert_called_once_with("fixture.invalid", socket.AF_INET6)
