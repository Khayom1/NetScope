"""Read the original Unix summary, rather than infer a replacement statistic."""
import inspect
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from netscope.cli import parse_ping_output, ping_host


class UnixCounterDocumentationTests(unittest.TestCase):
    def test_examples_keep_native_decoded_output_and_status(self):
        doc = (Path(__file__).resolve().parents[1]
               / "docs/report-workflow.md").read_text(encoding="utf-8")
        section = doc.split("### Read complete Unix packet counters", 1)[1]
        section = section.split("### Recognize a zero-transmission", 1)[0]
        self.assertIn("does not substitute its calculated percentage", section)
        self.assertIn("Older revisions may retain a contradictory", section)
        newer = 'match.group("unix_received")' in inspect.getsource(parse_ping_output)
        cases = (
            ("4 packets transmitted, 3 received, 75% packet loss",
             {} if newer else {"packet_loss_percent": 75.0}),
            ("3 packets transmitted, 2 received, 33.3% packet loss",
             {"packet_loss_percent": 33.3}),
            ("2 received, 25% packet loss", {"packet_loss_percent": 25.0}),
        )
        for output, expected in cases:
            self.assertIn(output, section)
            with (
                self.subTest(output=output),
                patch("netscope.cli.platform.system", return_value="Linux"),
                patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                    stdout=output, stderr="", returncode=1)) as run,
            ):
                result = ping_host("fixture.invalid")
                run.assert_called_once()
                self.assertEqual(result["statistics"], expected)
                self.assertEqual(result["output"], output)
                self.assertEqual(result["returncode"], 1)
                self.assertFalse(result["ok"])
