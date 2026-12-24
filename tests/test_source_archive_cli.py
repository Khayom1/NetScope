"""Smoke-test the documented source-archive entry points without installation."""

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


MOCKED_WEB_ENTRY = r"""
import http.client
import json
import sys
import threading
from pathlib import Path


def reject_external(event, args):
    if event in ("socket.bind", "socket.connect", "socket.sendto"):
        address = args[1]
        if not isinstance(address, tuple) or address[0] != "127.0.0.1":
            raise AssertionError("unexpected non-loopback connection")
    if event in ("socket.getaddrinfo", "socket.gethostbyname",
                 "socket.gethostbyname_ex", "socket.gethostbyaddr"):
        if args[0] != "127.0.0.1":
            raise AssertionError("unexpected hostname lookup")
    if event.startswith("subprocess.") or event in (
        "os.exec", "os.fork", "os.forkpty", "os.posix_spawn", "os.system"
    ):
        raise AssertionError(f"unexpected external action: {event}")


sys.addaudithook(reject_external)
from netscope import __version__, web
package = Path.cwd().resolve() / "netscope"
assert Path(web.__file__).resolve().parent == package


def reject_diagnosis(*args, **kwargs):
    raise AssertionError("setup checks must not start diagnoses")


web.diagnose = reject_diagnosis


class SetupServer(web.NetScopeServer):
    def serve_forever(self):
        # Run the normal web entry locally on a disposable port and stop
        # after the two onboarding GETs. Never submit a diagnosis.
        thread = threading.Thread(target=super().serve_forever, daemon=True)
        thread.start()
        try:
            for path in ("/api/health", "/"):
                connection = http.client.HTTPConnection(
                    "127.0.0.1", self.server_port, timeout=3
                )
                try:
                    connection.request("GET", path)
                    response = connection.getresponse()
                    body = response.read()
                finally:
                    connection.close()
                assert response.status == 200, (path, response.status, body)
                if path == "/api/health":
                    assert json.loads(body) == {
                        "ok": True, "name": "NetScope", "version": __version__
                    }
                else:
                    assert response.getheader("Content-Type").startswith("text/html")
                    assert body == (package / "static" / "index.html").read_bytes()
                    assert b"<title>NetScope" in body
        finally:
            self.shutdown()
            thread.join(timeout=3)


web.PORT = 0
web.NetScopeServer = SetupServer
web.main()
"""


def extract_source(root):
    archive = root / "NetScope source.zip"
    extracted = root / "Source in Хатлон"
    with zipfile.ZipFile(archive, "w") as output:
        package = REPO / "netscope"
        sources = set(package.rglob("*.py"))
        sources.update(path for path in (package / "static").rglob("*") if path.is_file())
        for source in sorted(sources):
            output.write(source, source.relative_to(REPO))
    with zipfile.ZipFile(archive) as source:
        source.extractall(extracted)
    return extracted


class SourceArchiveCLITests(unittest.TestCase):
    def test_extracted_source_runs_and_saves_report_without_install(self):
        with tempfile.TemporaryDirectory() as folder:
            extracted = extract_source(Path(folder))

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

    def test_extracted_source_serves_local_setup_page_without_install(self):
        with tempfile.TemporaryDirectory() as folder:
            extracted = extract_source(Path(folder))
            env = os.environ.copy()
            env.pop("PYTHONPATH", None)
            env.pop("PYTHONOPTIMIZE", None)
            result = subprocess.run(
                [sys.executable, "-S", "-c", MOCKED_WEB_ENTRY],
                cwd=extracted, env=env, capture_output=True, timeout=15,
                check=False, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Local-only server.", result.stdout)
