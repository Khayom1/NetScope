"""Verify an explicit separate output stream preserves selected local evidence."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_source_archive_cli import (
    OFFLINE_REPORT_ENTRY,
    REPO,
    extract_source,
)


class StatusRedirectionTests(unittest.TestCase):
    def test_distinct_stdout_file_retains_selected_input(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            extracted = extract_source(root)
            original = b'{"status":"limited","host":"private-fixture.invalid"}\n'
            report = extracted / "Full report.json"
            summary = extracted / "status-only.json"
            report.write_bytes(original)
            for module in ("netscope", "netscope.cli"):
                with self.subTest(module=module):
                    # The parent opens a distinct new file, as shell redirection
                    # would; the selected input remains untouched.
                    with summary.open("xb") as out:
                        result = subprocess.run(
                            [sys.executable, "-E", "-S", "-B", "-c", OFFLINE_REPORT_ENTRY,
                             module, "report-status", report.name],
                            cwd=extracted, stdout=out, stderr=subprocess.PIPE,
                            timeout=15, check=False,
                        )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stderr,b"")
                    self.assertEqual(json.loads(summary.read_bytes()), {
                        "status":"limited",
                        "note":"Status only; not a full diagnostic report or a security assessment.",
                    })
                    self.assertNotIn(b"private-fixture", summary.read_bytes())
                    self.assertEqual(report.read_bytes(), original)
                    summary.unlink()
        guide = (REPO / "docs/status-sharing.md").read_text(encoding="utf-8")
        self.assertIn('report-status "REPORT.json" > "status-only.json"',guide)
        self.assertIn("Never redirect stdout into the selected report",guide)
        self.assertIn("check the exit code before sharing",guide)
