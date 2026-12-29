"""Verify the report guide against synthetic native timing output, never live ping."""

import inspect
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from netscope.cli import parse_ping_output, ping_host


class TimingProvenanceDocsTests(unittest.TestCase):
    def test_guide_distinguishes_diagnostic_prose_from_native_summary(self):
        doc = (Path(__file__).resolve().parents[1] / "docs/report-workflow.md").read_text(encoding="utf-8")
        self.assertIn('Utility help: "round-trip min/avg/max = 1/2/3 ms"', doc)
        self.assertIn("text, not a measured reply", doc)
        self.assertIn("Older revisions may extract timings from the quoted text", doc)
        self.assertIn("original decoded output and command return code remain available", doc)

    def test_mocked_native_output_and_returncode_remain_available(self):
        anchored = 'r"^[ \\t]*(?:rtt|round-trip)' in inspect.getsource(parse_ping_output)
        for system, summary in (
            ("Linux", "round-trip min/avg/max = 1/2/3 ms"),
            ("Windows", "Minimum = 1ms, Maximum = 3ms, Average = 2ms"),
        ):
            for valid in (False, True):
                with self.subTest(system=system, valid=valid):
                    output = f'Utility help: "{summary}"'
                    if valid:
                        output += f"\n    {summary}"
                    with (
                        patch("netscope.cli.platform.system", return_value=system),
                        patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                            stdout=output, stderr="", returncode=1,
                        )) as native,
                    ):
                        result = ping_host("fixture.invalid")
                    native.assert_called_once()
                    self.assertEqual(result["output"], output)
                    self.assertEqual(result["returncode"], 1)
                    self.assertFalse(result["ok"])
                    if valid or not anchored:
                        self.assertEqual(result["statistics"], {"min_ms": 1, "avg_ms": 2, "max_ms": 3})
                    else:
                        self.assertEqual(result["statistics"], {})
