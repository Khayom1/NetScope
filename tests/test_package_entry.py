"""Offline checks for the package-level CLI launcher."""

import io
import json
import runpy
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch


class PackageEntryTests(unittest.TestCase):
    def test_short_launcher_matches_existing_cli_without_diagnostics(self):
        for flags in (["--help"], ["--version"], ["diagnose", "--help"], ["unknown-command"]):
            with self.subTest(flags=flags):
                results = [
                    subprocess.run([sys.executable, "-m", module, *flags],
                                   check=False, capture_output=True, timeout=15)
                    for module in ("netscope", "netscope.cli")
                ]
                for result in results:
                    self.assertEqual(result.returncode, 2 if flags == ["unknown-command"] else 0)
                self.assertEqual(results[0].stdout, results[1].stdout)
                self.assertEqual(results[0].stderr, results[1].stderr)

    def test_help_and_usage_errors_show_the_runnable_source_launcher(self):
        for module in ("netscope", "netscope.cli"):
            for flags, status, command in (
                (["--help"], 0, "python -m netscope"),
                (["diagnose", "--help"], 0, "python -m netscope diagnose"),
                (["dns", "--help"], 0, "python -m netscope dns"),
                (["unknown-command"], 2, "python -m netscope"),
            ):
                with self.subTest(module=module, flags=flags):
                    result = subprocess.run(
                        [sys.executable, "-m", module, *flags],
                        check=False, capture_output=True, text=True, timeout=15,
                    )
                    self.assertEqual(result.returncode, status, result.stderr)
                    usage = result.stdout if status == 0 else result.stderr
                    self.assertTrue(usage.startswith(f"usage: {command} "), usage)

    def test_bare_package_launcher_is_not_an_offline_help_shortcut(self):
        stdout = io.StringIO()
        with (
            patch.object(sys, "argv", ["netscope"]),
            patch("netscope.cli.build_report", return_value={"note": "Ordinary mocked summary"}) as summary,
            redirect_stdout(stdout),
        ):
            runpy.run_module("netscope", run_name="__main__", alter_sys=True)
        summary.assert_called_once()
        self.assertIn("Ordinary mocked summary", stdout.getvalue())

    def test_short_launcher_dispatches_command_and_serializes_mocked_result(self):
        data = {"host": "example.test", "addresses": [], "ok": False}
        stdout = io.StringIO()
        with (
            patch.object(sys, "argv", ["netscope", "dns", "example.test", "--json"]),
            patch("netscope.cli.dns_lookup", return_value=data) as lookup,
            redirect_stdout(stdout),
        ):
            runpy.run_module("netscope", run_name="__main__", alter_sys=True)
        self.assertEqual(lookup.call_count, 1)
        self.assertEqual(lookup.call_args.args[0], "example.test")
        self.assertEqual(json.loads(stdout.getvalue()), data)
