"""Check the version-aware counter-only guidance with mocked native output."""
import inspect
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from netscope.cli import parse_ping_output, ping_host


class IPUtilsZeroCounterDocumentationTests(unittest.TestCase):
    def test_counter_only_line_does_not_establish_zero_loss_or_latency(self):
        doc = (Path(__file__).resolve().parents[1]
               / "docs/report-workflow.md").read_text(encoding="utf-8")
        self.assertIn("0 packets transmitted, 0 received, +1 errors", doc)
        self.assertIn("omits the percentage", doc)
        self.assertIn("Older\nparsers can retain a contradictory timing or loss fragment", doc)
        self.assertIn("https://github.com/iputils/iputils/blob/20240117/ping/ping_common.c", doc)
        # This documentation lane can be inspected before the parser lane is
        # integrated. Verify both supported revisions explicitly, not by
        # assuming that the parser always implements the newer behavior.
        newer = "zero_transmissions = re.search(" in inspect.getsource(parse_ping_output)
        timing = "rtt min/avg/max/mdev = 1/2/3/0 ms"
        positive = "3 packets transmitted, 3 received, 0% packet loss"
        old_measurements = {"packet_loss_percent": 0.0, "min_ms": 1.0,
                            "avg_ms": 2.0, "max_ms": 3.0}
        for summary, expected in (
            ("0 packets transmitted, 0 received", {}),
            ("0 packets transmitted, 0 received, +1 errors", {}),
            ("0 packets transmitted, 0 received\n" + positive + "\n" + timing,
             {} if newer else old_measurements),
            ('warning: "0 packets transmitted, 0 received"\n' + positive + "\n" + timing,
             old_measurements),
        ):
            with (
                self.subTest(summary=summary),
                patch("netscope.cli.platform.system", return_value="Linux"),
                patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                    stdout=summary, stderr="", returncode=1)) as run,
            ):
                result = ping_host("fixture.invalid")
                run.assert_called_once()
                self.assertEqual(result["statistics"], expected)
                self.assertEqual(result["output"], summary)
                self.assertEqual(result["returncode"], 1)
                self.assertFalse(result["ok"])
