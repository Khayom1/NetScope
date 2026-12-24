"""Exercise the shipped fictional status example, entirely offline."""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

from netscope.status_locale import STATUS_TEXT_LOCALES, localized_status_text


REPO = Path(__file__).resolve().parents[1]
EXAMPLE = REPO / "status-only.example.json"
SUMMARY = REPO / "report.example.json"
NOTE = "Status only; not a full diagnostic report or a security assessment."
LOCALES = ("en", "tg", "ru", "uz", "tr", "es", "fr", "de", "pt",
           "it", "id", "az", "zh", "hi", "ja")

# Run the real entry module in a fresh local interpreter. The audit hook
# prevents any network/subprocess action or file write even if a regression
# inadvertently dispatches a diagnosis. The selected fixture is opened just once.
OFFLINE_ENTRY = r"""
import os
import runpy
import sys
from pathlib import Path

selected = Path(sys.argv[3]).resolve()
reads = 0

def audit(event, args):
    global reads
    if event.startswith(("socket.", "subprocess.")) or event in (
        "os.exec", "os.fork", "os.forkpty", "os.posix_spawn", "os.system"
    ):
        raise AssertionError("unexpected external action")
    if event == "open":
        path, mode, flags = args
        if flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND):
            raise AssertionError("example must not create or modify files")
        if isinstance(path, (str, bytes)) and Path(os.fsdecode(path)).resolve() == selected:
            reads += 1

sys.addaudithook(audit)
import netscope
if Path(netscope.__file__).resolve().parent != Path.cwd().resolve() / "netscope":
    raise AssertionError("expected local source package")
runpy.run_module(sys.argv.pop(1), run_name="__main__", alter_sys=True)
if reads != 1:
    raise AssertionError("example must read the selected sample exactly once")
"""


class StatusExampleTests(unittest.TestCase):
    def invoke(self, module, file, *flags):
        env = os.environ.copy()
        env.pop("PYTHONPATH", None)
        env["PYTHONIOENCODING"] = "ascii"
        result = subprocess.run(
            [sys.executable, "-B", "-S", "-c", OFFLINE_ENTRY,
             module, "report-status", file.name, *flags],
            cwd=REPO, env=env, capture_output=True, check=False, timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        return result.stdout

    def test_shipped_status_sample_is_exact_canonical_json_and_localized_text(self):
        original = EXAMPLE.read_bytes()
        expected = (json.dumps({"status": "limited", "note": NOTE}, indent=2) + "\n")
        self.assertEqual(original.decode("ascii").replace("\r\n", "\n"), expected)
        self.assertEqual(STATUS_TEXT_LOCALES, LOCALES)
        for module in ("netscope", "netscope.cli"):
            with self.subTest(module=module, format="JSON"):
                self.assertEqual(self.invoke(module, EXAMPLE).decode("ascii"),
                                 expected.replace("\n", os.linesep))
            for locale in LOCALES:
                with self.subTest(module=module, locale=locale):
                    actual = self.invoke(module, EXAMPLE, "--locale", locale, "--utf8")
                    text = localized_status_text("limited", locale) + "\n"
                    self.assertEqual(actual, text.encode("utf-8"))
                    self.assertIn(": limited (", text)
                    self.assertEqual(len(text.splitlines()), 2)
            self.assertEqual(EXAMPLE.read_bytes(), original)

    def test_general_example_remains_distinct_and_has_no_recorded_status(self):
        original = SUMMARY.read_bytes()
        self.assertNotIn("status", json.loads(original))
        expected = {"status": "unavailable", "note": NOTE}
        for module in ("netscope", "netscope.cli"):
            with self.subTest(module=module):
                self.assertEqual(json.loads(self.invoke(module, SUMMARY)), expected)
        self.assertEqual(SUMMARY.read_bytes(), original)
