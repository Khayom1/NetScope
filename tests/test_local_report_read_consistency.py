"""Deterministic ordinary-file read-boundary mutation and FD ownership."""
import errno
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from netscope.local_report_status import MAX_LOCAL_REPORT_BYTES, status_from_local_report

NOTE = "Status only; not a full diagnostic report or a security assessment."


class LocalReportReadConsistencyTests(unittest.TestCase):
    def test_observed_inplace_rewrite_is_rejected_without_descriptor_leak(self):
        old = b'{"status":"healthy","fixture":1}'
        choices = (
            b'{"status":"problem","fixture":2}',  # same size, different metadata
            b'{"status":"limited","fixture":12345}',  # size differs
        )
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "report.json"
            for new in choices:
                with self.subTest(same_length=len(new) == len(old)):
                    path.write_bytes(old)
                    before = path.stat()
                    real_fdopen = os.fdopen
                    seen = []

                    class MutatingSource:
                        def __init__(self, fd, *args, **kwargs):
                            seen.append(fd)
                            self.source = real_fdopen(fd, *args, **kwargs)

                        def __enter__(self):
                            self.source.__enter__()
                            return self

                        def __exit__(self, *args):
                            return self.source.__exit__(*args)

                        def read(self, n):
                            data = self.source.read(n)
                            # Only this owned fixture is changed by the
                            # synthetic writer, after the descriptor read.
                            try:
                                path.write_bytes(new)
                                os.utime(path, ns=(before.st_atime_ns,
                                                   before.st_mtime_ns + 2_000_000_000))
                            except PermissionError:
                                # Some filesystems prohibit simultaneous write.
                                raise unittest.SkipTest("concurrent fixture write unavailable")
                            return data

                    with patch("netscope.local_report_status.os.fdopen", side_effect=MutatingSource):
                        with self.assertRaisesRegex(ValueError, "selected report file changed"):
                            status_from_local_report(str(path))
                    self.assertEqual(len(seen), 1)
                    with self.assertRaises(OSError) as closed:
                        os.fstat(seen[0])
                    self.assertEqual(closed.exception.errno, errno.EBADF)
                    self.assertEqual(path.read_bytes(), new)
                    self.assertTrue(os.path.samestat(before, path.stat()))

    def test_stable_regular_read_uses_bounded_length_and_closes_descriptor(self):
        raw = b'{"status":"limited","fixture":2}'
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "report.json"
            path.write_bytes(raw)
            seen = []
            requests = []
            real_fdopen = os.fdopen

            class RecordedSource:
                def __init__(self, fd, *args, **kwargs):
                    seen.append(fd)
                    self.source = real_fdopen(fd, *args, **kwargs)

                def __enter__(self):
                    self.source.__enter__()
                    return self

                def __exit__(self, *args):
                    return self.source.__exit__(*args)

                def read(self, n):
                    requests.append(n)
                    return self.source.read(n)

            with patch("netscope.local_report_status.os.fdopen", side_effect=RecordedSource):
                self.assertEqual(status_from_local_report(str(path)),
                                 {"status": "limited", "note": NOTE})
            self.assertEqual(requests, [MAX_LOCAL_REPORT_BYTES + 1])
            self.assertEqual(len(seen), 1)
            with self.assertRaises(OSError) as closed:
                os.fstat(seen[0])
            self.assertEqual(closed.exception.errno, errno.EBADF)
            self.assertEqual(path.read_bytes(), raw)

    def test_read_failure_and_cancellation_close_owned_descriptor(self):
        raw = b'{"status":"healthy"}'
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "report.json"
            path.write_bytes(raw)
            for failure in (OSError("synthetic read failure"), KeyboardInterrupt()):
                with self.subTest(failure=type(failure)):
                    seen = []
                    real_fdopen = os.fdopen

                    class FailedSource:
                        def __init__(self, fd, *args, **kwargs):
                            seen.append(fd)
                            self.source = real_fdopen(fd, *args, **kwargs)

                        def __enter__(self):
                            self.source.__enter__()
                            return self

                        def __exit__(self, *args):
                            return self.source.__exit__(*args)

                        def read(self, n):
                            raise failure

                    with patch("netscope.local_report_status.os.fdopen", side_effect=FailedSource):
                        with self.assertRaises(type(failure)):
                            status_from_local_report(str(path))
                    self.assertEqual(len(seen), 1)
                    with self.assertRaises(OSError) as closed:
                        os.fstat(seen[0])
                    self.assertEqual(closed.exception.errno, errno.EBADF)
                    self.assertEqual(path.read_bytes(), raw)
