"""Keep the offline example in sync with the real JSON summary entry point."""

import io
import json
import runpy
import socket
import sys
import unittest
from contextlib import nullcontext, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from netscope import cli


class ExampleSummaryTests(unittest.TestCase):
    def test_documented_example_matches_mocked_cli_summary(self):
        example_path = Path(__file__).resolve().parents[1] / "report.example.json"
        example = json.loads(example_path.read_text(encoding="utf-8"))
        stdout = io.StringIO()
        stderr = io.StringIO()
        with (
            patch.object(sys, "argv", ["netscope", "summary", "--host", "example.test", "--json"]),
            patch.object(cli.platform, "system", return_value="ExampleOS"),
            patch.object(cli.platform, "python_version", return_value="3.12.0"),
            patch.object(cli.time, "perf_counter", side_effect=[1.0, 1.0124, 2.0, 2.0182]),
            patch.object(cli.socket, "getaddrinfo", return_value=[
                (socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", ("192.0.2.10", 0))
            ]) as dns,
            patch.object(cli.socket, "create_connection", return_value=nullcontext()) as tcp,
            redirect_stdout(stdout),
            redirect_stderr(stderr),
        ):
            runpy.run_module("netscope", run_name="__main__", alter_sys=True)

        dns.assert_called_once_with("example.test", None, socket.AF_UNSPEC, socket.SOCK_STREAM)
        self.assertEqual(tcp.call_count, 1)
        self.assertEqual(stderr.getvalue(), "")
        self.assertEqual(json.loads(stdout.getvalue()), example)
