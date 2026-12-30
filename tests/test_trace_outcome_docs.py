"""Version-aware trace report examples exercise mocked native outcomes."""
import inspect
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from netscope.cli import traceroute_host


class TraceOutcomeDocsTests(unittest.TestCase):
    def test_native_code_examples_do_not_claim_destination_reachability(self):
        doc = (Path(__file__).resolve().parents[1] /
               "docs/report-workflow.md").read_text("utf-8")
        section = doc.split("### Interpret the native route command outcome", 1)[1]
        section = section.split("A slow ping or timeout", 1)[0]
        for phrase in (
            "not proof\nthat the destination was reached",
            "Older reports may omit the code",
            "route trace command failed without output",
            "route trace command was interrupted without output",
            "unavailable, not zero",
            "not a live route test",
        ):
            self.assertIn(phrase, section)
        newer = '"returncode": completed.returncode' in inspect.getsource(traceroute_host)
        for code, output, error in (
            (0, "", None),
            (1, "", "route trace command failed without output"),
            (-15, "", "route trace command was interrupted without output"),
            (2, "partial fixture route", None),
        ):
            with (
                self.subTest(code=code),
                patch("netscope.cli.platform.system", return_value="Linux"),
                patch("netscope.cli.shutil.which", return_value="/fixture/trace"),
                patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                    returncode=code, stdout=output, stderr="")) as native,
            ):
                report = traceroute_host("fixture.invalid")
                native.assert_called_once()
                self.assertEqual(report["ok"], code == 0)
                self.assertEqual(report["output"], output)
                if newer:
                    self.assertEqual(report["returncode"], code)
                    self.assertEqual(report.get("error"), error)
                else:
                    self.assertNotIn("returncode", report)
        with (
            patch("netscope.cli.platform.system", return_value="Linux"),
            patch("netscope.cli.shutil.which", return_value=None),
            patch("netscope.cli.subprocess.run") as native,
        ):
            report = traceroute_host("fixture.invalid")
            native.assert_not_called()
            self.assertFalse(report["ok"])
            self.assertNotIn("returncode", report)
            self.assertNotIn("output", report)

    def test_lookup_failure_guidance_distinguishes_absence_from_local_exception(self):
        doc = (Path(__file__).resolve().parents[1] /
               "docs/report-workflow.md").read_text("utf-8")
        for phrase in (
            "route trace command lookup failed; check local installation and PATH",
            "lookup is not\nproof that the utility is absent",
            "Older revisions may surface a local\nexception",
            "Do not elevate privileges or change PATH indiscriminately",
            "no native\nroute command was started",
            "no recorded return code or hop\noutput",
            "cannot establish any remote reachability outcome",
        ):
            self.assertIn(phrase, doc)
        diagnostic = "route trace command lookup failed; check local installation and PATH"
        newer = diagnostic in inspect.getsource(traceroute_host)
        for system in ("Linux", "Windows"):
            for failure in (OSError("private fixture"), UnicodeEncodeError(
                    "fixture", "private fixture", 0, 1, "synthetic")):
                with (
                    self.subTest(system=system, failure=type(failure).__name__),
                    patch("netscope.cli.platform.system", return_value=system),
                    patch("netscope.cli.shutil.which", side_effect=failure) as which,
                    patch("netscope.cli.subprocess.run") as native,
                ):
                    if newer:
                        self.assertEqual(traceroute_host("fixture.invalid"), {
                            "host": "fixture.invalid", "ok": False, "error": diagnostic,
                        })
                    else:
                        with self.assertRaises(type(failure)):
                            traceroute_host("fixture.invalid")
                    which.assert_called_once_with("tracert" if system == "Windows" else "traceroute")
                    native.assert_not_called()
