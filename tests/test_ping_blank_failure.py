"""Mocked native command failure evidence; no new measurements or probes."""
import io
import json
import subprocess
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import patch

from netscope import cli


class PingBlankFailureTests(unittest.TestCase):
    def test_cli_blank_native_outcome_preserves_code_and_unknown_measurements(self):
        for system in ("Linux", "Darwin", "Windows"):
            for code, message in (
                (0, None),
                (1, "ping command failed without output"),
                (-15, "ping command was interrupted without output"),
            ):
                with (
                    self.subTest(system=system, code=code),
                    patch("sys.argv", ["netscope", "ping", "fixture.invalid", "--json"]),
                    patch("netscope.cli.platform.system", return_value=system),
                    patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                        returncode=code, stdout=" \n", stderr="\t")) as run,
                    redirect_stdout(io.StringIO()) as out,
                ):
                    cli.main()
                    expected = {"host": "fixture.invalid", "ok": code == 0,
                                "returncode": code, "statistics": {}, "output": ""}
                    if message:
                        expected["error"] = message
                    self.assertEqual(json.loads(out.getvalue()), expected)
                    run.assert_called_once()

    def test_existing_native_output_and_timeout_are_not_reinterpreted(self):
        cases = [
            (SimpleNamespace(returncode=1, stdout="  ", stderr="native fixture"),
             {"host": "fixture.invalid", "ok": False, "returncode": 1,
              "statistics": {}, "output": "native fixture"}),
            (SimpleNamespace(returncode=-2, stdout="partial fixture", stderr="other detail"),
             {"host": "fixture.invalid", "ok": False, "returncode": -2,
              "statistics": {}, "output": "partial fixture"}),
            (subprocess.TimeoutExpired("fixture", 1, output=b"partial fixture"),
             {"host": "fixture.invalid", "ok": False, "error": "ping command timed out"}),
        ]
        for value, expected in cases:
            kwargs = ({"side_effect": value} if isinstance(value, Exception)
                      else {"return_value": value})
            with (
                self.subTest(value=type(value).__name__),
                patch("netscope.cli.platform.system", return_value="Linux"),
                patch("netscope.cli.subprocess.run", **kwargs) as run,
            ):
                self.assertEqual(cli.ping_host("fixture.invalid"), expected)
                run.assert_called_once()
