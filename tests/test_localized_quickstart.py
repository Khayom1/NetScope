"""Keep source-install translations and their safe setup examples aligned."""

import re
import subprocess
import sys
import unittest
from pathlib import Path

from netscope import __version__


REPO = Path(__file__).resolve().parents[1]
GUIDE_PATH = REPO / "docs" / "quick-start-languages.md"
LOCALES = ("tg", "ru", "uz", "tr", "es", "fr", "de", "pt", "it", "id", "az", "zh", "hi", "ja")
EXPECTED_FENCES = (
    "git clone https://github.com/Khayom1/NetScope.git\ncd NetScope",
    "python --version\npython -m netscope --version\npython -m netscope --help",
    "python -m netscope.web",
)


class LocalizedQuickStartTests(unittest.TestCase):
    def test_utf8_navigation_and_setup_commands_remain_complete(self):
        guide = GUIDE_PATH.read_text(encoding="utf-8")
        header, *sections = re.split(r"^## ([a-z]{2})$", guide, flags=re.MULTILINE)
        self.assertEqual(tuple(sections[::2]), LOCALES)
        self.assertNotIn("\ufffd", guide)
        self.assertIn("[English](../INSTALL.txt)", header)
        self.assertIn("[platform verification](platform-verification.md)", header)
        for link in ("../INSTALL.txt", "../README.md", "../TESTING.md", "platform-verification.md"):
            self.assertTrue((GUIDE_PATH.parent / link).is_file(), link)
        self.assertIn("(docs/quick-start-languages.md)",
                      (REPO / "README.md").read_text(encoding="utf-8"))
        self.assertIn("docs/quick-start-languages.md",
                      (REPO / "INSTALL.txt").read_text(encoding="utf-8"))
        for entry in ("INSTALL.txt", "TESTING.md"):
            self.assertIn("docs/platform-verification.md",
                          (REPO / entry).read_text(encoding="utf-8"))
        for locale, section in zip(sections[::2], sections[1::2]):
            with self.subTest(locale=locale):
                self.assertIn(f"](#{locale})", header)
                self.assertFalse(section.isascii())
                fences = re.findall(r"```bash\n(.*?)\n```", section, flags=re.DOTALL)
                self.assertEqual(tuple(fences), EXPECTED_FENCES)
                for literal in ("Python 3.10", "pkg install python git", "python3", "py -3",
                                "http://127.0.0.1:8765/", "http://127.0.0.1:8765/api/health",
                                '"ok": true', "netscope/static/index.html", "Ctrl+C",
                                "`tg`, `ru`, `en`"):
                    self.assertIn(literal, section)

    def test_status_guide_links_and_local_examples_cover_all_fifteen_languages(self):
        sharing_path = REPO / "docs" / "status-sharing.md"
        guide = sharing_path.read_text(encoding="utf-8")
        head, *sections = re.split(r"^## ([a-z]{2}|Commands)$", guide, flags=re.MULTILINE)
        locales = ("en", *LOCALES)
        self.assertEqual(tuple(sections[::2]), (*locales, "Commands"))
        self.assertNotIn("\ufffd", guide)
        for locale, section in zip(sections[::2], sections[1::2]):
            if locale == "Commands":
                break
            with self.subTest(locale=locale):
                self.assertIn(f"](#{locale})", head)
                self.assertIn(f'python -m netscope report-status "REPORT.json" --locale {locale}', section)
                self.assertIn("](#commands)", section)
                self.assertIn("netscope-status.json", section)
                self.assertIn("netscope-status.txt", section)
                self.assertIn("1 MiB", section)
        quickstart = GUIDE_PATH.read_text(encoding="utf-8")
        for locale in ("it", "id", "az", "zh", "hi", "ja"):
            self.assertIn(f"](status-sharing.md#{locale})", quickstart)
            self.assertIn(f"python -m netscope guide --locale {locale}", quickstart)

    def test_documented_setup_help_and_version_are_actual_offline_entry_points(self):
        # Do not execute commands taken from documentation dynamically. Check
        # the specific shared help/version entry points, not clone or diagnosis.
        for flags in (["--version"], ["--help"], []):
            with self.subTest(flags=flags):
                result = subprocess.run(
                    [sys.executable, "-m", "netscope", *flags],
                    cwd=REPO, capture_output=True, text=True, timeout=15, check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, "")
                if flags == ["--version"]:
                    self.assertEqual(result.stdout.strip(), f"netscope {__version__}")
                else:
                    self.assertTrue(result.stdout.startswith("usage: python -m netscope "))
