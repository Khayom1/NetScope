"""Check cancellation at the actual CLI entry point with network I/O blocked."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


INTERRUPTED_DNS = """
import runpy
import socket
import sys

def reject_external(event, args):
    if event.startswith(("socket.", "subprocess.")) or event in (
        "os.exec", "os.fork", "os.forkpty", "os.posix_spawn", "os.system"
    ):
        raise AssertionError(f"unexpected external action: {event}")

def interrupted_lookup(*args):
    raise KeyboardInterrupt

sys.addaudithook(reject_external)
socket.getaddrinfo = interrupted_lookup
runpy.run_module("netscope.cli", run_name="__main__", alter_sys=True)
"""


class CLIInterruptTests(unittest.TestCase):
    def test_interrupt_during_diagnosis_is_a_clean_cancellation(self):
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "should-not-be-created.json"
            for output in ((), ("--json",)):
                with self.subTest(output=output):
                    result = subprocess.run(
                        [sys.executable, "-c", INTERRUPTED_DNS, "dns", "fixture.test",
                         "--output", str(report), *output],
                        capture_output=True, text=True, timeout=15, check=False,
                    )
                    self.assertEqual(result.stdout, "")
                    self.assertEqual(result.stderr, "NetScope interrupted.\n")
                    self.assertEqual(result.returncode, 130)
                    self.assertFalse(report.exists())


if __name__ == "__main__":
    unittest.main()
