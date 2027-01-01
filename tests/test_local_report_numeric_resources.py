"""Status extraction validates JSON syntax without converting unused numbers."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from netscope.local_report_status import MAX_LOCAL_REPORT_BYTES, status_from_local_report

NOTE = "Status only; not a full diagnostic report or a security assessment."


class LocalReportNumericResourcesTests(unittest.TestCase):
    def test_large_ignored_numbers_do_not_depend_on_python_integer_conversion_limit(self):
        token = b"9" * 10000
        cases = (
            (b'{"status":"healthy","metadata":' + token + b"}", "healthy"),
            (b'{"metadata":[{"sample":-' + token + b'}],"status":"limited"}', "limited"),
            (b'{"status":' + token + b'}', "unavailable"),
            (b'{"status":"problem","ignored":1e' + token + b"}", "problem"),
            (b'{"status":-1.25e3}', "unavailable"),
            (b'{"status":"healthy","metadata":[1,2.5,null,true,false]}', "healthy"),
        )
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "report.json"
            for raw, status in cases:
                with self.subTest(size=len(raw), status=status):
                    self.assertLess(len(raw), MAX_LOCAL_REPORT_BYTES)
                    path.write_bytes(raw)
                    with patch("netscope.local_report_status.json.loads", wraps=json.loads) as loads:
                        self.assertEqual(status_from_local_report(str(path)),
                                         {"status": status, "note": NOTE})
                    # The resource property is independent of interpreter
                    # configuration: no ignored integer/float conversion.
                    self.assertIsNone(loads.call_args.kwargs["parse_int"]("9" * 10000))
                    self.assertIsNone(loads.call_args.kwargs["parse_float"]("1e999999"))
                    self.assertEqual(path.read_bytes(), raw)

    def test_ignored_numbers_do_not_loosen_json_syntax_duplicate_or_constant_validation(self):
        large = b"9" * 10000
        cases = (
            b'{"status":"healthy","ignored":01}',
            b'{"status":"healthy","ignored":1e}',
            b'{"status":"healthy","ignored":-}',
            b'{"status":"healthy","ignored":NaN}',
            b'{"status":"healthy","ignored":Infinity}',
            b'{"status":"healthy","ignored":-Infinity}',
            b'{"status":"healthy","ignored":{"a":' + large + b',"a":1}}',
            large,  # non-object root remains invalid
        )
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "report.json"
            for raw in cases:
                with self.subTest(prefix=raw[:35], size=len(raw)):
                    path.write_bytes(raw)
                    with self.assertRaises(ValueError):
                        status_from_local_report(str(path))
                    self.assertEqual(path.read_bytes(), raw)
