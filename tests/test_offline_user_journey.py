"""Cross-interface acceptance journeys using synthetic observations, not probes.

Run: python -m unittest discover -s tests -p test_offline_user_journey.py -v
Python 3.10+; optional Node.js section runs the production Web script in a VM,
not a browser. All fixtures and generated evidence remain local and temporary.
"""
from __future__ import annotations

import copy
import io
import itertools
import json
import os
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import unittest
from contextlib import ExitStack, redirect_stdout, redirect_stderr, contextmanager
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from netscope import cli, smart, web
from netscope.status_locale import localized_status_text

HOST = "journey-private.invalid"
ADDRESS = "192.0.2.34"  # documentation-only network
CANARY = "JOURNEY_RAW_ONLY_73"
NOTE = "Status only; not a full diagnostic report or a security assessment."
PAGE = Path(__file__).resolve().parents[1] / "netscope" / "static" / "index.html"
JS = Path(__file__).with_name("fixtures") / "offline_journey_web.cjs"


@dataclass(frozen=True)
class Journey:
    name: str
    dns: bool
    tcp: bool
    https: int | str
    ping: str
    status: str

    def observations(self):
        dns = {"host": HOST, "ok": self.dns, "elapsed_ms": 9.25}
        if self.dns:
            dns["addresses"] = [ADDRESS]
        else:
            dns["error"] = "Synthetic resolver observation " + CANARY
        tcp = {"host": HOST, "port": 443, "open": self.tcp, "elapsed_ms": 11.0}
        if not self.tcp:
            tcp["error"] = "TCP connection reported a refusal"
        ping = {"host": HOST, "ok": self.ping == "clean"}
        if self.ping == "unavailable":
            ping["error"] = "ping command permission denied"
        elif self.ping == "clean":
            ping.update(returncode=0, statistics={"packet_loss_percent": 0.0,
                        "min_ms": 8.0, "avg_ms": 11.0, "max_ms": 14.0},
                        output=CANARY)
        elif self.ping == "loss":
            ping.update(returncode=1, statistics={"packet_loss_percent": 33.3,
                        "min_ms": 120.0, "avg_ms": 174.0, "max_ms": 220.0},
                        output=CANARY)
        else:
            raise AssertionError("Unknown fixture ping outcome")
        return dns, tcp, ping


JOURNEYS = (
    Journey("clean-response", True, True, 200, "clean", "healthy"),
    Journey("application-503-response", True, True, 503, "clean", "healthy"),
    Journey("final-302-response", True, True, 302, "loss", "healthy"),
    Journey("independent-tcp-refusal", True, False, 200, "clean", "healthy"),
    Journey("dns-failed-https-responded", False, True, 200, "loss", "limited"),
    Journey("certificate-verification", True, True, "certificate", "unavailable", "limited"),
    Journey("all-connectivity-checks-failed", False, False, "timeout", "unavailable", "problem"),
    Journey("ping-permission-no-network-verdict", True, True, 200, "unavailable", "healthy"),
)


class ProbeEscape(BaseException):
    """Cannot be swallowed by product code handling ordinary exceptions."""


@contextmanager
def denied_io():
    blocked = []
    def deny(*args, **kwargs):
        blocked.append(1)
        raise ProbeEscape("Offline journey attempted unapproved I/O")
    with ExitStack() as stack:
        for module, names in (
            (socket, ("socket", "socketpair", "create_connection", "getaddrinfo",
                      "gethostbyname", "gethostbyname_ex", "gethostbyaddr")),
            (subprocess, ("Popen", "run", "check_call", "check_output", "call")),
            (os, tuple(n for n in ("system", "posix_spawn", "posix_spawnp", "spawnv", "spawnve",
                                   "spawnvp", "spawnvpe", "fork", "forkpty", "execv", "execve",
                                   "execl", "execle", "execlp", "execlpe", "execvp", "execvpe")
                       if hasattr(os, n))),
        ):
            for name in names:
                if hasattr(module, name):
                    stack.enter_context(patch.object(module, name, side_effect=deny))
        # Block even an accidentally unpatched HTTPS path at the entry adapter.
        stack.enter_context(patch.object(smart, "urlopen", side_effect=deny))
        yield
    if blocked:
        raise ProbeEscape("Offline journey attempted blocked I/O")


