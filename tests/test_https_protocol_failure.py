"""An HTTP transport failure does not establish a remote or certificate outage."""
import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from http.client import BadStatusLine, IncompleteRead, RemoteDisconnected
from unittest.mock import patch
from urllib.error import URLError

from netscope.cli import main


class HttpsProtocolFailureTests(unittest.TestCase):
    def test_direct_and_wrapped_http_failures_preserve_independent_checks(self):
        failures = (
            BadStatusLine("private synthetic reply"),
            IncompleteRead(b"private synthetic body", 42),
            RemoteDisconnected("private synthetic disconnect"),
        )
        for lang, title in (
            ("en", "HTTPS did not produce a usable HTTP response"),
            ("ru", "HTTPS не получил пригодный ответ HTTP"),
            ("tg", "HTTPS ҷавоби қобили истифодаи HTTP нагирифт"),
        ):
            for dns_ok, tcp_open in ((True, True), (True, False), (False, True), (False, False)):
                for failure in failures:
                    for error in (failure, URLError(failure)):
                        with (
                            self.subTest(lang=lang, dns=dns_ok, tcp=tcp_open, error=type(error)),
                            patch("sys.argv", ["netscope", "diagnose", "fixture.invalid", "--lang", lang, "--json"]),
                            patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": dns_ok}, None)) as dns,
                            patch("netscope.smart.cli.check_port", return_value={"open": tcp_open}) as tcp,
                            patch("netscope.smart.cli.ping_host", return_value={"ok": True, "statistics": {"packet_loss_percent": 0}}) as ping,
                            patch("netscope.smart.urlopen", side_effect=error) as fetch,
                            redirect_stdout(io.StringIO()) as out,
                            redirect_stderr(io.StringIO()) as err,
                        ):
                            main()
                            result = json.loads(out.getvalue())
                            self.assertEqual(result["status"], "limited" if dns_ok else "problem")
                            self.assertEqual(result["checks"]["https"], {
                                "checked": True, "ok": False,
                                "error": "HTTPS exchange did not produce a usable HTTP response",
                            })
                            self.assertEqual(result["checks"]["dns"], {"ok": dns_ok})
                            self.assertEqual(result["checks"]["tcp_443"], {"open": tcp_open})
                            self.assertEqual(sum(f["title"] == title for f in result["findings"]), 1)
                            self.assertNotIn("private synthetic", out.getvalue())
                            self.assertEqual(err.getvalue(), "")
                            for operation in (dns, tcp, ping, fetch):
                                operation.assert_called_once()
                            self.assertEqual(fetch.call_args.args[0].get_method(), "HEAD")
