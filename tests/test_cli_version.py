"""Offline version checks for the standard CLI entry point."""

import io
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from netscope import __version__, cli


class CLIVersionTests(unittest.TestCase):
    def test_version_exits_without_running_default_report(self):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with (
            patch.object(sys, "argv", ["netscope", "--version"]),
            patch.object(cli, "build_report") as report,
            redirect_stdout(stdout),
            redirect_stderr(stderr),
            self.assertRaises(SystemExit) as exit_context,
        ):
            cli.main()

        self.assertEqual(exit_context.exception.code, 0)
        report.assert_not_called()
        self.assertEqual(stdout.getvalue(), f"netscope {__version__}\n")
        self.assertEqual(stderr.getvalue(), "")

    def test_command_local_version_needs_no_target_and_never_saves_a_report(self):
        commands = ("summary", "dns", "port", "ping", "ipv6", "trace", "diagnose")
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "should-not-be-written.json"
            for module in ("netscope", "netscope.cli"):
                for command in commands:
                    with self.subTest(module=module, command=command):
                        result = subprocess.run(
                            [sys.executable, "-m", module, command, "--json",
                             "--output", str(output), "--version"],
                            check=False, capture_output=True, text=True, timeout=15,
                        )
                        self.assertEqual(result.returncode, 0, result.stderr)
                        self.assertEqual(result.stdout, f"netscope {__version__}\n")
                        self.assertEqual(result.stderr, "")
                        self.assertFalse(output.exists())

    def test_report_uses_the_package_version(self):
        with (
            patch.object(cli, "dns_lookup", return_value={"ok": True}),
            patch.object(cli, "check_port", return_value={"open": True}),
        ):
            data = cli.build_report("example.test")

        self.assertEqual(data["version"], __version__)

    def test_offline_subcommand_versions_do_not_read_report_or_render_guide(self):
        with tempfile.TemporaryDirectory(prefix="netscope version ") as directory:
            report = Path(directory) / "Набуда.json"
            commands = (
                ["report-status", "--version"],
                ["report-status", str(report), "--locale", "tg", "--utf8", "--version"],
                ["guide", "--locale", "tg", "--utf8", "--version"],
            )
            for module in ("netscope", "netscope.cli"):
                for args in commands:
                    with self.subTest(module=module, args=args):
                        result = subprocess.run(
                            [sys.executable, "-m", module, *args],
                            check=False, capture_output=True, text=True, timeout=15,
                        )
                        self.assertEqual(result.returncode, 0, result.stderr)
                        self.assertEqual(result.stdout, f"netscope {__version__}\n")
                        self.assertEqual(result.stderr, "")
                        self.assertFalse(report.exists())
                        self.assertEqual(list(Path(directory).iterdir()), [])
