"""A positional CLI target must not be reinterpreted as a native utility option."""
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
GUARD = """
import runpy, socket, subprocess, sys, urllib.request
def forbidden(*args, **kwargs):
    raise AssertionError("invalid target reached a native operation")
socket.socket = forbidden
socket.create_connection = forbidden
socket.getaddrinfo = forbidden
subprocess.run = forbidden
subprocess.Popen = forbidden
urllib.request.urlopen = forbidden
name = sys.argv.pop(1)
runpy.run_module(name, run_name="__main__", alter_sys=True)
"""


class CLINativeTargetTests(unittest.TestCase):
    def test_option_shaped_targets_rejected_before_probe_and_save(self):
        env = {**os.environ, "PYTHONPATH": str(ROOT)}
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "report.json"
            original = b"preserved report\n"
            report.write_bytes(original)
            for module in ("netscope", "netscope.cli"):
                for command in ("ping", "trace"):
                    for target in (
                        ["--", "--help"], ["--", "--"], ["--", "-c"],
                        ["-1"], ["/?"], ["--", "/h"], ["--", "  -V"],
                    ):
                        with self.subTest(module=module, command=command, target=target):
                            result = subprocess.run(
                                [sys.executable, "-c", GUARD, module, command,
                                 "--json", "--output", str(report), *target],
                                cwd=directory, env=env, capture_output=True,
                                text=True, timeout=10,
                            )
                            self.assertEqual(result.returncode, 2, result.stderr)
                            self.assertEqual(result.stdout, "")
                            self.assertIn("provide a hostname or IP address, not an option",
                                          result.stderr)
                            self.assertNotIn("native operation", result.stderr)
                            self.assertNotIn("Traceback", result.stderr)
                            self.assertEqual(report.read_bytes(), original)

    def test_normal_hosts_are_forwarded_unchanged_to_the_native_adapter(self):
        for system in ("Linux", "Darwin", "Windows"):
            for command in ("ping", "trace"):
                for host in (
                    "fixture.invalid", "192.0.2.1", "fe80::1%fixture",
                    "  Fixture.Invalid.  ", "намуна.invalid",
                ):
                    with (
                        self.subTest(system=system, command=command, host=host),
                        patch.object(sys, "argv", ["netscope", command, "--json", "--", host]),
                        patch("netscope.cli.platform.system", return_value=system),
                        patch("netscope.cli.shutil.which", return_value="/fixture/route"),
                        patch("netscope.cli.subprocess.run", return_value=subprocess.CompletedProcess(
                            [], 0, "native fixture", "",
                        )) as native,
                        patch("socket.socket", side_effect=AssertionError("network forbidden")),
                        redirect_stdout(io.StringIO()) as out,
                        redirect_stderr(io.StringIO()) as err,
                    ):
                        cli.main()
                        native.assert_called_once()
                        self.assertEqual(native.call_args.args[0][-1], host)
                        self.assertEqual(json.loads(out.getvalue())["host"], host)
                        self.assertEqual(err.getvalue(), "")

    def test_help_remains_help_not_a_target(self):
        for command in ("ping", "trace"):
            with (
                self.subTest(command=command),
                patch.object(sys, "argv", ["netscope", command, "--help"]),
                patch("netscope.cli.subprocess.run") as native,
                redirect_stdout(io.StringIO()) as out,
                redirect_stderr(io.StringIO()) as err,
            ):
                with self.assertRaises(SystemExit) as exit:
                    cli.main()
                self.assertEqual(exit.exception.code, 0)
                self.assertIn("usage:", out.getvalue())
                self.assertEqual(err.getvalue(), "")
                native.assert_not_called()
