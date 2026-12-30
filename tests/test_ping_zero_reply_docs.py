"""Document how contradictory zero-reply text differs from measured RTT."""
import inspect
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from netscope.cli import parse_ping_output, ping_host


class ZeroReplyDocsTests(unittest.TestCase):
    def test_version_aware_zero_reply_examples_preserve_native_outcome(self):
        guide = (Path(__file__).resolve().parents[1] /
                 "docs/report-workflow.md").read_text("utf-8")
        section = guide.split("Revisions that retain zero-reply context", 1)[1]
        section = section.split("Identical reported min/avg/max values", 1)[0]
        for phrase in ("zero received packets", "both loss and reply timing unavailable",
                       "Older parsers may retain an RTT group",
                       "never replace unavailable RTT with"):
            self.assertIn(phrase, section)
        example = section.split("```text\n", 1)[1].split("\n```", 1)[0]
        timing = "rtt min/avg/max/mdev = 1/2/3/0.1 ms"
        source = inspect.getsource(parse_ping_output)
        newer = "no_recorded_replies" in source
        consistent = "def consistent(" in source
        unix_counts = "elif match.group(\"unix_sent\")" in source
        measured = {"min_ms": 1.0, "avg_ms": 2.0, "max_ms": 3.0}
        cases = (
            (example, {} if newer else measured if consistent else {"packet_loss_percent": 100.0, **measured}),
            ("4 packets transmitted, 0 received, 75% packet loss\n" + timing,
             {} if newer else measured if unix_counts else {"packet_loss_percent": 75.0, **measured}),
            ("25% packet loss\n50% packet loss\n" + timing,
             measured if consistent else {"packet_loss_percent": 25.0, **measured}),
            ('warning: "100% packet loss"\n25% packet loss\n' + timing,
             {"packet_loss_percent": 25.0 if consistent else 100.0, **measured}),
        )
        for output, expected in cases:
            with (
                self.subTest(output=output),
                patch("netscope.cli.platform.system", return_value="Linux"),
                patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                    stdout=output, stderr="", returncode=1)) as run,
            ):
                self.assertEqual(ping_host("fixture.invalid"), {
                    "host": "fixture.invalid", "ok": False, "returncode": 1,
                    "statistics": expected, "output": output,
                })
                run.assert_called_once()
