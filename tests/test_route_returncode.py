"""Retain native route command outcomes without inferring hop reachability."""
import io
import json
import subprocess
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import patch

from netscope import cli


class RouteReturnCodeTests(unittest.TestCase):
    def test_completed_route_preserves_native_code_and_available_output(self):
        for system in ("Linux", "Darwin", "Windows"):
            for code, stdout, stderr, expected in (
                (0, "  fixture trace\n", "", {"ok": True, "output": "fixture trace"}),
                (0, "   ", "", {"ok": True, "output": ""}),
                (2, "partial fixture", "other detail", {"ok": False, "output": "partial fixture"}),
                (1, " ", "native fixture", {"ok": False, "output": "native fixture"}),
                (1, "\n", " ", {"ok": False, "output": "",
                                  "error": "route trace command failed without output"}),
                (-15, "", "", {"ok": False, "output": "",
                                "error": "route trace command was interrupted without output"}),
                (-2, "partial fixture", "", {"ok": False, "output": "partial fixture"}),
            ):
                with (
                    self.subTest(system=system, code=code, stdout=stdout),
                    patch("sys.argv", ["netscope", "trace", "fixture.invalid", "--json"]),
                    patch("netscope.cli.platform.system", return_value=system),
                    patch("netscope.cli.shutil.which", return_value="/fixture/native-trace"),
                    patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                        returncode=code, stdout=stdout, stderr=stderr)) as run,
                    redirect_stdout(io.StringIO()) as out,
                ):
                    cli.main()
                    run.assert_called_once()
                    self.assertEqual(json.loads(out.getvalue()), {
                        "host": "fixture.invalid", "returncode": code, **expected,
                    })

    def test_early_failure_does_not_invent_a_return_code(self):
        for error in (
            subprocess.TimeoutExpired("fixture", 1),
            PermissionError("private fixture"),
            FileNotFoundError("private fixture"),
        ):
            with (
                self.subTest(error=type(error).__name__),
                patch("netscope.cli.platform.system", return_value="Linux"),
                patch("netscope.cli.shutil.which", return_value="/fixture/native-trace"),
                patch("netscope.cli.subprocess.run", side_effect=error) as run,
            ):
                result = cli.traceroute_host("fixture.invalid")
                self.assertFalse(result["ok"])
                self.assertNotIn("returncode", result)
                self.assertNotIn("output", result)
                self.assertNotIn("private fixture", str(result))
                run.assert_called_once()
