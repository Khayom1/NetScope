"""Test an incomplete local source extraction without starting any diagnostic probes."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest


PROJECT = Path(__file__).resolve().parents[1]
SOURCE = PROJECT/"netscope"
VERIFY_SCRIPT = PROJECT/"scripts"/"verify_source.py"
FIXED_ERROR = "Create-only report files are incomplete. Re-extract the complete NetScope source.\n"
RUN = '''
import sys, socket, subprocess, runpy
from pathlib import Path
def blocked(*a, **kw):
    raise AssertionError("unexpected network/native probe")
def fake_dns(*a, **kw):
    Path("diagnostic.called").touch()
    return [(socket.AF_INET, socket.SOCK_STREAM, 0, "", ("192.0.2.1", 0))]
socket.socket = socket.create_connection = subprocess.run = subprocess.Popen = blocked
socket.getaddrinfo = fake_dns
module = sys.argv.pop(1)
runpy.run_module(module, run_name="__main__", alter_sys=True)
'''


class CreateOnlyOptionalTests(unittest.TestCase):
    def test_source_metadata_preflight_detects_missing_or_empty_create_only_module(self):
        # Unlike an arbitrary partial module, absent/empty required paths
        # fall squarely within the metadata-only completeness contract.
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw).resolve()
            pkg = root / "netscope"
            shutil.copytree(SOURCE, pkg, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            writer = pkg / "report_publication.py"
            def verify():
                return subprocess.run(
                    [sys.executable, "-I", "-B", str(VERIFY_SCRIPT), "--root", str(root)],
                    cwd=root, capture_output=True, encoding="utf-8", timeout=10, check=False,
                )
            complete = verify()
            self.assertEqual(complete.returncode, 0, complete.stderr)
            for variant in ("missing", "empty"):
                with self.subTest(variant=variant):
                    if variant == "missing":
                        writer.unlink()
                    else:
                        writer.write_bytes(b"")
                    result = verify()
                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                    self.assertIn(f"FAIL netscope/report_publication.py: {variant}", result.stdout.splitlines())
                    self.assertNotIn(str(root), result.stdout + result.stderr)
                    target = root / "new-report.json"
                    cli = self.run_cli(root, "netscope", "dns", "fixture.test", "--json", "--output-new", str(target))
                    self.assertEqual((cli.returncode, cli.stdout, cli.stderr), (1, "", FIXED_ERROR))
                    self.assertFalse((root / "diagnostic.called").exists())
                    self.assertFalse(target.exists())
            self.assertIn("OK netscope/report_publication.py", complete.stdout.splitlines())

    def test_absent_and_incomplete_module_preflight(self):
        variants = {
            "missing": None,
            "empty": "",
            "partial": "def preflight_new_destination(path): pass\ndef validate_new_name(path): pass\n",
            "invalid_exports": (
                "def preflight_new_destination(path): pass\n"
                "def validate_new_name(path): pass\n"
                "publish_new_bytes = None\nPublishedButUnconfirmedError = RuntimeError\n"
            ),
        }
        for variant, stub in variants.items():
            with tempfile.TemporaryDirectory() as raw:
                root = Path(raw)
                pkg = root / "netscope"
                shutil.copytree(SOURCE, pkg, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "report_publication.py"))
                if stub is not None:
                    (pkg / "report_publication.py").write_text(stub, encoding="utf-8")
                for module in ("netscope", "netscope.cli"):
                    with self.subTest(module=module, variant=variant):
                        marker = root / "diagnostic.called"
                        target = root / "private name.json"
                        legacy = root / "legacy.json"
                        marker.unlink(missing_ok=True)
                        target.unlink(missing_ok=True)
                        result = self.run_cli(root, module, "dns", "fixture.test", "--json", "--output-new", str(target))
                        self.assertFalse(marker.exists(), "diagnostic dispatched without a complete writer")
                        self.assertFalse(target.exists())
                        self.assertEqual(result.returncode, 1, result.stderr)
                        self.assertEqual(result.stderr, FIXED_ERROR)
                        self.assertEqual(result.stdout, "")
                        for option in ("--help", "--version"):
                            result = self.run_cli(root,module,"dns","--output-new",str(target), option)
                            self.assertEqual((result.returncode,result.stderr), (0,""))
                            self.assertFalse(marker.exists())
                            self.assertFalse(target.exists())
                        legacy.write_bytes(b"prior bytes")
                        result = self.run_cli(root,module,"dns","fixture.test","--json","--output",str(legacy))
                        self.assertEqual(result.returncode,0,result.stderr)
                        self.assertTrue(marker.is_file())
                        self.assertEqual(json.loads(result.stdout)["addresses"],["192.0.2.1"])
                        self.assertEqual(json.loads(legacy.read_bytes()),json.loads(result.stdout))
                        self.assertEqual(result.stderr,f"Saved report: {legacy}\n")

    @staticmethod
    def run_cli(root, module, *args):
        env = dict(os.environ)
        env.pop("PYTHONPATH",None)
        env["PYTHONNOUSERSITE"] = "1"
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        return subprocess.run(
            [sys.executable,"-E","-B","-c",RUN,module,*args], cwd=root, env=env,
            timeout=10, check=False, capture_output=True, encoding="utf-8"
        )
