"""Smoke-test the documented source-archive CLI without installing a package."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
MOCKED_ENTRY = r"""
import runpy
import socket
import sys
from pathlib import Path

def reject_external(event, args):
    if event.startswith(("socket.", "subprocess.")) or event in (
        "os.exec", "os.fork", "os.forkpty", "os.posix_spawn", "os.system"
    ):
        raise AssertionError(f"unexpected external action: {event}")

def mocked_lookup(host, *args, **kwargs):
    if host != "fixture.test":
        raise AssertionError("unexpected diagnostic target")
    return [(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "",
             ("192.0.2.55", 0))]

sys.addaudithook(reject_external)
socket.getaddrinfo = mocked_lookup
import netscope
if Path(netscope.__file__).resolve().parent != Path.cwd().resolve() / "netscope":
    raise AssertionError("CLI must be loaded from the extracted source")
runpy.run_module(sys.argv.pop(1), run_name="__main__", alter_sys=True)
"""


class SourceArchiveCLITests(unittest.TestCase):
    def test_extracted_source_runs_and_saves_report_without_install(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            archive = root / "NetScope source.zip"
            extracted = root / "Source in Хатлон"
            with zipfile.ZipFile(archive, "w") as output:
                for source in sorted((REPO / "netscope").rglob("*.py")):
                    output.write(source, source.relative_to(REPO))
            with zipfile.ZipFile(archive) as source:
                source.extractall(extracted)

            env = os.environ.copy()
            env.pop("PYTHONPATH", None)
            env["PYTHONIOENCODING"] = "utf-8"
            for index, module in enumerate(("netscope", "netscope.cli")):
                with self.subTest(module=module):
                    filename = f"Санҷиш report {index}.json"
                    report = extracted / filename
                    result = subprocess.run(
                        [sys.executable, "-S", "-c", MOCKED_ENTRY, module, "dns",
                         "fixture.test", "--json", "--output", filename],
                        cwd=extracted, env=env, capture_output=True, timeout=15, check=False,
                    )
                    stderr = result.stderr.decode("utf-8")
                    self.assertEqual(result.returncode, 0, stderr)
                    self.assertEqual(stderr.splitlines(), [f"Saved report: {filename}"])
                    data = json.loads(result.stdout)
                    self.assertTrue(data["ok"])
                    self.assertEqual(data["addresses"], ["192.0.2.55"])
                    report_bytes = report.read_bytes()
                    self.assertEqual(json.loads(report_bytes), data)
                    self.assertNotIn(b"\r\n", report_bytes)
