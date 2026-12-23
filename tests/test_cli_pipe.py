"""Real CLI pipe handling with fully mocked DNS and blocked external I/O."""

import json
import os
import subprocess
import sys
import unittest


GUARDED_DNS = """
import runpy
import socket
import sys

def reject_external(event, args):
    if event.startswith(("socket.", "subprocess.")) or event in (
        "os.exec", "os.fork", "os.forkpty", "os.posix_spawn", "os.system"
    ):
        raise AssertionError(f"unexpected external action: {event}")

sys.addaudithook(reject_external)
socket.getaddrinfo = lambda *_: [(0, 0, 0, "", ("192.0.2.10", 0))]
runpy.run_module("netscope.cli", run_name="__main__", alter_sys=True)
"""


@unittest.skipUnless(os.name == "posix", "requires POSIX pipe semantics")
class CLIPipeTests(unittest.TestCase):
    def run_with_closed_stdout(self, *args):
        read_fd, write_fd = os.pipe()
        os.close(read_fd)
        env = os.environ.copy()
        env.pop("PYTHONUNBUFFERED", None)
        try:
            return subprocess.run(
                [sys.executable, *args], stdout=write_fd, stderr=subprocess.PIPE,
                text=True, env=env, timeout=15, check=False,
            )
        finally:
            os.close(write_fd)

    def test_closed_pipe_does_not_print_a_traceback(self):
        for buffering in ((), ("-u",)):
            for output in ((), ("--json",)):
                with self.subTest(buffering=buffering, output=output):
                    result = self.run_with_closed_stdout(
                        *buffering, "-c", GUARDED_DNS, "dns", "fixture.test", *output,
                    )
                    self.assertEqual(result.returncode, 1, result.stderr)
                    self.assertEqual(result.stderr, "")

    def test_buffered_version_also_handles_closed_stdout(self):
        result = self.run_with_closed_stdout("-m", "netscope.cli", "--version")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stderr, "")

    def test_open_pipe_still_returns_valid_json(self):
        result = subprocess.run(
            [sys.executable, "-c", GUARDED_DNS, "dns", "fixture.test", "--json"],
            capture_output=True, text=True, timeout=15, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertEqual(json.loads(result.stdout)["addresses"], ["192.0.2.10"])


if __name__ == "__main__":
    unittest.main()
