"""Explicitly blank standalone targets are usage errors, not diagnostic results."""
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
    raise AssertionError("a blank target reached a native operation")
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


def commands(host):
    return (
        ("summary", ["summary", "--host", host], "build_report", (host,)),
        ("dns", ["dns", host], "dns_lookup", (host, cli.socket.AF_UNSPEC)),
        ("port", ["port", host, "443"], "check_port", (host, 443, 3.0)),
        ("ping", ["ping", host], "ping_host", (host, 4, 2)),
        ("trace", ["trace", host], "traceroute_host", (host, 12, 2)),
        ("ipv6", ["ipv6", "--host", host], "ipv6_check", (host,)),
    )


class BlankHostTests(unittest.TestCase):
    def test_invalid_explicit_hosts_exit_two_before_probe_or_write(self):
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / "unused.json"
            env = {**os.environ, "PYTHONPATH": str(ROOT)}
            for module in ("netscope", "netscope.cli"):
                for host in ("", "   ", "\t\n", "\u2003"):
                    for command, args, _, _ in commands(host):
                        with self.subTest(module=module, command=command, host=repr(host)):
                            result = subprocess.run(
                                [sys.executable, "-c", GUARD, module, *args, "--json",
                                 "--output", str(report)], cwd=folder, env=env,
                                capture_output=True, text=True, timeout=10,
                            )
                            self.assertEqual(result.returncode, 2, result.stderr)
                            self.assertEqual(result.stdout, "")
                            self.assertIn("provide a non-empty hostname or IP address", result.stderr)
                            self.assertNotIn("native operation", result.stderr)
                            self.assertNotIn("Traceback", result.stderr)
                            self.assertFalse(report.exists())

    def test_option_shaped_targets_exit_two_before_probe_or_save(self):
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / "unused.json"
            env = {**os.environ, "PYTHONPATH": str(ROOT)}
            for module in ("netscope", "netscope.cli"):
                for host in ("-fixture", "  -fixture", "\u2003-fixture"):
                    for command, _, _, _ in commands(host):
                        args = ([command, "--host=" + host]
                                if command in ("summary", "ipv6")
                                else [command])
                        args += ["--json", "--output", str(report)]
                        if command not in ("summary", "ipv6"):
                            args += ["--", host]
                            if command == "port":
                                args += ["443"]
                        with self.subTest(module=module, command=command, host=repr(host)):
                            result = subprocess.run(
                                [sys.executable, "-c", GUARD, module, *args],
                                cwd=folder, env=env, capture_output=True, text=True,
                                timeout=10,
                            )
                            self.assertEqual(result.returncode, 2, result.stderr)
                            self.assertEqual(result.stdout, "")
                            self.assertIn("provide a hostname or IP address, not an option", result.stderr)
                            self.assertNotIn("native operation", result.stderr)
                            self.assertNotIn("Traceback", result.stderr)
                            self.assertFalse(report.exists())

    def test_nonblank_hosts_and_default_controls_still_dispatch_unchanged(self):
        cases = [case for host in ("fixture.invalid", "192.0.2.1", "fe80::1%fixture",
                                   "  Fixture.Invalid.  ", "намуна.invalid")
                 for case in commands(host)]
        cases += [
            ("summary", ["summary"], "build_report", ("example.com",)),
            ("ipv6", ["ipv6"], "ipv6_check", ("cloudflare.com",)),
        ]
        for command, args, target, expected in cases:
            with (
                self.subTest(command=command, args=args),
                patch.object(sys, "argv", ["netscope", *args, "--json"]),
                patch.object(cli, target, return_value={"fixture": True}) as dispatch,
                patch("socket.socket", side_effect=AssertionError("native socket forbidden")),
                patch("socket.getaddrinfo", side_effect=AssertionError("native resolver forbidden")),
                patch("subprocess.run", side_effect=AssertionError("native process forbidden")),
                redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err,
            ):
                cli.main()
                dispatch.assert_called_once_with(*expected)
                self.assertEqual(json.loads(out.getvalue()), {"fixture": True})
                self.assertEqual(err.getvalue(), "")
