"""Opt-in encoding for fixed offline text, not report data or active checks."""

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from netscope import cli, local_guide, status_locale


LOCALES = status_locale.STATUS_TEXT_LOCALES
MODULES = ("netscope", "netscope.cli")
STATUSES = ("healthy", "limited", "problem", "unavailable")
PRIVATE = "private-utf8-fixture.invalid"


class AsciiTextOnly(io.StringIO):
    @property
    def encoding(self):
        return "ascii"


class OfflineUTF8Tests(unittest.TestCase):
    def run_cli(self, module, *args):
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "ascii"
        return subprocess.run(
            [sys.executable, "-m", module, *map(str, args)],
            capture_output=True, timeout=10, check=False, env=env,
        )

    def test_actual_guides_emit_exact_utf8_under_ascii_output_encoding(self):
        for module in MODULES:
            for locale in LOCALES:
                with self.subTest(locale=locale, module=module):
                    expected = local_guide.local_report_guide(locale) + "\n"
                    result = self.run_cli(module, "guide", "--locale", locale, "--utf8")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout, expected.encode("utf-8"))
                    self.assertEqual(result.stderr, b"")
                    default = self.run_cli(module, "guide", "--locale", locale)
                    self.assertEqual(default.returncode, 0, default.stderr)
                    self.assertEqual(default.stdout, expected.encode("ascii", "backslashreplace"))
                    self.assertEqual(default.stderr, b"")
            default = self.run_cli(module, "guide", "--utf8")
            self.assertEqual(default.returncode, 0)
            self.assertEqual(default.stdout, (local_guide.local_report_guide("en") + "\n").encode("utf-8"))
            self.assertEqual(default.stderr, b"")

    def test_actual_statuses_and_generic_errors_emit_exact_utf8(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / (PRIVATE + ".json")
            for code in STATUSES:
                source = PRIVATE if code == "unavailable" else code
                data = json.dumps({"status": source, "host": PRIVATE}).encode("utf-8")
                path.write_bytes(data)
                for module in MODULES:
                    for locale in LOCALES:
                        with self.subTest(locale=locale, module=module, code=code):
                            expected = status_locale.localized_status_text(code, locale) + "\n"
                            result = self.run_cli(module, "report-status", path, "--locale", locale, "--utf8")
                            self.assertEqual(result.returncode, 0, result.stderr)
                            self.assertEqual(result.stdout, expected.encode("utf-8"))
                            self.assertEqual(result.stderr, b"")
                            self.assertNotIn(PRIVATE.encode(), result.stdout)
                            self.assertEqual(path.read_bytes(), data)
                            self.assertEqual(list(Path(folder).iterdir()), [path])
            path.unlink()
            for raw in (None, b'{'):
                if raw is not None:
                    path.write_bytes(raw)
                for module in MODULES:
                    for locale in LOCALES:
                        with self.subTest(locale=locale, module=module, raw=raw):
                            expected = status_locale.localized_report_error(locale) + "\n"
                            result = self.run_cli(module, "report-status", path, "--locale", locale, "--utf8")
                            self.assertEqual(result.returncode, 1)
                            self.assertEqual(result.stdout, b"")
                            self.assertEqual(result.stderr, expected.encode("utf-8"))
                            self.assertNotIn(PRIVATE.encode(), result.stderr)
                            if raw is None:
                                self.assertEqual(list(Path(folder).iterdir()), [])
                            else:
                                self.assertEqual(path.read_bytes(), raw)
                                self.assertEqual(list(Path(folder).iterdir()), [path])

    def test_utf8_without_locale_fails_before_read_or_diagnosis(self):
        for args in (
            ["report-status", PRIVATE, "--utf8"],
            ["report-status", PRIVATE, "--locale", PRIVATE, "--utf8"],
            ["diagnose", PRIVATE, "--utf8"],
        ):
            with self.subTest(args=args), ExitStack() as stack:
                out, err = io.StringIO(), io.StringIO()
                stack.enter_context(patch.object(sys, "argv", ["netscope", *args]))
                stack.enter_context(redirect_stdout(out))
                stack.enter_context(redirect_stderr(err))
                read = stack.enter_context(patch("netscope.local_report_status.status_from_local_report"))
                diagnose = stack.enter_context(patch("netscope.smart.diagnose"))
                save = stack.enter_context(patch("netscope.cli.save_report"))
                with self.assertRaises(SystemExit) as context:
                    cli.main()
                self.assertEqual(context.exception.code, 2)
                read.assert_not_called()
                diagnose.assert_not_called()
                save.assert_not_called()
                self.assertEqual(out.getvalue(), "")
                # For the two offline validation messages, no private input is echoed.
                if args[0] == "report-status":
                    self.assertNotIn(PRIVATE, err.getvalue())
                    self.assertIn("locale", err.getvalue())

    def test_utf8_guide_uses_no_io_except_existing_output_stream(self):
        forbidden = (
            "builtins.open", "io.open", "os.open", "os.lstat",
            "pathlib.Path.read_text", "pathlib.Path.read_bytes",
            "socket.socket", "socket.getaddrinfo", "subprocess.Popen",
            "netscope.local_report_status.status_from_local_report",
            "netscope.smart.diagnose", "netscope.cli.build_report", "netscope.cli.save_report",
        )
        for locale in LOCALES:
            with self.subTest(locale=locale), ExitStack() as stack:
                data = io.BytesIO()
                out = io.TextIOWrapper(data, encoding="ascii")
                err = io.StringIO()
                stack.enter_context(patch.object(sys, "argv", ["netscope", "guide", "--locale", locale, "--utf8"]))
                stack.enter_context(redirect_stdout(out))
                stack.enter_context(redirect_stderr(err))
                mocks = [stack.enter_context(patch(name, side_effect=AssertionError("unexpected I/O")))
                         for name in forbidden]
                cli.main()
                for mock in mocks:
                    mock.assert_not_called()
                self.assertEqual(data.getvalue(), (local_guide.local_report_guide(locale) + "\n").encode("utf-8"))
                self.assertEqual(err.getvalue(), "")

    def test_report_utf8_uses_only_one_existing_local_read(self):
        for locale in LOCALES:
            for failure in (None, OSError(PRIVATE)):
                with self.subTest(locale=locale, failure=type(failure).__name__), ExitStack() as stack:
                    out_data, err_data = io.BytesIO(), io.BytesIO()
                    out = io.TextIOWrapper(out_data, encoding="ascii")
                    err = io.TextIOWrapper(err_data, encoding="ascii")
                    stack.enter_context(patch.object(sys, "argv", ["netscope", "report-status", PRIVATE, "--locale", locale, "--utf8"]))
                    stack.enter_context(redirect_stdout(out))
                    stack.enter_context(redirect_stderr(err))
                    read = stack.enter_context(patch("netscope.local_report_status.status_from_local_report",
                                                     side_effect=failure, return_value={"status": "limited"}))
                    diagnose = stack.enter_context(patch("netscope.smart.diagnose"))
                    summary = stack.enter_context(patch("netscope.cli.build_report"))
                    save = stack.enter_context(patch("netscope.cli.save_report"))
                    if failure is None:
                        cli.main()
                        self.assertEqual(out_data.getvalue(), (status_locale.localized_status_text("limited", locale) + "\n").encode("utf-8"))
                        self.assertEqual(err_data.getvalue(), b"")
                    else:
                        with self.assertRaises(SystemExit) as context:
                            cli.main()
                        self.assertEqual(context.exception.code, 1)
                        self.assertEqual(out_data.getvalue(), b"")
                        self.assertEqual(err_data.getvalue(), (status_locale.localized_report_error(locale) + "\n").encode("utf-8"))
                    read.assert_called_once_with(PRIVATE)
                    for fn in (diagnose, summary, save):
                        fn.assert_not_called()

    def test_text_only_stream_keeps_existing_safe_fallback(self):
        text = "Ҳолат"
        normal = io.StringIO()
        cli._print_offline_text(text, normal, True)
        self.assertEqual(normal.getvalue(), text + "\n")
        ascii_stream = AsciiTextOnly()
        cli._print_offline_text(text, ascii_stream, True)
        self.assertEqual(ascii_stream.getvalue(), (text + "\n").encode("ascii", "backslashreplace").decode("ascii"))
