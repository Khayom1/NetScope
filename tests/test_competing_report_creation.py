"""A new local output must not truncate a different concurrent creator."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from netscope.cli import save_report


class CompetingReportCreationTests(unittest.TestCase):
    def test_concurrent_creation_of_regular_file_is_preserved(self):
        for report_format in ("json", "text", "markdown"):
            with self.subTest(report_format=report_format), tempfile.TemporaryDirectory() as folder:
                destination = Path(folder) / "output"
                before = b"independently created ordinary local fixture\n"
                native_open = os.open
                seen = []

                def competing_open(filename, flags, mode):
                    self.assertFalse(destination.exists())
                    self.assertEqual(os.fspath(filename), os.fspath(destination))
                    with destination.open("xb") as other:
                        other.write(before)
                    seen.append(destination.stat())
                    return native_open(filename, flags, mode)

                with patch.object(os, "open", side_effect=competing_open) as adapter:
                    failure = None
                    try:
                        save_report({"fixture": "different"}, str(destination), save_format=report_format)
                    except OSError as exc:
                        failure = exc
                    adapter.assert_called_once()
                self.assertEqual(len(seen), 1)
                self.assertTrue(os.path.samestat(destination.stat(), seen[0]))
                # Check the actual filesystem evidence before the error message.
                self.assertEqual(destination.read_bytes(), before)
                self.assertEqual(destination.stat().st_mode, seen[0].st_mode)
                self.assertIsInstance(failure, OSError)
                self.assertEqual(str(failure), "Report destination changed before it could be saved.")

    def test_normal_initial_creation_and_existing_identity_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "ordinary.json"
            save_report({"long": "01234567890123456789"}, str(path))
            first = path.stat()
            self.assertEqual(path.read_bytes(), b'{\n  "long": "01234567890123456789"\n}\n')
            save_report({"ok": 1}, str(path))
            second = path.stat()
            self.assertTrue(os.path.samestat(first, second))
            self.assertEqual(first.st_mode, second.st_mode)
            self.assertEqual(path.read_bytes(), b'{\n  "ok": 1\n}\n')

    def test_disappearing_existing_file_is_not_recreated(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "existing.json"
            saved = path.with_name("saved-before-open.json")
            before = b"previously inspected synthetic file\n"
            path.write_bytes(before)
            native_open = os.open

            def disappearing_open(filename, flags, mode):
                path.rename(saved)
                return native_open(filename, flags, mode)

            with patch.object(os, "open", side_effect=disappearing_open):
                with self.assertRaises(OSError):
                    save_report({"fixture": 1}, str(path))
            self.assertEqual(saved.read_bytes(), before)
            self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
