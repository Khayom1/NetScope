"""Verify documented codec-failure behavior without resolving any host."""
import inspect
import io
import json
import socket
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from netscope import cli


class HostnameEncodingDocsTests(unittest.TestCase):
    def test_guide_matches_version_aware_local_hostname_diagnostics(self):
        guide = (Path(__file__).resolve().parents[1] /
                 "docs/report-workflow.md").read_text("utf-8")
        section = guide.split("### Read a standalone DNS or TCP failure", 1)[1]
        section = section.split("### Browser report handling", 1)[0]
        self.assertIn("before a DNS query or connection is attempted", section)
        self.assertIn("Older revisions may instead raise an", section)
        self.assertIn("No automatic retry or alternative target", section)
        cases = (
            (["dns", "fixture.invalid"], "getaddrinfo", cli._dns_lookup_with_reason,
             "DNS lookup could not process the hostname encoding", "ok"),
            (["dns", "fixture.invalid", "--ipv6"], "getaddrinfo", cli._dns_lookup_with_reason,
             "IPv6 DNS lookup could not process the hostname encoding", "ok"),
            (["port", "fixture.invalid", "443"], "create_connection", cli.check_port,
             "TCP connection could not process the hostname encoding", "open"),
        )
        for args, operation, function, message, flag in cases:
            self.assertIn("`" + message + "`", section)
            newer = "could not process the hostname encoding" in inspect.getsource(function)
            with (
                self.subTest(args=args),
                patch("sys.argv", ["netscope", *args, "--json"]),
                patch("netscope.cli.socket." + operation,
                      side_effect=UnicodeEncodeError("idna", "x", 0, 1, "fixture codec failure")) as native,
                redirect_stdout(io.StringIO()) as out,
            ):
                if newer:
                    cli.main()
                    report = json.loads(out.getvalue())
                    self.assertFalse(report[flag])
                    self.assertEqual(report["error"], message)
                    self.assertNotIn("fixture codec failure", out.getvalue())
                else:
                    with self.assertRaises(UnicodeError):
                        cli.main()
                    self.assertEqual(out.getvalue(), "")
                native.assert_called_once()

    def test_ipv6_encoding_failure_does_not_attempt_tcp(self):
        with (
            patch("netscope.cli.socket.getaddrinfo", side_effect=UnicodeError("fixture")) as resolve,
            patch("netscope.cli.socket.create_connection") as connect,
        ):
            if "could not process the hostname encoding" in inspect.getsource(cli._dns_lookup_with_reason):
                result = cli.ipv6_check("fixture.invalid")
                self.assertFalse(result["dns_available"])
                self.assertFalse(result["connectivity_available"])
                self.assertEqual(result["dns_error"], "IPv6 DNS lookup could not process the hostname encoding")
            else:
                with self.assertRaises(UnicodeError):
                    cli.ipv6_check("fixture.invalid")
            resolve.assert_called_once_with("fixture.invalid", None, socket.AF_INET6, socket.SOCK_STREAM)
            connect.assert_not_called()
