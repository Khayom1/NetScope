"""A missing status-only presentation module must not start diagnostics.

Use actual isolated entry points in a disposable extracted package, with
synthetic adapter outcomes and an audit guard against real I/O.
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_source_archive_cli import extract_source

MARKER = "mock probe: "
MISSING_MESSAGE = "Status-only report files are incomplete. Re-extract the complete NetScope source."
NOTE = "Status only; not a full diagnostic report or a security assessment."
GUARDED_ENTRY = r"""
import contextlib
import runpy
import socket
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
import urllib.request

def reject_external(event, args):
    if event.startswith(("socket.", "subprocess.")) or event in (
            "os.exec", "os.fork", "os.forkpty", "os.posix_spawn", "os.system"):
        raise AssertionError("unexpected actual network/process operation")

sys.addaudithook(reject_external)
def mocked_lookup(*args, **kwargs):
    print("mock probe: dns", file=sys.stderr)
    return [(socket.AF_INET, socket.SOCK_STREAM, 0, "", ("192.0.2.12", 0))]
def mocked_connect(*args, **kwargs):
    print("mock probe: tcp", file=sys.stderr)
    return contextlib.nullcontext()
def mocked_https(request, **kwargs):
    assert request.get_method() == "HEAD"
    print("mock probe: https", file=sys.stderr)
    return contextlib.nullcontext(SimpleNamespace(status=200))
def mocked_ping(*args, **kwargs):
    print("mock probe: ping", file=sys.stderr)
    return SimpleNamespace(returncode=0, stdout="3 packets transmitted, 3 received, 0% packet loss", stderr="")
socket.getaddrinfo = mocked_lookup
socket.create_connection = mocked_connect
urllib.request.urlopen = mocked_https
subprocess.run = mocked_ping
import netscope
assert Path(netscope.__file__).resolve().parent == Path.cwd().resolve() / "netscope"
runpy.run_module(sys.argv.pop(1), run_name="__main__", alter_sys=True)
"""


class ArchiveStatusOnlyPreflightTests(unittest.TestCase):
    def test_incomplete_presenter_fails_before_any_diagnostic_or_report_write(self):
        with tempfile.TemporaryDirectory() as folder:
            source = extract_source(Path(folder))
            presenter = source / "netscope/report_presentation.py"
            presenter.unlink()
            for mode in ("missing", "empty"):
                if mode == "empty":
                    presenter.write_bytes(b"")
                for module in ("netscope", "netscope.cli"):
                    with self.subTest(mode=mode, module=module):
                        for flag in ("--help", "--version"):
                            help_result = subprocess.run(
                                [sys.executable, "-E", "-B", "-S", "-m", module, flag],
                                cwd=source, capture_output=True, timeout=15,
                            )
                            self.assertEqual(help_result.returncode, 0, help_result.stderr)
                            self.assertTrue(help_result.stdout)
                            self.assertEqual(help_result.stderr, b"")
                        report = source / "existing.json"
                        original = b'{"previous":"preserve"}\n'
                        report.write_bytes(original)
                        result = self.run_entry(source, module, ["--status-only", "--output", str(report)])
                        self.assertEqual(result.returncode, 1)
                        self.assertEqual(result.stdout, "")
                        self.assertEqual(report.read_bytes(), original)
                        self.assertEqual(result.stderr.splitlines(), [MISSING_MESSAGE])

    def test_complete_status_only_and_partial_full_diagnosis_keep_existing_behavior(self):
        with tempfile.TemporaryDirectory() as folder:
            source = extract_source(Path(folder))
            markers = [MARKER + name for name in ("dns", "tcp", "https", "ping")]
            for module in ("netscope", "netscope.cli"):
                with self.subTest(mode="complete", module=module):
                    result = self.run_entry(source, module, ["--status-only"])
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stderr.splitlines(), markers)
                    self.assertEqual(json.loads(result.stdout), {"status": "healthy", "note": NOTE})
            # Full diagnostics do not need the optional status-only presenter.
            (source / "netscope/report_presentation.py").unlink()
            for module in ("netscope", "netscope.cli"):
                with self.subTest(mode="full", module=module):
                    result = self.run_entry(source, module, [])
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stderr.splitlines(), markers)
                    self.assertEqual(json.loads(result.stdout)["status"], "healthy")
                    self.assertIn("checks", json.loads(result.stdout))

    @staticmethod
    def run_entry(source, module, flags):
        return subprocess.run(
            [sys.executable, "-E", "-B", "-S", "-c", GUARDED_ENTRY, module,
             "diagnose", "fixture.invalid", "--json", *flags],
            cwd=source, capture_output=True, timeout=15, encoding="utf-8",
        )
