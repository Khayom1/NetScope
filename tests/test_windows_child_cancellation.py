"""Mocked Windows native child cancellation; never start a native utility."""
import subprocess
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from netscope import cli, smart


class ChildCancellationTests(unittest.TestCase):
    def test_native_blank_results_and_non_signal_controls(self):
        for system, code, interrupted in (
            ("Windows", 0xC000013A, True),
            ("Windows", 0xC0000005, False),
            ("Windows", 1, False),
            ("Linux", 0xC000013A, False),
            ("Linux", -2, True),
            ("Darwin", -15, True),
        ):
            for run_tool, name in ((cli.ping_host, "ping command"),
                                   (cli.traceroute_host, "route trace command")):
                with (self.subTest(system=system, code=code, tool=name),
                      patch.object(cli.platform, "system", return_value=system),
                      patch.object(cli.shutil, "which", return_value="fixture-only"),
                      patch.object(cli.subprocess, "run", return_value=
                                   SimpleNamespace(stdout="", stderr="", returncode=code)) as native):
                    value = run_tool("fixture.invalid")
                    native.assert_called_once()
                    self.assertIs(value["ok"], False)
                    self.assertEqual(value["returncode"], code)
                    self.assertEqual(value["output"], "")
                    what = "was interrupted" if interrupted else "failed"
                    self.assertEqual(value["error"], f"{name} {what} without output")
                    self.assertFalse(value.get("statistics"))

    def test_windows_evidence_survives_in_diagnosis(self):
        for lang, title in (("en", "Local ping command was interrupted"),
                            ("ru", "Локальная команда ping прервана"),
                            ("tg", "Фармони маҳаллии ping қатъ шуд")):
            for stdout in ("", "33.3% packet loss"):
                with (self.subTest(lang=lang, stdout=stdout),
                      patch.object(cli.platform, "system", return_value="Windows"),
                      patch.object(cli, "_dns_lookup_with_reason", return_value=({"ok": True}, None)),
                      patch.object(cli, "check_port", return_value={"open": True}),
                      patch.object(smart, "urlopen") as request,
                      patch.object(cli.subprocess, "run", return_value=
                                   SimpleNamespace(stdout=stdout, stderr="", returncode=0xC000013A)) as native):
                    request.return_value.__enter__.return_value.status = 200
                    value = smart.diagnose("fixture.invalid", lang=lang)
                    native.assert_called_once()
                    self.assertEqual(value["status"], "healthy")
                    ping = value["checks"]["ping"]
                    self.assertEqual(ping["output"], stdout)
                    self.assertEqual(ping["returncode"], 0xC000013A)
                    self.assertEqual(ping["statistics"], {"packet_loss_percent": 33.3} if stdout else {})
                    self.assertEqual(value["findings"][1]["title"], title)
                    self.assertIn("Windows", value["findings"][1]["why"])
                    self.assertNotIn("POSIX", value["findings"][1]["why"])

    def test_timeout_and_keyboard_interrupt_remain_distinct(self):
        for run_tool in (cli.ping_host, cli.traceroute_host):
            for failure in (KeyboardInterrupt(), subprocess.TimeoutExpired("fixture", 1)):
                with (self.subTest(tool=run_tool.__name__, error=type(failure).__name__),
                      patch.object(cli.platform, "system", return_value="Windows"),
                      patch.object(cli.shutil, "which", return_value="fixture-only"),
                      patch.object(cli.subprocess, "run", side_effect=failure) as native):
                    if isinstance(failure, KeyboardInterrupt):
                        with self.assertRaises(KeyboardInterrupt):
                            run_tool("fixture.invalid")
                    else:
                        value = run_tool("fixture.invalid")
                        self.assertNotIn("returncode", value)
                        self.assertIn("timed out", value["error"])
                    native.assert_called_once()
