"""Actual argparse native output contracts do not depend on buffering."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUARD = r"""
import os,runpy,sys
from pathlib import Path
def audit(event,args):
    if event.startswith(("socket.","subprocess.")) or event in (
            "os.exec","os.fork","os.forkpty","os.posix_spawn","os.system"):
        raise AssertionError("unexpected native/network operation")
sys.addaudithook(audit)
sys.excepthook = lambda typ,value,tb: Path(os.environ["NS_UNHANDLED"]).write_text(typ.__name__)
runpy.run_module(sys.argv.pop(1),run_name="__main__",alter_sys=True)
"""


class CLIHelpSinkTests(unittest.TestCase):
    def invoke(self, module, folder, args, *, unbuffered=False,
               stdout=subprocess.PIPE, stderr=subprocess.PIPE):
        marker = folder / "unhandled"
        marker.unlink(missing_ok=True)
        env = {**os.environ, "PYTHONPATH": str(ROOT), "PYTHONIOENCODING": "utf-8",
               "COLUMNS": "80", "NS_UNHANDLED": str(marker)}
        env.pop("PYTHONUNBUFFERED", None)
        result = subprocess.run(
            [sys.executable, "-B", *(["-u"] if unbuffered else []),
             "-c", GUARD, module, *args],
            cwd=folder, env=env, stdout=stdout, stderr=stderr, timeout=10,
        )
        self.assertFalse(marker.exists(), marker.read_text() if marker.exists() else "")
        return result

    @unittest.skipUnless(sys.platform.startswith("linux")
                         and Path("/dev/full").is_char_device(),
                         "requires Linux native failing output sink")
    def test_native_help_and_version_failure_does_not_report_success(self):
        cases = ([], ["--help"], ["--version"], ["dns", "--help"],
                 ["dns", "--version"])
        for module in ("netscope", "netscope.cli"):
            for args in cases:
                with self.subTest(module=module, args=args), tempfile.TemporaryDirectory() as temp:
                    folder = Path(temp)
                    normal = self.invoke(module, folder, args)
                    self.assertEqual(normal.returncode, 0)
                    self.assertTrue(normal.stdout)
                    self.assertEqual(normal.stderr, b"")
                    for unbuffered in (False, True):
                        control = self.invoke(module, folder, args, unbuffered=unbuffered)
                        self.assertEqual(control.returncode, 0)
                        self.assertEqual(control.stdout, normal.stdout)
                        self.assertEqual(control.stderr, b"")
                        with open("/dev/full", "wb") as sink:
                            failed = self.invoke(module, folder, args,
                                                 unbuffered=unbuffered, stdout=sink)
                        self.assertEqual(failed.returncode, 1)
                        self.assertEqual(failed.stderr,
                                         b"Could not write complete command output.\n")

    @unittest.skipUnless(sys.platform.startswith("linux")
                         and Path("/dev/full").is_char_device(),
                         "requires Linux native failing output sink")
    def test_invalid_arguments_keep_usage_exit_when_stderr_is_unavailable(self):
        for module in ("netscope", "netscope.cli"):
            for args in (["not-a-command"], ["ping", "fixture.invalid", "--count", "0"],
                         ["trace", "fixture.invalid", "--save-format", "json"]):
                with self.subTest(module=module, args=args), tempfile.TemporaryDirectory() as temp:
                    folder = Path(temp)
                    normal = self.invoke(module, folder, args)
                    self.assertEqual(normal.returncode, 2)
                    self.assertEqual(normal.stdout, b"")
                    self.assertIn(b"usage:", normal.stderr)
                    for unbuffered in (False, True):
                        control = self.invoke(module, folder, args, unbuffered=unbuffered)
                        self.assertEqual(control.returncode, 2)
                        self.assertEqual(control.stdout, b"")
                        self.assertEqual(control.stderr, normal.stderr)
                        with open("/dev/full", "wb") as sink:
                            failed = self.invoke(module, folder, args, unbuffered=unbuffered,
                                                 stderr=sink)
                        self.assertEqual(failed.returncode, 2)
                        self.assertEqual(failed.stdout, b"")

    @unittest.skipUnless(os.name == "posix", "requires POSIX pipe semantics")
    def test_closed_help_pipe_exits_one_without_polluting_stderr(self):
        for module in ("netscope", "netscope.cli"):
            with self.subTest(module=module), tempfile.TemporaryDirectory() as temp:
                folder = Path(temp)
                rfd, wfd = os.pipe()
                os.close(rfd)
                try:
                    result = self.invoke(module, folder, ["--help"], stdout=wfd)
                finally:
                    os.close(wfd)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stderr, b"")
