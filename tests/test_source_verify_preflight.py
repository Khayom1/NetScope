"""Offline subprocess contracts for the source-extraction metadata verifier."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest


REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "verify_source.py"
REQUIRED = (
    "netscope/__init__.py",
    "netscope/__main__.py",
    "netscope/cli.py",
    "netscope/local_guide.py",
    "netscope/local_report_status.py",
    "netscope/report_presentation.py",
    "netscope/report_publication.py",
    "netscope/smart.py",
    "netscope/status_locale.py",
    "netscope/web.py",
    "netscope/static/index.html",
)
PRIVATE_MARKER = b"PRIVATE_SOURCE_BODY_MUST_NOT_BE_READ_OR_PRINTED"
GUARD_RECEIPT = b"source-verifier-audit-active\n"
METADATA_RECEIPT = b"synthetic-metadata-denial\n"

# Loaded only in the child process. The verifier may inspect metadata, but it
# must not read fixture source bodies, import project code, create a network
# socket, start another process, or modify any file. The fixture is not code.
GUARD = r"""
import os
import sys

root = os.path.abspath(os.environ["VERIFY_TEST_ROOT"])
project = os.path.join(root, "netscope")
denied_metadata = os.environ.get("VERIFY_TEST_DENY_METADATA", "")

def fail(message):
    os.write(2, b"guard-denied: " + message + b"\n")
    os._exit(120)

def norm(path):
    if isinstance(path, (str, bytes, os.PathLike)):
        return os.path.normcase(os.path.abspath(os.fsdecode(path)))
    return ""

project = norm(project)
denied_metadata = norm(denied_metadata) if denied_metadata else ""

def inside_project(path):
    return path == project or path.startswith(project + os.sep)

def audit(event, args):
    if event == "import" and (args[0] == "netscope" or args[0].startswith("netscope.")):
        fail(b"project import")
    if event.startswith(("socket.", "subprocess.", "os.exec", "os.spawn", "os.fork",
                         "os.posix_spawn", "ctypes.dlopen")) or event in ("os.system", "pty.spawn"):
        fail(b"network or external process")
    if event in ("os.mkdir", "os.rmdir", "os.remove", "os.rename", "os.chmod",
                 "os.chown", "os.link", "os.symlink", "os.truncate", "os.utime"):
        fail(b"filesystem mutation")
    if event == "open":
        path = norm(args[0])
        if inside_project(path):
            fail(b"source content opened")
        if len(args) > 2 and isinstance(args[2], int):
            if args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND):
                fail(b"file writing")

# A simulated metadata failure is narrowly scoped to one fixture path, so it
# works under root, on Windows, and on hosts without usable Unix permissions.
def with_metadata_denial(original):
    def guarded(path, *args, **kwargs):
        if denied_metadata and norm(path) == denied_metadata:
            os.write(2, b"synthetic-metadata-denial\n")
            raise PermissionError("synthetic metadata denial")
        return original(path, *args, **kwargs)
    # A staticmethod is directly callable on 3.10+ and does not bind an
    # accessor instance if pathlib captures it on a class.
    return staticmethod(guarded)

if denied_metadata:
    os.stat = with_metadata_denial(os.stat)
    os.lstat = with_metadata_denial(os.lstat)

