"""Actual offline CLI safeguards for a late-created output and failed stderr."""
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest.mock import patch

from netscope import cli

ROOT = Path(__file__).resolve().parents[1]
MODULES = ("netscope", "netscope.cli")
NOTE = "Status only; not a full diagnostic report or a security assessment."
CREATED = b"newly appeared independent evidence\n"
OLD = b"previous report fixture\n"
CHANGED = b"Could not save report: Report destination changed before it could be saved.\n"
GUARD = r"""
import contextlib, itertools, os, runpy, socket, subprocess, sys, time
from pathlib import Path
from types import SimpleNamespace
import urllib.request

selected = os.environ["NS_SELECTED"]
marker = Path(os.environ["NS_EVENTS"])
appear = os.environ["NS_APPEAR"] == "1"
bad = os.environ["NS_BAD"] == "1"
def event(value):
    with marker.open("a", encoding="ascii") as out:
        out.write(value + "\n")
def audit(event, args):
    if event.startswith(("socket.", "subprocess.")) or event in (
        "os.exec", "os.fork", "os.forkpty", "os.posix_spawn", "os.system"
    ):
        raise AssertionError("unexpected native/network operation")
sys.addaudithook(audit)
# Record uncontrolled interpreter exceptions even when stderr is unavailable.
sys.excepthook = lambda typ, value, tb: event("unhandled:" + typ.__name__)
def lookup(*args, **kwargs):
    event("dns")
    if os.environ["NS_INTERRUPT"] == "1":
        raise KeyboardInterrupt()
    addr = "synthetic\udcff" if bad else "192.0.2.42"
    return [(socket.AF_INET, socket.SOCK_STREAM, 0, "", (addr, 0))]
def connect(*args, **kwargs):
    event("tcp")
    return contextlib.nullcontext()
def https(request, **kwargs):
    assert request.get_method() == "HEAD"
    event("https")
    return contextlib.nullcontext(SimpleNamespace(status=200))
def ping(*args, **kwargs):
    event("ping")
    return SimpleNamespace(returncode=0,
                           stdout="3 packets transmitted, 3 received, 0% packet loss",
                           stderr="")
socket.getaddrinfo = lookup
socket.create_connection = connect
urllib.request.urlopen = https
subprocess.run = ping
ticks = itertools.count()
time.perf_counter = lambda: next(ticks) / 8.0

def is_selected(path):
    return not isinstance(path, int) and os.path.abspath(os.fsdecode(path)) == selected
real_lstat = os.lstat
def inspect(path, *args, **kwargs):
    if is_selected(path):
        event("inspect")
    return real_lstat(path, *args, **kwargs)
real_open = os.open
def open_selected(path, flags, mode=0o777, **kwargs):
    if is_selected(path):
        event("open")
        if appear:
            # Synthetic race: create an unrelated regular file *after* the
            # observed absence and immediately before the selected os.open.
            Path(selected).write_bytes(b"newly appeared independent evidence\n")
            os.chmod(selected, 0o640)
            event("appeared")
    return real_open(path, flags, mode, **kwargs)
os.lstat = inspect
os.open = open_selected
runpy.run_module(sys.argv.pop(1), run_name="__main__", alter_sys=True)
"""


