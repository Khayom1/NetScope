"""English locale discovery on existing offline help, with no selected read."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from netscope.local_guide import GUIDE_LOCALES
from netscope.status_locale import STATUS_TEXT_LOCALES

from test_source_archive_cli import EXTERNAL_REPORT_AUDIT, REPO, external_report_env, external_report_fixture


LANGUAGES = (
    ("en", "English"),
    ("tg", "Tajik"),
    ("ru", "Russian"),
    ("uz", "Uzbek (Latin script)"),
    ("tr", "Turkish"),
    ("es", "Spanish"),
    ("fr", "French"),
    ("de", "German"),
    ("pt", "Portuguese"),
    ("it", "Italian"),
    ("id", "Indonesian"),
    ("az", "Azerbaijani (Latin script)"),
    ("zh", "Simplified Chinese"),
    ("hi", "Hindi"),
    ("ja", "Japanese"),
)


class OfflineLocaleHelpTests(unittest.TestCase):
    def invoke(self, guard, folder, selected, module, flags, width=40, exit_code=0):
        env = external_report_env(guard, REPO, folder, selected, 0, module)
        env["PYTHONIOENCODING"] = "ascii"
        env["COLUMNS"] = str(width)
        result = subprocess.run(
            [sys.executable, "-B", "-m", module, *flags],
            cwd=REPO, env=env, capture_output=True, check=False, timeout=15,
        )
        self.assertEqual(result.returncode, exit_code, result.stderr)
        self.assertTrue(result.stderr.endswith(EXTERNAL_REPORT_AUDIT), result.stderr)
        error = result.stderr.removesuffix(EXTERNAL_REPORT_AUDIT)
        self.assertNotIn(str(selected).encode(), result.stdout + error)
        self.assertNotIn(b"selected-private-marker", result.stdout + error)
        if exit_code == 0:
            self.assertEqual(error, b"")
        else:
            self.assertEqual(result.stdout, b"")
        return result.stdout.decode("ascii"), error.decode("ascii")

    def test_actual_offline_help_names_every_supported_cli_locale_in_narrow_ascii_stream(self):
        expected_codes = tuple(code for code, _ in LANGUAGES)
        self.assertEqual(GUIDE_LOCALES, expected_codes)
        self.assertEqual(STATUS_TEXT_LOCALES, expected_codes)
        expected_lines = [f"  {code}  {name}" for code, name in LANGUAGES]
        with tempfile.TemporaryDirectory() as temp:
            _, folder, selected, decoy, guard = external_report_fixture(Path(temp))
            originals = selected.read_bytes(), decoy.read_bytes()
            for width in (40, 80):
                for command in ("guide", "report-status"):
                    outputs = []
                    for module in ("netscope", "netscope.cli"):
                        with self.subTest(width=width, command=command, module=module):
                            help_text, _ = self.invoke(
                                guard, folder, selected, module, [command, "--help"], width
                            )
                            epilog = help_text.split("Available CLI locale codes:\n", 1)
                            self.assertEqual(len(epilog), 2)
                            lines = epilog[1].splitlines()
                            self.assertEqual(lines[:15], expected_lines)
                            self.assertIn("  uz (Web tag: uz-Latn)", lines)
                            self.assertIn("  zh (Web tag: zh-Hans)", lines)
                            self.assertIn("  Guide and saved-status text: all 15.", lines)
                            self.assertIn("  Read error: explicit CLI locale.", lines)
                            self.assertIn("  Help and usage errors: English.", lines)
                            self.assertIn("  Diagnosis explanations: en, tg, ru.", lines)
                            self.assertIn("  Other Web locales: English fallback.", lines)
                            self.assertLessEqual(max(map(len, lines)), width - 2)
                            self.assertIn("--locale", help_text)
                            self.assertIn("--utf8", help_text)
                            self.assertIn("--version", help_text)
                            outputs.append(help_text)
                    self.assertEqual(outputs[0], outputs[1])
            self.assertEqual((selected.read_bytes(), decoy.read_bytes()), originals)
            self.assertEqual(sorted(folder.iterdir()), sorted((selected, decoy)))

    def test_web_language_tags_remain_invalid_cli_options_without_a_report_read(self):
        with tempfile.TemporaryDirectory() as temp:
            _, folder, selected, decoy, guard = external_report_fixture(Path(temp))
            originals = selected.read_bytes(), decoy.read_bytes()
            for module in ("netscope", "netscope.cli"):
                for web_tag in ("uz-Latn", "zh-Hans"):
                    for command, args in (
                        ("guide", ["guide", "--locale", web_tag]),
                        ("report-status", ["report-status", str(selected), "--locale", web_tag]),
                    ):
                        with self.subTest(module=module, command=command, tag=web_tag):
                            _, error = self.invoke(
                                guard, folder, selected, module, args, exit_code=2
                            )
                            self.assertIn(f"{command} locale must be one of", error)
                            self.assertNotIn(web_tag, error)
            self.assertEqual((selected.read_bytes(), decoy.read_bytes()), originals)
            self.assertEqual(sorted(folder.iterdir()), sorted((selected, decoy)))
