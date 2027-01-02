"""Offline fixture adapters for the real CLI diagnostics. Standalone, single-threaded use only.

Callers must decode the whole corpus before replay. Only adapter observations, not
arbitrary targets, commands, native text, or expectations, enter the diagnostic path.
Nothing installs an adapter at import time.
"""
from contextlib import ExitStack, nullcontext
from itertools import count
from types import SimpleNamespace
from unittest.mock import patch
from urllib.error import HTTPError, URLError
import io
import ipaddress
import socket
import ssl
import subprocess
import threading

from . import cli, smart
from .scenario_lab_schema import _INPUTS, validate_observation

_HOST = "fixture.invalid"
_URL = "https://fixture.invalid/"
_V4, _V6A, _V6B = "192.0.2.1", "2001:db8::1", "2001:db8::2"
_SYSTEM = {"linux": "Linux", "darwin": "Darwin", "windows": "Windows"}
_CLOCK_STEP = 0.125
_LOCK = threading.Lock()


class ReplayError(RuntimeError):
    """Fixed-text fail-closed replay contract error (contains no data)."""


def _require(condition):
    if not condition:
        raise ReplayError("invalid_replay_observation")


def _denied(*args, **kwargs):
    raise ReplayError("unplanned_native_operation")


def _inputs(case):
    # No recipe is configurable. Keep a fresh snapshot and drop expectations
    # before touching the adapters. The public decoder validated expect.
    if type(case) is not dict or case.keys() != ({*_INPUTS, "expect"}):
        raise ReplayError("invalid_replay_case")
    result = {}
    for name, allowed in _INPUTS.items():
        value = case[name]
        if type(value) is not str or value not in allowed:
            raise ReplayError("invalid_replay_case")
        result[name] = value
    return result


def _temporary():
    return socket.gaierror(socket.EAI_AGAIN, "synthetic temporary resolver failure")


def _secure_error(category):
    return {
        "tls": ssl.SSLError(1, "synthetic TLS error"),
        "cert": ssl.SSLCertVerificationError(1, "synthetic certificate error"),
        "timeout": TimeoutError(),
    }[category]