@contextmanager
def fixture_probes(journey):
    """Inject only observations; run real aggregation, findings and interfaces."""
    dns, tcp, ping = journey.observations()
    calls = []
    def dns_probe(host, family=socket.AF_UNSPEC):
        calls.append(("dns", host, family))
        return copy.deepcopy(dns), None
    def tcp_probe(host, port, timeout):
        calls.append(("tcp", host, port, timeout))
        return copy.deepcopy(tcp)
    def ping_probe(host, count, timeout):
        calls.append(("ping", host, count, timeout))
        return copy.deepcopy(ping)
    @contextmanager
    def response(code):
        yield SimpleNamespace(status=code)
    def https_probe(request, timeout):
        calls.append(("https", request.full_url, request.get_method(), timeout))
        value = journey.https
        if value == "certificate":
            raise URLError(ssl.SSLCertVerificationError(1, CANARY))
        if value == "timeout":
            raise URLError(TimeoutError(CANARY))
        if value == 503:
            # Exercise the adapter's real HTTPError path, not a generic false.
            raise HTTPError(request.full_url, value, "Service unavailable", {}, io.BytesIO(b"unused"))
        return response(value)
    with ExitStack() as stack:
        stack.enter_context(denied_io())
        stack.enter_context(patch.object(cli, "_dns_lookup_with_reason", side_effect=dns_probe))
        stack.enter_context(patch.object(cli, "check_port", side_effect=tcp_probe))
        stack.enter_context(patch.object(cli, "ping_host", side_effect=ping_probe))
        stack.enter_context(patch.object(smart, "urlopen", side_effect=https_probe))
        # The aggregator times the complete fixture diagnosis.
        clock = itertools.count(0)
        stack.enter_context(patch.object(smart.time, "perf_counter", side_effect=lambda: next(clock) / 1000))
        yield calls


def cli_call(*args):
    """Actual module-entry wrapper and parser; no executable launch."""
    out, err = io.StringIO(), io.StringIO()
    code = 0
    with patch.object(sys, "argv", ["netscope", *args]), redirect_stdout(out), redirect_stderr(err):
        try:
            cli._run_cli()
        except SystemExit as failure:
            code = failure.code
    return code, out.getvalue(), err.getvalue()


class InMemoryHandler(web.Handler):
    def setup(self):
        self.rfile, self.wfile = io.BytesIO(self.request), io.BytesIO()
    def finish(self):
        self.response = self.wfile.getvalue()
    def log_message(self, *_):
        pass


def web_reply(method, path, body=None):
    """Exact HTTP request/response parsing; never bind or connect a socket."""
    data = b"" if body is None else json.dumps(body).encode("utf-8")
    port = web.PORT
    raw = (f"{method} {path} HTTP/1.0\r\nHost: localhost:{port}\r\n"
           f"Origin: http://localhost:{port}\r\nContent-Type: application/json\r\n"
           f"Content-Length: {len(data)}\r\n\r\n").encode("ascii") + data
    with patch.object(web, "_request_times", {}):
        handler = InMemoryHandler(raw, ("127.0.0.1", 12501),
                                  SimpleNamespace(server_port=port))
    head, payload = handler.response.split(b"\r\n\r\n", 1)
    first, *lines = head.decode("iso-8859-1").split("\r\n")
    headers = dict(line.split(": ", 1) for line in lines)
    if int(headers["Content-Length"]) != len(payload):
        raise AssertionError("HTTP body length does not agree with its header")
    return int(first.split()[1]), headers, payload


