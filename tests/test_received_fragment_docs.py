"""Check documented received-only summaries with mocked native output."""
import inspect
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from netscope.cli import parse_ping_output, ping_host


class ReceivedFragmentDocsTests(unittest.TestCase):
    def test_version_aware_received_only_table_preserves_native_evidence(self):
        guide = (Path(__file__).resolve().parents[1] /
                 "docs/report-workflow.md").read_text("utf-8")
        section = guide.split("#### Read a received-only native summary", 1)[1]
        section = section.split("### Recognize a zero-transmission", 1)[0]
        self.assertIn("no exact\nloss fraction can be recalculated", section)
        self.assertIn("independently valid reply timing may remain", section)
        self.assertIn("Older parsers may retain", section)
        source = inspect.getsource(parse_ping_output)
        newer = 'elif match.group("unix_received")' in source
        total_suppressed = "no_recorded_replies" in source or '!= 100 and timings' in source
        timing = "rtt min/avg/max/mdev = 1/2/3/0.1 ms"
        measured = {"min_ms": 1.0, "avg_ms": 2.0, "max_ms": 3.0}
        old_total = {"packet_loss_percent": 100.0} if total_suppressed else {
            "packet_loss_percent": 100.0, **measured}
        cases = (
            ("0 received, 25% packet loss", {} if newer else {"packet_loss_percent": 25.0, **measured}),
            ("0 received, 100% packet loss", {"packet_loss_percent": 100.0} if newer else old_total),
            ("2 received, 100% packet loss", measured if newer else old_total),
            ("2 received, 25% packet loss", {"packet_loss_percent": 25.0, **measured}),
        )
        for fragment, expected in cases:
            self.assertIn("`" + fragment + "`", section)
            output = fragment + "\n" + timing
            with (
                self.subTest(fragment=fragment),
                patch("netscope.cli.platform.system", return_value="Linux"),
                patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                    stdout=output, stderr="", returncode=1)) as run,
            ):
                self.assertEqual(ping_host("fixture.invalid"), {
                    "host": "fixture.invalid", "ok": False, "returncode": 1,
                    "statistics": expected, "output": output,
                })
                run.assert_called_once()
