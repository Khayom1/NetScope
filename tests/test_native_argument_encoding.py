"""Distinguish a local argument encoding failure from unreadable command output."""
import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from netscope import cli


class NativeArgumentEncodingTests(unittest.TestCase):
    def test_cli_ping_and_trace_encoding_error_has_no_result_or_retry(self):
        failure = UnicodeEncodeError("fixture", "private", 0, 1, "synthetic")
        for system in ("Linux", "Windows", "Darwin"):
            for name, expected in (
                ("ping", "ping command arguments could not be encoded"),
                ("trace", "route trace command arguments could not be encoded"),
            ):
                with (
                    self.subTest(system=system, name=name),
                    patch("sys.argv", ["netscope", name, "fixture.test", "--json"]),
                    patch("netscope.cli.platform.system", return_value=system),
                    patch("netscope.cli.shutil.which", return_value="/synthetic/local-command"),
                    patch("netscope.cli.subprocess.run", side_effect=failure) as native,
                    redirect_stdout(io.StringIO()) as out,
                ):
                    cli.main()
                    native.assert_called_once()
                    self.assertEqual(json.loads(out.getvalue()), {
                        "host": "fixture.test", "ok": False, "error": expected,
                    })
                    self.assertNotIn("private", out.getvalue())

    def test_smart_report_localizes_encoding_without_a_network_verdict(self):
        for language, title in (
            ("en", "Ping arguments could not be encoded"),
            ("ru", "Не удалось закодировать аргументы ping"),
            ("tg", "Рамзгузории аргументҳои ping ноком шуд"),
        ):
            with (
                self.subTest(language=language),
                patch("sys.argv", ["netscope", "diagnose", "fixture.test",
                                  "--lang", language, "--json"]),
                patch("netscope.smart.cli._dns_lookup_with_reason",
                      return_value=({"ok": True}, None)),
                patch("netscope.smart.cli.check_port", return_value={"open": True}),
                patch("netscope.cli.subprocess.run", side_effect=UnicodeEncodeError(
                    "fixture", "private", 0, 1, "synthetic")) as native,
                patch("netscope.smart.urlopen") as request,
                redirect_stdout(io.StringIO()) as out,
            ):
                request.return_value.__enter__.return_value.status = 200
                cli.main()
                native.assert_called_once()
                request.assert_called_once()
                result = json.loads(out.getvalue())
                self.assertEqual(result["status"], "healthy")
                self.assertEqual(result["findings"][-1]["title"], title)
                self.assertIn("HTTPS", result["findings"][-1]["action"])
                self.assertNotIn("statistics", result["checks"]["ping"])
