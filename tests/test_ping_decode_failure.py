"""A native output decoding failure is not a measured packet-loss result."""
import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from netscope import cli


class PingDecodeFailureTests(unittest.TestCase):
    def test_cli_keeps_local_decode_failure_distinct_from_packet_loss(self):
        error = UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid start byte")
        expected = {
            "host": "fixture.test", "ok": False,
            "error": "ping command output could not be decoded",
        }
        with (
            patch("sys.argv", ["netscope", "ping", "fixture.test", "--json"]),
            patch("netscope.cli.platform.system", return_value="Windows"),
            patch("netscope.cli.subprocess.run", side_effect=error) as run,
            redirect_stdout(io.StringIO()) as out,
        ):
            cli.main()
        run.assert_called_once()
        self.assertEqual(json.loads(out.getvalue()), expected)

        titles = {
            "en": "Ping output could not be read",
            "ru": "Не удалось прочитать вывод ping",
            "tg": "Натиҷаи ping хонда нашуд",
        }
        for language, title in titles.items():
            with (
                self.subTest(language=language),
                patch("sys.argv", ["netscope", "diagnose", "fixture.test",
                                     "--lang", language, "--json"]),
                patch("netscope.smart.cli._dns_lookup_with_reason",
                      return_value=({"ok": True}, None)),
                patch("netscope.smart.cli.check_port", return_value={"open": True}),
                patch("netscope.cli.platform.system", return_value="Windows"),
                patch("netscope.cli.subprocess.run", side_effect=error) as run,
                patch("netscope.smart.urlopen") as request,
                redirect_stdout(io.StringIO()) as out,
            ):
                request.return_value.__enter__.return_value.status = 200
                cli.main()
            run.assert_called_once()
            request.assert_called_once()
            result = json.loads(out.getvalue())
            self.assertEqual(result["status"], "healthy")
            self.assertEqual(result["checks"]["ping"], expected)
            self.assertEqual(result["findings"][-1]["title"], title)
            self.assertIn("HTTPS", result["findings"][-1]["action"])
