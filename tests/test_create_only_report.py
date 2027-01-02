"""Bounded local-only report publication tests (no diagnostic/network calls)."""
import errno
import os
import stat
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from netscope.cli import save_new_report, save_report
from netscope import report_publication as rp


class WriterFault:
    def __init__(self, raw, mode):
        self.raw, self.mode, self.calls = raw, mode, 0

    def __enter__(self):
        return self

    def __exit__(self, typ, exc, tb):
        self.raw.close()
        if self.mode == "close":
            raise OSError(errno.EIO, "synthetic delayed close error")

    def fileno(self):
        return self.raw.fileno()

    def write(self, remaining):
        self.calls += 1
        if self.mode == "disk-full" and self.calls == 2:
            raise OSError(errno.ENOSPC, "synthetic disk full")
        if self.mode == "zero":
            return 0
        return self.raw.write(remaining[:3])


class OfflinePublicationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.dst = self.root / "new.json"

    def test_default_save_still_supports_overwrite(self):
        self.dst.write_text("OLD")
        save_report({"fixture": 1}, str(self.dst))
        self.assertIn('"fixture": 1', self.dst.read_text())

    def test_known_unsupported_platform_no_partial_file(self):
        with patch.object(rp, "_supported", return_value=False), self.assertRaises(OSError) as got:
            save_new_report({}, str(self.dst))
        self.assertEqual(got.exception.errno, errno.ENOTSUP)
        self.assertEqual(list(self.root.iterdir()), [])

    @unittest.skipUnless(rp._supported(), "requires Linux publication APIs")
    def test_linux_publication(self):
        # Fail closed is expected on filesystems without anonymous files or
        # hard-link support; the capability test must not mask other failures.
        try:
            save_new_report({"probe": "local"}, str(self.dst))
        except OSError as exc:
            if exc.errno == errno.ENOTSUP:
                self.skipTest("temporary filesystem lacks required publication support")
            raise
        self.dst.unlink()
        for method in (
            self._canonical, self._existing, self._path, self._faults, self._collision,
            self._concurrent, self._post_commit,
        ):
            with self.subTest(scenario=method.__name__), tempfile.TemporaryDirectory(dir=self.root) as sub:
                method(Path(sub))

    def _canonical(self, root):
        data = {"feedback": "Хайём 🌿", "nested": ["ю", 2]}
        for i, (fmt, as_json, suffix) in enumerate([
            ("json", False, ".txt"), ("markdown", False, ".log"), ("text", True, ".json"),
            (None, True, ".out"), (None, False, ".JSON"), (None, False, ".out"),
        ]):
            ref, dst = (root / (s + str(i) + suffix) for s in ("r", "d"))
            save_report(data, str(ref), as_json, save_format=fmt)
            save_new_report(data, str(dst), as_json, save_format=fmt)
            self.assertEqual(ref.read_bytes(), dst.read_bytes())
            self.assertEqual(stat.S_IMODE(dst.stat().st_mode) & 0o177, 0)
        for bad, kwargs, error in [({"h":"\udcff"}, {}, OSError), ({}, {"save_format":"bad"}, ValueError)]:
            dst = root / "must-not-exist"
            with self.assertRaises(error):
                save_new_report(bad, str(dst), **kwargs)
            self.assertFalse(dst.exists())

    def _existing(self, root):
        target = root / "original"
        target.write_bytes(b"previous")
        target.chmod(0o640)
        (root / "link").symlink_to(target)
        (root / "dangling").symlink_to(root / "not-created")
        os.mkfifo(root / "fifo")
        (root / "folder").mkdir()
        os.link(target, root / "hardlink")
        for p in root.iterdir():
            prior = p.lstat()
            with patch.object(rp, "_open_stage", side_effect=AssertionError("opened a stage")), self.assertRaises(FileExistsError):
                save_new_report({}, str(p))
            self.assertEqual((p.lstat().st_ino, p.lstat().st_mode), (prior.st_ino, prior.st_mode))
        self.assertEqual(target.read_bytes(), b"previous")
        self.assertFalse((root / "not-created").exists())

    def _path(self, root):
        (root / "dir").mkdir()
        (root / "alias").symlink_to(root / "dir", target_is_directory=True)
        with self.assertRaises(OSError):
            save_new_report({}, str(root / "alias" / "write"))
        for suffix in ("dir/../unexpected", "p/", "p/.", ".."):
            with self.assertRaises(ValueError):
                save_new_report({}, str(root) + "/" + suffix)
        self.assertEqual(list((root / "dir").iterdir()), [])
        self.assertFalse((root / "unexpected").exists())

    def _faults(self, root):
        path = root / "new"
        original = os.fdopen
        for mode, expected in [("zero", errno.EIO), ("disk-full", errno.ENOSPC), ("close", errno.EIO)]:
            with patch.object(os, "fdopen", side_effect=lambda *a, **k: WriterFault(original(*a, **k), mode)), self.assertRaises(OSError) as got:
                save_new_report({"more than": "three bytes"}, str(path))
            self.assertEqual(got.exception.errno, expected)
            self.assertEqual(list(root.iterdir()), [])
        for stub in (patch.object(os, "fsync", side_effect=OSError(errno.EIO, "synthetic")),
                     patch.object(rp, "_publish", side_effect=OSError(errno.EPERM, "synthetic"))):
            with stub, self.assertRaises(OSError):
                save_new_report({}, str(path))
            self.assertEqual(list(root.iterdir()), [])
        with patch.object(os, "fdopen", side_effect=lambda *a, **k: WriterFault(original(*a, **k), "short")):
            save_new_report({"a": "short write"}, str(path), as_json=True)
        self.assertEqual(path.read_bytes(), b'{\n  "a": "short write"\n}\n')

    def _collision(self, root):
        dst = root / "fresh"
        original = rp._publish
        def race(stage, proc, parent, name):
            dst.write_bytes(b"another writer")
            return original(stage, proc, parent, name)
        with patch.object(rp, "_publish", side_effect=race), self.assertRaises(FileExistsError):
            save_new_report({}, str(dst))
        self.assertEqual(dst.read_bytes(), b"another writer")
        self.assertEqual(list(root.iterdir()), [dst])

    def _concurrent(self, root):
        import json
        from threading import Barrier
        start = Barrier(8)
        dst = root / "race.json"
        def contender(n):
            start.wait(timeout=5)
            try:
                save_new_report({"n": n, "pad": "x"*4096}, str(dst))
                return n
            except FileExistsError:
                return None
        with ThreadPoolExecutor(8) as pool:
            winners = [n for n in pool.map(contender, range(8)) if n is not None]
        self.assertEqual(len(winners), 1)
        self.assertEqual(json.loads(dst.read_bytes()), {"n": winners[0], "pad": "x"*4096})
        self.assertEqual(list(root.iterdir()), [dst])

    def _post_commit(self, root):
        dst = root / "published.json"
        original = os.fsync
        def fail_dir(fd):
            if stat.S_ISDIR(os.fstat(fd).st_mode):
                raise OSError(errno.EIO, "synthetic directory sync")
            return original(fd)
        with patch.object(os, "fsync", side_effect=fail_dir), self.assertRaises(rp.PublishedButUnconfirmedError):
            save_new_report({}, str(dst))
        self.assertEqual(dst.read_bytes(), b"{}\n")
        with self.assertRaises(FileExistsError):
            save_new_report({}, str(dst))
