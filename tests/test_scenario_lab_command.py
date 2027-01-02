"""Actual stdin command boundary for the synthetic-only scenario laboratory."""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "replay_scenario_lab.py"
SPEC = spec_from_file_location("scenario_lab_command", SCRIPT)
COMMAND = module_from_spec(SPEC)
SPEC.loader.exec_module(COMMAND)
CASE = {
    "platform": "linux", "dns": "ipv4", "tcp": "open", "https": "http200",
    "ping": "success", "expect": {"smart_status": "healthy", "http_status": 200,
                                      "gateway": "unavailable"},
}
DOCUMENT = {"schema": "netscope-scenario-lab-v1", "cases": [CASE]}


class ScenarioLabCommand(unittest.TestCase):
    def setUp(self):
        self.wire = json.dumps(DOCUMENT).encode()
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        # Child may perform synthetic monkeypatch calls but any real OS
        # socket or diagnostic subprocess is denied by the interpreter audit.
        (Path(self.temp.name) / "sitecustomize.py").write_text(
            'import sys\n'
            'def deny(event,args):\n'
            '    if event.startswith("socket.") or event.startswith("subprocess.") or event=="os.system":\n'
            '        raise RuntimeError("offline guard")\n'
            'sys.addaudithook(deny)\n', encoding="utf-8")

    def invoke(self, payload, *args):
        result = subprocess.run([sys.executable, str(SCRIPT), *args],
                                input=payload, capture_output=True, cwd=self.temp.name,
                                env={"PYTHONPATH": self.temp.name + os.pathsep + str(ROOT),
                                     "PYTHONIOENCODING": "utf-8", "PYTHONHASHSEED": "0"},
                                timeout=20, check=False)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(len(result.stdout.splitlines()), 1)
        return result.returncode, json.loads(result.stdout)

    def test_actual_command_reproducible_and_explicitly_synthetic(self):
        a = self.invoke(self.wire)
        b = self.invoke(json.dumps(DOCUMENT, indent=2).encode())
        self.assertEqual(a, b)
        code, report = a
        self.assertEqual(code, 0)
        self.assertEqual((report["synthetic"], report["matched_count"]), (True, 1))
        self.assertEqual(report["cases"][0]["observed"]["http_status"], 200)
        self.assertEqual(report["cases"][0]["observed"]["gateway"], "unavailable")
        self.assertEqual(report["cases"][0]["trace"], ["dns", "tcp", "https", "ping"])

    def test_wrong_expectation_is_mismatch_not_probe_failure(self):
        data = json.loads(self.wire)
        data["cases"][0]["expect"]["http_status"] = 504
        code, report = self.invoke(json.dumps(data).encode())
        self.assertEqual(code, 1)
        self.assertEqual(report["matched_count"], 0)
        self.assertEqual(report["cases"][0]["mismatches"], ["http_status"])
        self.assertEqual(report["cases"][0]["observed"]["http_status"], 200)

    def test_invalid_args_and_wire_do_not_echo_text(self):
        for payload, args in ((b'{"PRIVATE_MARKER":1}', ()), (self.wire, ("PRIVATE_FILENAME",)),
                              (b'\xff', ())):
            with self.subTest(args=args):
                self.assertEqual(self.invoke(payload, *args),
                                 (3, {"status": "invalid", "code": "invalid_scenario_input"}))

    def test_short_write_and_injected_overread(self):
        class Short(io.StringIO):
            def write(self, text):
                super().write(text[:1])
                return 1
        class Overread(io.BytesIO):
            def read(self, n=-1):
                return b"x" * (n + 1)
        sink = Short()
        self.assertEqual(COMMAND.run(self.wire_stream(), sink), 3)
        self.assertEqual(len(sink.getvalue()), 1)
        out = io.StringIO()
        self.assertEqual(COMMAND.run(Overread(), out), 3)
        self.assertEqual(json.loads(out.getvalue())["code"], "invalid_scenario_input")

    def wire_stream(self):
        return io.BytesIO(self.wire)


if __name__ == "__main__":
    unittest.main()
