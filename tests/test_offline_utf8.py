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


class UTF8TextOnly(io.StringIO):
    @property
    def encoding(self):
        return "UTF_8"


class UnknownEncodedTextOnly(io.StringIO):
    @property
    def encoding(self):
        return "unverified-encoding"


class UnverifiedTextOnly:
    encoding = None

    def __init__(self):
        self.writes = 0
        self.flushes = 0

    def write(self, text):
        self.writes += 1
        return len(text)

    def flush(self):
        self.flushes += 1


class SyntheticBinary:
    def __init__(self, mode):
        self.mode = mode
        self.data = bytearray()
        self.writes = 0
        self.flushes = 0

    def write(self, data):
        self.writes += 1
        if self.mode == "write-failure":
            raise OSError(PRIVATE)
        if self.mode == "broken-pipe":
            raise BrokenPipeError(PRIVATE)
        if self.mode in ("short", "none"):
            self.data.extend(data[:4])
            return 4 if self.mode == "short" else None
        self.data.extend(data)
        return len(data) + 1 if self.mode == "invalid-count" else len(data)

    def flush(self):
        self.flushes += 1
        if self.mode == "flush-failure":
            raise OSError(PRIVATE)


class SyntheticBinaryStream:
    def __init__(self, mode):
        self.buffer = SyntheticBinary(mode)
        self.flushes = 0

    def flush(self):
        self.flushes += 1


