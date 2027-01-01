"""Version-aware documentation examples using only scripted native output."""
import inspect
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from netscope.cli import parse_ping_output, ping_host


class WindowsCounterDocumentationTests(unittest.TestCase):
    def test_examples_preserve_raw_output_and_do_not_recalculate_loss(self):
        doc = (Path(__file__).resolve().parents[1]
               / "docs/report-workflow.md").read_text(encoding="utf-8")
        source = inspect.getsource(parse_ping_output)
        count_check = "received + lost != sent" in source
        percent_check = ("abs(percentage - expected)" in source
                         or "loss_matches_counters(" in source)
        zero_check = "zero_transmissions" in source
        cases = (
            ("Windows", "Packets: Sent = 4, Received = 4, Lost = 1 (25% loss)",
             {} if count_check else {"packet_loss_percent": 25.0}),
            ("Windows", "Packets: Sent = 4, Received = 3, Lost = 1 (75% loss)",
             {} if percent_check else {"packet_loss_percent": 75.0}),
            ("Windows", "Packets: Sent = 3, Received = 2, Lost = 1 (33% loss)",
             {"packet_loss_percent": 33.0}),
            ("Windows", "(25% loss)", {"packet_loss_percent": 25.0}),
        )
        self.assertIn("never substitutes a recalculated percentage", doc)
        self.assertIn("no denominator for", doc)
        for system, output, expected in cases:
            self.assertIn(output, doc)
            with (
                self.subTest(system=system, output=output),
                patch("netscope.cli.platform.system", return_value=system),
                patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                    stdout=output, stderr="", returncode=1)) as run,
            ):
                result = ping_host("fixture.invalid")
                run.assert_called_once()
                self.assertEqual(result["statistics"], expected)
                self.assertEqual(result["output"], output)
                self.assertEqual(result["returncode"], 1)
                self.assertFalse(result["ok"])
        native = "0 packets transmitted, 0 received, 0% packet loss"
        with (
            patch("netscope.cli.platform.system", return_value="Linux"),
            patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                stdout=native, stderr="", returncode=0)) as run,
        ):
            result = ping_host("fixture.invalid")
            run.assert_called_once()
        self.assertEqual(result["statistics"], {} if zero_check else {"packet_loss_percent": 0.0})
        self.assertEqual(result["output"], native)
        self.assertEqual(result["returncode"], 0)
        self.assertTrue(result["ok"])
