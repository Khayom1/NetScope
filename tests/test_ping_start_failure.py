"""Native launch failures do not invent ping loss or erase other observations."""
import errno
import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
from netscope import cli


class PingStartFailureTests(unittest.TestCase):
    def test_local_ping_start_failure_is_bounded_on_each_platform(self):
        for system in ("Linux", "Windows", "Darwin"):
            with self.subTest(system=system), patch(
                "netscope.cli.platform.system", return_value=system
            ), patch("netscope.cli.subprocess.run", side_effect=OSError(
                errno.ENOEXEC, "synthetic", "private-native-path"
            )) as run:
                self.assertEqual(cli.ping_host("fixture.invalid"), {
                    "host": "fixture.invalid", "ok": False,
                    "error": "ping command could not be started",
                })
                run.assert_called_once()

    def test_diagnosis_preserves_healthy_https_and_localizes_start_failure(self):
        for language, title in {
            "en": "Local ping command could not be started",
            "ru": "Не удалось запустить локальную команду ping",
            "tg": "Фармони маҳаллии ping оғоз нашуд",
        }.items():
            with (
                self.subTest(language=language),
                patch("sys.argv", ["netscope", "diagnose", "fixture.invalid",
                                    "--lang", language, "--json"]),
                patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)),
                patch("netscope.smart.cli.check_port", return_value={"open": True}),
                patch("netscope.cli.platform.system", return_value="Linux"),
                patch("netscope.cli.subprocess.run", side_effect=OSError(
                    errno.EIO, "synthetic", "private-native-path"
                )) as run,
                patch("netscope.smart.urlopen") as request,
                redirect_stdout(io.StringIO()) as out,
            ):
                request.return_value.__enter__.return_value.status = 200
                cli.main()
                run.assert_called_once()
                request.assert_called_once()
                result = json.loads(out.getvalue())
                self.assertEqual(result["status"], "healthy")
                self.assertEqual(result["checks"]["ping"], {
                    "host": "fixture.invalid", "ok": False,
                    "error": "ping command could not be started",
                })
                self.assertEqual(result["findings"][-1]["title"], title)
                self.assertIn("HTTPS", result["findings"][-1]["action"])
                self.assertNotIn("private-native-path", out.getvalue())