class ShortUTF8TextOnly(UTF8TextOnly):
    def __init__(self):
        super().__init__()
        self.writes = 0
        self.flushes = 0

    def write(self, text):
        self.writes += 1
        return super().write(text[:1])

    def flush(self):
        self.flushes += 1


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

    def test_text_only_stream_requires_actual_unicode_capability_when_explicit(self):
        text = "Ҳолат"
        for stream in (io.StringIO(), UTF8TextOnly()):
            with self.subTest(stream=type(stream).__name__):
                cli._print_offline_text(text, stream, True)
                self.assertEqual(stream.getvalue(), text + "\n")
        ascii_stream = AsciiTextOnly()
        cli._print_offline_text(text, ascii_stream)
        self.assertEqual(ascii_stream.getvalue(), (text + "\n").encode("ascii", "backslashreplace").decode("ascii"))

        for stream in (AsciiTextOnly(), UnknownEncodedTextOnly(), UnverifiedTextOnly(), ShortUTF8TextOnly()):
            with self.subTest(stream=type(stream).__name__):
                stderr = io.StringIO()
                with redirect_stderr(stderr), self.assertRaises(SystemExit) as context:
                    cli._print_offline_text(text, stream, True)
                self.assertEqual(context.exception.code, 1)
                self.assertEqual(stderr.getvalue(), "Could not write complete UTF-8 text.\n")
                if isinstance(stream, (AsciiTextOnly, UnknownEncodedTextOnly)):
                    self.assertEqual(stream.getvalue(), "")
                elif isinstance(stream, UnverifiedTextOnly):
                    self.assertEqual((stream.writes, stream.flushes), (0, 0))
                else:
                    self.assertEqual(stream.getvalue(), text[:1])
                    self.assertEqual((stream.writes, stream.flushes), (1, 0))

    def test_actual_guide_dispatch_fails_on_short_none_or_failed_binary_output(self):
        for mode in ("short", "none", "invalid-count", "write-failure", "flush-failure", "broken-pipe"):
            with self.subTest(mode=mode), ExitStack() as stack:
                out = SyntheticBinaryStream(mode)
                err = io.StringIO()
                stack.enter_context(patch.object(sys, "argv", ["netscope", "guide", "--locale", "tg", "--utf8"]))
                stack.enter_context(redirect_stdout(out))
                stack.enter_context(redirect_stderr(err))
                forbidden = ("builtins.open", "io.open", "os.open", "socket.socket", "subprocess.Popen",
                             "netscope.local_report_status.status_from_local_report", "netscope.smart.diagnose",
                             "netscope.cli.save_report")
                mocks = [stack.enter_context(patch(name, side_effect=AssertionError("unexpected I/O")))
                         for name in forbidden]
                with self.assertRaises(SystemExit) as context:
                    cli._run_cli()
                self.assertEqual(context.exception.code, 1)
                self.assertEqual(err.getvalue(), "Could not write complete UTF-8 text.\n")
                self.assertNotIn(PRIVATE, err.getvalue())
                self.assertEqual(out.buffer.writes, 1)
                self.assertEqual(out.buffer.flushes, int(mode == "flush-failure"))
                self.assertEqual(out.flushes, 0, "failed explicit output must not be flushed again")
                for mock in mocks:
                    mock.assert_not_called()

    def test_failed_explicit_report_output_keeps_single_read_and_never_retries(self):
        for locale in LOCALES:
            for read_failure in (False, True):
                with self.subTest(locale=locale, read_failure=read_failure), ExitStack() as stack:
                    attempted = SyntheticBinaryStream("short")
                    out = io.StringIO() if read_failure else attempted
                    err = attempted if read_failure else io.StringIO()
                    stack.enter_context(patch.object(sys, "argv", ["netscope", "report-status", PRIVATE, "--locale", locale, "--utf8"]))
                    stack.enter_context(redirect_stdout(out))
                    stack.enter_context(redirect_stderr(err))
                    read = stack.enter_context(patch("netscope.local_report_status.status_from_local_report",
                                                     side_effect=OSError(PRIVATE) if read_failure else None,
                                                     return_value={"status": "limited"}))
                    diagnose = stack.enter_context(patch("netscope.smart.diagnose"))
                    summary = stack.enter_context(patch("netscope.cli.build_report"))
                    save = stack.enter_context(patch("netscope.cli.save_report"))
                    with self.assertRaises(SystemExit) as context:
                        cli._run_cli()
                    self.assertEqual(context.exception.code, 1)
                    read.assert_called_once_with(PRIVATE)
                    for fn in (diagnose, summary, save):
                        fn.assert_not_called()
                    self.assertEqual(attempted.buffer.writes, 1)
                    self.assertEqual((attempted.buffer.flushes, attempted.flushes), (0, 0))
                    self.assertNotIn(PRIVATE.encode(), bytes(attempted.buffer.data))
                    if read_failure:
                        self.assertEqual(out.getvalue(), "")
                    else:
                        self.assertEqual(err.getvalue(), "Could not write complete UTF-8 text.\n")

    def test_actual_native_closed_stdout_pipe_utf8_fails_without_traceback(self):
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "ascii"
        with subprocess.Popen(
            [sys.executable, "-m", "netscope", "guide", "--locale", "tg", "--utf8"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env,
        ) as process:
            process.stdout.close()
            error = process.stderr.read()
            self.assertEqual(process.wait(timeout=10), 1)
        self.assertNotIn(b"Traceback", error)
        self.assertNotIn(b"Exception ignored", error)

    @unittest.skipUnless(
        sys.platform.startswith("linux") and Path("/dev/full").is_char_device(),
        "requires the Linux native failing output device",
    )
    def test_actual_native_failed_explicit_utf8_destinations_exit_one(self):
        # /dev/full is a local failing sink; the test itself sets up native
        # output redirection. No user file or remote target is used.
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "ascii"
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / "REPORT.json"
            original = b'{"status":"limited","private":"native-output-fixture"}\n'
            report.write_bytes(original)
            missing = Path(folder) / "missing.json"
            guide = ["guide", "--locale", "tg", "--utf8"]
            status = ["report-status", str(report), "--locale", "tg", "--utf8"]
            read_error = ["report-status", str(missing), "--locale", "tg", "--utf8"]
            for module in MODULES:
                for args, label in ((guide, "guide"), (status, "status")):
                    with self.subTest(module=module, stdout=label):
                        with open("/dev/full", "wb") as sink:
                            result = subprocess.run(
                                [sys.executable, "-B", "-m", module, *args],
                                stdout=sink, stderr=subprocess.PIPE, env=env,
                                check=False, timeout=15,
                            )
                        self.assertEqual(result.returncode, 1, result.stderr)
                        self.assertEqual(result.stderr, b"Could not write complete UTF-8 text.\n")
                        self.assertEqual(report.read_bytes(), original)
                with self.subTest(module=module, stderr="read-error"):
                    with open("/dev/full", "wb") as sink:
                        result = subprocess.run(
                            [sys.executable, "-B", "-m", module, *read_error],
                            stdout=subprocess.PIPE, stderr=sink, env=env,
                            check=False, timeout=15,
                        )
                    self.assertEqual(result.returncode, 1)
                    self.assertEqual(result.stdout, b"")
                with self.subTest(module=module, stdout="guide", stderr="warning"):
                    with open("/dev/full", "wb") as sink:
                        result = subprocess.run(
                            [sys.executable, "-B", "-m", module, *guide],
                            stdout=sink, stderr=sink, env=env, check=False, timeout=15,
                        )
                    self.assertEqual(result.returncode, 1)
            self.assertEqual(report.read_bytes(), original)
            self.assertFalse(missing.exists())
            self.assertEqual(list(Path(folder).iterdir()), [report])

    def test_library_main_does_not_discard_failed_stream_descriptors(self):
        # Even when main reports a native failure to its caller, descriptor
        # cleanup belongs to the actual CLI entry wrapper only.
        out = SyntheticBinaryStream("short")
        err = io.StringIO()
        with patch.object(sys, "argv", ["netscope", "guide", "--locale", "tg", "--utf8"]), \
                redirect_stdout(out), redirect_stderr(err), \
                patch("netscope.cli._native_output_fd", return_value=1), \
                patch("netscope.cli.os.dup2") as discard, \
                patch("builtins.open", side_effect=AssertionError("unexpected file opening")), \
                self.assertRaises(SystemExit) as context:
            cli.main()
        self.assertEqual(context.exception.code, 1)
        discard.assert_not_called()
        self.assertEqual(err.getvalue(), "Could not write complete UTF-8 text.\n")
        self.assertEqual((out.buffer.writes, out.buffer.flushes, out.flushes), (1, 0, 0))

    def test_unusable_stderr_does_not_hide_nonzero_output_failure(self):
        class UnusableStderr(io.StringIO):
            def __init__(self):
                super().__init__()
                self.writes = 0

            def write(self, text):
                self.writes += 1
                raise OSError(PRIVATE)

        out = SyntheticBinaryStream("short")
        err = UnusableStderr()
        with patch.object(sys, "argv", ["netscope", "guide", "--locale", "tg", "--utf8"]), \
                redirect_stdout(out), redirect_stderr(err), self.assertRaises(SystemExit) as context:
            cli._run_cli()
        self.assertEqual(context.exception.code, 1)
        self.assertEqual(out.buffer.writes, 1)
        self.assertEqual((out.buffer.flushes, out.flushes), (0, 0))
        self.assertEqual(err.writes, 1)
        self.assertEqual(err.getvalue(), "")
