import unittest
from unittest.mock import patch

from netscope.cli import traceroute_host


class RouteDecodeErrorTests(unittest.TestCase):
    def test_native_decode_failure_is_a_bounded_diagnostic_without_retry(self):
        for system in ("Linux", "Windows", "Darwin"):
            with self.subTest(system=system), patch("netscope.cli.platform.system", return_value=system), patch(
                "netscope.cli.shutil.which", return_value="/synthetic/native-command"
            ), patch("netscope.cli.subprocess.run", side_effect=UnicodeDecodeError(
                "utf-8", b"\xffprivate-native-output", 0, 1, "synthetic decode failure"
            )) as native:
                result = traceroute_host("fixture.invalid")
                self.assertEqual(result, {
                    "host": "fixture.invalid",
                    "ok": False,
                    "error": "route trace command output could not be decoded",
                })
                native.assert_called_once()
                self.assertNotIn("private-native-output", str(result))
