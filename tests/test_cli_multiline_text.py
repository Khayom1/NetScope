"""Offline checks for readable multiline text, without changing report data."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class CLIMultilineTextTests(unittest.TestCase):
    def test_multiline_values_stay_under_their_fields_and_json_stays_literal(self):
        fixture = {
            "note": "First note\nSecond note",
            "details": {"description": "Санҷиш\r\nSecond line\n\nLast line", "count": 2},
            "ready": True,
        }
        runner = """
import json
import runpy
import sys
from unittest.mock import patch
from netscope import cli
data = json.loads(sys.argv.pop(1))
with patch.object(cli, "dns_lookup", return_value=data):
    runpy.run_module("netscope", run_name="__main__", alter_sys=True)
"""

        def run(*args):
            result = subprocess.run(
                [sys.executable, "-c", runner, json.dumps(fixture), "dns", "fixture.test", *args],
                capture_output=True, encoding="utf-8", timeout=10,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            return result

        human = run()
        self.assertEqual(human.stderr, "")
        self.assertIn("NOTE:\n  First note\n    Second note\n", human.stdout)
        self.assertIn(
            "DETAILS:\n  description: Санҷиш\n    Second line\n\n    Last line\n  count: 2\n",
            human.stdout,
        )
        self.assertIn("READY:\n  True\n", human.stdout)

        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "result.json"
            structured = run("--json", "--output", str(report))
            self.assertEqual(json.loads(structured.stdout), fixture)
            self.assertEqual(structured.stderr, f"Saved report: {report}\n")
            self.assertEqual(report.read_bytes(), structured.stdout.encode("utf-8"))
