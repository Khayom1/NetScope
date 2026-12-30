"""Version-aware blank ping examples with only mocked process outcomes."""
import inspect
import subprocess
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from netscope.cli import ping_host


class BlankPingOutcomeDocsTests(unittest.TestCase):
    def test_documented_outcomes_retain_unknown_measurements(self):
        guide = (Path(__file__).resolve().parents[1] /
                 "docs/report-workflow.md").read_text("utf-8")
        section = guide.split("### Interpret a blank standalone ping result", 1)[1]
        section = section.split("A negative native return code", 1)[0]
        for phrase in (
            "not a live ping test", "ping command failed without output",
            "ping command was interrupted without output",
            "Older reports can omit", "not as a measurement",
            "no completed return code or recorded statistics", "automatic retry",
        ):
            self.assertIn(phrase, section)
        newer = "ping command failed without output" in inspect.getsource(ping_host)
        for platform in ("Linux", "Darwin", "Windows"):
            for code, error in (
                (0, None),
                (1, "ping command failed without output"),
                (-15, "ping command was interrupted without output"),
            ):
                with (
                    self.subTest(platform=platform, code=code),
                    patch("netscope.cli.platform.system", return_value=platform),
                    patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                        returncode=code, stdout=" \n", stderr="\t")) as native,
                ):
                    report = ping_host("fixture.invalid")
                    self.assertEqual(report["ok"], code == 0)
                    self.assertEqual(report["returncode"], code)
                    self.assertEqual(report["statistics"], {})
                    self.assertEqual(report["output"], "")
                    self.assertEqual(report.get("error"), error if newer else None)
                    native.assert_called_once()
        with (
            patch("netscope.cli.platform.system", return_value="Linux"),
            patch("netscope.cli.subprocess.run", side_effect=subprocess.TimeoutExpired(
                "fixture", 1, output=b"partial fixture")) as native,
        ):
            report = ping_host("fixture.invalid")
            self.assertEqual(report, {"host": "fixture.invalid", "ok": False,
                                      "error": "ping command timed out"})
            native.assert_called_once()
