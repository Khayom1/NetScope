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

    def test_loss_examples_use_native_summaries_not_error_quotes(self):
        doc = (Path(__file__).resolve().parents[1] / "docs/report-workflow.md").read_text(encoding="utf-8")
        unix = "3 packets transmitted, 2 received, +1 errors, 33.3% packet loss"
        windows = "Packets: Sent = 4, Received = 3, Lost = 1 (25% loss)"
        quoted = 'Utility help: "100% packet loss"'
        for text in (unix, windows, quoted, "not evidence of total loss"):
            self.assertIn(text, doc)
        anchored = "Recognize a native summary line" in inspect.getsource(parse_ping_output)
        for system, summary, loss in (("Linux", unix, 33.3), ("Windows", windows, 25.0)):
            for output, expected in (
                (summary, {"packet_loss_percent": loss}),
                (quoted, {} if anchored else {"packet_loss_percent": 100.0}),
                (quoted + "\n" + summary, {"packet_loss_percent": loss} if anchored else {}),
            ):
                with self.subTest(system=system, output=output):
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
                    if not anchored and output.startswith(quoted + "\n"):
                        self.assertIn(result["statistics"], ({}, {"packet_loss_percent": 100.0}))
                    else:
                        self.assertEqual(result["statistics"], expected)
                    self.assertFalse(result["ok"])

    def test_loss_ending_examples_keep_raw_provenance(self):
        doc = (Path(__file__).resolve().parents[1] / "docs/report-workflow.md").read_text(encoding="utf-8")
        linux = "3 packets transmitted, 2 received, 33.3% packet loss, time 2000ms"
        windows = "(25% loss),"
        prediction = "100% packet loss expected"
        truncated = "Packets: Sent = 4, Received = 0, Lost = 4 (100% loss"
        for text in (linux, windows, prediction, truncated, "time suffix is not reply RTT"):
            self.assertIn(text, doc)
        parser_source = inspect.getsource(parse_ping_output)
        strict_ending = "(?P<percent>" in parser_source
        anchored = "Recognize a native summary line" in parser_source
        for system, output, expected in (
            ("Linux", linux, {"packet_loss_percent": 33.3}),
            ("Windows", windows, {"packet_loss_percent": 25.0}),
            ("Linux", prediction, {} if strict_ending else {"packet_loss_percent": 100.0}),
            ("Windows", truncated, {} if strict_ending else {"packet_loss_percent": 100.0}),
            ("Linux", prediction + "\n" + linux, {"packet_loss_percent": 33.3} if strict_ending else ({} if anchored else {"packet_loss_percent": 100.0})),
        ):
            with self.subTest(system=system, output=output):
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
                self.assertEqual(result["statistics"], expected)

    def test_timing_endings_distinguish_native_metadata_from_predictions(self):
        doc = (Path(__file__).resolve().parents[1] / "docs/report-workflow.md").read_text(encoding="utf-8")
        native = "rtt min/avg/max/mdev = 1/2/3/0.5 ms, pipe 2, ipg/ewma 4.500/1.250 ms"
        estimated = "round-trip min/avg/max = 1/2/3 ms estimated"
        predicted = "Minimum = 1ms, Maximum = 3ms, Average = 2ms predicted"
        for text in (native, estimated, predicted, "not an additional measured field"):
            self.assertIn(text, doc)
        strict_ending = "ipg/ewma metadata" in inspect.getsource(parse_ping_output)
        timing = {"min_ms": 1.0, "avg_ms": 2.0, "max_ms": 3.0}
        for system, output, expected in (
            ("Linux", native, timing),
            ("Linux", estimated, {} if strict_ending else timing),
            ("Windows", predicted, {} if strict_ending else timing),
        ):
            with self.subTest(system=system, output=output):
                with (
                    patch("netscope.cli.platform.system", return_value=system),
                    patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                        stdout=output, stderr="", returncode=1,
                    )) as invocation,
                ):
                    result = ping_host("fixture.invalid")
                    invocation.assert_called_once()
                    self.assertEqual(result["output"], output)
                    self.assertEqual(result["returncode"], 1)
                    self.assertFalse(result["ok"])
                    self.assertEqual(result["statistics"], expected)

    def test_corrupted_counter_does_not_add_a_report_measurement(self):
        doc = (Path(__file__).resolve().parents[1] / "docs/report-workflow.md").read_text(encoding="utf-8")
        native = "4 packets transmitted, 2 received, +1 corrupted, 50% packet loss, time 2001ms"
        self.assertIn(native, doc)
        self.assertIn("counter is not a new public report field", doc)
        self.assertIn("Older strict parsers may leave the loss unavailable", doc)
        source = inspect.getsource(parse_ping_output)
        has_corrupted = '"+N corrupted" counter' in source
        anchored = "Recognize a native summary line" in source
        expected = {"packet_loss_percent": 50.0} if has_corrupted or not anchored else {}
        with (
            patch("netscope.cli.platform.system", return_value="Linux"),
            patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                stdout=native, stderr="", returncode=1,
            )) as invocation,
        ):
            result = ping_host("fixture.invalid")
        invocation.assert_called_once()
        self.assertEqual(result["output"], native)
        self.assertEqual(result["returncode"], 1)
        self.assertFalse(result["ok"])
        self.assertEqual(result["statistics"], expected)

    def test_numeric_token_examples_distinguish_partial_decimals_from_valid_fractions(self):
        doc = (Path(__file__).resolve().parents[1] / "docs/report-workflow.md").read_text(encoding="utf-8")
        incomplete = "rtt min/avg/max/mdev = 1./2/3/0.5 ms"
        for text in (incomplete, "ASCII", "leading-dot fraction", "timings unavailable",
                     "decoded output and the native"):
            self.assertIn(text, doc)
        strict = "truncated decimal tokens" in inspect.getsource(parse_ping_output)
        loss = {"packet_loss_percent": 25.0}
        valid = {"min_ms": 1.0, "avg_ms": 2.0, "max_ms": 3.0}
        for system, summary, expected in (
            ("Linux", incomplete, {} if strict else valid),
            ("Linux", "rtt min/avg/max/mdev = ١/٢/٣/٠ ms", {} if strict else valid),
            ("Windows", "Minimum = 1ms, Maximum = 3ms, Average = 2.ms", {} if strict else valid),
            ("Darwin", "round-trip min/avg/max = .5/1/2.5 ms", {"min_ms": .5, "avg_ms": 1., "max_ms": 2.5}),
        ):
            with self.subTest(system=system, summary=summary):
                output = "25% packet loss\n" + summary
                with (
                    patch("netscope.cli.platform.system", return_value=system),
                    patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                        stdout=output, stderr="", returncode=1,
                    )) as invocation,
                ):
                    result = ping_host("fixture.invalid")
                invocation.assert_called_once()
                self.assertEqual(result["statistics"], {**loss, **expected})
                self.assertEqual(result["output"], output)
                self.assertEqual(result["returncode"], 1)
                self.assertFalse(result["ok"])
