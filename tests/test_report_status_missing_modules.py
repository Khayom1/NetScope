"""Extracted CLI: validate offline input before loading optional report files."""
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from netscope.status_locale import localized_report_error, localized_status_text

ROOT = Path(__file__).resolve().parents[1]
MODULES = ("netscope", "netscope.cli")
OPTIONAL = ("status_locale", "local_report_status", "report_presentation")
GUIDANCE = "Status-only report files are incomplete. Re-extract the complete NetScope source."
NOTE = "Status only; not a full diagnostic report or a security assessment."
PAYLOAD = b'{"status":"limited","private":"synthetic-private-marker"}\n'

GUARD = r"""
import atexit
import os
import runpy
import sys
from pathlib import Path
selected = os.path.abspath(sys.argv.pop(1))
watched = {"netscope.status_locale", "netscope.local_report_status", "netscope.report_presentation"}
imports = []
reads = 0
stats = 0
def audit(event, args):
    global reads
    if event.startswith(("socket.", "subprocess.")) or event in (
            "os.exec", "os.fork", "os.forkpty", "os.posix_spawn", "os.system"):
        raise AssertionError("unexpected native/network operation")
    if event == "import" and args[0] in watched:
        imports.append(args[0])
    if event == "open" and isinstance(args[0], (str, bytes, os.PathLike)):
        if os.path.abspath(os.fsdecode(args[0])) == selected:
            reads += 1
real_lstat = os.lstat
def observed_lstat(path, *args, **kwargs):
    global stats
    if isinstance(path, (str, bytes, os.PathLike)):
        if os.path.abspath(os.fsdecode(path)) == selected:
            stats += 1
    return real_lstat(path, *args, **kwargs)
os.lstat = observed_lstat
sys.addaudithook(audit)
@atexit.register
def report():
    print(f"fixture audit: lstat={stats} opens={reads} optional_imports={len(imports)}", file=sys.stderr)
import netscope
assert Path(netscope.__file__).resolve().parent == Path.cwd().resolve() / "netscope"
runpy.run_module(sys.argv.pop(1), run_name="__main__", alter_sys=True)
"""


def extract_source(root):
    # CLI-only zip fixture: every shipped Python file in this package.
    archive = root / "source.zip"
    with zipfile.ZipFile(archive, "w") as output:
        for path in sorted((ROOT / "netscope").glob("*.py")):
            output.write(path, path.relative_to(ROOT))
    source = root / "Source in Хатлон"
    with zipfile.ZipFile(archive) as package:
        package.extractall(source)
    return source


