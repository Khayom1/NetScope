"""A failed UTF-8 report encoding must not truncate local evidence."""
import builtins
import io
import json
import os
import stat
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from netscope import cli


def fixture_data(host):
    return {"host": host, "ok": False, "error": "ordinary encoding fixture"}


class ReportSaveEncodingTests(unittest.TestCase):
    def assert_guarded_save(self, host, data, path, fmt):
        raw_stdout = io.BytesIO()
        stderr = io.StringIO()
        before = path.read_bytes() if path.exists() else None
        mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else None
        with io.TextIOWrapper(raw_stdout, encoding="utf-8", errors="strict") as stdout:
            with (
                patch.object(sys, "argv", [
                    "netscope", "dns", host, "--json", "--output", str(path),
                    "--save-format", fmt,
                ]),
                patch.object(cli, "dns_lookup", return_value=data) as lookup,
                patch.object(cli, "open", wraps=builtins.open, create=True) as opened,
                patch("socket.getaddrinfo", side_effect=AssertionError("no native resolver")),
                patch("socket.create_connection", side_effect=AssertionError("no native connect")),
                patch("socket.socket", side_effect=AssertionError("no native socket")),
                patch("subprocess.run", side_effect=AssertionError("no native process")),
                redirect_stdout(stdout), redirect_stderr(stderr),
                self.assertRaises(SystemExit) as error,
            ):
                cli.main()
            lookup.assert_called_once()
            opened.assert_not_called()
            self.assertEqual(error.exception.code, 1)
            stdout.flush()
            self.assertEqual(json.loads(raw_stdout.getvalue().decode("utf-8")), data)
            self.assertEqual(stderr.getvalue(),
                             "Could not save report: Report text cannot be encoded as UTF-8. "
                             "The destination was not changed.\n")
        if before is None:
            self.assertFalse(path.exists())
        else:
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), mode)

    def test_unencodable_reports_refuse_before_open(self):
        with tempfile.TemporaryDirectory() as folder:
            # An ordinary synthetic non-Unicode character can originate in a
            # POSIX argv decoded with surrogateescape, or from a native adapter.
            host = "ordinary-fixture" + "\udcff"
            data = fixture_data(host)
            for fmt in ("json", "text", "markdown"):
                for exists in (False, True):
                    with self.subTest(format=fmt, exists=exists):
                        path = Path(folder) / f"report-{fmt}-{exists}.out"
                        if exists:
                            path.write_bytes(b"previous local fixture report\n")
                            os.chmod(path, 0o640)
                        self.assert_guarded_save(host, data, path, fmt)

    def test_valid_multilingual_reports_preserve_literal_bytes_and_existing_mode(self):
        data = fixture_data("Ҷавоб нест 🌿")
        payload = json.dumps(data, indent=2, ensure_ascii=False)
        expected = {
            "json": payload + "\n",
            "text": "NetScope Report\n" + "=" * 40 + "\n" + payload + "\n",
            "markdown": (
                "# NetScope Report\n\n"
                "Review before sharing: this report can contain hostnames, addresses and error details. "
                "It is not redacted.\n\n"
                + "\n".join("    " + line for line in payload.split("\n")) + "\n"
            ),
        }
        with tempfile.TemporaryDirectory() as folder:
            for fmt, content in expected.items():
                with self.subTest(format=fmt):
                    path = Path(folder) / f"report-{fmt}.out"
                    path.write_bytes(b"previous fixture\n")
                    os.chmod(path, 0o640)
                    mode = stat.S_IMODE(path.stat().st_mode)
                    cli.save_report(data, str(path), save_format=fmt)
                    self.assertEqual(path.read_bytes(), content.encode("utf-8"))
                    self.assertEqual(stat.S_IMODE(path.stat().st_mode), mode)
