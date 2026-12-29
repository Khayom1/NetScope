"""Missing executable guidance does not guess the operating system's package manager."""
import unittest
from unittest.mock import patch

from netscope.cli import traceroute_host


class MissingRouteCommandTests(unittest.TestCase):
    def test_missing_native_command_has_portable_guidance(self):
        for system in ("Linux", "Darwin", "Android", "FreeBSD", "Windows"):
            with self.subTest(system=system), patch(
                "netscope.cli.platform.system", return_value=system
            ), patch("netscope.cli.shutil.which", return_value=None) as which, patch(
                "netscope.cli.subprocess.run"
            ) as run:
                result = traceroute_host("fixture.invalid")
                command = "tracert" if system == "Windows" else "traceroute"
                which.assert_called_once_with(command)
                run.assert_not_called()
                self.assertEqual(result, {
                    "host": "fixture.invalid", "ok": False,
                    "error": command + " command not found; check installation and PATH for your platform",
                })
                self.assertNotIn("pkg install", result["error"])
