"""Version-aware documentation fixtures for recorded BSD-style summary text."""
import inspect
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from netscope.cli import parse_ping_output, ping_host


class BSDDocumentationTests(unittest.TestCase):
    def test_guidance_matches_recorded_text_without_platform_claim(self):
        doc = (Path(__file__).resolve().parents[1] /
               "docs/report-workflow.md").read_text(encoding="utf-8")
        section = doc.split("### Read compatible BSD summary text", 1)[1]
        section = section.split("### Read only a coherent native timing group", 1)[0]
        self.assertIn("https://github.com/openbsd/src/blob/master/sbin/ping/ping.c", section)
        self.assertIn("do not\nestablish runtime support on OpenBSD", section)
        self.assertIn("Older parsers may omit", section)
        self.assertIn("not a measured\nzero loss or zero latency", section)
        newer = "std-dev" in inspect.getsource(parse_ping_output)
        bsd_timing = "round-trip min/avg/max/std-dev = 1/2/3/0.5 ms"
        zero = "0 packets transmitted, 0 packets received,"
        self.assertIn(bsd_timing, section)
        self.assertIn(zero, section)
        timings = {"min_ms": 1.0, "avg_ms": 2.0, "max_ms": 3.0}
        for output, expected in (
            (bsd_timing, timings if newer else {}),
            (zero + "\nrtt min/avg/max/mdev = 1/2/3/0 ms",
             {} if newer else timings),
            ("warning: " + zero + "\nrtt min/avg/max/mdev = 1/2/3/0 ms", timings),
        ):
            with (
                self.subTest(output=output),
                patch("netscope.cli.platform.system", return_value="Linux"),
                patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                    stdout=output, stderr="", returncode=1)) as run,
            ):
                result = ping_host("fixture.invalid")
                run.assert_called_once()
                self.assertEqual(result["output"], output)
                self.assertEqual(result["returncode"], 1)
                self.assertFalse(result["ok"])
                self.assertEqual(result["statistics"], expected)
