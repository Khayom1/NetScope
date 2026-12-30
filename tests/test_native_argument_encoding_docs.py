"""Confirm version-dependent recovery guidance with mocked local commands."""
import inspect
import unittest
from pathlib import Path
from unittest.mock import patch

from netscope import cli


class NativeArgumentEncodingDocsTests(unittest.TestCase):
    def test_command_encoding_and_decoding_guidance_matches_recorded_error(self):
        guide = (Path(__file__).resolve().parents[1] /
                 "docs/report-workflow.md").read_text("utf-8")
        section = guide.split("### Distinguish native argument encoding from output decoding", 1)[1]
        section = section.split("For ping and traceroute", 1)[0]
        for phrase in (
            "Older revisions can report an encoding error as an output decoding",
            "raise an exception in revisions without codec-error handling",
            "Neither establishes packet loss, round-trip time, or destination",
            "Do not substitute zero for unavailable measurements",
            "no automatic retry or alternative target",
        ):
            self.assertIn(phrase, section)
        for command, call in (("ping", cli.ping_host), ("route trace", cli.traceroute_host)):
            encoded = command + " command arguments could not be encoded"
            decoded = command + " command output could not be decoded"
            self.assertIn("`" + encoded + "`", section)
            self.assertIn("`" + decoded + "`", section)
            for failure, expected in (
                (UnicodeEncodeError("fixture", "private", 0, 1, "fixture"),
                 encoded if encoded in inspect.getsource(call) else decoded),
                (UnicodeDecodeError("fixture", b"\xff", 0, 1, "fixture"), decoded),
            ):
                with (
                    self.subTest(command=command, failure=type(failure)),
                    patch("netscope.cli.platform.system", return_value="Linux"),
                    patch("netscope.cli.shutil.which", return_value="/fixture/native"),
                    patch("netscope.cli.subprocess.run", side_effect=failure) as native,
                ):
                    if decoded not in inspect.getsource(call):
                        with self.assertRaises(UnicodeError):
                            call("fixture.invalid")
                    else:
                        result = call("fixture.invalid")
                        self.assertEqual(result, {
                            "host": "fixture.invalid", "ok": False, "error": expected,
                        })
                    native.assert_called_once()
