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

    def test_local_https_encoding_guide_keeps_dns_tcp_evidence_independent(self):
        from urllib.error import URLError
        from netscope import smart

        guide = (Path(__file__).resolve().parents[1] /
                 "docs/report-workflow.md").read_text("utf-8")
        section = guide.split("A local HTTPS text-encoding failure is different", 1)[1]
        section = section.split("### Distinguish an HTTP response", 1)[0]
        diagnostic = "HTTPS request could not process local text encoding"
        for phrase in (
            diagnostic, "`checked: true`", "`ok: false`", "no `status_code`",
            "direct\nor wrapped", "original DNS and TCP observations\nremain independent",
            "cannot establish remote service\nfailure or certificate problems",
            "Older revisions may raise a local\nexception",
            "keep certificate\nverification enabled", "No automatic retry or extra probe",
        ):
            self.assertIn(phrase, section)
        newer = diagnostic in inspect.getsource(smart.diagnose)
        failure = UnicodeEncodeError("idna", "private fixture", 0, 1, "synthetic codec")
        for error in (failure, URLError(failure)):
            for lang in ("en", "ru", "tg"):
                with (
                    self.subTest(error=type(error), lang=lang),
                    patch("sys.argv", ["netscope", "diagnose", "fixture.invalid", "--lang", lang, "--json"]),
                    patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)),
                    patch("netscope.smart.cli.check_port", return_value={"open": True}),
                    patch("netscope.smart.cli.ping_host", return_value={"ok": True}),
                    patch("netscope.smart.urlopen", side_effect=error) as native,
                    redirect_stdout(io.StringIO()) as out,
                ):
                    if not newer and isinstance(error, UnicodeError):
                        with self.assertRaises(UnicodeError):
                            cli.main()
                        self.assertEqual(out.getvalue(), "")
                    else:
                        cli.main()
                        report = json.loads(out.getvalue())
                        self.assertEqual(report["status"], "limited")
                        self.assertEqual(report["checks"]["dns"], {"ok": True})
                        self.assertEqual(report["checks"]["tcp_443"], {"open": True})
                        https = report["checks"]["https"]
                        self.assertTrue(https["checked"])
                        self.assertFalse(https["ok"])
                        self.assertNotIn("status_code", https)
                        if newer:
                            self.assertEqual(https["error"], diagnostic)
                            self.assertNotIn("private fixture", out.getvalue())
                    native.assert_called_once()