class MissingReportModuleTests(unittest.TestCase):
    @staticmethod
    def run_entry(source, module, report, flags):
        return subprocess.run(
            [sys.executable, "-E", "-B", "-S", "-c", GUARD, str(report), module,
             "report-status", str(report), *flags],
            cwd=source, capture_output=True, timeout=12, encoding="utf-8",
        )

    def test_usage_validates_all_locales_before_optional_import_or_file(self):
        for component in OPTIONAL:
            for mode in ("missing", "empty"):
                with tempfile.TemporaryDirectory() as folder:
                    source = extract_source(Path(folder))
                    optional = source / "netscope" / (component + ".py")
                    if mode == "missing":
                        optional.unlink()
                    else:
                        optional.write_bytes(b"")
                    report = source / "private synthetic input.json"
                    report.write_bytes(PAYLOAD)
                    for module in MODULES:
                        for flags, hint in (
                            (["--locale", "bad", "--locale", "tg"], "locale must be one of"),
                            (["--locale", "tg", "--locale", "bad"], "locale must be one of"),
                            (["--utf8"], "--utf8 requires --locale"),
                        ):
                            with self.subTest(component=component, mode=mode, module=module, flags=flags):
                                result = self.run_entry(source, module, report, flags)
                                self.assertEqual(result.returncode, 2, result.stderr)
                                self.assertEqual(result.stdout, "")
                                self.assertIn(hint, result.stderr)
                                self.assertNotIn("Traceback", result.stderr)
                                self.assertNotIn(GUIDANCE, result.stderr)
                                self.assertTrue(result.stderr.endswith("fixture audit: lstat=0 opens=0 optional_imports=0\n"))
                                self.assertEqual(report.read_bytes(), PAYLOAD)

    def test_valid_usage_with_missing_or_empty_optional_module_gets_repair_guidance(self):
        for component in OPTIONAL:
            for mode in ("missing", "empty"):
                with tempfile.TemporaryDirectory() as folder:
                    source = extract_source(Path(folder))
                    optional = source / "netscope" / (component + ".py")
                    if mode == "missing":
                        optional.unlink()
                    else:
                        optional.write_bytes(b"")
                    report = source / "private synthetic input.json"
                    report.write_bytes(b"\xef\xbb\xbf"+PAYLOAD)
                    for module in MODULES:
                        for flags in ([], ["--locale", "en", "--locale", "tg", "--utf8"]):
                            with self.subTest(component=component, mode=mode, module=module, flags=flags):
                                result = self.run_entry(source, module, report, flags)
                                self.assertEqual(result.returncode, 1)
                                self.assertEqual(result.stdout, "")
                                self.assertEqual(result.stderr.splitlines()[0], GUIDANCE)
                                self.assertEqual(len(result.stderr.splitlines()), 2)
                                self.assertRegex(result.stderr.splitlines()[1],
                                                 r"^fixture audit: lstat=0 opens=0 optional_imports=[1-9][0-9]*$")
                                self.assertNotIn("synthetic-private-marker", result.stderr)
                                self.assertNotIn(str(report), result.stderr)
                                self.assertEqual(report.read_bytes(), b"\xef\xbb\xbf"+PAYLOAD)

    def test_complete_source_preserves_plain_bom_json_localized_and_invalid_encoding(self):
        with tempfile.TemporaryDirectory() as folder:
            source = extract_source(Path(folder))
            report = source / "input.json"
            for module in MODULES:
                for prefix in (b"", b"\xef\xbb\xbf"):
                    raw = prefix + PAYLOAD
                    report.write_bytes(raw)
                    for flags, locale in (([], None), (["--locale", "en", "--locale", "tg", "--utf8"], "tg")):
                        with self.subTest(module=module, prefix=prefix, locale=locale):
                            result = self.run_entry(source, module, report, flags)
                            self.assertEqual(result.returncode, 0, result.stderr)
                            if locale is None:
                                self.assertEqual(json.loads(result.stdout), {"status": "limited", "note": NOTE})
                            else:
                                self.assertEqual(result.stdout, localized_status_text("limited", locale)+"\n")
                            self.assertRegex(result.stderr, r"^fixture audit: lstat=1 opens=1 optional_imports=[1-9][0-9]*\n$")
                            self.assertNotIn("synthetic-private-marker", result.stdout+result.stderr)
                            self.assertEqual(report.read_bytes(), raw)
                for raw in (b"\xef\xbb\xbf\xef\xbb\xbf"+PAYLOAD, PAYLOAD.decode("utf-8").encode("utf-16")):
                    report.write_bytes(raw)
                    with self.subTest(module=module, bad=raw[:6]):
                        result = self.run_entry(source,module,report,["--locale","tg","--utf8"])
                        self.assertEqual(result.returncode, 1, result.stderr)
                        self.assertEqual(result.stdout, "")
                        self.assertEqual(result.stderr.splitlines()[0], localized_report_error("tg"))
                        self.assertRegex(result.stderr.splitlines()[1],
                                         r"^fixture audit: lstat=1 opens=1 optional_imports=[1-9][0-9]*$")
                        self.assertEqual(report.read_bytes(), raw)


if __name__ == "__main__":
    unittest.main()
