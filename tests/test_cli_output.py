"""Offline checks for report output at the CLI entry point."""

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from netscope import cli


class CLIReportOutputTests(unittest.TestCase):
    data = {"host": "example.test", "ok": False, "error": "Ҷавоб нест"}

    def run_report(self, report, *options):
        stdout = io.StringIO()
        stderr = io.StringIO()
        args = ["netscope", "dns", "example.test", "--output", str(report), *options]
        with (
            patch.object(sys, "argv", args),
            patch.object(cli, "dns_lookup", return_value=self.data) as lookup,
            redirect_stdout(stdout),
            redirect_stderr(stderr),
        ):
            cli.main()
        lookup.assert_called_once()
        return stdout.getvalue(), stderr.getvalue()

    def test_json_stdout_stays_parseable_when_saving_a_report(self):
        with tempfile.TemporaryDirectory() as folder:
            for extension in ("json", "txt"):
                with self.subTest(extension=extension):
                    report = Path(folder) / f"local report.{extension}"
                    stdout, stderr = self.run_report(report, "--json")

                    self.assertEqual(json.loads(stdout), self.data)
                    self.assertEqual(stderr, f"Saved report: {report}\n")
                    saved = report.read_text(encoding="utf-8")
                    if extension == "json":
                        self.assertEqual(saved, stdout)
                    else:
                        self.assertEqual(saved, "NetScope Report\n" + "=" * 40 + "\n" + stdout)

    def test_human_output_keeps_save_confirmation_on_stdout(self):
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / "local report.json"
            stdout, stderr = self.run_report(report)

            self.assertIn("NetScope — Network Diagnostics", stdout)
            self.assertTrue(stdout.endswith(f"Saved report: {report}\n"))
            self.assertEqual(stderr, "")
            self.assertEqual(json.loads(report.read_text(encoding="utf-8")), self.data)