def decode_saved(path, fmt):
    """Read the actual saved document, not the command's in-memory report."""
    text = path.read_text(encoding="utf-8")
    if fmt == "text":
        head = "NetScope Report\n" + "=" * 40 + "\n"
        if not text.startswith(head):
            raise AssertionError("Saved text lacks its required report header")
        text = text[len(head):]
    elif fmt == "markdown":
        if not text.startswith("# NetScope Report\n\n") or "It is not redacted." not in text:
            raise AssertionError("Markdown full-report privacy warning missing")
        split = text.split("\n\n", 2)
        lines = split[2].splitlines()
        if not lines or not all(l.startswith("    ") for l in lines):
            raise AssertionError("Markdown JSON must be literal indented data")
        text = "\n".join(l[4:] for l in lines)
    return json.loads(text)


class OfflineJourneyTests(unittest.TestCase):
    def assert_calls(self, calls, count=1):
        sequence = [("dns", HOST, socket.AF_UNSPEC), ("tcp", HOST, 443, 3.0),
                    ("https", "https://" + HOST + "/", "HEAD", 3.0),
                    ("ping", HOST, 3, 3)]
        self.assertEqual(calls, sequence * count)

    def assert_summary(self, summary, status):
        self.assertEqual(summary, {"status": status, "note": NOTE})
        for secret in (HOST, ADDRESS, CANARY):
            self.assertNotIn(secret, json.dumps(summary, ensure_ascii=False))

    def assert_success(self, result, j):
        self.assertEqual(result["host"], HOST)
        self.assertEqual(result["status"], j.status)
        checks = result["checks"]
        self.assertEqual(set(checks), {"dns", "tcp_443", "https", "ping"})
        self.assertIs(checks["dns"]["ok"], j.dns)
        self.assertIs(checks["tcp_443"]["open"], j.tcp)
        self.assertIs(checks["https"]["ok"], isinstance(j.https, int))
        self.assertEqual(checks["https"].get("status_code"),
                         j.https if isinstance(j.https, int) else None)
        self.assertTrue(result["findings"])
        self.assertTrue(all(set(f) == {"title", "why", "action"} and
                            all(isinstance(s, str) and s.strip() for s in f.values())
                            for f in result["findings"]))

    def make_journey(self, folder, journey, lang):
        """One exported report, all formats, one status-only view, matching Web response."""
        base = ["diagnose", HOST, "--lang", lang, "--json"]
        # CLI/JSON, Text, Markdown, and the ordinary live restricted export.
        reports = []
        with fixture_probes(journey) as calls:
            for fmt in ("json", "text", "markdown"):
                path = folder / ("report-" + fmt + ".data")
                code, out, err = cli_call(*base, "--output", str(path), "--save-format", fmt)
                self.assertEqual(code, 0)
                report = json.loads(out)
                self.assert_success(report, journey)
                self.assertEqual(decode_saved(path, fmt), report)
                self.assertIn("Saved report:", err)
                self.assertIn(HOST, path.read_text(encoding="utf-8"))
                reports.append(report)
            share = folder / "status-restricted.json"
            code, out, err = cli_call(*base, "--status-only", "--output", str(share))
            self.assertEqual(code, 0)
            summary = json.loads(out)
            self.assert_summary(summary, journey.status)
            self.assertEqual(json.loads(share.read_text(encoding="utf-8")), summary)
            self.assertEqual(err.strip(), "Saved status-only report.")
            for secret in (str(folder), HOST, ADDRESS, CANARY):
                self.assertNotIn(secret, out + err + share.read_text(encoding="utf-8"))
            status, headers, body = web_reply("POST", "/api/run",
                        {"action": "diagnose", "host": HOST, "lang": lang})
            self.assertEqual(status, 200)
            self.assertEqual(headers["Content-Type"], "application/json; charset=utf-8")
            self.assertEqual(headers["Cache-Control"], "no-store")
            envelope = json.loads(body.decode("utf-8"))
            self.assertEqual(envelope, {"ok": True, "action": "diagnose", "result": reports[0]})
            self.assert_calls(calls, 5)
        self.assertEqual(reports[0], reports[1])
        self.assertEqual(reports[0], reports[2])
        path = folder / "report-json.data"
        private_before = path.read_bytes()
        with denied_io():
            code, out, err = cli_call("report-status", str(path))
            self.assertEqual((code, err), (0, ""))
            self.assertEqual(json.loads(out), summary)
            code, out, err = cli_call("report-status", str(share), "--locale", lang, "--utf8")
            self.assertEqual((code, err), (0, ""))
            text = out.strip()
            self.assertEqual(text, localized_status_text(journey.status, lang))
        self.assertEqual(path.read_bytes(), private_before)
        return {"id": journey.name, "language": lang, "host": HOST,
                "envelope": envelope, "summary": summary, "summaryText": text}

    def test_full_cli_file_and_http_journeys(self):
        cases = []
        with tempfile.TemporaryDirectory(prefix="netscope-acceptance-") as scratch:
            for j in JOURNEYS:
                for lang in ("en", "tg", "ru"):
                    with self.subTest(fixture=j.name, language=lang):
                        folder = Path(scratch) / (j.name + "-Хайём " + lang)
                        folder.mkdir()
                        cases.append(self.make_journey(folder, j, lang))
            # A regular file or no status should never turn into fictional findings.
            unknown = Path(scratch) / "unknown.json"
            unknown.write_text(json.dumps({"status": CANARY, "host": HOST}), encoding="utf-8")
            bad = Path(scratch) / "invalid.json"
            bad.write_text('{"status":"healthy","status":"problem","host":"' + CANARY + '"}', encoding="utf-8")
            with denied_io():
                code, out, err = cli_call("report-status", str(unknown))
                self.assertEqual((code, err), (0, ""))
                self.assert_summary(json.loads(out), "unavailable")
                code, out, err = cli_call("report-status", str(bad), "--locale", "tg", "--utf8")
                self.assertEqual(code, 1)
                self.assertEqual(out, "")
                self.assertTrue(err.strip())
                self.assertNotIn(CANARY, err)
                self.assertNotIn(str(bad), err)
        self.assertEqual(len(cases), len(JOURNEYS)*3)
        self._execute_web_model(cases)

    def _execute_web_model(self, cases):
        # Test suite remains usable on Python-only devices. Deliberate Web VM
        # validation may be required independently by invoking -k web_vm_gate.
        if not shutil.which("node"):
            print("SKIP Web response-model portion: Node.js unavailable; CLI/HTTP journeys passed.", file=sys.stderr)
            return
        self._require_web_model(cases)

    def _require_web_model(self, cases):
        result = subprocess.run([shutil.which("node"), str(JS), str(PAGE)],
                    input=json.dumps(cases).encode("utf-8"), capture_output=True, timeout=25)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", errors="replace"))
        proof = json.loads(result.stdout.decode("utf-8"))
        exports = proof.pop("exports")
        self.assertEqual(proof, {"journeys": len(cases), "rejected": 3, "cleared": len(cases)})
        self.assertEqual(len(exports), len(cases))
        # Capture simulated browser download bytes, then feed them back through
        # the real CLI reader. No claimed native file download or clipboard I/O.
        with tempfile.TemporaryDirectory(prefix="netscope-journey-reimport-") as scratch:
            for i, (case, exported) in enumerate(zip(cases, exports)):
                self.assertEqual((exported["id"], exported["language"]),
                                 (case["id"], case["language"]))
                for kind in ("full", "status"):
                    path = Path(scratch) / f"web-export-{i}-{kind}.json"
                    path.write_bytes(exported[kind].encode("utf-8"))
                    before = path.read_bytes()
                    with denied_io():
                        code, out, err = cli_call("report-status", str(path))
                    self.assertEqual((code, err), (0, ""))
                    self.assertEqual(json.loads(out), case["summary"])
                    self.assertEqual(path.read_bytes(), before)

    @unittest.skipUnless(shutil.which("node"), "Node.js required for isolated Web response acceptance")
    def test_web_vm_gate(self):
        # A separately visible skipped gate avoids misreporting the optional
        # dependency as validated on Android/Python-only devices.
        # This self-contained negative/positive path checks the actual Web
        # fixture helper without duplicating the full matrix above.
        with tempfile.TemporaryDirectory(prefix="netscope-web-model-") as folder:
            case = self.make_journey(Path(folder), JOURNEYS[0], "en")
        self._require_web_model([case])


if __name__ == "__main__":
    unittest.main()
