"""Smoke-test the documented source-archive entry points without installation."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


from netscope import __version__
from netscope.local_guide import GUIDE_LOCALES, local_report_guide
from netscope.status_locale import STATUS_TEXT_LOCALES, localized_report_error, localized_status_text


ARCHIVE_LOCALES = ("en", "tg", "ru", "uz", "tr", "es", "fr", "de", "pt",
                   "it", "id", "az", "zh", "hi", "ja")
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
missing_page = sys.argv[1:] == ["missing-page"]


def reject_diagnosis(*args, **kwargs):
    raise AssertionError("setup checks must not start diagnoses")


web.diagnose = reject_diagnosis


class SetupServer(web.NetScopeServer):
    def serve_forever(self):
        # Run the normal web entry locally on a disposable port and stop
        # after the health and page GETs. Never submit a diagnosis.
        thread = threading.Thread(target=super().serve_forever, daemon=True)
        thread.start()
        try:
            for path in ("/api/health", "/", "/index.html"):
                connection = http.client.HTTPConnection(
                    "127.0.0.1", self.server_port, timeout=3
                )
                try:
                    connection.request("GET", path)
                    response = connection.getresponse()
                    body = response.read()
                finally:
                    connection.close()
                if path == "/api/health":
                    assert response.status == 200
                    assert json.loads(body) == {
                        "ok": True, "name": "NetScope", "version": __version__
                    }
                elif missing_page:
                    assert response.status == 500, (path, response.status)
                    assert response.getheader("Content-Type").startswith("application/json")
                    assert json.loads(body) == {
                        "ok": False, "error": "Web interface files are missing"
                    }
                else:
                    assert response.status == 200, (path, response.status)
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


# Loaded only by the actual -m subprocesses in the selected-source
# portability fixture. Confirm what package/entry was loaded without
# importing it in the guard. The unrelated report directory is synthetic.
EXTERNAL_REPORT_GUARD = r"""
import atexit
import os
import sys

def normalized(value):
    return os.path.normcase(os.path.abspath(os.fsdecode(value)))

source = normalized(os.environ["NS_FIXTURE_SOURCE"])
folder = normalized(os.environ["NS_FIXTURE_REPORT_FOLDER"])
selected = normalized(os.environ["NS_FIXTURE_SELECTED"])
expected_reads = int(os.environ["NS_FIXTURE_READS"])
module_name = os.environ["NS_FIXTURE_MODULE"]
reads = 0

def in_report_folder(value):
    if not isinstance(value, (str, bytes, os.PathLike)):
        return False
    try:
        return os.path.commonpath([folder, normalized(value)]) == folder
    except ValueError:
        return False

def audit(event, args):
    global reads
    if event.startswith(("socket.", "subprocess.")) or event in (
        "os.exec", "os.fork", "os.forkpty", "os.posix_spawn", "os.system"
    ):
        raise AssertionError(f"unexpected external action: {event}")
    if event in ("os.listdir", "os.scandir") and in_report_folder(args[0]):
        raise AssertionError("unrelated report directory must not be enumerated")
    if event == "open" and in_report_folder(args[0]):
        if normalized(args[0]) != selected or not expected_reads:
            raise AssertionError("unexpected local report read")
        flags = args[2]
        if flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND):
            raise AssertionError("selected report must not be written")
        reads += 1

def verify_at_exit():
    package = sys.modules.get("netscope")
    entry = sys.modules.get("__main__")
    expected_entry = "__main__.py" if module_name == "netscope" else "cli.py"
    if (package is None or normalized(package.__file__) !=
            normalized(os.path.join(source, "netscope", "__init__.py"))):
        raise AssertionError("CLI did not load the selected local package")
    if (entry is None or normalized(entry.__file__) !=
            normalized(os.path.join(source, "netscope", expected_entry))):
        raise AssertionError("CLI did not use the selected module entry")
    if reads != expected_reads:
        raise AssertionError(f"expected {expected_reads} selected report opens, got {reads}")
    # Explicit test-only evidence that sitecustomize and the exit audit ran.
    sys.stderr.write("external report fixture: audit verified\n")

