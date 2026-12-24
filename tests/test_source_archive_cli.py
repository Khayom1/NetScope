"""Smoke-test the documented source-archive entry points without installation."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


from netscope.local_guide import local_report_guide
from netscope.status_locale import localized_report_error, localized_status_text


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


OFFLINE_REPORT_ENTRY = r"""
import runpy
import sys
from pathlib import Path

def reject_external(event, args):
    if event.startswith(("socket.", "subprocess.")) or event in (
        "os.exec", "os.fork", "os.forkpty", "os.posix_spawn", "os.system"
    ):
        raise AssertionError(f"unexpected external action: {event}")

sys.addaudithook(reject_external)
import netscope
if Path(netscope.__file__).resolve().parent != Path.cwd().resolve() / "netscope":
    raise AssertionError("CLI must be loaded from the chosen local source")
runpy.run_module(sys.argv.pop(1), run_name="__main__", alter_sys=True)
"""


# These are actual child streams redirected to local temporary files. Check
# their encoding before the normal entry point, not just the environment flag.
ASCII_OFFLINE_REPORT_ENTRY = r"""
import sys

if sys.stdout.encoding != "ascii" or sys.stderr.encoding != "ascii":
    raise AssertionError("test requires ASCII stdout and stderr")
""" + OFFLINE_REPORT_ENTRY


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

    def test_extracted_source_has_all_offline_guide_and_saved_status_text(self):
        """Exercise actual package entry modules, independent of site packages."""
        with tempfile.TemporaryDirectory() as folder:
            extracted = extract_source(Path(folder))
            # The only input is an ordinary local synthetic saved report,
            # not a diagnostic target or previously collected user data.
            report = extracted / "Ҳолат laporan.json"
            original = '{"status":"limited","private":"fixture-not-for-sharing"}\n'.encode("utf-8")
            report.write_bytes(original)
            initial_files = sorted(
                path.relative_to(extracted) for path in extracted.rglob("*") if path.is_file()
            )
            env = os.environ.copy()
            env.pop("PYTHONPATH", None)
            env["PYTHONIOENCODING"] = "utf-8"
            env["PYTHONUTF8"] = "1"
            env["PYTHONDONTWRITEBYTECODE"] = "1"
            locales = ("en", "tg", "ru", "uz", "tr", "es", "fr", "de", "pt", "it", "id", "az")
            commands = [
                [], ["--help"], ["--version"], ["guide", "--help"], ["report-status", "--help"],
                ["report-status", str(report)],
                *[["guide", "--locale", locale] for locale in locales],
                *[["report-status", str(report), "--locale", locale] for locale in locales],
            ]

            def run(directory, module, flags):
                result = subprocess.run(
                    [sys.executable, "-B", "-S", "-c", OFFLINE_REPORT_ENTRY, module, *flags],
                    cwd=directory, env=env, capture_output=True, timeout=15, check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8"))
                self.assertEqual(result.stderr, b"")
                self.assertNotIn(b"fixture-not-for-sharing", result.stdout)
                return result.stdout

            # Compare to the actual long entry point in the current source,
            # not to an installed package accidentally leaked via PYTHONPATH.
            expected = {}
            for flags in commands:
                expected[tuple(flags)] = run(REPO, "netscope.cli", flags)
                for module in ("netscope", "netscope.cli"):
                    with self.subTest(module=module, flags=flags):
                        self.assertEqual(
                            run(extracted, module, flags), expected[tuple(flags)]
                        )

            self.assertEqual(expected[()], expected[("--help",)])
            canonical = json.loads(expected[("report-status", str(report))])
            self.assertEqual(canonical, {
                "status": "limited",
                "note": "Status only; not a full diagnostic report or a security assessment.",
            })
            for locale in locales:
                guide = expected[("guide", "--locale", locale)].decode("utf-8")
                self.assertIn(f'python -m netscope report-status "REPORT.json" --locale {locale}', guide)
                text = expected[("report-status", str(report), "--locale", locale)].decode("utf-8")
                self.assertEqual(len(text.splitlines()), 2)
                self.assertIn(": limited (", text.splitlines()[0])
            self.assertEqual(report.read_bytes(), original)
            self.assertEqual(
                sorted(path.relative_to(extracted) for path in extracted.rglob("*") if path.is_file()),
                initial_files,
            )

    def test_ascii_redirected_offline_archive_output(self):
        """Keep default output safe even when a reader cannot encode Unicode."""
        # On baseline revisions, only the default contract is tested. The
        # explicit opt-in gate requires the newer flag and must fail if absent;
        # it is never inferred from help or silently skipped when requested.
        mode = os.environ.get("NETSCOPE_SOURCE_ARCHIVE_EXPECT_UTF8", "0")
        self.assertIn(mode, ("0", "1"))
        expect_utf8 = mode == "1"
        locales = ("en", "tg", "ru", "uz", "tr", "es", "fr", "de", "pt", "it", "id", "az")
        marker = b"private-ascii-fixture"
        canonical = {
            "status": "limited",
            "note": "Status only; not a full diagnostic report or a security assessment.",
        }
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            extracted = extract_source(root)
            report = extracted / "private-ascii-fixture Хатлон report.json"
            missing = extracted / "private-ascii-fixture missing.json"
            original = b'{"status":"limited","private":"private-ascii-fixture"}\n'
            report.write_bytes(original)
            initial_files = sorted(
                path.relative_to(extracted) for path in extracted.rglob("*") if path.is_file()
            )
            env = os.environ.copy()
            env.pop("PYTHONPATH", None)
            env.pop("PYTHONOPTIMIZE", None)
            env.update({
                "LC_ALL": "C",
                "LANG": "C",
                "PYTHONCOERCECLOCALE": "0",
                "PYTHONUTF8": "0",
                "PYTHONIOENCODING": "ascii",
                "PYTHONDONTWRITEBYTECODE": "1",
            })

            def run(directory, module, flags):
                # Redirect both streams to files as users may do when
                # preparing a local handoff. These are disposable test files.
                with tempfile.TemporaryFile(dir=root) as stdout, tempfile.TemporaryFile(dir=root) as stderr:
                    result = subprocess.run(
                        [sys.executable, "-B", "-S", "-c", ASCII_OFFLINE_REPORT_ENTRY,
                         module, *flags],
                        cwd=directory, env=env, stdout=stdout, stderr=stderr,
                        timeout=15, check=False,
                    )
                    stdout.seek(0)
                    stderr.seek(0)
                    output, error = stdout.read(), stderr.read()
                self.assertNotIn(marker, output)
                self.assertNotIn(marker, error)
                return result.returncode, output, error

            def encoded(text, utf8=False):
                # The default text stream uses its native newline convention;
                # explicit binary UTF-8 output promises literal LF.
                if utf8:
                    return (text + "\n").encode("utf-8")
                return (text + "\n").replace("\n", os.linesep).encode("ascii", "backslashreplace")

            cases = [
                (["report-status", str(report)],
                 (0, encoded(json.dumps(canonical, indent=2)), b""))
            ]
            for locale in locales:
                guidance = local_report_guide(locale)
                status = localized_status_text("limited", locale)
                error = localized_report_error(locale)
                for utf8 in ((False, True) if expect_utf8 else (False,)):
                    option = ["--utf8"] if utf8 else []
                    cases.extend([
                        (["guide", "--locale", locale, *option],
                         (0, encoded(guidance, utf8), b"")),
                        (["report-status", str(report), "--locale", locale, *option],
                         (0, encoded(status, utf8), b"")),
                        (["report-status", str(missing), "--locale", locale, *option],
                         (1, b"", encoded(error, utf8))),
                    ])
            # Confirm the restriction is consequential: the Tajik text must
            # escape non-ASCII characters instead of losing/replacing them.
            self.assertIn(b"\\u", encoded(local_report_guide("tg")))
            self.assertNotEqual(encoded(local_report_guide("tg")), encoded(local_report_guide("tg"), True))
            for directory in (REPO, extracted):
                for module in ("netscope", "netscope.cli"):
                    for flags, expected in cases:
                        with self.subTest(source=directory == REPO, module=module, flags=flags):
                            self.assertEqual(run(directory, module, flags), expected)
                    if expect_utf8:
                        # The new option is intentionally not a new JSON mode.
                        with self.subTest(source=directory == REPO, module=module):
                            code, out, err = run(
                                directory, module, ["report-status", str(report), "--utf8"]
                            )
                            self.assertEqual(code, 2)
                            self.assertEqual(out, b"")
                            self.assertIn(b"locale", err)

            self.assertEqual(report.read_bytes(), original)
            self.assertFalse(missing.exists())
            self.assertEqual(
                sorted(path.relative_to(extracted) for path in extracted.rglob("*") if path.is_file()),
                initial_files,
            )