class _Harness:
    def __init__(self, options):
        self.options = options
        self.trace = []
        self.expected = ["dns", "tcp", "https", "ping"]
        if options["ipv6"] != "not_requested":
            self.expected.append("ipv6_dns")
            if options["ipv6"] != "empty":
                self.expected.append("ipv6_tcp_1")
            if options["ipv6"] == "second_reachable":
                self.expected.append("ipv6_tcp_2")

    def record(self, kind):
        i = len(self.trace)
        _require(i < len(self.expected) and kind == self.expected[i])
        self.trace.append(kind)

    def resolve(self, host, service, family, socktype):
        _require(host == _HOST and service is None and socktype == socket.SOCK_STREAM)
        _require(family in (socket.AF_UNSPEC, socket.AF_INET6))
        if family == socket.AF_INET6:
            self.record("ipv6_dns")
            mode = self.options["ipv6"]
            addresses = [] if mode == "empty" else ([_V6B, _V6A] if mode == "second_reachable" else [_V6A])
        else:
            self.record("dns")
            mode = self.options["dns"]
            if mode == "permission":
                raise PermissionError()
            if mode == "timeout":
                raise TimeoutError()
            if mode == "temporary":
                raise _temporary()
            addresses = {"empty": [], "ipv4": [_V4], "ipv6": [_V6A], "mixed": [_V6A, _V4]}[mode]
        return [(socket.AF_INET if address == _V4 else socket.AF_INET6,
                 socket.SOCK_STREAM, socket.IPPROTO_TCP, "",
                 (address, 0) if address == _V4 else (address, 0, 0, 0))
                for address in addresses]

    def connect(self, address, *, timeout):
        _require(timeout == 1.0 and type(address) is tuple and len(address) == 2 and address[1] == 443)
        target = address[0]
        if target == _HOST:
            self.record("tcp")
            error = {"refused": ConnectionRefusedError, "timeout": TimeoutError,
                     "resolver": _temporary, "permission": PermissionError}.get(self.options["tcp"])
            if error is not None:
                raise error()
        else:
            _require(target in (_V6A, _V6B))
            self.record("ipv6_tcp_1" if target == _V6A else "ipv6_tcp_2")
            if self.options["ipv6"] == "unreachable" or (
                    self.options["ipv6"] == "second_reachable" and target == _V6A):
                raise ConnectionRefusedError()
        return nullcontext()

    def head(self, request, *, timeout):
        _require(timeout == 1.0 and request.full_url == _URL and request.get_method() == "HEAD"
                 and request.data is None and request.header_items() == [("User-agent", "NetScope/0.3.0")])
        self.record("https")
        mode = self.options["https"]
        if mode == "http403" or mode == "http504":
            raise HTTPError(_URL, int(mode[4:]), "synthetic HTTP response", {}, io.BytesIO())
        if mode == "http200" or mode == "invalid_status":
            return nullcontext(SimpleNamespace(status=200 if mode == "http200" else None))
        raise URLError(_secure_error(mode))

    def ping(self, command, *, capture_output, text, timeout):
        platform = self.options["platform"]
        windows = platform == "windows"
        args = ["-n", "3", "-w", "1000"] if windows else ["-c", "3", "-W", "1000" if platform == "darwin" else "1"]
        _require(type(command) is list and command == ["ping", *args, _HOST]
                 and capture_output is True and text is (not windows) and timeout == 8)
        self.record("ping")
        mode = self.options["ping"]
        if mode == "missing":
            raise FileNotFoundError()
        if mode == "timeout":
            raise subprocess.TimeoutExpired(command, timeout)
        if mode == "permission":
            raise PermissionError()
        if mode == "decode_error":
            # Windows decodes BOTH streams in _run_native_capture; POSIX normally
            # decodes via subprocess.run(text=True). Exercise those two boundaries.
            if windows:
                return subprocess.CompletedProcess(command, 0, b"(0% loss)", b"\xff")
            raise UnicodeDecodeError("ascii", b"\xff", 0, 1, "synthetic native bytes")
        code, output = 0, ""
        if mode == "interrupted":
            code = 0xC000013A if windows else -2
        elif mode != "blank":
            received, loss = {"success": (3, 0), "partial": (2, 33),
                              "no_reply": (0, 100), "conflicting": (0, 100), "measured_nonzero": (3, 0)}[mode]
            code = 1 if mode in ("no_reply", "measured_nonzero") else 0
            if windows:
                output = f"Packets: Sent = 3, Received = {received}, Lost = {3-received} ({loss}% loss),\r\n"
            else:
                # BSD-style integral outcomes can be printed with a decimal.
                display = f"{loss}.0" if platform == "darwin" and loss in (0, 100) else str(loss)
                output = f"3 packets transmitted, {received} packets received, {display}% packet loss\n"
        return subprocess.CompletedProcess(command, code, output.encode("ascii") if windows else output,
                                           b"" if windows else "")

    def install(self, stack):
        # Deny raw fall-through in either module. Platform/clock/locale doubles
        # are module-local, so other modules never see a fabricated clock or OS.
        for obj, name, stub in [(socket, "socket", _denied), (subprocess, "Popen", _denied),
                                (socket, "getaddrinfo", self.resolve),
                                (socket, "create_connection", self.connect),
                                (subprocess, "run", self.ping), (smart, "urlopen", self.head)]:
            stack.enter_context(patch.object(obj, name, stub))
        clock = count()
        timer = SimpleNamespace(perf_counter=lambda: next(clock) * _CLOCK_STEP)
        for module in (cli, smart):
            stack.enter_context(patch.object(module, "time", timer))
        stack.enter_context(patch.object(cli, "platform", SimpleNamespace(system=lambda: _SYSTEM[self.options["platform"]])))
        def encoding(set_locale):
            _require(set_locale is False)
            return "ascii"
        stack.enter_context(patch.object(cli, "locale", SimpleNamespace(getpreferredencoding=encoding)))


def _reason(raw, success, errors):
    if raw[success] is True:
        _require("error" not in raw)
        return "none"
    _require(raw[success] is False and raw.get("error") in errors)
    return errors[raw["error"]]


def _ping_reason(ping):
    # The return code belongs to the native command, not to the network.
    # Measured statistics survive even when the command reported an error.
    code = ping.get("returncode")
    if type(code) is int:
        if cli._native_interrupted(code, cli.platform.system() == "Windows"):
            return "interrupted"
        if code != 0:
            return "nonzero_exit"
        return "none" if ping.get("statistics") else "no_measurements"
    observed = {
        "ping command not found": "missing", "ping command timed out": "timeout",
        "ping command permission denied": "permission",
        "ping command output could not be decoded": "decode_error",
    }
    _require(code is None and ping.get("error") in observed)
    return observed[ping["error"]]