sys.addaudithook(audit)
atexit.register(verify_at_exit)
"""


EXTERNAL_REPORT_AUDIT = ("external report fixture: audit verified" + os.linesep).encode()


def external_report_env(guard, directory, folder, selected, reads, module):
    env = os.environ.copy()
    # This PYTHONPATH is a test-only audit guard, never a NetScope install
    # method nor a global path change. The actual package must come from cwd.
    for name in ("PYTHONOPTIMIZE", "PYTHONSAFEPATH", "PYTHONHOME"):
        env.pop(name, None)
    env.update({
        "PYTHONPATH": str(guard),
        "PYTHONNOUSERSITE": "1",
        "PYTHONUTF8": "1",
        "PYTHONIOENCODING": "utf-8",
        "PYTHONDONTWRITEBYTECODE": "1",
        "NS_FIXTURE_SOURCE": str(directory),
        "NS_FIXTURE_REPORT_FOLDER": str(folder),
        "NS_FIXTURE_SELECTED": str(selected),
        "NS_FIXTURE_READS": str(reads),
        "NS_FIXTURE_MODULE": module,
    })
    return env


def external_report_fixture(root):
    extracted = extract_source(root)
    working = root / "Separate reports Хатлон"
    working.mkdir()
    selected = working / "Ҳолат laporan.json"
    decoy = working / "Other private fixture.json"
    selected.write_bytes(b'{"status":"limited","private":"selected-private-marker"}\n')
    decoy.write_bytes(b'{"status":"problem","private":"decoy-private-marker"}\n')
    guard = root / "entry audit"
    guard.mkdir()
    (guard / "sitecustomize.py").write_text(EXTERNAL_REPORT_GUARD, encoding="utf-8")
    return extracted, working, selected, decoy, guard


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
    def expected_locales(self):
        # Require exact 15-locale support by default. A known prior source
        # must opt into the 12-locale baseline rather than silently dropping
        # locales from the ordinary or restricted-stream matrices.
        count = os.environ.get("NETSCOPE_SOURCE_ARCHIVE_EXPECT_LOCALES", "15")
        self.assertIn(count, ("12", "15"))
        expected = ARCHIVE_LOCALES[:int(count)]
        self.assertEqual(GUIDE_LOCALES, expected)
        self.assertEqual(STATUS_TEXT_LOCALES, expected)
        return expected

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

    def test_one_entry_version_does_not_prove_both_launchers_were_extracted(self):
        with tempfile.TemporaryDirectory() as folder:
            extracted = extract_source(Path(folder))

            def version(module):
                # Actual isolated module entry, not an import or mock startup.
                # Version performs no diagnostic or network request.
                return subprocess.run(
                    [sys.executable, "-E", "-S", "-B", "-m", module, "--version"],
                    cwd=extracted, capture_output=True, timeout=15, check=False,
                )

            for module in ("netscope", "netscope.cli"):
                complete = version(module)
                self.assertEqual(complete.returncode, 0, complete.stderr)
                self.assertEqual(complete.stdout.decode().splitlines(), [f"netscope {__version__}"])
                self.assertEqual(complete.stderr, b"")
            # Omit one launcher in the disposable extraction only.
            (extracted / "netscope" / "__main__.py").unlink()
            partial = version("netscope.cli")
            self.assertEqual(partial.returncode, 0, partial.stderr)
            self.assertEqual(partial.stdout.decode().splitlines(), [f"netscope {__version__}"])
            missing = version("netscope")
            self.assertNotEqual(missing.returncode, 0)
            self.assertEqual(missing.stdout, b"")
            self.assertIn(b"netscope.__main__", missing.stderr)

    def test_install_smoke_checks_guide_but_does_not_certify_complete_archive(self):
        guide = (REPO / "INSTALL.txt").read_text(encoding="utf-8")
        self.assertIn("python -m netscope.cli guide --locale en", guide)
        self.assertIn("not the completeness of every module", guide)
        self.assertIn("do not prove all features are present or working", guide)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            extracted, working, selected, decoy, guard = external_report_fixture(root)
            original, other = selected.read_bytes(), decoy.read_bytes()
            for incomplete in (False, True):
                if incomplete:
                    (extracted / "netscope" / "local_guide.py").unlink()
                for module in ("netscope", "netscope.cli"):
                    for args in (["--version"], ["--help"], ["guide", "--locale", "en"]):
                        with self.subTest(incomplete=incomplete, module=module, args=args):
                            result = subprocess.run(
                                [sys.executable, "-B", "-m", module, *args], cwd=extracted,
                                env=external_report_env(guard, extracted, working, selected, 0, module),
                                capture_output=True, timeout=15, check=False,
                            )
                            self.assertTrue(result.stderr.endswith(EXTERNAL_REPORT_AUDIT), result.stderr)
                            if incomplete and args[0] == "guide":
                                self.assertNotEqual(result.returncode, 0)
                                self.assertEqual(result.stdout, b"")
                                self.assertIn(b"ModuleNotFoundError", result.stderr)
                            else:
                                self.assertEqual(result.returncode, 0, result.stderr)
                                self.assertNotEqual(result.stdout, b"")
                                self.assertEqual(result.stderr, EXTERNAL_REPORT_AUDIT)
                            self.assertEqual(selected.read_bytes(), original)
                            self.assertEqual(decoy.read_bytes(), other)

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

    def test_extracted_source_health_is_not_proof_of_included_web_page(self):
        with tempfile.TemporaryDirectory() as folder:
            extracted = extract_source(Path(folder))
            # Deliberately omit the page from this disposable local extraction.
            # The real checkout and original source archive remain unchanged.
            (extracted / "netscope" / "static" / "index.html").unlink()
            env = os.environ.copy()
            env.pop("PYTHONPATH", None)
            env.pop("PYTHONOPTIMIZE", None)
            result = subprocess.run(
                [sys.executable, "-S", "-c", MOCKED_WEB_ENTRY, "missing-page"],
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
            locales = self.expected_locales()
            commands = [
                [], ["--help"], ["--version"], ["guide", "--help"], ["report-status", "--help"],
                ["report-status", str(report)],
                *[["guide", "--locale", locale] for locale in locales],
                *[["report-status", str(report), "--locale", locale] for locale in locales],
            ]

            def run(directory, module, flags, code=0):
                result = subprocess.run(
                    [sys.executable, "-B", "-S", "-c", OFFLINE_REPORT_ENTRY, module, *flags],
                    cwd=directory, env=env, capture_output=True, timeout=15, check=False,
                )
                self.assertEqual(result.returncode, code, result.stderr.decode("utf-8"))
                self.assertNotIn(b"fixture-not-for-sharing", result.stdout + result.stderr)
                if code == 0:
                    self.assertEqual(result.stderr, b"")
                else:
                    self.assertEqual(result.stdout, b"")
                    self.assertTrue(result.stderr)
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
            guide_help = " ".join(expected[("guide", "--help")].decode("utf-8").split())
            status_help = " ".join(expected[("report-status", "--help")].decode("utf-8").split())
            guide_codes = re.search(r"guide language: ([a-z, ]+?) \(default: en\)", guide_help)
            status_codes = re.search(r"show localized text rather than default JSON: ([a-z, ]+?) --version",
                                     status_help)
            self.assertIsNotNone(guide_codes)
            self.assertIsNotNone(status_codes)
            for match in (guide_codes, status_codes):
                self.assertEqual(tuple(code.strip() for code in match.group(1).split(",")), locales)
            # Exact prior-locale baseline: new locale options must reject
            # before producing text rather than silently fall back to EN.
            for locale in ARCHIVE_LOCALES[len(locales):]:
                for directory in (REPO, extracted):
                    for module in ("netscope", "netscope.cli"):
                        for flags in (["guide", "--locale", locale],
                                      ["report-status", str(report), "--locale", locale]):
                            with self.subTest(locale=locale, module=module, source=directory == REPO):
                                self.assertEqual(run(directory, module, flags, 2), b"")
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
        # Current revisions require the explicit UTF-8 flag. Only a pinned
        # historical source that predates the flag may opt out explicitly.
        # The gate is never inferred from help or silently skipped.
        mode = os.environ.get("NETSCOPE_SOURCE_ARCHIVE_EXPECT_UTF8", "1")
        self.assertIn(mode, ("0", "1"))
        expect_utf8 = mode == "1"
        locales = self.expected_locales()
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

    def test_actual_module_uses_selected_source_and_external_saved_report(self):
        """No package install, global path adjustment or report-directory scan."""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            extracted, working, selected, decoy, guard = external_report_fixture(root)
            original = selected.read_bytes()
            other = decoy.read_bytes()
            missing = working / "missing private fixture.json"
            canonical = {
                "status": "limited",
                "note": "Status only; not a full diagnostic report or a security assessment.",
            }
            # Demonstrate why a source-only installation cannot assume a
            # module is installed in the caller's report folder. Inspect the
            # isolated import specification, never run an unknown module.
            env = os.environ.copy()
            for name in ("PYTHONPATH", "PYTHONHOME"):
                env.pop(name, None)
            result = subprocess.run(
                [sys.executable, "-B", "-S", "-c",
                 "import importlib.util; print(importlib.util.find_spec('netscope') is None)"],
                cwd=working, env=env, capture_output=True, timeout=15, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), b"True")
            self.assertEqual(result.stderr, b"")

            def encoded(text):
                return (text + "\n").replace("\n", os.linesep).encode("utf-8")

            cases = [
                (["--version"], 0, 0, encoded("netscope " + __version__), b""),
                (["guide", "--locale", "tg"], 0, 0, encoded(local_report_guide("tg")), b""),
                (["guide", "--locale", "az"], 0, 0, encoded(local_report_guide("az")), b""),
                (["report-status", str(selected)], 1, 0,
                 encoded(json.dumps(canonical, indent=2)), b""),
                (["report-status", str(selected), "--locale", "tg"], 1, 0,
                 encoded(localized_status_text("limited", "tg")), b""),
                (["report-status", str(selected), "--locale", "az"], 1, 0,
                 encoded(localized_status_text("limited", "az")), b""),
                (["report-status", str(missing), "--locale", "tg"], 0, 1,
                 b"", encoded(localized_report_error("tg"))),
            ]
            package_files = sorted(
                path.relative_to(extracted) for path in extracted.rglob("*") if path.is_file()
            )
            for directory in (REPO, extracted):
                for module in ("netscope", "netscope.cli"):
                    for flags, reads, code, expected, stderr in cases:
                        with self.subTest(source=directory == REPO, module=module, flags=flags):
                            env = external_report_env(
                                guard, directory, working, selected, reads, module
                            )
                            result = subprocess.run(
                                [sys.executable, "-B", "-m", module, *flags],
                                cwd=directory, env=env, capture_output=True,
                                timeout=15, check=False,
                            )
                            self.assertEqual(result.returncode, code, result.stderr)
                            self.assertEqual(result.stderr, stderr + EXTERNAL_REPORT_AUDIT)
                            self.assertEqual(result.stdout, expected)
                            for marker in (b"selected-private-marker", b"decoy-private-marker"):
                                self.assertNotIn(marker, result.stdout + result.stderr)
            self.assertEqual(selected.read_bytes(), original)
            self.assertEqual(decoy.read_bytes(), other)
            self.assertEqual(sorted(working.iterdir()), sorted((selected, decoy)))
            self.assertEqual(
                sorted(path.relative_to(extracted) for path in extracted.rglob("*") if path.is_file()),
                package_files,
            )

    @unittest.skipUnless(os.name == "posix" and shutil.which("sh"), "requires a POSIX shell")
    def test_posix_source_subshell_preserves_caller_folder(self):
        """Use the documented scoped cd from a separate synthetic report folder."""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            extracted, working, selected, decoy, guard = external_report_fixture(root)
            originals = (selected.read_bytes(), decoy.read_bytes())
            # Fixed local shell block, not dynamically evaluated documentation.
            # Choose the absolute report path before entering the source.
            block = r"""
