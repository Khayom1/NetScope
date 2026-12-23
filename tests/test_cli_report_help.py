"""Check report usability at the real CLI help entry point."""

import subprocess
import sys
import unittest


class CLIReportHelpTests(unittest.TestCase):
    def test_all_subcommands_explain_report_streams_and_file_format(self):
        for command in ("summary", "dns", "port", "ping", "ipv6", "trace", "diagnose"):
            with self.subTest(command=command):
                result = subprocess.run(
                    [sys.executable, "-m", "netscope", command, "--help"],
                    check=False, capture_output=True, text=True, timeout=15,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, "")
                help_text = " ".join(result.stdout.split())
                self.assertIn("report options:", help_text)
                self.assertIn(
                    "--json write JSON to stdout; if saving, confirm on stderr",
                    help_text,
                )
                self.assertIn(
                    "--output PATH save one UTF-8 file (.json for JSON, otherwise text)",
                    help_text,
                )
                self.assertIn(
                    "--save-format {json,text,markdown} override the saved file format; requires --output",
                    help_text,
                )

    def test_top_level_help_points_to_command_help(self):
        result = subprocess.run(
            [sys.executable, "-m", "netscope", "--help"],
            check=False, capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertIn(
            "Run python -m netscope COMMAND --help for report options.",
            " ".join(result.stdout.split()),
        )

    def test_report_help_warns_about_overwrites_and_unredacted_content(self):
        for module in ("netscope", "netscope.cli"):
            for command in ("summary", "dns", "port", "ping", "ipv6", "trace", "diagnose"):
                with self.subTest(module=module, command=command):
                    result = subprocess.run(
                        [sys.executable, "-m", module, command, "--help"],
                        check=False, capture_output=True, text=True, timeout=15,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stderr, "")
                    help_text = " ".join(result.stdout.split())
                    self.assertIn("Saved reports are not redacted.", help_text)
                    self.assertIn("Review hostnames, addresses and error details before sharing.", help_text)
                    self.assertIn("overwrites existing files", help_text)
