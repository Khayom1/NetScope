"""Offline localized CLI guide: static text, no report or diagnostic I/O."""

import io
import os
import subprocess
import sys
import unittest
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from unittest.mock import patch

from netscope import cli, local_guide  # Load executable modules before no-I/O checks.
from netscope import local_report_status, smart, status_locale


HEADINGS = {
    "en": "NetScope — local report guide",
    "tg": "NetScope — роҳнамои ҳисоботи маҳаллӣ",
    "ru": "NetScope — руководство по локальному отчёту",
    "uz": "NetScope — mahalliy hisobot qo‘llanmasi",
    "tr": "NetScope — yerel rapor kılavuzu",
    "es": "NetScope — guía del informe local",
    "fr": "NetScope — guide du rapport local",
    "de": "NetScope — Leitfaden für lokale Berichte",
    "pt": "NetScope — guia do relatório local",
    "it": "NetScope — guida al rapporto locale",
    "id": "NetScope — panduan laporan lokal",
    "az": "NetScope — yerli hesabat bələdçisi",
}
PRIVACY = {
    "en": "Share only what is needed.",
    "tg": "Танҳо маълумоти лозимро мубодила кунед.",
    "ru": "Передавайте только необходимое.",
    "uz": "Faqat kerakli ma’lumotni ulashing.",
    "tr": "Yalnızca gerekli bilgiyi paylaşın.",
    "es": "Comparte solo lo necesario.",
    "fr": "Ne partagez que le nécessaire.",
    "de": "Teilen Sie nur das Nötige.",
    "pt": "Compartilhe apenas o necessário.",
    "it": "Condividi solo ciò che serve.",
    "id": "Bagikan hanya informasi yang diperlukan.",
    "az": "Yalnız lazım olan məlumatı paylaşın.",
}
PRIVATE = "private-guide-input-fixture.invalid"


class LocalGuideTests(unittest.TestCase):
    def run_guide(self, *args, module="netscope", env=None):
        return subprocess.run(
            [sys.executable, "-m", module, "guide", *args],
            capture_output=True, check=False, timeout=10, env=env,
        )

    def test_static_guide_twelve_locales_only_existing_safe_command_examples(self):
        self.assertEqual(local_guide.GUIDE_LOCALES, tuple(HEADINGS))
        self.assertEqual(local_guide.GUIDE_LOCALES, status_locale.STATUS_TEXT_LOCALES)
        for locale, heading in HEADINGS.items():
            with self.subTest(locale=locale):
                guide = local_guide.local_report_guide(locale)
                lines = guide.splitlines()
                normalized = " ".join(guide.split())
                self.assertEqual(lines[0], heading)
                self.assertIn(PRIVACY[locale], normalized)
                self.assertIn("1 MiB", normalized)
                self.assertIn("unavailable", normalized)
                self.assertIn("--locale", normalized)
                self.assertIn("JSON", normalized)
                self.assertNotIn(PRIVATE, guide)
                self.assertEqual(
                    [line.strip() for line in lines if line.strip().startswith("python -m ")],
                    [
                        "python -m netscope --help",
                        "python -m netscope report-status --help",
                        'python -m netscope report-status "REPORT.json"',
                        f'python -m netscope report-status "REPORT.json" --locale {locale}',
                    ],
                )
                self.assertTrue(all(len(line) <= 76 for line in lines), locale)

    def test_both_actual_cli_launchers_all_twelve_locales_default_english(self):
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        for module in ("netscope", "netscope.cli"):
            default = self.run_guide(module=module, env=env)
            self.assertEqual(default.returncode, 0, default.stderr)
            self.assertEqual(default.stderr, b"")
            self.assertEqual(default.stdout, (local_guide.local_report_guide("en") + "\n").encode("utf-8"))
            for locale in HEADINGS:
                with self.subTest(locale=locale, module=module):
                    result = self.run_guide("--locale", locale, module=module, env=env)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stderr, b"")
                    self.assertEqual(result.stdout,
                                     (local_guide.local_report_guide(locale) + "\n").encode("utf-8"))

    def test_valid_guide_does_not_open_read_write_reports_or_use_network_or_subprocess(self):
        # Imports above are deliberately outside the assertion. During command
        # execution, only stdout receives the static text.
        functions = (
            "builtins.open", "io.open", "os.open", "os.lstat",
            "pathlib.Path.read_text", "pathlib.Path.read_bytes",
            "socket.socket", "socket.getaddrinfo", "subprocess.Popen",
            "netscope.local_report_status.status_from_local_report",
            "netscope.smart.diagnose", "netscope.cli.build_report",
            "netscope.cli.dns_lookup", "netscope.cli.check_port",
            "netscope.cli.ping_host", "netscope.cli.traceroute_host",
            "netscope.cli.ipv6_check", "netscope.cli.save_report",
        )
        for locale in HEADINGS:
            with self.subTest(locale=locale):
                stdout, stderr = io.StringIO(), io.StringIO()
                with ExitStack() as stack:
                    stack.enter_context(patch.object(sys, "argv", ["netscope", "guide", "--locale", locale]))
                    stack.enter_context(redirect_stdout(stdout))
                    stack.enter_context(redirect_stderr(stderr))
                    mocks = [stack.enter_context(patch(name, side_effect=AssertionError("unexpected I/O")))
                             for name in functions]
                    cli.main()
                    for mock in mocks:
                        mock.assert_not_called()
                self.assertEqual(stdout.getvalue(), local_guide.local_report_guide(locale) + "\n")
                self.assertEqual(stderr.getvalue(), "")

    def test_invalid_locale_and_extra_inputs_are_generic_not_echoed(self):
        for args in (
            ("--locale", PRIVATE),
            (PRIVATE,),
            ("--output", PRIVATE),
            ("--locale", "tg", PRIVATE),
            ("--locale",),
        ):
            with self.subTest(args=args):
                result = self.run_guide(*args)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(result.stdout, b"")
                self.assertNotIn(PRIVATE.encode(), result.stderr)

    def test_help_and_version_are_offline_and_discoverable(self):
        for module in ("netscope", "netscope.cli"):
            with self.subTest(module=module):
                help_result = self.run_guide("--help", module=module)
                self.assertEqual(help_result.returncode, 0)
                self.assertIn(b"--locale", help_result.stdout)
                version = self.run_guide("--version", module=module)
                self.assertEqual(version.returncode, 0)
                self.assertTrue(version.stdout.startswith(b"netscope "))
                top = subprocess.run(
                    [sys.executable, "-m", module, "--help"],
                    capture_output=True, timeout=10, check=False,
                )
                self.assertEqual(top.returncode, 0)
                self.assertIn(b"guide", top.stdout)
                bare = subprocess.run(
                    [sys.executable, "-m", module],
                    capture_output=True, timeout=10, check=False,
                )
                self.assertEqual(bare.returncode, 0)
                self.assertEqual(bare.stdout, top.stdout)
                self.assertEqual(bare.stderr, b"")

    def test_ascii_terminal_existing_fallback_preserves_guide_without_crash(self):
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "ascii"
        result = self.run_guide("--locale", "tg", env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout,
                         (local_guide.local_report_guide("tg") + "\n").encode("ascii", "backslashreplace"))


if __name__ == "__main__":
    unittest.main()
