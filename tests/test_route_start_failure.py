"""Route diagnostics retain bounded local start-failure messages."""
import errno
import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from netscope import cli


class RouteStartFailureTests(unittest.TestCase):
    def test_native_launch_failure_has_no_platform_path_or_retry(self):
        for system in ("Linux", "Windows", "Darwin"):
            for error, expected in (
                (FileNotFoundError(errno.ENOENT, "synthetic", "private-native-path"),
                 "route trace command no longer available"),
                (PermissionError(errno.EACCES, "synthetic", "private-native-path"),
                 "route trace command permission denied"),
                (OSError(errno.ENOEXEC, "synthetic", "private-native-path"),
                 "route trace command could not be started"),
            ):
                with self.subTest(system=system, error=type(error).__name__), patch(
                    "netscope.cli.platform.system", return_value=system
                ), patch("netscope.cli.shutil.which", return_value="/synthetic/private-native-path"), patch(
                    "netscope.cli.subprocess.run", side_effect=error
                ) as native:
                    self.assertEqual(cli.traceroute_host("fixture.invalid"), {
                        "host": "fixture.invalid", "ok": False, "error": expected,
                    })
                    native.assert_called_once()

    def test_json_cli_preserves_local_failure_without_invented_hops(self):
        with patch("sys.argv", ["netscope", "trace", "fixture.invalid", "--json"]), patch(
            "netscope.cli.platform.system", return_value="Linux"
        ), patch("netscope.cli.shutil.which", return_value="/synthetic/private-native-path"), patch(
            "netscope.cli.subprocess.run", side_effect=OSError(errno.EIO, "synthetic", "private-native-path")
        ) as native, redirect_stdout(io.StringIO()) as output:
            cli.main()
            self.assertEqual(json.loads(output.getvalue()), {
                "host": "fixture.invalid", "ok": False,
                "error": "route trace command could not be started",
            })
            native.assert_called_once()

    def test_local_command_lookup_error_is_not_missing_command_or_remote_failure(self):
        for system in ("Linux", "Windows", "Darwin"):
            for failure in (
                PermissionError(errno.EACCES, "synthetic", "private-native-path"),
                OSError(errno.EIO, "synthetic", "private-native-path"),
                UnicodeEncodeError("fixture", "private-native-path", 0, 1, "synthetic"),
            ):
                with (
                    self.subTest(system=system, failure=type(failure).__name__),
                    patch("sys.argv", ["netscope", "trace", "fixture.invalid", "--json"]),
                    patch("netscope.cli.platform.system", return_value=system),
                    patch("netscope.cli.shutil.which", side_effect=failure) as which,
                    patch("netscope.cli.subprocess.run") as native,
                    redirect_stdout(io.StringIO()) as output,
                ):
                    cli.main()
                    self.assertEqual(json.loads(output.getvalue()), {
                        "host": "fixture.invalid", "ok": False,
                        "error": "route trace command lookup failed; check local installation and PATH",
                    })
                    self.assertNotIn("private-native-path", output.getvalue())
                    which.assert_called_once_with("tracert" if system == "Windows" else "traceroute")
                    native.assert_not_called()
