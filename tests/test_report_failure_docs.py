"""Keep native-command and unknown-status guidance precise without live checks."""
import json
import unittest
from pathlib import Path
from netscope.report_presentation import status_only_report

ROOT = Path(__file__).resolve().parents[1]


class ReportFailureDocsTests(unittest.TestCase):
    def test_report_reference_distinguishes_local_launch_failure(self):
        text = (ROOT / "docs/report-workflow.md").read_text(encoding="utf-8")
        for label in ("route trace command no longer available", "route trace command permission denied",
                      "route trace command could not be started"):
            self.assertIn(f"`{label}`", text)
        self.assertIn("without hop output", text)
        self.assertIn("no automatic\nsecond attempt or fabricated route measurement", text)
        self.assertIn("Older revisions can\ninclude native exception details", text)

    def test_missing_status_uses_existing_fixed_unavailable_summary(self):
        text = (ROOT / "docs/report-workflow.md").read_text(encoding="utf-8")
        self.assertIn("**Recorded status unavailable**", text)
        self.assertIn("`unavailable`, not `limited`", text)
        self.assertIn("not a fourth\nnetwork diagnosis outcome", text)
        for value in (None, "", "private-fixture", 17, [], {}):
            with self.subTest(value=value):
                original = {"status": value, "host": "private-fixture", "checks": {"dns": {"ok": True}}}
                summary = status_only_report(original)
                self.assertEqual(summary["status"], "unavailable")
                self.assertNotIn("private-fixture", json.dumps(summary))
        self.assertEqual(status_only_report({})["status"], "unavailable")
        for value in ("healthy", "limited", "problem"):
            self.assertEqual(status_only_report({"status": value})["status"], value)
