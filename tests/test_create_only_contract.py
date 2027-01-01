"""Independent, synthetic, offline acceptance tests for the opt-in new-report exporter.

Run from the project root with PYTHONPATH pointing at that root. A missing API is
a failing test, not a skip. Native tests may skip only on explicitly unsupported OS.
"""
import concurrent.futures
import contextlib
import errno
import json
import os
from pathlib import Path
import stat
import tempfile
import threading
import unittest
from unittest.mock import patch

from netscope import cli

REPORT = {'пример': 'салом, ҷаҳон', 'lines': 'A\nB', 'opaque': 'PRIVATE_REPORT_PROBE_T7'}
MARKER = REPORT['opaque']
OTHER = b'old synthetic complete report\n'
PAYLOAD = json.dumps(REPORT, ensure_ascii=False, indent=2)
EXPECTED = {
    'json': (PAYLOAD + '\n').encode(),
    'text': ('NetScope Report\n' + ('=' * 40) + '\n' + PAYLOAD + '\n').encode(),
    'markdown': ('# NetScope Report\n\nReview before sharing: this report can contain hostnames, addresses and error details. It is not redacted.\n\n' + '\n'.join('    ' + line for line in PAYLOAD.split('\n')) + '\n').encode(),
}

class PublicAPI(unittest.TestCase):
    def test_api_exists(self):
        self.assertTrue(callable(getattr(cli, 'save_new_report', None)), 'create-only API is absent')

