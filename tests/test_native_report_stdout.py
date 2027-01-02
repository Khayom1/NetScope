"""Ordinary CLI report stream failures, with the resolver entirely synthetic."""
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from netscope import cli


FIXTURE = r"""
import runpy
import socket
import sys

def reject_external(event, args):
    if event.startswith(("socket.", "subprocess.")) or event in (
        "os.exec", "os.fork", "os.forkpty", "os.posix_spawn", "os.system"
    ):
        raise AssertionError("unexpected native action: " + event)

def lookup(host, *args, **kwargs):
    assert host == "fixture.invalid"
    return [(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "",
             ("192.0.2.42", 0))]

sys.addaudithook(reject_external)
socket.getaddrinfo = lookup
runpy.run_module(sys.argv.pop(1), run_name="__main__", alter_sys=True)
"""


LATE_CONFIRMATION_FIXTURE = r"""
import atexit,builtins,os,runpy,socket,sys,time
module=sys.argv.pop(1);fail=sys.argv.pop(1)=="fail"
target=sys.argv[sys.argv.index("--output")+1]
events=[]
def guard(event,args):
 if event.startswith(("socket.","subprocess.")) or event in ("os.exec","os.fork","os.posix_spawn","os.system"):
  raise AssertionError("native adapter forbidden")
sys.addaudithook(guard)
def lookup(host,*args,**kwargs):
 assert host=="fixture.invalid"
 events.append("dns")
 return [(socket.AF_INET,socket.SOCK_STREAM,socket.IPPROTO_TCP,"",("192.0.2.42",0))]
socket.getaddrinfo=lookup
# Both independent processes must measure the same synthetic DNS duration.
# Preserve the exact saved-byte assertion, including the timing field.
ticks=iter((10.0,10.125))
time.perf_counter=lambda: next(ticks)
real_open=builtins.open
class FileWrapper:
 def __init__(self,fp): self.fp=fp
 def __enter__(self):
  events.append("save_open")
  return self.fp.__enter__()
 def __exit__(self,*a):
  result=self.fp.__exit__(*a)
  assert a[0] is None
  events.append("save_closed")
  if fail:
   # Fixture only: report body already written to the parent pipe.
   # Simulate a native output device failing precisely after a real save.
   with real_open("/dev/full","wb") as full:
    os.dup2(full.fileno(),sys.stdout.fileno())
   events.append("late_output_fault")
  return result
def local_open(path,*a,**kw):
 f=real_open(path,*a,**kw)
 return FileWrapper(f) if os.fspath(path)==target and kw.get("mode")=="w" else f
builtins.open=local_open
atexit.register(lambda: print("EVENTS "+",".join(events),file=sys.stderr))
runpy.run_module(module,run_name="__main__",alter_sys=True)
"""

class NativeReportStdoutTests(unittest.TestCase):
    @unittest.skipUnless(
        sys.platform.startswith("linux") and Path("/dev/full").is_char_device(),
        "requires Linux native failing output sink",
    )
    def test_actual_ordinary_report_stdout_failure_is_controlled(self):
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        env.pop("PYTHONUNBUFFERED", None)
        for module in ("netscope", "netscope.cli"):
            for flags in ([], ["-u"]):
                for mode in ([], ["--json"]):
                    with self.subTest(module=module, flags=flags, mode=mode):
                        args = [sys.executable, "-B", *flags, "-c", FIXTURE, module,
                                "dns", "fixture.invalid", *mode]
                        normal = subprocess.run(args, capture_output=True, env=env,
                                                timeout=10, check=False)
                        self.assertEqual(normal.returncode, 0, normal.stderr)
                        self.assertEqual(normal.stderr, b"")
                        if mode:
                            self.assertEqual(json.loads(normal.stdout)["addresses"], ["192.0.2.42"])
                        else:
                            self.assertIn(b"192.0.2.42", normal.stdout)
                        with open("/dev/full", "wb") as sink:
                            failure = subprocess.run(args, stdout=sink, stderr=subprocess.PIPE,
                                                     env=env, timeout=10, check=False)
                        self.assertEqual(failure.returncode, 1, failure.stderr)
                        self.assertEqual(failure.stderr, b"Could not write complete report output.\n")
                        with open("/dev/full", "wb") as sink:
                            both = subprocess.run(args, stdout=sink, stderr=sink, env=env,
                                                  timeout=10, check=False)
                        self.assertEqual(both.returncode, 1)

    @unittest.skipUnless(
        sys.platform.startswith("linux") and Path("/dev/full").is_char_device(),
        "requires Linux native failing output sink",
    )
    def test_late_readable_confirmation_failure_preserves_completed_save(self):
        with tempfile.TemporaryDirectory() as folder:
            for module in ("netscope", "netscope.cli"):
                for fmt in ("json", "text", "markdown"):
                    with self.subTest(module=module, save_format=fmt):
                        report = Path(folder) / "selected report"
                        control = None
                        for mode in ("normal", "fail"):
                            report.write_bytes(b"previous synthetic report")
                            result = subprocess.run(
                                [sys.executable, "-B", "-u", "-S", "-c",
                                 LATE_CONFIRMATION_FIXTURE, module, mode, "dns",
                                 "fixture.invalid", "--output", str(report),
                                 "--save-format", fmt],
                                capture_output=True, timeout=10, check=False,
                            )
                            self.assertIn(b"192.0.2.42", result.stdout)
                            self.assertIn(b"192.0.2.42", report.read_bytes())
                            if mode == "normal":
                                self.assertEqual(result.returncode, 0, result.stderr)
                                self.assertIn(b"Saved report:", result.stdout)
                                self.assertEqual(result.stderr,
                                                 b"EVENTS dns,save_open,save_closed\n")
                                control = report.read_bytes()
                            else:
                                self.assertEqual(result.returncode, 1, result.stderr)
                                self.assertNotIn(b"Saved report:", result.stdout)
                                self.assertEqual(report.read_bytes(), control)
                                self.assertEqual(
                                    result.stderr,
                                    b"Could not write complete report output.\n"
                                    b"EVENTS dns,save_open,save_closed,late_output_fault\n",
                                )

    def test_custom_stdout_failure_is_not_redirected_or_hidden(self):
        class FailingOutput(io.StringIO):
            def write(self, value):
                raise OSError("synthetic custom stream failure")

        for as_json in (False, True):
            with self.subTest(json=as_json), redirect_stdout(FailingOutput()), \
                    patch("netscope.cli.os.dup2") as dup2, \
                    self.assertRaisesRegex(OSError, "synthetic custom stream failure"):
                cli.print_result({"host": "fixture.invalid"}, as_json)
            dup2.assert_not_called()
