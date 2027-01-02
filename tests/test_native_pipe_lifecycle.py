"""Offline, two-adapter contracts for native pipe decode and cancellation.

A Windows text-mode pipe reader may fail before it appends to its buffer,
leaving None when the subprocess finishes. Simulate both that legacy shape
and the bytes returned by a binary pipe. No subprocess runs in these tests.
"""
import locale
import subprocess
import unittest
from contextlib import ExitStack
from unittest.mock import patch

from netscope import cli


class PipeLifecycleTests(unittest.TestCase):
    adapters = ((cli.ping_host, "ping command"), (cli.traceroute_host, "route trace command"))

    def invoke(self, fn, system, stdout=b"", stderr=b"", code=0, failure=None,
               encoding="ascii"):
        def completed(args, *, capture_output, text, timeout):
            self.assertTrue(capture_output)
            if failure:
                raise failure
            streams = [stdout, stderr]
            if text:
                # Simulate the Windows reader-thread result rather than running
                # the OS or leaking a synthetic thread traceback to stderr.
                for i, stream in enumerate(streams):
                    if isinstance(stream, bytes):
                        try:
                            streams[i] = stream.decode(encoding).replace("\r\n", "\n").replace("\r", "\n")
                        except UnicodeDecodeError:
                            if system != "Windows":
                                raise
                            streams[i] = None
            return subprocess.CompletedProcess(args, code, *streams)
        with ExitStack() as stack:
            stack.enter_context(patch.object(cli.platform, "system", return_value=system))
            stack.enter_context(patch.object(cli.shutil, "which", return_value="fixture-tool"))
            stack.enter_context(patch.object(locale, "getpreferredencoding", return_value=encoding))
            run = stack.enter_context(patch.object(cli.subprocess, "run", side_effect=completed))
            try:
                return fn("fixture.invalid")
            finally:
                run.assert_called_once()

    def test_undecodable_windows_stdout_is_a_bounded_adapter_failure(self):
        for fn, label in self.adapters:
            with self.subTest(fn=fn.__name__):
                result = self.invoke(fn, "Windows", b"private\xff", b"competing", code=1)
                self.assertEqual(result, {"host": "fixture.invalid", "ok": False,
                                          "error": label + " output could not be decoded"})

    def test_undecodable_second_pipe_is_not_mistaken_for_complete_success_or_blank(self):
        for fn, label in self.adapters:
            for stdout in (b"", b"partial result\n"):
                with self.subTest(fn=fn.__name__, stdout=stdout):
                    result = self.invoke(fn, "Windows", stdout, b"private\xff")
                    self.assertEqual(result, {"host": "fixture.invalid", "ok": False,
                                              "error": label + " output could not be decoded"})

    def test_decode_preserves_locale_newlines_and_nonblank_stream_precedence(self):
        raw = "Один\r\nДва\rТри\n".encode("cp1251")
        for fn, _ in self.adapters:
            for stdout, stderr in ((raw, b"ignored"), (b" \t\r\n", raw)):
                with self.subTest(fn=fn.__name__, fallback=(stderr == raw)):
                    value = self.invoke(fn, "Windows", stdout, stderr, code=2, encoding="cp1251")
                    self.assertFalse(value["ok"])
                    self.assertEqual(value["returncode"], 2)
                    self.assertEqual(value["output"], "Один\nДва\nТри")
                    self.assertNotIn("error", value)

    def test_missing_capture_is_never_a_measurement_or_python_attribute_error(self):
        for fn, label in self.adapters:
            for pair in ((None, ""), ("", None), (None, None)):
                with self.subTest(fn=fn.__name__, pair=pair):
                    result = self.invoke(fn, "Windows", *pair)
                    self.assertEqual(result, {"host": "fixture.invalid", "ok": False,
                                              "error": label + " output could not be decoded"})

    def test_cancel_or_timeout_precedes_any_output_processing(self):
        for fn, _ in self.adapters:
            for system in ("Windows", "Linux", "Darwin"):
                with self.subTest(fn=fn.__name__, system=system):
                    with self.assertRaises(KeyboardInterrupt):
                        self.invoke(fn, system, failure=KeyboardInterrupt())
                    failed = self.invoke(fn, system, failure=subprocess.TimeoutExpired(
                        "fixture", 5, output=b"private partial", stderr=b"private error"))
                    self.assertFalse(failed["ok"])
                    self.assertEqual(set(failed), {"host", "ok", "error"})
                    self.assertIn("timed out", failed["error"])
