"""Actual command for comparing two selected synthetic laboratory records."""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "compare_scenario_lab.py"
EXAMPLE = ROOT / "docs" / "examples" / "scenario-lab-compat-input.json"


class CompatibilityCommand(unittest.TestCase):
    def setUp(self):
        self.example = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        self.guard = tempfile.TemporaryDirectory()
        self.addCleanup(self.guard.cleanup)
        Path(self.guard.name, "sitecustomize.py").write_text(
            'import sys\n'
            'def deny(event,args):\n'
            '    if event.startswith("socket.") or event.startswith("subprocess.") or event=="os.system":\n'
            '        raise RuntimeError("offline guard")\n'
            'sys.addaudithook(deny)\n', encoding="utf-8")

    def invoke(self, value=None, raw=None, args=()):
        if raw is None:
            raw = json.dumps(value, ensure_ascii=True).encode("ascii")
        child = subprocess.run([sys.executable, str(SCRIPT), *args], input=raw,
                               capture_output=True, cwd=self.guard.name,
                               env={"PYTHONPATH": self.guard.name + os.pathsep + str(ROOT),
                                    "PYTHONIOENCODING": "utf-8", "PYTHONHASHSEED": "0"},
                               timeout=20, check=False)
        self.assertEqual(child.stderr, b"")
        self.assertEqual(len(child.stdout.splitlines()), 1)
        self.assertNotIn(b"PRIVATE_MARKER", child.stdout)
        return child.returncode, json.loads(child.stdout)

    def test_two_real_mock_records_compare_equal(self):
        code, result = self.invoke(self.example)
        self.assertEqual((code, result["schema"], result["synthetic"]),
                         (0, "netscope-scenario-lab-compat-v1", True))
        self.assertEqual((result["status"], result["code"], result["changed_count"]),
                         ("comparable", "equal", 0))

    def test_explicit_counterfactual_different_is_not_a_probe(self):
        changed = copy.deepcopy(self.example)
        row = changed["after"]["cases"][0]
        row["observed"]["http_status"] = 403
        row["mismatches"] = ["http_status"]
        row["status"] = "mismatch"
        changed["after"]["status"] = "mismatch"
        changed["after"]["matched_count"] = 0
        code, result = self.invoke(changed)
        self.assertEqual((code, result["status"], result["code"]),
                         (1, "comparable", "different"))
        self.assertEqual(result["cases"][0]["changed_fields"], ["http_status"])

    def test_wrong_corpus_or_tampered_counts_refused(self):
        for kind in ("digest", "count", "marker"):
            with self.subTest(kind=kind):
                altered = copy.deepcopy(self.example)
                if kind == "digest":
                    altered["after"]["input_sha256"] = "0" * 64
                elif kind == "count":
                    altered["after"]["matched_count"] = 0
                else:
                    altered["after"]["cases"][0]["observed"]["gateway"] = "PRIVATE_MARKER"
                code, result = self.invoke(altered)
                self.assertEqual((code, result["status"], result["code"]),
                                 (2, "noncomparable", "invalid_evidence"))
                self.assertNotIn("cases", result)

    def test_malformed_wrapper_is_fixed_invalid(self):
        for raw in (b'{"PRIVATE_MARKER":1}', b'{"corpus":{},"corpus":{},"before":{},"after":{}}', b"\xff"):
            with self.subTest(raw=raw[:3]):
                code, result = self.invoke(raw=raw)
                self.assertEqual((code, result["status"], result["code"]),
                                 (3, "invalid", "invalid_envelope"))


if __name__ == "__main__":
    unittest.main()
