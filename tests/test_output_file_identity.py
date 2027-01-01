"""Offline ordinary-file replacement must not truncate a different file."""
import errno
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from netscope.cli import save_report


class ReportOutputIdentityTests(unittest.TestCase):
    def test_different_regular_file_between_inspection_and_open_is_untouched(self):
        for save_format in ("json", "text", "markdown"):
            with self.subTest(save_format=save_format), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                output = root / "output"
                original_copy = root / "original-copy"
                replacement = root / "replacement"
                original = b"synthetic original file\n"
                other = b"synthetic separate regular file\n"
                output.write_bytes(original)
                replacement.write_bytes(other)
                self.assertFalse(os.path.samestat(output.stat(), replacement.stat()))
                real_open = os.open
                opened = []

                def replace_at_open(filename, flags, mode):
                    self.assertEqual(os.fspath(filename), os.fspath(output))
                    self.assertFalse(opened)
                    os.replace(output, original_copy)
                    os.replace(replacement, output)
                    fd = real_open(filename, flags, mode)
                    opened.append(fd)
                    return fd

                failure = None
                with patch("netscope.cli.os.open", side_effect=replace_at_open) as adapter:
                    try:
                        save_report({"status": "healthy"}, str(output), save_format=save_format)
                    except OSError as exc:
                        failure = exc
                    adapter.assert_called_once()

                self.assertEqual(len(opened), 1)
                with self.assertRaises(OSError) as closed:
                    os.fstat(opened[0])
                self.assertEqual(closed.exception.errno, errno.EBADF)
                self.assertEqual(original_copy.read_bytes(), original)
                self.assertEqual(output.read_bytes(), other)
                self.assertIsInstance(failure, OSError)
                self.assertEqual(str(failure), "Report destination changed before it could be saved.")

    def test_normal_creation_and_same_identity_overwrite_are_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "output.json"
            save_report({"status": "healthy", "note": "long value"}, str(path))
            before = path.stat()
            save_report({"status": "problem"}, str(path))
            after = path.stat()
            self.assertTrue(os.path.samestat(before, after))
            self.assertEqual(before.st_mode, after.st_mode)
            self.assertEqual(path.read_bytes(), b'{\n  "status": "problem"\n}\n')
