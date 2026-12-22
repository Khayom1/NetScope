"""Offline version checks for the standard CLI entry point."""

import io
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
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

    def test_report_uses_the_package_version(self):
        with (
            patch.object(cli, "dns_lookup", return_value={"ok": True}),
            patch.object(cli, "check_port", return_value={"open": True}),
        ):
            data = cli.build_report("example.test")

        self.assertEqual(data["version"], __version__)
