"""Ordinary CLI report stream failures, with the resolver entirely synthetic."""
import io
import json
import os
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from netscope import cli


FIXTURE = r"""
import runpy
import socket
import sys

def reject_external(event, args):
    if event.startswith(("socket.", "subprocess.")) or event in (
        "os.exec", "os.fork", "os.forkpty", "os.posix_spawn", "os.system"
    ):
        raise AssertionError("unexpected native action: " + event)

def lookup(host, *args, **kwargs):
    assert host == "fixture.invalid"
    return [(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "",
             ("192.0.2.42", 0))]

sys.addaudithook(reject_external)
socket.getaddrinfo = lookup
runpy.run_module(sys.argv.pop(1), run_name="__main__", alter_sys=True)
"""


class NativeReportStdoutTests(unittest.TestCase):
    @unittest.skipUnless(
        sys.platform.startswith("linux") and Path("/dev/full").is_char_device(),
        "requires Linux native failing output sink",
    )
    def test_actual_ordinary_report_stdout_failure_is_controlled(self):
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        env.pop("PYTHONUNBUFFERED", None)
        for module in ("netscope", "netscope.cli"):
            for flags in ([], ["-u"]):
                for mode in ([], ["--json"]):
                    with self.subTest(module=module, flags=flags, mode=mode):
                        args = [sys.executable, "-B", *flags, "-c", FIXTURE, module,
                                "dns", "fixture.invalid", *mode]
                        normal = subprocess.run(args, capture_output=True, env=env,
                                                timeout=10, check=False)
                        self.assertEqual(normal.returncode, 0, normal.stderr)
                        self.assertEqual(normal.stderr, b"")
                        if mode:
                            self.assertEqual(json.loads(normal.stdout)["addresses"], ["192.0.2.42"])
                        else:
                            self.assertIn(b"192.0.2.42", normal.stdout)
                        with open("/dev/full", "wb") as sink:
                            failure = subprocess.run(args, stdout=sink, stderr=subprocess.PIPE,
                                                     env=env, timeout=10, check=False)
                        self.assertEqual(failure.returncode, 1, failure.stderr)
                        self.assertEqual(failure.stderr, b"Could not write complete report output.\n")
                        with open("/dev/full", "wb") as sink:
                            both = subprocess.run(args, stdout=sink, stderr=sink, env=env,
                                                  timeout=10, check=False)
                        self.assertEqual(both.returncode, 1)

    def test_custom_stdout_failure_is_not_redirected_or_hidden(self):
        class FailingOutput(io.StringIO):
            def write(self, value):
                raise OSError("synthetic custom stream failure")

        for as_json in (False, True):
            with self.subTest(json=as_json), redirect_stdout(FailingOutput()), \
                    patch("netscope.cli.os.dup2") as dup2, \
                    self.assertRaisesRegex(OSError, "synthetic custom stream failure"):
                cli.print_result({"host": "fixture.invalid"}, as_json)
            dup2.assert_not_called()
