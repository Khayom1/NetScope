"""Both CLI entry points reject invalid bounds before any probe or report write."""
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from netscope import cli

ROOT = Path(__file__).resolve().parents[1]
# Run the same package entry points in a fresh interpreter with native operations blocked.
GUARDED_ENTRY = """
import runpy, socket, subprocess, sys, urllib.request
def forbidden(*args, **kwargs):
    raise AssertionError("invalid argument reached a native operation")
socket.create_connection = forbidden
socket.getaddrinfo = forbidden
socket.socket.connect = forbidden
socket.socket.connect_ex = forbidden
subprocess.run = forbidden
subprocess.Popen = forbidden
urllib.request.urlopen = forbidden
name = sys.argv.pop(1)
runpy.run_module(name, run_name="__main__", alter_sys=True)
"""


class CLINumericLimitsTests(unittest.TestCase):
    def test_invalid_numbers_fail_at_both_entry_points(self):
        cases = (
            (["port", "fixture.invalid", "0"], "integer from 1 to 65535"),
            (["port", "fixture.invalid", "65536"], "integer from 1 to 65535"),
            (["port", "fixture.invalid", "1.2"], "integer from 1 to 65535"),
            (["port", "fixture.invalid", "443", "--timeout", "nan"], "number from 0.1 to 30"),
            (["port", "fixture.invalid", "443", "--timeout", "inf"], "number from 0.1 to 30"),
            (["port", "fixture.invalid", "443", "--timeout", "0.01"], "number from 0.1 to 30"),
            (["ping", "fixture.invalid", "--count", "0"], "integer from 1 to 20"),
            (["ping", "fixture.invalid", "--count", "21"], "integer from 1 to 20"),
            (["ping", "fixture.invalid", "-W", "0"], "integer from 1 to 10"),
            (["ping", "fixture.invalid", "-W", "11"], "integer from 1 to 10"),
            (["trace", "fixture.invalid", "--max-hops", "0"], "integer from 1 to 30"),
            (["trace", "fixture.invalid", "--max-hops", "31"], "integer from 1 to 30"),
            (["trace", "fixture.invalid", "--timeout", "6"], "integer from 1 to 5"),
            (["diagnose", "fixture.invalid", "--timeout", "inf"], "number from 0.5 to 10"),
            (["diagnose", "fixture.invalid", "--timeout", "nan"], "number from 0.5 to 10"),
            (["diagnose", "fixture.invalid", "--timeout", "0.4"], "number from 0.5 to 10"),
        )
        env = {**os.environ, "PYTHONPATH": str(ROOT)}
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "never-written.json"
            for module in ("netscope", "netscope.cli"):
                for arguments, message in cases:
                    with self.subTest(module=module, args=arguments):
                        result = subprocess.run(
                            [sys.executable, "-c", GUARDED_ENTRY, module, *arguments,
                             "--json", "--output", str(report)],
                            cwd=directory, env=env, capture_output=True, text=True, timeout=10,
                        )
                        self.assertEqual(result.returncode, 2, result.stderr)
                        self.assertEqual(result.stdout, "")
                        self.assertIn(message, result.stderr)
                        self.assertNotIn("Traceback", result.stderr)
                        self.assertNotIn("native operation", result.stderr)
                        self.assertFalse(report.exists())

    def test_valid_bounds_and_defaults_dispatch_once_to_mocks(self):
        cases = (
            ("port", ["fixture.invalid", "1", "--timeout", "0.1"], "check_port", ("fixture.invalid", 1, 0.1)),
            ("port", ["fixture.invalid", "65535", "--timeout", "30"], "check_port", ("fixture.invalid", 65535, 30.0)),
            ("port", ["fixture.invalid", "443"], "check_port", ("fixture.invalid", 443, 3.0)),
            ("ping", ["fixture.invalid", "-c", "1", "-W", "1"], "ping_host", ("fixture.invalid", 1, 1)),
            ("ping", ["fixture.invalid", "-c", "20", "-W", "10"], "ping_host", ("fixture.invalid", 20, 10)),
            ("ping", ["fixture.invalid"], "ping_host", ("fixture.invalid", 4, 2)),
            ("trace", ["fixture.invalid", "--max-hops", "1", "--timeout", "1"], "traceroute_host", ("fixture.invalid", 1, 1)),
            ("trace", ["fixture.invalid", "--max-hops", "30", "--timeout", "5"], "traceroute_host", ("fixture.invalid", 30, 5)),
            ("trace", ["fixture.invalid"], "traceroute_host", ("fixture.invalid", 12, 2)),
            ("diagnose", ["fixture.invalid", "--timeout", "5e-1"], "smart.diagnose", ("fixture.invalid", 0.5, "tg")),
            ("diagnose", ["fixture.invalid", "--timeout", "10"], "smart.diagnose", ("fixture.invalid", 10.0, "tg")),
            ("diagnose", ["fixture.invalid"], "smart.diagnose", ("fixture.invalid", 3.0, "tg")),
        )
        for command, args, function, expected in cases:
            target = "netscope." + (function if function.startswith("smart.") else "cli." + function)
            with (self.subTest(command=command, args=args),
                  patch("sys.argv", ["netscope", command, *args, "--json"]),
                  patch(target, return_value={"fixture": True}) as probe,
                  redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err):
                cli.main()
                probe.assert_called_once_with(*expected)
                self.assertEqual(json.loads(out.getvalue()), {"fixture": True})
                self.assertEqual(err.getvalue(), "")