class LocalContract(unittest.TestCase):
    def setUp(self):
        from netscope import report_publication
        self.rp = report_publication
        self.save = cli.save_new_report
        self.tmp = tempfile.TemporaryDirectory(prefix='ns-create-only-test-')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.previous = self.root/'unrelated-report'
        self.previous.write_bytes(OTHER)
        self.dest = self.root/'export.JSON'
    def assert_unpublished(self):
        self.assertFalse(os.path.lexists(self.dest))
        self.assertEqual(self.previous.read_bytes(), OTHER)
        self.assertEqual(set(self.root.iterdir()), {self.previous}, 'staging name leaked')
    def need_native(self):
        if not self.rp._supported():
            self.skipTest('platform lacks required create-only primitive')
    def attempt(self, *a, **kw):
        return self.save(REPORT, str(self.dest), *a, **kw)

    def test_default_api_still_writes_regular_file(self):
        cli.save_report(REPORT, str(self.previous), save_format='text')
        self.assertEqual(self.previous.read_bytes(), EXPECTED['text'])
    def test_unsupported_platform_fails_closed(self):
        with patch.object(self.rp, '_supported', return_value=False):
            with self.assertRaises(OSError) as caught:
                self.attempt()
        self.assertNotIn(MARKER, str(caught.exception))
        self.assert_unpublished()
    def test_invalid_surrogate_never_publishes(self):
        with self.assertRaises((OSError, UnicodeError, ValueError)) as caught:
            self.save({'value': MARKER+'\udcff'}, str(self.dest))
        self.assertNotIn(MARKER, str(caught.exception))
        self.assert_unpublished()
    def test_invalid_format_never_publishes(self):
        with self.assertRaises(ValueError):
            self.attempt(save_format='zip')
        self.assert_unpublished()
    def test_three_explicit_formats_and_inference(self):
        self.need_native()
        forms = [('explicit-json.txt', False, 'json', 'json'),
                 ('explicit-text.json', True, 'text', 'text'),
                 ('explicit-md.data', False, 'markdown','markdown'),
                 ('auto.JsOn', False, None, 'json'),
                 ('auto.txt', False, None, 'text'),
                 ('flag.txt', True, None, 'json')]
        for name, as_json, fmt, expected in forms:
            with self.subTest(name=name):
                path = self.root/name
                self.save(REPORT, str(path), as_json, save_format=fmt)
                self.assertEqual(path.read_bytes(), EXPECTED[expected])
        self.assertEqual(self.previous.read_bytes(), OTHER)
        self.assertEqual(len(list(self.root.iterdir())), 1 + len(forms))

    def test_posix_no_group_or_other_access(self):
        self.need_native()
        before = os.umask(0)
        try:
            self.attempt()
        finally:
            os.umask(before)
        self.assertEqual(stat.S_IMODE(self.dest.stat().st_mode), 0o600)
    def test_existing_regular_refused_without_mutating_inode_mode_or_content(self):
        self.need_native()
        self.dest.write_bytes(OTHER)
        self.dest.chmod(0o640)
        before = self.dest.stat()
        with self.assertRaises(FileExistsError):
            self.attempt()
        after = self.dest.stat()
        self.assertEqual((after.st_dev,after.st_ino,after.st_mode,after.st_mtime_ns),
                         (before.st_dev,before.st_ino,before.st_mode,before.st_mtime_ns))
        self.assertEqual(self.dest.read_bytes(), OTHER)
        self.assertEqual(set(self.root.iterdir()), {self.dest,self.previous})
    def test_existing_symlink_refused_and_referent_kept(self):
        self.need_native()
        self.dest.symlink_to(self.previous)
        self.assert_occupied()
        self.assertEqual(self.dest.readlink(), self.previous)
        self.assertEqual(self.previous.read_bytes(), OTHER)
    def test_dangling_symlink_refused_without_creating_referent(self):
        self.need_native()
        missing = self.root/'missing'
        self.dest.symlink_to(missing)
        self.assert_occupied()
        self.assertTrue(self.dest.is_symlink())
        self.assertFalse(missing.exists())
    def test_fifo_refused_without_opening_it(self):
        self.need_native()
        os.mkfifo(self.dest)
        self.assert_occupied()
        self.assertTrue(stat.S_ISFIFO(self.dest.lstat().st_mode))
    def test_directory_refused_without_adding_files(self):
        self.need_native()
        self.dest.mkdir()
        self.assert_occupied()
        self.assertEqual(list(self.dest.iterdir()), [])
    def assert_occupied(self):
        with self.assertRaises(FileExistsError):
            self.attempt()
        self.assertEqual(set(self.root.iterdir()), {self.dest,self.previous})

    @contextlib.contextmanager
    def writer_fault(self, mode, hits):
        real_fdopen = os.fdopen
        test = self
        class Writer:
            def __init__(self, *a, **kw):
                self.raw = real_fdopen(*a, **kw)
            def __enter__(self):
                return self
            def __exit__(self, before, exc, tb):
                self.raw.close()
                if mode == 'close' and before is None:
                    hits.append('close')
                    raise OSError(errno.EIO, 'synthetic writer close')
                return False
            def fileno(self):
                return self.raw.fileno()
            def write(self, buf):
                test.assertFalse(os.path.lexists(test.dest), 'published before final write')
                if mode == 'short':
                    hits.append('short')
                    return self.raw.write(buf[:7])
                if mode == 'write':
                    self.raw.write(buf[:7])
                    hits.append('write')
                    raise OSError(errno.ENOSPC, 'synthetic full disk')
                if mode == 'zero':
                    hits.append('zero')
                    return 0
                return self.raw.write(buf)
        with patch.object(self.rp.os, 'fdopen', Writer):
            yield
    def test_writer_construction_failure_releases_duplicated_fd(self):
        self.need_native()
        seen = []
        def reject(fd, *args, **kw):
            seen.append(fd)
            raise OSError(errno.ENOMEM, 'synthetic writer construction failure')
        with patch.object(self.rp.os, 'fdopen', side_effect=reject):
            with self.assertRaises(OSError):
                self.attempt()
        self.assertEqual(len(seen), 1)
        with self.assertRaises(OSError) as closed:
            os.fstat(seen[0])
        self.assertEqual(closed.exception.errno, errno.EBADF)
        self.assert_unpublished()
    def test_midwrite_failure_cleanup_and_privacy(self):
        self.need_native()
        self.check_writer_failure('write')
    def test_close_failure_cleanup_and_privacy(self):
        self.need_native()
        self.check_writer_failure('close')
    def test_zero_byte_write_does_not_commit(self):
        self.need_native()
        self.check_writer_failure('zero')
    def check_writer_failure(self, mode):
        hits = []
        with self.writer_fault(mode, hits):
            with self.assertRaises(OSError) as caught:
                self.attempt()
        self.assertEqual(hits, [mode])
        self.assertNotIn(MARKER, str(caught.exception))
        self.assert_unpublished()
    def test_short_writes_finish_exactly_before_publishing(self):
        self.need_native()
        hits=[]
        with self.writer_fault('short', hits):
            self.attempt()
        self.assertGreater(len(hits), 1)
        self.assertEqual(self.dest.read_bytes(), EXPECTED['json'])
    def test_stage_fsync_failure_prevents_publication(self):
        self.need_native()
        with patch.object(self.rp.os, 'fsync', side_effect=OSError(errno.EIO,'synthetic sync')) as sync:
            with self.assertRaises(OSError) as caught:
                self.attempt()
        self.assertEqual(sync.call_count,1)
        self.assertNotIn(MARKER, str(caught.exception))
        self.assert_unpublished()
    def test_publication_failure_does_not_fallback_to_replace(self):
        self.need_native()
        with patch.object(self.rp, '_publish', side_effect=OSError(errno.EPERM,'synthetic unavailable link')) as publish:
            with self.assertRaises(OSError) as caught:
                self.attempt()
        self.assertEqual(publish.call_count,1)
        self.assertNotIn(MARKER, str(caught.exception))
        self.assert_unpublished()
    def test_failure_to_create_anonymous_stage_preserves_other_reports(self):
        self.need_native()
        with patch.object(self.rp, '_open_stage', side_effect=OSError(errno.ENOTSUP,'synthetic unavailable stage')) as stage:
            with self.assertRaises(OSError):
                self.attempt()
        self.assertEqual(stage.call_count,1)
        self.assert_unpublished()
    def test_postcommit_sync_failure_reports_uncertain_durability_not_absence(self):
        self.need_native()
        real_sync = os.fsync
        def sync(fd):
            if stat.S_ISDIR(os.fstat(fd).st_mode):
                raise OSError(errno.EIO, 'synthetic directory sync')
            return real_sync(fd)
        with patch.object(self.rp.os,'fsync',side_effect=sync):
            with self.assertRaises(self.rp.PublishedButUnconfirmedError) as caught:
                self.attempt()
        self.assertNotIn(MARKER, str(caught.exception))
        self.assertEqual(self.dest.read_bytes(), EXPECTED['json'])
        self.assertEqual(set(self.root.iterdir()), {self.dest,self.previous})
    def test_existing_name_at_publication_is_not_replaced(self):
        self.need_native()
        real = self.rp._publish
        def competing_export(*a):
            with open(self.dest,'xb') as earlier_export:
                earlier_export.write(OTHER)
            return real(*a)
        with patch.object(self.rp,'_publish',side_effect=competing_export):
            with self.assertRaises(FileExistsError):
                self.attempt()
        self.assertEqual(self.dest.read_bytes(), OTHER)
        self.assertEqual(set(self.root.iterdir()), {self.dest,self.previous})
    def test_four_simultaneous_exports_one_complete_winner(self):
        self.need_native()
        start = threading.Barrier(4,timeout=10)
        def write(i):
            start.wait()
            try:
                self.save({'fixture':i}, str(self.dest))
            except FileExistsError:
                return None
            return i
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            wins = [i for i in pool.map(write,range(4)) if i is not None]
        self.assertEqual(len(wins), 1)
        self.assertEqual(self.dest.read_bytes(), (json.dumps({'fixture':wins[0]},indent=2)+'\n').encode())
        self.assertEqual(set(self.root.iterdir()), {self.dest,self.previous})

if __name__ == '__main__':
    unittest.main()
