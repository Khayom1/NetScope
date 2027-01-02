"""Every explicitly supplied locale is validated before an offline report read."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from netscope.local_guide import local_report_guide
from netscope.status_locale import localized_report_error, localized_status_text


ROOT = Path(__file__).resolve().parents[1]
GUARD = r"""
import os, runpy, sys
from pathlib import Path
selected = os.environ["NS_LOCALE_SELECTED"]
marker = Path(os.environ["NS_LOCALE_MARKER"])
real_lstat = os.lstat
def observe_lstat(path, *args, **kwargs):
    if os.fspath(path) == selected:
        with marker.open("a", encoding="ascii") as stream:
            stream.write("selected\n")
    return real_lstat(path, *args, **kwargs)
os.lstat = observe_lstat
def reject_native(event, args):
    if event.startswith(("socket.", "subprocess.")) or event in (
            "os.exec", "os.fork", "os.forkpty", "os.posix_spawn", "os.system"):
        raise AssertionError("unexpected network or native operation")
sys.addaudithook(reject_native)
name = sys.argv.pop(1)
runpy.run_module(name, run_name="__main__", alter_sys=True)
"""


class CLILocaleOccurrencesTests(unittest.TestCase):
    def invoke(self, folder, module, command, options, exists=True):
        selected = folder / "selected.json"
        raw = b'{"status":"limited"}\n'
        if exists:
            selected.write_bytes(raw)
        elif selected.exists():
            selected.unlink()
        marker = folder / "read-marker"
        marker.unlink(missing_ok=True)
        env = {**os.environ, "PYTHONPATH": str(ROOT), "PYTHONIOENCODING": "ascii",
               "NS_LOCALE_SELECTED": str(selected), "NS_LOCALE_MARKER": str(marker)}
        arguments = ([str(selected)] if command == "report-status" else []) + options
        result = subprocess.run(
            [sys.executable, "-B", "-c", GUARD, module, command, *arguments],
            cwd=folder, env=env, capture_output=True, timeout=10,
        )
        self.assertEqual(selected.read_bytes() if selected.exists() else None,
                         raw if exists else None)
        return result, marker.read_text().splitlines() if marker.exists() else []

    def test_invalid_value_is_never_hidden_by_a_valid_later_locale(self):
        invalid = (
            ["--locale", "zh-Hans", "--locale", "en"],
            ["--locale=uz-Latn", "--locale=tg"],
            ["--locale", "en", "--locale", "not-a-locale", "--locale", "ru"],
            ["--locale", "en", "--locale", "zh-Hans"],
        )
        with tempfile.TemporaryDirectory() as directory:
            for module in ("netscope", "netscope.cli"):
                for command in ("guide", "report-status"):
                    for options in invalid:
                        with self.subTest(module=module, command=command, options=options):
                            result, reads = self.invoke(
                                Path(directory), module, command, [*options, "--utf8"])
                            self.assertEqual(result.returncode, 2, result.stderr)
                            self.assertEqual(result.stdout, b"")
                            self.assertIn(f"{command} locale must be one of".encode("ascii"),
                                          result.stderr)
                            self.assertEqual(reads, [])

    def test_valid_repeated_locales_keep_existing_last_value_behavior(self):
        with tempfile.TemporaryDirectory() as directory:
            for module in ("netscope", "netscope.cli"):
                for command in ("guide", "report-status"):
                    with self.subTest(module=module, command=command):
                        result, reads = self.invoke(
                            Path(directory), module, command,
                            ["--locale", "ja", "--locale", "tg", "--utf8"])
                        text = (local_report_guide("tg") if command == "guide"
                                else localized_status_text("limited", "tg"))
                        self.assertEqual(result.returncode, 0, result.stderr)
                        self.assertEqual(result.stdout, (text + "\n").encode("utf-8"))
                        self.assertEqual(result.stderr, b"")
                        self.assertEqual(reads, ["selected"] if command == "report-status" else [])

    def test_saved_status_default_json_and_last_locale_read_error_remain_unchanged(self):
        with tempfile.TemporaryDirectory() as directory:
            for module in ("netscope", "netscope.cli"):
                with self.subTest(module=module):
                    result, reads = self.invoke(Path(directory), module, "report-status", [])
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(json.loads(result.stdout), {
                        "status": "limited",
                        "note": "Status only; not a full diagnostic report or a security assessment.",
                    })
                    self.assertEqual(result.stderr, b"")
                    self.assertEqual(reads, ["selected"])
                    missing, attempts = self.invoke(
                        Path(directory), module, "report-status",
                        ["--locale", "ru", "--locale=tg", "--utf8"], exists=False)
                    self.assertEqual(missing.returncode, 1, missing.stderr)
                    self.assertEqual(missing.stdout, b"")
                    self.assertEqual(missing.stderr,
                                     (localized_report_error("tg") + "\n").encode("utf-8"))
                    self.assertEqual(attempts, ["selected"])
