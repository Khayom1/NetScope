"""Test offline report writing; no diagnostic probes."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from netscope.cli import save_report


class RegularReportOutputTests(unittest.TestCase):
    def test_regular_file_creation_and_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "out.json"
            save_report({"status": "healthy", "note": "long value"}, str(path))
            save_report({"status": "problem"}, str(path))
            self.assertEqual(path.read_text(encoding="utf-8"), '{\n  "status": "problem"\n}\n')
            if os.name == "posix":
                self.assertEqual(path.stat().st_mode & 0o077, 0)

    def test_symlink_target_never_truncated(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            target = root / "fixture"
            target.write_text("untouched", encoding="utf-8")
            link = root / "out"
            try:
                link.symlink_to(target)
            except OSError:
                self.skipTest("symlink not available")
            with self.assertRaises(OSError):
                save_report({"status": "healthy"}, str(link))
            self.assertEqual(target.read_text(encoding="utf-8"), "untouched")
            self.assertTrue(link.is_symlink())

    @unittest.skipUnless(hasattr(os, "mkfifo"), "FIFO not available")
    def test_fifo_rejected_without_blocking(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "pipe"
            os.mkfifo(path)
            result = subprocess.run(
                [sys.executable, "-c",
                 "from netscope.cli import save_report; import sys\n"
                 "try: save_report({'status':'healthy'},sys.argv[1])\n"
                 "except OSError: sys.exit(9)",
                 str(path)],
                timeout=3, capture_output=True, check=False,
            )
            self.assertEqual(result.returncode, 9, result.stderr)

    def test_directory_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "output"
            path.mkdir()
            with self.assertRaises(OSError):
                save_report({"status": "healthy"}, str(path))
            self.assertTrue(path.is_dir())


if __name__ == "__main__":
    unittest.main()
