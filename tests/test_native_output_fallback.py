"""Preserve useful existing native output when stdout contains only whitespace."""
import io
import json
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import patch

from netscope import cli


class NativeOutputFallbackTests(unittest.TestCase):
    def test_native_cli_preserves_preferred_nonblank_output_without_retry(self):
        cases = (
            (" \r\n\t", "native fixture error\n", "native fixture error"),
            (" ordinary result\n", "unused warning\n", "ordinary result"),
            ("", "fallback result\n", "fallback result"),
            ("\n", "\t", ""),
        )
        for command in ("ping", "trace"):
            for stdout, stderr, expected in cases:
                with (
                    self.subTest(command=command, stdout=stdout),
                    patch("sys.argv", ["netscope", command, "example.test", "--json"]),
                    patch("netscope.cli.platform.system", return_value="Linux"),
                    patch("netscope.cli.shutil.which", return_value="/ordinary/fixture-command"),
                    patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                        stdout=stdout, stderr=stderr, returncode=1)) as run,
                    redirect_stdout(io.StringIO()) as out,
                ):
                    cli.main()
                result = json.loads(out.getvalue())
                run.assert_called_once()
                self.assertFalse(result["ok"])
                self.assertEqual(result["output"], expected)
                if command == "ping":
                    self.assertEqual(result["statistics"], {})
                    self.assertEqual(result["returncode"], 1)