def _project(report, ipv6, trace):
    """Project only actual core observations, without reading any scenario outcome."""
    checks = report["checks"]
    dns, tcp, https, ping = (checks[k] for k in ("dns", "tcp_443", "https", "ping"))
    _require(report.get("host") == _HOST and report["status"] in ("healthy", "limited", "problem"))
    addresses = dns.get("addresses", [])
    _require(type(addresses) is list and set(addresses) <= {_V4, _V6A})
    versions = [ipaddress.ip_address(a).version for a in addresses]
    v4, v6 = versions.count(4), versions.count(6)
    _require(v4 <= 1 and v6 <= 1)
    loss = ping.get("statistics", {}).get("packet_loss_percent")
    if loss is not None:
        _require(type(loss) in (int, float) and 0 <= loss <= 100 and int(loss) == loss)
        loss = int(loss)
    _require(type(ping["ok"]) is bool)
    evidence = ("unavailable" if loss is None else
                "contradictory" if loss == 100 and ping.get("returncode") == 0 else "observed")
    outcome = "not_requested"
    if ipv6 is not None:
        _require(ipv6.get("host") == _HOST and type(ipv6["dns_available"]) is bool
                 and type(ipv6["connectivity_available"]) is bool)
        if ipv6["connectivity_available"]:
            _require(ipv6["dns_available"] and ipv6["tcp_443_reachable"] is True)
            _require(trace[-1] == {_V6A: "ipv6_tcp_1", _V6B: "ipv6_tcp_2"}.get(ipv6["tested_address"]))
            outcome = "reachable"
        else:
            outcome = "unreachable" if ipv6["dns_available"] else "dns_unavailable"
    return {
        "smart_status": report["status"], "dns_ok": dns["ok"], "dns_ipv4_count": v4,
        "dns_ipv6_count": v6, "dns_families": ("mixed" if v4 and v6 else "v4" if v4 else "v6" if v6 else "none"),
        "dns_reason": _reason(dns, "ok", {"DNS lookup returned no addresses": "empty",
            "DNS lookup timed out": "timeout", "DNS lookup access was denied locally": "permission",
            str(_temporary()): "temporary"}),
        "tcp_open": tcp["open"], "tcp_reason": _reason(tcp, "open", {
            "TCP connection reported a refusal": "refused", "TCP connection timed out": "timeout",
            "TCP connection access was denied locally": "permission",
            "TCP connection reported a name-resolution error": "resolver"}),
        "https_ok": https["ok"], "http_status": https.get("status_code"), "https_reason": _reason(https, "ok", {
            str(_secure_error("tls")): "tls", str(_secure_error("cert")): "cert",
            "HTTPS request timed out": "timeout", "HTTPS exchange did not produce a usable HTTP response": "invalid_status"}),
        "ping_ok": ping["ok"], "loss_percent": loss, "ping_evidence": evidence, "ping_reason": _ping_reason(ping),
        "gateway": "unavailable", "ipv6_outcome": outcome,
        "ipv6_attempts": sum(kind in ("ipv6_tcp_1", "ipv6_tcp_2") for kind in trace),
    }


def replay_case_with_trace(validated_case: dict) -> tuple[dict, tuple[str, ...]]:
    opts = _inputs(validated_case)
    if (threading.current_thread() is not threading.main_thread()
            or threading.active_count() != 1 or not _LOCK.acquire(blocking=False)):
        raise ReplayError("standalone_replay_required")
    try:
        harness = _Harness(opts)
        with ExitStack() as stack:
            harness.install(stack)
            report = smart.diagnose(_HOST, timeout=1.0, lang="en")
            ipv6 = None if opts["ipv6"] == "not_requested" else cli.ipv6_check(_HOST, timeout=1.0)
            _require(harness.trace == harness.expected)
            trace = tuple(harness.trace)
            observation = _project(report, ipv6, trace)
            _require(validate_observation(observation))
            return observation, trace
    finally:
        _LOCK.release()


def replay_case(validated_case: dict) -> dict:
    return replay_case_with_trace(validated_case)[0]