sys.addaudithook(audit)
os.write(2, b"source-verifier-audit-active\n")
"""


def snapshot(root: Path):
    """Take a no-follow snapshot; never open a FIFO or a linked target."""
    result = {}

    def visit(path):
        info = path.lstat()
        mode = info.st_mode
        if stat.S_ISLNK(mode):
            value = os.readlink(path)
        elif stat.S_ISREG(mode):
            value = path.read_bytes()
        else:
            value = None
        result[path.relative_to(root).as_posix()] = (mode, info.st_size, info.st_mtime_ns, value)
        if stat.S_ISDIR(mode):
            for child in sorted(path.iterdir()):
                visit(child)

    visit(root)
    return result


class SourceVerifyPreflightTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not SCRIPT.is_file():
            raise AssertionError("Source verifier is missing: scripts/verify_source.py")

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="netscope-source-preflight-")
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name).resolve()  # Canonicalize a trusted OS temp prefix (e.g. /var on macOS).
        self.root = self.home / "Source fixture — Тоҷикӣ 日本"
        self.cwd = self.home / "unrelated working directory"
        self.guard = self.home / "guard"
        self.cwd.mkdir()
        self.guard.mkdir()
        (self.guard / "sitecustomize.py").write_text(GUARD, encoding="ascii")
        for relative in REQUIRED:
            path = self.root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(PRIVATE_MARKER + b"\n")

    def invoke(self, *args, script=SCRIPT, denied_metadata=None):
        before = snapshot(self.home)
        env = {
            name: os.environ[name]
            for name in ("PATH", "SystemRoot", "WINDIR", "TEMP", "TMP", "TMPDIR")
            if name in os.environ
        }
        env.update({
            "PYTHONPATH": str(self.guard),
            "PYTHONNOUSERSITE": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONUTF8": "1",
            "PYTHONIOENCODING": "utf-8:strict",
            "VERIFY_TEST_ROOT": str(self.root),
        })
        if denied_metadata is not None:
            env["VERIFY_TEST_DENY_METADATA"] = str(denied_metadata)
        proc = subprocess.run(
            [sys.executable, "-B", str(script), *map(str, args)],
            cwd=self.cwd, env=env, stdin=subprocess.DEVNULL,
            capture_output=True, timeout=15, check=False,
        )
        self.assertEqual(snapshot(self.home), before, "Verifier changed the fixture")
        self.assertTrue(proc.stderr.startswith(GUARD_RECEIPT), proc.stderr)
        error = proc.stderr[len(GUARD_RECEIPT):]
        self.assertNotIn(b"guard-denied:", error)
        if denied_metadata is not None:
            self.assertIn(METADATA_RECEIPT, error)
            error = error.replace(METADATA_RECEIPT, b"")
        out = proc.stdout.decode("utf-8")
        err = error.decode("utf-8")
        combined = out + err
        self.assertNotIn(str(self.home), combined)
        self.assertNotIn(PRIVATE_MARKER.decode("ascii"), combined)
        self.assertNotIn("synthetic metadata denial", combined)
        return proc.returncode, out, err

    def check_paths(self, result, failures=None):
        failures = failures or {}
        rc, out, err = result
        self.assertEqual(rc, 1 if failures else 0, (out, err))
        expected = sorted(
            f"FAIL {path}: {failures[path]}" if path in failures else f"OK {path}"
            for path in REQUIRED
        )
        actual = sorted(
            line for text in (out, err) for line in text.splitlines()
            if line.startswith(("OK ", "FAIL "))
        )
        self.assertEqual(actual, expected)

    def check_root(self, failures=None, **kwargs):
        result = self.invoke("--root", self.root, **kwargs)
        self.check_paths(result, failures)
        return result

    def test_complete_unicode_root_from_unrelated_cwd(self):
        self.check_root()

    def test_default_root_resolves_script_location_not_working_directory(self):
        copy = self.root / "scripts" / "verify_source.py"
        copy.parent.mkdir()
        shutil.copyfile(SCRIPT, copy)
        self.check_paths(self.invoke(script=copy))

    def test_every_required_path_is_checked(self):
        for relative in REQUIRED:
            with self.subTest(path=relative):
                path = self.root / relative
                data = path.read_bytes()
                path.unlink()
                self.check_root({relative: "missing"})
                path.write_bytes(data)

    def test_empty_files_and_multiple_failures_have_deterministic_diagnostics(self):
        empty = ("netscope/__init__.py", "netscope/static/index.html")
        for relative in empty:
            (self.root / relative).write_bytes(b"")
        missing = "netscope/smart.py"
        (self.root / missing).unlink()
        failures = {**dict.fromkeys(empty, "empty"), missing: "missing"}
        self.assertEqual(self.check_root(failures), self.check_root(failures))

    def test_directory_instead_of_regular_file(self):
        relative = "netscope/local_guide.py"
        path = self.root / relative
        path.unlink()
        path.mkdir()
        self.check_root({relative: "not-regular"})

    def test_regular_file_instead_of_parent_directory(self):
        path = self.root / "netscope" / "static"
        (path / "index.html").unlink()
        path.rmdir()
        path.write_bytes(PRIVATE_MARKER)
        self.check_root({"netscope/static/index.html": "not-directory"})

    def test_fifo_is_rejected_without_opening(self):
        if not hasattr(os, "mkfifo"):
            self.skipTest("FIFO is unavailable on this platform")
        relative = "netscope/web.py"
        path = self.root / relative
        path.unlink()
        try:
            os.mkfifo(path)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"FIFO fixture unavailable: {type(exc).__name__}")
        self.check_root({relative: "not-regular"})

    def link(self, path, target, directory=False):
        try:
            path.symlink_to(target, target_is_directory=directory)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"Symlink fixture unavailable: {type(exc).__name__}")

    def test_symlink_to_nonempty_regular_file_is_rejected(self):
        relative = "netscope/report_presentation.py"
        path = self.root / relative
        target = self.home / "external fixture.py"
        target.write_bytes(PRIVATE_MARKER)
        path.unlink()
        self.link(path, target)
        self.check_root({relative: "symlink"})

    def test_symlinked_parent_is_not_followed(self):
        relative = "netscope/static/index.html"
        parent = (self.root / relative).parent
        target = self.home / "external static directory"
        parent.rename(target)
        self.link(parent, target, directory=True)
        self.check_root({relative: "symlink"})

    def test_nonexistent_explicit_root_reports_all_required_paths_missing(self):
        absent = self.home / "nonexistent source root"
        result = self.invoke("--root", absent)
        self.check_paths(result, dict.fromkeys(REQUIRED, "missing"))

    def test_symlinked_explicit_root_is_not_followed(self):
        alias = self.home / "redirected source root"
        self.link(alias, self.root, directory=True)
        result = self.invoke("--root", alias)
        self.check_paths(result, dict.fromkeys(REQUIRED, "symlink"))

    def test_symlinked_root_ancestor_is_not_followed(self):
        alias = self.home / "redirected fixture parent"
        self.link(alias, self.home, directory=True)
        root_through_alias = alias / self.root.name
        result = self.invoke("--root", root_through_alias)
        self.check_paths(result, dict.fromkeys(REQUIRED, "symlink"))

    def test_metadata_inaccessible_fails_closed_without_path_or_error_leak(self):
        relative = "netscope/status_locale.py"
        self.check_root(
            {relative: "metadata-inaccessible"},
            denied_metadata=self.root / relative,
        )

    def test_metadata_guard_preserves_class_attribute_calls(self):
        # Python 3.10 pathlib captures os.stat on a class, then calls it via
        # an instance. Exercise that lookup on newer interpreters as well.
        probe = self.home / "accessor_probe.py"
        probe.write_text(
            "import os, sys\n"
            "class Accessor:\n"
            "    stat = os.stat\n"
            "    lstat = os.lstat\n"
            "access = Accessor()\n"
            "for fn, opts in ((access.stat, {'follow_symlinks': False}), (access.lstat, {})):\n"
            "    fn(sys.argv[1], **opts)\n"
            "    try:\n"
            "        fn(sys.argv[2], **opts)\n"
            "    except PermissionError:\n"
            "        pass\n"
            "    else:\n"
            "        raise AssertionError('expected denial')\n",
            encoding="ascii",
        )
        denied = self.root / REQUIRED[0]
        self.assertEqual(
            self.invoke(self.root, denied, script=probe, denied_metadata=denied),
            (0, "", ""),
        )

    def test_malformed_arguments_return_usage_error(self):
        for args in (
            ("--root",), ("--root", ""), ("--unknown-option",),
            ("unexpected-positional", str(self.root)),
        ):
            with self.subTest(args=args):
                rc, out, err = self.invoke(*args)
                self.assertEqual(rc, 2, (out, err))
                self.assertNotIn("OK netscope/", out + err)


if __name__ == "__main__":
    unittest.main()
