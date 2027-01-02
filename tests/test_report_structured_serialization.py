"""Strict saved JSON must fail before opening on malformed structured data."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from netscope.cli import save_report
from netscope.local_report_status import status_from_local_report

MESSAGE = "Report data cannot be serialized as JSON. The destination was not changed."


class ReportStructuredSerializationTests(unittest.TestCase):
    def test_invalid_structured_data_never_opens_or_changes_destination(self):
        cycle = {}
        cycle["nested"] = cycle
        cases = (
            {"status": "healthy", "checks": {"ping": {"avg_ms": float("nan")}}},
            {"status": "healthy", "checks": [float("inf")]},
            {"status": "healthy", "checks": [float("-inf")]},
            {"status": "healthy", "checks": [object()]},
            {"status": "healthy", "checks": cycle},
        )
        with tempfile.TemporaryDirectory() as folder:
            for i, case in enumerate(cases):
                for fmt in ("json", "text", "markdown"):
                    for exists in (False, True):
                        with self.subTest(case=i, fmt=fmt, exists=exists):
                            path = Path(folder) / f"out-{i}-{fmt}-{exists}"
                            before = None
                            original = b"synthetic saved evidence\n"
                            if exists:
                                path.write_bytes(original)
                                before = path.stat()
                            with patch("netscope.cli.open", create=True) as opened:
                                with self.assertRaises(OSError) as failure:
                                    save_report(case, str(path), save_format=fmt)
                                self.assertEqual(str(failure.exception), MESSAGE)
                                opened.assert_not_called()
                            if exists:
                                self.assertEqual(path.read_bytes(), original)
                                self.assertTrue(os.path.samestat(before, path.stat()))
                                self.assertEqual(before.st_mode, path.stat().st_mode)
                            else:
                                self.assertFalse(path.exists())

    def test_serialization_recursion_failure_is_reported_before_open(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "report"
            path.write_bytes(b"existing synthetic report")
            with (
                patch("netscope.cli.json.dumps", side_effect=RecursionError("synthetic depth")),
                patch("netscope.cli.open", create=True) as opened,
            ):
                with self.assertRaises(OSError) as failure:
                    save_report({"status": "healthy"}, str(path))
                self.assertEqual(str(failure.exception), MESSAGE)
                opened.assert_not_called()
            self.assertEqual(path.read_bytes(), b"existing synthetic report")

    def test_valid_multilingual_strict_json_roundtrips_through_status_reader(self):
        data = {"status": "healthy", "checks": {"ping": {"avg_ms": 2.5}},
                "note": "Ҷавоб 日本語 🌿"}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "report.json"
            save_report(data, str(path), save_format="json")
            self.assertEqual(path.read_bytes(), (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode())
            self.assertEqual(json.loads(path.read_bytes()), data)
            self.assertEqual(status_from_local_report(str(path))["status"], "healthy")