source_dir=$1
python=$2
module=$3
report_file="$PWD/$4"
shift 4
caller=$PWD
(cd "$source_dir" && "$python" -B -m "$module" report-status "$report_file" "$@")
status=$?
[ "$PWD" = "$caller" ] || exit 99
exit "$status"
"""
            canonical = {
                "status": "limited",
                "note": "Status only; not a full diagnostic report or a security assessment.",
            }
            for directory in (REPO, extracted):
                for module in ("netscope", "netscope.cli"):
                    for flags, expected in [
                        ([], json.dumps(canonical, indent=2)),
                        (["--locale", "tg"], localized_status_text("limited", "tg")),
                    ]:
                        with self.subTest(source=directory == REPO, module=module, flags=flags):
                            env = external_report_env(
                                guard, directory, working, selected, 1, module
                            )
                            result = subprocess.run(
                                [shutil.which("sh"), "-c", block, "sh", str(directory),
                                 sys.executable, module, selected.name, *flags],
                                cwd=working, env=env, capture_output=True, timeout=15,
                                check=False,
                            )
                            self.assertEqual(result.returncode, 0, result.stderr)
                            self.assertEqual(result.stderr, EXTERNAL_REPORT_AUDIT)
                            self.assertEqual(result.stdout, (expected + "\n").encode("utf-8"))
            self.assertEqual((selected.read_bytes(), decoy.read_bytes()), originals)
            self.assertEqual(sorted(working.iterdir()), sorted((selected, decoy)))