class CLIReportSinkAndCreationTests(unittest.TestCase):
    def invoke(self, module, directory, output, flags, *, appear=False,
               bad=False, interrupt=False, unbuffered=False, stdout=subprocess.PIPE,
               stderr=subprocess.PIPE):
        marker = directory / "events"
        marker.unlink(missing_ok=True)
        env = {**os.environ, "PYTHONPATH": str(ROOT), "PYTHONIOENCODING": "utf-8",
               "NS_SELECTED": str(output), "NS_EVENTS": str(marker),
               "NS_APPEAR": str(int(appear)), "NS_BAD": str(int(bad)),
               "NS_INTERRUPT": str(int(interrupt))}
        env.pop("PYTHONUNBUFFERED", None)
        result = subprocess.run(
            [sys.executable, "-B", *(["-u"] if unbuffered else []),
             "-c", GUARD, module, *flags],
            cwd=directory, env=env, stdout=stdout, stderr=stderr, timeout=15,
        )
        events = marker.read_text().splitlines() if marker.exists() else []
        self.assertFalse(any(event.startswith("unhandled:") for event in events), events)
        return result, events

    def test_absent_destination_that_appears_before_open_is_not_overwritten(self):
        # Actual argparse + both entry forms and the real guarded write opener.
        for module in MODULES:
            for fmt in ("json", "text", "markdown"):
                with self.subTest(module=module, fmt=fmt), tempfile.TemporaryDirectory() as temp:
                    folder = Path(temp)
                    output = folder / "new-report Ҳолат-中文"
                    flags = ["dns", "fixture.invalid", "--json", "--output", str(output),
                             "--save-format", fmt]
                    result, events = self.invoke(module, folder, output, flags, appear=True)
                    self.assertEqual(result.returncode, 1)
                    self.assertEqual(result.stderr, CHANGED)
                    self.assertTrue(json.loads(result.stdout)["ok"])
                    self.assertEqual(events, ["dns", "inspect", "open", "appeared"])
                    self.assertEqual(output.read_bytes(), CREATED)
                    if os.name == "posix":
                        self.assertEqual(output.stat().st_mode & 0o777, 0o640)

                    # Same user operation on a genuinely unused name remains valid.
                    ordinary = folder / "unused-report Ҳолат-中文"
                    flags[flags.index(str(output))] = str(ordinary)
                    control, events = self.invoke(module, folder, ordinary, flags)
                    self.assertEqual(control.returncode, 0, control.stderr)
                    self.assertEqual(events, ["dns", "inspect", "open"])
                    self.assertIn(b"192.0.2.42", ordinary.read_bytes())
                    self.assertIn(b"Saved report:", control.stderr)
                    if os.name == "posix":
                        self.assertEqual(ordinary.stat().st_mode & 0o077, 0)

    @unittest.skipUnless(sys.platform.startswith("linux")
                         and Path("/dev/full").is_char_device(),
                         "requires Linux native failing output sink")
    def test_native_stderr_failure_never_retries_or_changes_report_evidence(self):
        for module in MODULES:
            for unbuffered in (False, True):
                for kind in ("saved-json", "save-error", "encoding-error", "status-only"):
                    with self.subTest(module=module, unbuffered=unbuffered, kind=kind), \
                            tempfile.TemporaryDirectory() as temp:
                        folder = Path(temp)
                        output = folder / "selected.json"
                        output.write_bytes(OLD)
                        if kind == "save-error":
                            target = folder / "directory"
                            target.mkdir()
                        else:
                            target = output
                        flags = (["diagnose", "fixture.invalid", "--lang", "en", "--status-only"]
                                 if kind == "status-only" else ["dns", "fixture.invalid"])
                        flags += ["--json", "--output", str(target)]
                        with open("/dev/full", "wb") as sink:
                            result, events = self.invoke(
                                module, folder, target, flags, bad=kind == "encoding-error",
                                unbuffered=unbuffered, stderr=sink)
                        self.assertEqual(result.returncode, 1)
                        body = json.loads(result.stdout)
                        if kind == "saved-json":
                            self.assertEqual(json.loads(output.read_bytes()), body)
                            self.assertEqual(events, ["dns", "inspect", "open"])
                        elif kind == "status-only":
                            self.assertEqual(body, {"status": "healthy", "note": NOTE})
                            self.assertEqual(json.loads(output.read_bytes()), body)
                            self.assertEqual(events, ["dns", "tcp", "https", "ping",
                                                      "inspect", "open"])
                        elif kind == "encoding-error":
                            self.assertEqual(body["addresses"], ["synthetic\udcff"])
                            self.assertEqual(output.read_bytes(), OLD)
                            self.assertEqual(events, ["dns"])
                        else:
                            self.assertTrue(body["ok"])
                            self.assertTrue(target.is_dir())
                            self.assertEqual(output.read_bytes(), OLD)
                            self.assertEqual(events, ["dns", "inspect"])

    @unittest.skipUnless(os.name == "posix", "requires POSIX pipe semantics")
    def test_closed_stderr_pipe_preserves_completed_json_save(self):
        for module in MODULES:
            with self.subTest(module=module), tempfile.TemporaryDirectory() as temp:
                folder = Path(temp)
                selected = folder / "result.json"
                rfd, wfd = os.pipe()
                os.close(rfd)
                try:
                    result, events = self.invoke(
                        module, folder, selected,
                        ["dns", "fixture.invalid", "--json", "--output", str(selected)],
                        stderr=wfd)
                finally:
                    os.close(wfd)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(json.loads(result.stdout), json.loads(selected.read_bytes()))
                self.assertEqual(events, ["dns", "inspect", "open"])

    @unittest.skipUnless(sys.platform.startswith("linux")
                         and Path("/dev/full").is_char_device(),
                         "requires Linux native failing output sink")
    def test_both_sinks_fail_before_or_after_save_based_on_actual_buffering(self):
        for module in MODULES:
            for unbuffered in (False, True):
                with self.subTest(module=module, unbuffered=unbuffered), \
                        tempfile.TemporaryDirectory() as temp:
                    folder = Path(temp)
                    selected = folder / "result.json"
                    selected.write_bytes(OLD)
                    with open("/dev/full", "wb") as sink:
                        result, events = self.invoke(
                            module, folder, selected,
                            ["dns", "fixture.invalid", "--json", "--output", str(selected)],
                            stdout=sink, stderr=sink, unbuffered=unbuffered)
                    self.assertEqual(result.returncode, 1)
                    if unbuffered:
                        self.assertEqual(selected.read_bytes(), OLD)
                        self.assertEqual(events, ["dns"])
                    else:
                        self.assertTrue(json.loads(selected.read_bytes())["ok"])
                        self.assertEqual(events, ["dns", "inspect", "open"])

    @unittest.skipUnless(sys.platform.startswith("linux")
                         and Path("/dev/full").is_char_device(),
                         "requires Linux native failing output sink")
    def test_cancellation_keeps_exit_130_even_if_native_warning_fails(self):
        for module in MODULES:
            for unbuffered in (False, True):
                with self.subTest(module=module, unbuffered=unbuffered), \
                        tempfile.TemporaryDirectory() as temp:
                    folder = Path(temp)
                    selected = folder / "result.json"
                    selected.write_bytes(OLD)
                    flags = ["dns", "fixture.invalid", "--json", "--output", str(selected)]
                    control, events = self.invoke(
                        module, folder, selected, flags, interrupt=True, unbuffered=unbuffered)
                    self.assertEqual(control.returncode, 130)
                    self.assertEqual(control.stdout, b"")
                    self.assertEqual(control.stderr, b"NetScope interrupted.\n")
                    self.assertEqual(events, ["dns"])
                    with open("/dev/full", "wb") as sink:
                        result, events = self.invoke(
                            module, folder, selected, flags, interrupt=True,
                            unbuffered=unbuffered, stderr=sink)
                    self.assertEqual(result.returncode, 130)
                    self.assertEqual(result.stdout, b"")
                    self.assertEqual(events, ["dns"])
                    self.assertEqual(selected.read_bytes(), OLD)

    def test_library_custom_stderr_error_is_not_hidden_or_redirected(self):
        class FailingStderr(io.StringIO):
            def write(self, text):
                raise OSError("custom stderr fixture")

        with (
            tempfile.TemporaryDirectory() as temp,
            redirect_stdout(io.StringIO()) as out,
            redirect_stderr(FailingStderr()),
            patch("netscope.cli.dns_lookup", return_value={"ok": True}) as probe,
            patch("netscope.cli.os.dup2") as dup2,
        ):
            selected = Path(temp) / "report.json"
            with (
                patch.object(sys, "argv", ["netscope", "dns", "fixture.invalid",
                                           "--json", "--output", str(selected)]),
                self.assertRaisesRegex(OSError, "custom stderr fixture"),
            ):
                cli.main()
            probe.assert_called_once()
            dup2.assert_not_called()
            self.assertEqual(json.loads(out.getvalue()), json.loads(selected.read_bytes()))

    def test_library_custom_stderr_is_not_newly_flushed(self):
        class CallerOwnedStderr(io.StringIO):
            def flush(self):
                raise AssertionError("CLI must not flush an injected stderr")

        with (
            tempfile.TemporaryDirectory() as temp,
            redirect_stdout(io.StringIO()) as out,
            redirect_stderr(CallerOwnedStderr()) as err,
            patch("netscope.cli.dns_lookup", return_value={"ok": True}) as probe,
        ):
            selected = Path(temp) / "report.json"
            with patch.object(sys, "argv", ["netscope", "dns", "fixture.invalid",
                                             "--json", "--output", str(selected)]):
                cli.main()
            probe.assert_called_once()
            self.assertIn("Saved report:", err.getvalue())
            self.assertEqual(json.loads(out.getvalue()), json.loads(selected.read_bytes()))
