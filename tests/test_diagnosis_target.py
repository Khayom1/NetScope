"""Offline regression: every diagnosis must describe one submitted host."""
import io
import json
from http.client import HTTPMessage
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch
from urllib.parse import urlsplit

from netscope import cli, smart, web


INVALID = (
    "fixture.invalid:8443", "fixture.invalid/path", "fixture.invalid?query",
    "fixture.invalid#fragment", "fixture.invalid%2e", "[2001:db8::1]",
    "fe80::1%lo", "https://fixture.invalid", "local@fixture.invalid",
    "fixture.invalid\\path", "fixture. invalid", "fixture.invalid\x00", " ",
    "-fixture.invalid", "--help",
)
VALID = (
    ("  Fixture.Invalid.  ", "Fixture.Invalid."),
    ("192.0.2.1", "192.0.2.1"),
    ("2001:DB8::1", "2001:DB8::1"),
    ("::ffff:192.0.2.1", "::ffff:192.0.2.1"),
    ("localhost", "localhost"),
)


class DiagnosisTargetTests(unittest.TestCase):
    def test_direct_invalid_targets_never_dispatch(self):
        with (
            patch("netscope.smart.cli._dns_lookup_with_reason") as dns,
            patch("netscope.smart.cli.check_port") as tcp,
            patch("netscope.smart.cli.ping_host") as ping,
            patch("netscope.smart.urlopen") as https,
            patch("socket.socket", side_effect=AssertionError("network forbidden")),
        ):
            for host in INVALID:
                with self.subTest(host=host), self.assertRaisesRegex(ValueError, "hostname or IP address"):
                    smart.diagnose(host)
            for probe in (dns, tcp, ping, https):
                probe.assert_not_called()

    def test_cli_invalid_targets_exit_two_without_dispatch_or_save(self):
        with (
            patch("netscope.smart.diagnose") as diagnose,
            patch("netscope.cli.save_report") as save,
            patch("socket.socket", side_effect=AssertionError("network forbidden")),
        ):
            for host in INVALID:
                with self.subTest(host=host), redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err, patch("sys.argv", ["netscope", "diagnose", "--json", "--output", "unused.json", "--", host]):
                    with self.assertRaises(SystemExit) as exit:
                        cli.main()
                    self.assertEqual(exit.exception.code, 2)
                    self.assertEqual(out.getvalue(), "")
                    self.assertIn("hostname or IP address", err.getvalue())
                    self.assertNotIn("Traceback", err.getvalue())
            diagnose.assert_not_called()
            save.assert_not_called()

    def test_web_invalid_targets_validation_and_api_reject_before_dispatch(self):
        with patch("netscope.web.diagnose") as diagnose, patch("socket.socket", side_effect=AssertionError("network forbidden")):
            for host in INVALID:
                with self.subTest(host=host):
                    with self.assertRaises(ValueError):
                        web.validate_host(host)
                    payload = json.dumps({"action": "diagnose", "host": host}).encode()
                    handler = object.__new__(web.Handler)
                    handler.headers = HTTPMessage()
                    handler.headers["Content-Length"] = str(len(payload))
                    handler.path = "/api/run"
                    handler.rfile = io.BytesIO(payload)
                    with (
                        patch.object(handler, "_check_host", return_value=True),
                        patch.object(handler, "_check_origin", return_value=True),
                        patch.object(handler, "_allow_request", return_value=True),
                        patch.object(handler, "_json") as reply,
                    ):
                        handler.do_POST()
                        reply.assert_called_once()
                        self.assertEqual(reply.call_args.args[0], 400)
                        self.assertFalse(reply.call_args.args[1]["ok"])
            diagnose.assert_not_called()

    def test_valid_hosts_keep_the_same_target_in_all_checks(self):
        for entered, host in VALID:
            with (
                self.subTest(host=host),
                patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)) as dns,
                patch("netscope.smart.cli.check_port", return_value={"open": True}) as tcp,
                patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                patch("netscope.smart.urlopen") as https,
                patch("socket.socket", side_effect=AssertionError("network forbidden")),
                patch("sys.argv", ["netscope", "diagnose", entered, "--json", "--timeout", "2"]),
                redirect_stdout(io.StringIO()) as out,
            ):
                https.return_value.__enter__.return_value.status = 200
                self.assertEqual(web.validate_host(entered), host)
                cli.main()
                self.assertEqual(json.loads(out.getvalue())["host"], host)
                dns.assert_called_once_with(host)
                tcp.assert_called_once_with(host, 443, 2.0)
                ping.assert_called_once_with(host, count=3, timeout=2)
                https.assert_called_once()
                url = urlsplit(https.call_args.args[0].full_url)
                self.assertEqual(url.hostname, host.lower())
                self.assertIsNone(url.port)
                self.assertEqual(url.path, "/")
                self.assertEqual(url.query, "")
                self.assertEqual(url.fragment, "")
