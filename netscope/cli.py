from __future__ import annotations

import argparse
import errno
import io
import json
import locale
import math
import os
import platform
import re
import shutil
import socket
import stat
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, TextIO

from . import __version__ as VERSION


SAVED_REPORT_FORMATS = ("json", "text", "markdown")

# English, ASCII-only help for the existing offline presentation choices.
# The locale catalogs and command validation remain unchanged.
_OFFLINE_LOCALE_NAMES = (
    ("en", "English"),
    ("tg", "Tajik"),
    ("ru", "Russian"),
    ("uz", "Uzbek (Latin script)"),
    ("tr", "Turkish"),
    ("es", "Spanish"),
    ("fr", "French"),
    ("de", "German"),
    ("pt", "Portuguese"),
    ("it", "Italian"),
    ("id", "Indonesian"),
    ("az", "Azerbaijani (Latin script)"),
    ("zh", "Simplified Chinese"),
    ("hi", "Hindi"),
    ("ja", "Japanese"),
)
_OFFLINE_LOCALE_HELP = "\n".join((
    "Available CLI locale codes:",
    *(f"  {code}  {name}" for code, name in _OFFLINE_LOCALE_NAMES),
    "",
    "Use CLI codes, not Web language tags:",
    "  uz (Web tag: uz-Latn)",
    "  zh (Web tag: zh-Hans)",
    "",
    "Language coverage:",
    "  Guide and saved-status text: all 15.",
    "  Read error: explicit CLI locale.",
    "  Help and usage errors: English.",
    "  Diagnosis explanations: en, tg, ru.",
    "  Other Web locales: English fallback.",
))


def get_local_ip() -> str:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("1.1.1.1", 80))
        return str(sock.getsockname()[0])
    except OSError:
        return "unavailable"
    finally:
        sock.close()


def dns_lookup(host: str, family: int = socket.AF_UNSPEC) -> dict[str, Any]:
    return _dns_lookup_with_reason(host, family)[0]


def _dns_lookup_with_reason(
    host: str, family: int = socket.AF_UNSPEC,
) -> tuple[dict[str, Any], str | None]:
    """Resolve once and keep the optional diagnostic reason out of raw reports."""
    started = time.perf_counter()
    try:
        results = socket.getaddrinfo(host, None, family, socket.SOCK_STREAM)
        addresses = sorted({item[4][0] for item in results})
        result = {"host": host, "ok": bool(addresses), "addresses": addresses,
                  "elapsed_ms": round((time.perf_counter() - started) * 1000, 2)}
        if not addresses:
            # An empty resolver result is not evidence of a missing DNS record:
            # getaddrinfo reports usable addresses, not authoritative DNS status.
            prefix = "IPv6 DNS lookup" if family == socket.AF_INET6 else "DNS lookup"
            result["error"] = prefix + " returned no addresses"
        return result, None
    except UnicodeError:
        # The local hostname codec can fail before the resolver runs.
        # Report the encoding failure, not a DNS record or network verdict.
        prefix = "IPv6 DNS lookup" if family == socket.AF_INET6 else "DNS lookup"
        return {"host": host, "ok": False,
                "error": prefix + " could not process the hostname encoding",
                "elapsed_ms": round((time.perf_counter() - started) * 1000, 2)}, "dns_encoding"
    except PermissionError:
        # Local resolver access was denied; no authoritative DNS verdict.
        prefix = "IPv6 DNS lookup" if family == socket.AF_INET6 else "DNS lookup"
        return {"host": host, "ok": False, "error": prefix + " access was denied locally",
                "elapsed_ms": round((time.perf_counter() - started) * 1000, 2)}, "dns_permission"
    except OSError as exc:
        reason = None
        if isinstance(exc, TimeoutError):
            reason = "dns_timeout"
        elif isinstance(exc, socket.gaierror):
            if exc.errno == socket.EAI_AGAIN:
                reason = "dns_temporary"
            elif exc.errno is not None and exc.errno == getattr(socket, "EAI_FAIL", None):
                reason = "dns_resolver_failure"
        detail = str(exc)
        if not detail.strip():
            prefix = "IPv6 DNS lookup" if family == socket.AF_INET6 else "DNS lookup"
            detail = prefix + (" timed out" if isinstance(exc, TimeoutError)
                               else " failed without an error description")
        return {"host": host, "ok": False, "error": detail,
                "elapsed_ms": round((time.perf_counter() - started) * 1000, 2)}, reason


def _connect_for_evidence(address: tuple[str, int], timeout: float) -> None:
    """Observe one connection attempt; cleanup cannot erase a completed handshake."""
    connected = False
    try:
        with socket.create_connection(address, timeout=timeout):
            connected = True
    except OSError:
        if not connected:
            raise
        # The connection was already established. A later native socket
        # cleanup failure is not an unreachable port or reason to reconnect.


def check_port(host: str, port: int, timeout: float = 3.0) -> dict[str, Any]:
    if not 1 <= port <= 65535:
        raise ValueError("port must be between 1 and 65535")
    if not 0.1 <= timeout <= 30:
        raise ValueError("timeout must be between 0.1 and 30 seconds")
    started = time.perf_counter()
    try:
        _connect_for_evidence((host, port), timeout)
        return {"host": host, "port": port, "open": True,
                "elapsed_ms": round((time.perf_counter() - started) * 1000, 2)}
    except UnicodeError:
        return {"host": host, "port": port, "open": False,
                "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
                "error": "TCP connection could not process the hostname encoding"}
    except PermissionError:
        # A local access denial is not a measured remote refusal.
        return {"host": host, "port": port, "open": False,
                "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
                "error": "TCP connection access was denied locally"}
    except socket.gaierror:
        # create_connection may resolve independently of the standalone lookup.
        return {"host": host, "port": port, "open": False,
                "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
                "error": "TCP connection reported a name-resolution error"}
    except TimeoutError:
        return {"host": host, "port": port, "open": False,
                "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
                "error": "TCP connection timed out"}
    except ConnectionRefusedError:
        # The adapter reported a refusal, not a conclusive service verdict.
        return {"host": host, "port": port, "open": False,
                "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
                "error": "TCP connection reported a refusal"}
    except OSError as exc:
        detail = str(exc)
        if not detail.strip():
            detail = "TCP connection failed without an error description"
        return {"host": host, "port": port, "open": False,
                "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
                "error": detail}


def parse_ping_output(output: str) -> dict[str, Any]:
    """Parse common English ping summaries, including compatible BSD text."""
    # Recognize a native summary line (or its standalone loss fragment),
    # rather than a percentage quoted in unrelated diagnostic prose.
    native_decimal = r"(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)"
    # A structurally complete counter group still records whether packets
    # were sent or received when its numeric loss token is malformed.
    # Match that token only to retain counter context; measurements()
    # still requires the strict native decimal. Standalone fragments
    # without counters retain the original strict token grammar.
    counter_loss_token = r"[+-]?[\d.][\d.,Ee+_-]*"
    loss = re.finditer(
        r"^[ \t]*(?:(?:(?P<unix_sent>[0-9]+)[ \t]+packets?[ \t]+transmitted,[ \t]*)?"
        r"(?P<unix_received>[0-9]+)[ \t]+(?:packets?[ \t]+)?received,[ \t]*"
        # iputils can report a separate "+N corrupted" counter before errors.
        # Preserve the native loss percentage, without treating it as another
        # measurement or adding a new public field.
        r"(?:(?:\+?[0-9]+[ \t]+(?:duplicates?|errors?)|\+[0-9]+[ \t]+corrupted),[ \t]*)*|"
        r"(?P<paren>Packets:[ \t]*Sent[ \t]*=[ \t]*(?P<sent>[0-9]+),[ \t]*Received[ \t]*=[ \t]*(?P<received>[0-9]+),[ \t]*"
        r"Lost[ \t]*=[ \t]*(?P<lost>[0-9]+)[ \t]*\(|\())?"
        rf"(?P<percent>(?(unix_received){counter_loss_token}|"
        rf"(?(sent){counter_loss_token}|{native_decimal})))%"
        r"[ \t]*(?:packet[ \t]+loss|loss)\b"
        r"(?(paren)\)[ \t]*,?|(?:,[ \t]*time[ \t]+[0-9]+[ \t]*ms)?)[ \t]*\r?$",
        output, re.IGNORECASE | re.MULTILINE,
    )
    # Native timing summaries begin a line; do not interpret quoted error prose.
    # As with complete counter groups, capture numeric-looking malformed
    # tokens so a structurally complete timing group can be rejected rather
    # than silently ignored beside a different valid group.
    timing_token = counter_loss_token
    rtt = re.finditer(
        r"^[ \t]*(?:rtt|round-trip)[ \t]+min/avg/max(?P<spread>/(?:mdev|stddev|std-dev))?[ \t]*=[ \t]*"
        rf"({timing_token})/({timing_token})/({timing_token})(?(spread)/({timing_token}))[ \t]*ms"
        # iputils may append pipe and ipg/ewma metadata in this order.
        # Neither contributes to the public reply timing fields.
        r"(?:,[ \t]*pipe[ \t]+[0-9]+)?"
        r"(?:,[ \t]*ipg/ewma[ \t]+[0-9]+\.[0-9]+/[0-9]+\.[0-9]+[ \t]*ms)?"
        r"[ \t]*\r?$",
        output,
        re.IGNORECASE | re.MULTILINE,
    )
    windows_rtt = re.finditer(
        # A native English Windows summary is one comma-separated group;
        # never combine independent lines or text into a synthetic timing.
        rf"^[ \t]*Minimum[ \t]*=[ \t]*({timing_token})[ \t]*ms[ \t]*,[ \t]*"
        rf"Maximum[ \t]*=[ \t]*({timing_token})[ \t]*ms[ \t]*,[ \t]*"
        rf"Average[ \t]*=[ \t]*({timing_token})[ \t]*ms[ \t]*\r?$",
        output,
        re.IGNORECASE | re.MULTILINE,
    )
    def measurements(groups, keys):
        if groups is None:
            return {}
        # float() accepts truncated decimal tokens (such as "1.") and
        # Unicode decimal digits. Native English summaries use ASCII integers
        # or decimal values with fractional digits. Keep malformed groups
        # invalid so they cannot verify a reply timing.
        if any(value is not None and re.fullmatch(native_decimal, value) is None
                for value in groups):
            return {}
        try:
            values = [float(value) for value in groups if value is not None]
        except ValueError:
            return {}
        # Keep unparseable or nonfinite fields absent, not zero or guessed.
        if not all(math.isfinite(value) for value in values):
            return {}
        return dict(zip(keys, values))

    def loss_matches_counters(token, candidate, sent, lost):
        """Compare a printed percentage at its printed decimal precision."""
        percentage = candidate.get("packet_loss_percent")
        if (percentage is None or lost == 0 and percentage != 0
                or lost == sent and percentage != 100
                or lost < sent and percentage == 100):
            return False
        # Work with integer display units: a whole percentage has one unit
        # per percent; one fractional digit has ten. This checks ordinary
        # truncation or nearest rounding (including either halfway tie)
        # without a loose one-percentage-point tolerance for decimal tokens.
        whole, _, fractional = token.partition(".")
        try:
            recorded = int(whole + fractional)
        except ValueError:
            return False
        scale = 10 ** len(fractional)
        truncated, remainder = divmod(100 * lost * scale, sent)
        return (recorded == truncated
                or remainder * 2 >= sent and recorded == truncated + 1)

    def consistent(groups):
        recorded = None
        ambiguous = False
        for candidate in groups:
            if not candidate or (recorded is not None and candidate != recorded):
                ambiguous = True
            elif recorded is None:
                recorded = candidate
        # Inspect all matching groups; a later native summary can provide
        # context (such as zero transmissions) even after a contradiction.
        return {} if ambiguous else recorded or {}

    # iputils 20240117 ping_common.c finish() emits packet counters but
    # no loss percentage or elapsed-time field when ntransmitted is zero.
    # Recognize that full native line too, not diagnostic prose or a bare
    # received-counter fragment. OpenBSD summary() also leaves a trailing
    # comma when no loss fraction is printed. No transmission can verify
    # a reply timing.
    zero_transmissions = re.search(
        r"^[ \t]*0+[ \t]+packets?[ \t]+transmitted,[ \t]*"
        r"[0-9]+[ \t]+(?:packets?[ \t]+)?received"
        r"(?:,[ \t]*(?:\+?[0-9]+[ \t]+(?:duplicates?|errors?)|"
        r"\+[0-9]+[ \t]+corrupted))*[ \t]*,?[ \t]*\r?$",
        output, re.IGNORECASE | re.MULTILINE,
    ) is not None

    no_recorded_replies = False

    def loss_groups():
        nonlocal zero_transmissions, no_recorded_replies
        for match in loss:
            # A complete native summary with no transmitted packets has no
            # measured loss fraction or reply timing. Keep raw output intact.
            sent_token = match.group("unix_sent") or match.group("sent")
            if sent_token is not None and not sent_token.strip("0"):
                zero_transmissions = True
                yield {}
                continue
            candidate = measurements((match.group("percent"),), ("packet_loss_percent",))
            # A complete Windows summary includes its packet counters. Do not
            # publish a loss percentage when those recorded counters disagree.
            # Retain standalone fragments without an implied counter.
            if match.group("sent") is not None:
                try:
                    sent, received, lost = (int(match.group(name))
                                            for name in ("sent", "received", "lost"))
                except ValueError:
                    yield {}
                    continue
                if received == 0:
                    no_recorded_replies = True
                if sent == 0 or received + lost != sent:
                    yield {}
                    continue
                # Windows normally displays a whole percentage, so compare
                # at the actual recorded precision without recalculating it.
                if not loss_matches_counters(match.group("percent"), candidate, sent, lost):
                    yield {}
                    continue
            elif match.group("unix_sent") is not None:
                # Native iputils 20240117 finish() uses sent and received
                # for loss, independent of duplicate/corrupted/error counts.
                # Allow rounding or truncation at the printed precision in
                # compatible utilities. Never substitute the calculated percentage.
                try:
                    sent = int(match.group("unix_sent"))
                    received = int(match.group("unix_received"))
                except ValueError:
                    yield {}
                    continue
                if received == 0:
                    no_recorded_replies = True
                if received > sent:
                    yield {}
                    continue
                if not loss_matches_counters(match.group("percent"), candidate, sent, sent - received):
                    yield {}
                    continue
            elif match.group("unix_received") is not None:
                # A compatible received-only fragment has no denominator,
                # but an explicit zero/nonzero reply count still constrains
                # total loss and whether reply timing can be verified.
                received_zero = not match.group("unix_received").strip("0")
                if received_zero:
                    no_recorded_replies = True
                if (received_zero and candidate.get("packet_loss_percent") != 100
                        or not received_zero and candidate.get("packet_loss_percent") == 100):
                    yield {}
                    continue
            if candidate.get("packet_loss_percent") == 100:
                no_recorded_replies = True
            yield candidate

    result = consistent(loss_groups())
    if zero_transmissions or result.get("packet_loss_percent", 0) > 100:
        result.clear()

    def timing_groups():
        # The optional dispersion label and fourth value must agree. Validate
        # that value too, even though it is not part of the public report.
        for match in rtt:
            yield measurements(match.groups()[1:], ("min_ms", "avg_ms", "max_ms"))
        for match in windows_rtt:
            yield measurements(match.groups(), ("min_ms", "max_ms", "avg_ms"))

    # A duplicate identical summary is harmless, but different matching
    # measurements are ambiguous. Preserve raw output; do not choose one.
    timings = consistent(timing_groups())
    # Preserve zero-reply context even if conflicting loss summaries make
    # the final percentage unavailable. Do not infer timing from those lines.
    if (not zero_transmissions and not no_recorded_replies and timings
            and timings["min_ms"] <= timings["avg_ms"] <= timings["max_ms"]):
        result.update(timings)
    return result


def _native_interrupted(code: int, windows: bool) -> bool:
    # Windows exposes STATUS_CONTROL_C_EXIT as an unsigned DWORD; do not
    # classify other high-bit Windows error values as signals.
    return type(code) is int and (code < 0 or (windows and code == 0xC000013A))


def _run_native_capture(command: list[str], timeout: int, windows: bool):
    """Capture once; report both pipes as text or fail, never invent empty output."""
    # On Windows CPython reads redirected pipes on worker threads. In text
    # mode a decoding error can terminate a reader before it appends its
    # result. The caller then sees None instead of a UnicodeDecodeError.
    # Capture bytes there and strictly decode on this thread after completion;
    # POSIX keeps subprocess's normal strict text/newline handling.
    completed = subprocess.run(command, capture_output=True, text=not windows, timeout=timeout)
    stdout, stderr = completed.stdout, completed.stderr
    if windows and isinstance(stdout, bytes) and isinstance(stderr, bytes):
        encoding = locale.getpreferredencoding(False)
        stdout = stdout.decode(encoding).replace("\r\n", "\n").replace("\r", "\n")
        stderr = stderr.decode(encoding).replace("\r\n", "\n").replace("\r", "\n")
    if not isinstance(stdout, str) or not isinstance(stderr, str):
        raise UnicodeError("native output unavailable")
    return completed, stdout.strip() or stderr.strip()


def ping_host(host: str, count: int = 4, timeout: int = 2) -> dict[str, Any]:
    if not 1 <= count <= 20 or not 1 <= timeout <= 10:
        raise ValueError("count must be 1–20 and timeout 1–10 seconds")
    system = platform.system()
    if system == "Windows":
        # Windows ping uses -n for count and -w in milliseconds.
        command = ["ping", "-n", str(count), "-w", str(timeout * 1000), host]
    elif system == "Darwin":
        # macOS ping's -W wait time is also expressed in milliseconds.
        command = ["ping", "-c", str(count), "-W", str(timeout * 1000), host]
    else:
        # Linux and Android/Termux iputils use -c and -W in seconds.
        command = ["ping", "-c", str(count), "-W", str(timeout), host]
    try:
        completed, output = _run_native_capture(command, count * timeout + 5, system == "Windows")
        result = {"host": host, "ok": completed.returncode == 0,
                  "returncode": completed.returncode,
                  "statistics": parse_ping_output(output), "output": output}
        # No native text is available to explain this command failure.
        # Do not replace missing statistics with measured packet loss or RTT.
        if not output and completed.returncode != 0:
            result["error"] = ("ping command was interrupted without output"
                               if _native_interrupted(completed.returncode, system == "Windows") else
                               "ping command failed without output")
        return result
    except FileNotFoundError:
        return {"host": host, "ok": False, "error": "ping command not found"}
    except PermissionError:
        return {"host": host, "ok": False, "error": "ping command permission denied"}
    except subprocess.TimeoutExpired:
        return {"host": host, "ok": False, "error": "ping command timed out"}
    except UnicodeEncodeError:
        return {"host": host, "ok": False, "error": "ping command arguments could not be encoded"}
    except UnicodeError:
        return {"host": host, "ok": False, "error": "ping command output could not be decoded"}
    except OSError:
        return {"host": host, "ok": False, "error": "ping command could not be started"}


def ipv6_check(host: str = "cloudflare.com", timeout: float = 3.0) -> dict[str, Any]:
    dns = dns_lookup(host, socket.AF_INET6)
    if not dns["ok"]:
        detail = dns.get("error", "No IPv6 DNS records found")
        if not isinstance(detail, str) or not detail.strip():
            detail = "IPv6 DNS lookup failed without an error description"
        return {"host": host, "dns_available": False,
                "connectivity_available": False, "ipv6_addresses": [],
                "dns_error": detail}
    addresses = dns["addresses"]
    started = time.perf_counter()
    errors = []
    for address in addresses:
        try:
            _connect_for_evidence((address, 443), timeout)
            return {"host": host, "dns_available": True,
                    "connectivity_available": True, "ipv6_addresses": addresses,
                    "tested_address": address, "tcp_443_reachable": True,
                    "elapsed_ms": round((time.perf_counter() - started) * 1000, 2)}
        except UnicodeError:
            # The local connection preparation can fail without evidence
            # about port reachability. Keep the existing address iteration
            # and last-error contract; don't expose native codec prose.
            errors.append("IPv6 TCP connection could not process local address encoding")
        except PermissionError:
            errors.append("IPv6 TCP connection access was denied locally")
        except socket.gaierror:
            # The connection adapter can fail even after the independent IPv6
            # lookup succeeded. Keep the existing address sequence and result.
            errors.append("IPv6 TCP connection reported a name-resolution error")
        except TimeoutError:
            # A typed time limit is not a refusal or proof of a remote outage.
            errors.append("IPv6 TCP connection timed out")
        except ConnectionRefusedError:
            errors.append("IPv6 TCP connection reported a refusal")
        except OSError as exc:
            detail = str(exc)
            if not detail.strip():
                detail = "IPv6 TCP connection failed"
            errors.append(detail)
    return {"host": host, "dns_available": True, "connectivity_available": False,
            "ipv6_addresses": addresses, "tcp_443_reachable": False,
            "error": errors[-1] if errors else "IPv6 connection failed"}


def traceroute_host(host: str, max_hops: int = 12, timeout: int = 2) -> dict[str, Any]:
    if not 1 <= max_hops <= 30 or not 1 <= timeout <= 5:
        raise ValueError("max_hops must be 1–30 and timeout 1–5 seconds")
    windows = platform.system() == "Windows"
    name = "tracert" if windows else "traceroute"
    try:
        executable = shutil.which(name)
    except (OSError, UnicodeError):
        # A local lookup failure is not proof that the command is absent or
        # that a remote hop failed. Do not expose PATH details or start it.
        return {"host": host, "ok": False,
                "error": "route trace command lookup failed; check local installation and PATH"}
    if not executable:
        return {"host": host, "ok": False,
                "error": name + " command not found; check installation and PATH for your platform"}
    if windows:
        command = [executable, "-h", str(max_hops), "-w", str(timeout * 1000), host]
    else:
        command = [executable, "-I", "-m", str(max_hops), "-w", str(timeout), host]
    try:
        completed, output = _run_native_capture(command, max_hops * timeout + 5, windows)
        # A native return code describes command completion, not whether
        # the destination was reached. Keep it as recorded, including a
        # negative signal code, without deriving or inventing hop data.
        result = {"host": host, "ok": completed.returncode == 0,
                  "returncode": completed.returncode, "output": output}
        if not output and completed.returncode != 0:
            result["error"] = ("route trace command was interrupted without output"
                               if _native_interrupted(completed.returncode, windows) else
                               "route trace command failed without output")
        return result
    except subprocess.TimeoutExpired:
        return {"host": host, "ok": False, "error": "traceroute timed out"}
    except UnicodeEncodeError:
        return {"host": host, "ok": False, "error": "route trace command arguments could not be encoded"}
    except UnicodeError:
        return {"host": host, "ok": False, "error": "route trace command output could not be decoded"}
    except FileNotFoundError:
        return {"host": host, "ok": False, "error": "route trace command no longer available"}
    except PermissionError:
        return {"host": host, "ok": False, "error": "route trace command permission denied"}
    except OSError:
        return {"host": host, "ok": False, "error": "route trace command could not be started"}


def build_report(host: str = "example.com") -> dict[str, Any]:
    return {"tool": "NetScope", "version": VERSION, "system": platform.system(),
            "python": platform.python_version(), "dns": dns_lookup(host),
            "https_1_1_1_1": check_port("1.1.1.1", 443)}


def _report_path(value: str) -> str:
    if value == "":
        raise argparse.ArgumentTypeError("provide a non-empty report path or omit --output")
    # Path normalizes away trailing directory markers, even after an ordinary file.
    if os.path.basename(value) in ("", ".", ".."):
        raise argparse.ArgumentTypeError("provide a report filename, not a directory-style path")
    return value


class _SingleReportOutput(argparse.Action):
    """Reject an ambiguous output before running diagnostics."""

    def __call__(self, parser: argparse.ArgumentParser, namespace: argparse.Namespace,
                 values: str, option_string: str | None = None) -> None:
        if getattr(namespace, self.dest, None) is not None:
            raise argparse.ArgumentError(self, "choose a single report destination")
        setattr(namespace, self.dest, values)


def _render_report(data: dict[str, Any], filename: str, as_json: bool,
                   save_format: str | None) -> tuple[Path, str]:
    if save_format is not None and save_format not in SAVED_REPORT_FORMATS:
        raise ValueError("save_format must be json, text or markdown")
    try:
        path = Path(filename).expanduser()
    except RuntimeError as exc:
        raise OSError("use a full path; the home directory in --output could not be resolved.") from exc
    if save_format is None:
        save_format = "json" if as_json or path.name.lower().endswith(".json") else "text"
    # The saved report should be strict JSON. Reject data that cannot be
    # represented before opening the selected destination, just as with the
    # subsequent UTF-8 preflight.
    try:
        payload = json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError, RecursionError):
        raise OSError("Report data cannot be serialized as JSON. "
                      "The destination was not changed.") from None
    if save_format == "json":
        content = payload + "\n"
    elif save_format == "markdown":
        literal = "\n".join("    " + line for line in payload.split("\n"))
        content = (
            "# NetScope Report\n\n"
            "Review before sharing: this report can contain hostnames, addresses and error details. "
            "It is not redacted.\n\n"
            + literal + "\n"
        )
    else:
        content = "NetScope Report\n" + "=" * 40 + "\n" + payload + "\n"
    return path, content


def _report_utf8(content: str) -> bytes:
    # Validate strict UTF-8 before opening a destination in write mode. A
    # native diagnostic may contain undecodable text carried as surrogates.
    # Do not truncate an existing report (or create an empty one) on this error.
    try:
        return content.encode("utf-8", errors="strict")
    except UnicodeEncodeError:
        raise OSError("Report text cannot be encoded as UTF-8. "
                      "The destination was not changed.") from None


def save_new_report(data: dict[str, Any], filename: str, as_json: bool = False,
                    *, save_format: str | None = None) -> None:
    """Opt-in Linux create-only publication, never replaces an existing name.

    See docs/save-new-report.md for filesystem requirements and errors.
    """
    from .report_publication import publish_new_bytes, validate_new_name

    validate_new_name(os.fspath(filename))
    path, content = _render_report(data, filename, as_json, save_format)
    publish_new_bytes(path, _report_utf8(content))


def save_report(data: dict[str, Any], filename: str, as_json: bool = False,
                *, save_format: str | None = None) -> None:
    path, content = _render_report(data, filename, as_json, save_format)
    _report_utf8(content)
    # Use owner-only access for new POSIX files (subject to umask). This creation
    # mode does not change the permissions of existing destinations.
    def private_opener(filename: str, flags: int) -> int:
        # Refuse special files and symlinks without opening a FIFO or
        # truncating any target reached through a link.
        try:
            existing = os.lstat(filename)
        except FileNotFoundError:
            existing = None
        if existing is not None and not stat.S_ISREG(existing.st_mode):
            raise OSError("Report destination must be a regular file, not a link or special file.")
        # Validate the opened descriptor before truncation. On platforms with
        # no-follow/non-blocking flags these also protect against a final-path race.
        safe_flags = (flags & ~os.O_TRUNC) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        # Missing and existing names are different preconditions. Create
        # only an unused name; a concurrently created report must not be
        # mistaken for ours. Never recreate a previously inspected file.
        if existing is None:
            safe_flags |= os.O_CREAT | os.O_EXCL
        else:
            safe_flags &= ~(os.O_CREAT | os.O_EXCL)
        try:
            fd = os.open(filename, safe_flags, 0o600)
        except FileExistsError:
            if existing is None:
                raise OSError("Report destination changed before it could be saved.") from None
            raise
        except FileNotFoundError:
            if existing is not None:
                raise OSError("Report destination changed before it could be saved.") from None
            raise
        try:
            current = os.fstat(fd)
            if not stat.S_ISREG(current.st_mode):
                raise OSError("Report destination must be a regular file.")
            # If a previously inspected destination was replaced by a
            # different regular file before open, do not truncate it.
            if existing is not None and not os.path.samestat(existing, current):
                raise OSError("Report destination changed before it could be saved.")
            if flags & os.O_TRUNC:
                os.ftruncate(fd, 0)
            return fd
        except BaseException:
            os.close(fd)
            raise

    # Keep the same report bytes when exchanging files between operating systems.
    with open(path, mode="w", encoding="utf-8", newline="\n", opener=private_opener) as report:
        report.write(content)


def _print_terminal(text: str, stream: TextIO) -> None:
    if stream is None:
        # At interpreter startup a closed descriptor can leave its native
        # Python stream absent. print(file=None) otherwise falls back to
        # stdout, corrupting JSON with an undeliverable stderr message.
        if _native_output_absent(2):
            _raise_native_stderr_error(OSError("native stderr unavailable"))
        if _native_output_absent(1):
            _raise_report_stdout_error(OSError("native stdout unavailable"),
                                       "Could not write complete command output.")
    encoding = getattr(stream, "encoding", None)
    if encoding:
        try:
            text.encode(encoding, "strict")
        except UnicodeEncodeError:
            text = text.encode(encoding, "backslashreplace").decode(encoding)
    print(text, file=stream)


class _CLIOutputError(SystemExit):
    """An output failure, including any affected native CLI descriptors."""

    def __init__(self, failed_native_fds: tuple[int, ...] = ()) -> None:
        super().__init__(1)
        self.failed_native_fds = failed_native_fds


def _native_output_absent(fd: int) -> bool:
    # CPython leaves both references None when a native descriptor was
    # closed before initialization. Do not classify a caller's replacement
    # stream as a native failure, or reopen a descriptor that may be reused.
    if fd == 1:
        return sys.stdout is None and sys.__stdout__ is None
    return sys.stderr is None and sys.__stderr__ is None


def _native_output_fd(stream: TextIO) -> int | None:
    """Recognize only the interpreter's actual stdout/stderr, not injected sinks."""
    if not isinstance(stream, io.TextIOWrapper):
        return None
    for active, original, fd in (
        (sys.stdout, sys.__stdout__, 1), (sys.stderr, sys.__stderr__, 2)
    ):
        if stream is active and stream is original:
            try:
                if stream.fileno() == fd:
                    return fd
            except (OSError, ValueError):
                pass
    return None


def _print_offline_text(text: str, stream: TextIO, utf8: bool = False) -> None:
    """Write fixed offline text; explicit UTF-8 must be complete or fail."""
    if not utf8:
        _print_terminal(text, stream)
        return
    try:
        binary = getattr(stream, "buffer", None)
        if binary is not None:
            sink, payload = binary, (text + "\n").encode("utf-8")
        else:
            # A genuine Unicode StringIO or declared UTF-8 text-only sink can
            # accept the exact characters. Do not silently escape to ASCII
            # or guess an unknown text-only encoding in explicit UTF-8 mode.
            encoding = getattr(stream, "encoding", None)
            normalized = encoding.lower().replace("-", "").replace("_", "") if isinstance(encoding, str) else None
            if not (
                (encoding is None and isinstance(stream, io.StringIO))
                or normalized in ("utf8", "utf", "u8", "cp65001")
            ):
                raise OSError("incompatible UTF-8 output stream")
            sink, payload = stream, text + "\n"
        written = sink.write(payload)
        if type(written) is not int or written != len(payload):
            raise OSError("incomplete UTF-8 text write")
        sink.flush()
    except Exception:
        # Never retry a failed output stream or print its exception details.
        failed_fd = _native_output_fd(stream)
        failed_native_fds = [] if failed_fd is None else [failed_fd]
        if stream is not sys.stderr and sys.stderr is not None:
            try:
                _print_terminal("Could not write complete UTF-8 text.", sys.stderr)
            except Exception:
                warning_fd = _native_output_fd(sys.stderr)
                if warning_fd is not None and warning_fd not in failed_native_fds:
                    failed_native_fds.append(warning_fd)
        # The CLI wrapper can discard the affected native destination before
        # shutdown. Library callers and injected/custom streams are untouched.
        raise _CLIOutputError(tuple(failed_native_fds)) from None


def _human_value(value: Any) -> str:
    """Indent continuation lines in terminal text only; keep JSON and saves literal."""
    first, *continuation = str(value).replace("\r\n", "\n").split("\n")
    return "\n".join([first, *("    " + line if line else "" for line in continuation)])


def _raise_report_stdout_error(
    error: OSError, warning: str = "Could not write complete report output.",
) -> None:
    """Handle only native stdout failures; leave injected/library streams alone."""
    fd = _native_output_fd(sys.stdout)
    if fd is None and not _native_output_absent(1):
        raise error
    failed_fds = [] if fd is None else [fd]
    # Keep the existing silent broken-pipe behavior. Other native output
    # errors need one useful, path-free warning, not a Python traceback.
    if not isinstance(error, BrokenPipeError) and sys.stderr is not None:
        try:
            _print_terminal(warning, sys.stderr)
            sys.stderr.flush()
        except (OSError, ValueError):
            warning_fd = _native_output_fd(sys.stderr)
            if warning_fd is not None and warning_fd not in failed_fds:
                failed_fds.append(warning_fd)
    raise _CLIOutputError(tuple(failed_fds)) from None


def _require_native_stdout() -> None:
    if _native_output_absent(1):
        _raise_report_stdout_error(OSError("native stdout unavailable"),
                                   "Could not write complete command output.")


def _print_report_stdout(content: str, as_json: bool = False) -> None:
    _require_native_stdout()
    try:
        if as_json:
            print(content)
        else:
            _print_terminal(content, sys.stdout)
    except OSError as error:
        _raise_report_stdout_error(error)


def _raise_native_stderr_error(error: OSError) -> None:
    """Fail a native stderr write without corrupting or retrying stdout."""
    fd = _native_output_fd(sys.stderr)
    if fd is None and not _native_output_absent(2):
        # Preserve failure behavior for injected/library streams.
        raise error
    failed_fds = [] if fd is None else [fd]
    # A report body may still be buffered on native stdout. Flush it
    # once so the wrapper can also discard it if both destinations fail.
    # Do not try to report a stderr error on stdout (it may contain JSON).
    stdout_fd = _native_output_fd(sys.stdout)
    if stdout_fd is not None:
        try:
            sys.stdout.flush()
        except OSError:
            failed_fds.append(stdout_fd)
    raise _CLIOutputError(tuple(failed_fds)) from None


def _print_report_stderr(content: str) -> None:
    """Complete an ordinary report message on stderr or fail without corrupting stdout."""
    try:
        _print_terminal(content, sys.stderr)
        if _native_output_fd(sys.stderr) is not None:
            sys.stderr.flush()
    except OSError as error:
        _raise_native_stderr_error(error)


class _CLIArgumentParser(argparse.ArgumentParser):
    """Keep ordinary argparse formatting but detect failed native help output."""

    def _print_message(self, message: str | None, file: TextIO | None = None) -> None:
        if not message:
            return
        # argparse passes file=None for its intended native stdout when that
        # stream is absent. Its default fallback to stderr is not a valid
        # successful delivery of help/version. Error() below preserves rc 2.
        if file is None:
            _require_native_stdout()
            if _native_output_absent(2):
                _raise_native_stderr_error(OSError("native stderr unavailable"))
        stream = sys.stderr if file is None else file
        fd = _native_output_fd(stream)
        if fd is None:
            # Retain argparse's behavior for a caller-supplied custom stream.
            super()._print_message(message, file)
            return
        try:
            # argparse normally suppresses OSError during this write. Check
            # completion here so unbuffered and buffered help agree.
            stream.write(message)
            stream.flush()
        except OSError as error:
            if fd == 1:
                _raise_report_stdout_error(error, "Could not write complete command output.")
            _raise_native_stderr_error(error)

    def error(self, message: str) -> None:
        try:
            if _native_output_absent(2):
                _raise_native_stderr_error(OSError("native stderr unavailable"))
            super().error(message)
        except _CLIOutputError as failure:
            # Invalid arguments remain a usage error even when their
            # explanatory stderr cannot be delivered.
            failure.code = 2
            raise


def print_result(data: dict[str, Any], as_json: bool = False) -> None:
    if as_json:
        content = json.dumps(data, indent=2, ensure_ascii=False)
        encoding = getattr(sys.stdout, "encoding", None)
        if encoding:
            try:
                content.encode(encoding, "strict")
            except UnicodeEncodeError:
                # Keep JSON lossless even when the output stream replaces bad characters.
                content = json.dumps(data, indent=2, ensure_ascii=True)
        _print_report_stdout(content, as_json=True)
        return
    lines = ["\nNetScope — Network Diagnostics\n" + "=" * 34]
    for key, value in data.items():
        lines.append(f"\n{key.upper()}:")
        if isinstance(value, dict):
            for subkey, subvalue in value.items():
                lines.append(f"  {subkey}: {_human_value(subvalue)}")
        else:
            lines.append(f"  {_human_value(value)}")
    lines.append("")
    _print_report_stdout("\n".join(lines))


def _add_version_option(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--version", action="version", version=f"netscope {VERSION}",
                        help="show the NetScope version and exit without diagnostics")


def _nonblank_host(value: str) -> str:
    """Reject blank or option-shaped targets without altering valid inputs."""
    if not value.strip():
        raise argparse.ArgumentTypeError("provide a non-empty hostname or IP address")
    if value.strip().startswith("-"):
        raise argparse.ArgumentTypeError("provide a hostname or IP address, not an option")
    return value


def _native_command_host(value: str) -> str:
    """Keep a CLI target from becoming a ping/traceroute utility option."""
    value = _nonblank_host(value)
    # argparse's "--" terminates its own options, not the native utility's.
    # Some Windows utilities also accept slash-prefixed options. Neither
    # prefix identifies a hostname or an IP address.
    if value.lstrip().startswith(("-", "/")):
        raise argparse.ArgumentTypeError("provide a hostname or IP address, not an option")
    return value


def _bounded_number(kind, minimum, maximum):
    """Reject invalid CLI limits before dispatching a diagnostic or saving a report."""
    label = "integer" if kind is int else "number"
    message = f"expected {label} from {minimum} to {maximum} (inclusive)"

    def parse(value: str):
        try:
            parsed = kind(value)
        except ValueError:
            raise argparse.ArgumentTypeError(message) from None
        # The comparison rejects NaN and infinities as well as out-of-range values.
        if not minimum <= parsed <= maximum:
            raise argparse.ArgumentTypeError(message)
        return parsed

    return parse


def _output_argv(argv: list[str], parser: argparse.ArgumentParser) -> list[str]:
    """Keep historical --o through --outpu spellings; the new mode requires its full name."""
    if argv and argv[0].partition("=")[0] == "--output-new":
        parser.error("put --output-new PATH after a diagnostic command")
    if not argv or argv[0] not in ("summary", "dns", "port", "ping", "ipv6", "trace", "diagnose"):
        return argv
    adjusted = argv[:]
    for i in range(1, len(argv)):
        arg = argv[i]
        if arg == "--":
            break
        option, sep, value = arg.partition("=")
        if option in ("--o", "--ou", "--out", "--outp", "--outpu"):
            adjusted[i] = "--output" + sep + value
        elif option in ("--output-", "--output-n", "--output-ne"):
            parser.error("spell --output-new PATH in full")
    return adjusted


def _new_output_error(exc: OSError) -> str:
    from .report_publication import PublishedButUnconfirmedError

    if isinstance(exc, PublishedButUnconfirmedError):
        return "New report was published. Final sync or close failed; inspect before retrying."
    if isinstance(exc, FileExistsError):
        return "Could not save new report. Destination already exists."
    if exc.errno in (errno.ENOTSUP, errno.ENOSYS):
        return "Create-only save is unavailable on this platform or filesystem."
    if isinstance(exc, PermissionError):
        return "Could not save new report. Access denied."
    if isinstance(exc, (FileNotFoundError, NotADirectoryError)):
        return "Could not access a required local directory for create-only save."
    return "Could not save new report. Check the local directory."


def main() -> None:
    parser = _CLIArgumentParser(
        prog="python -m netscope", description="Privacy-first network diagnostics. No root required.",
        epilog="Run python -m netscope COMMAND --help for report options.")
    _add_version_option(parser)
    sub = parser.add_subparsers(dest="command")
    summary = sub.add_parser("summary", help="show a quick network report")
    summary.add_argument("--host", type=_nonblank_host, default="example.com")
    dns = sub.add_parser("dns", help="resolve a hostname")
    dns.add_argument("host", type=_nonblank_host)
    dns.add_argument("--ipv6", action="store_true")
    port = sub.add_parser("port", help="test a TCP port")
    port.add_argument("host", type=_nonblank_host)
    port.add_argument("port", type=_bounded_number(int, 1, 65535), help="TCP port (1 to 65535)")
    port.add_argument("--timeout", type=_bounded_number(float, 0.1, 30), default=3.0,
                      help="connection timeout in seconds (0.1 to 30)")
    ping = sub.add_parser("ping", help="measure packet loss and latency")
    ping.add_argument("host", type=_native_command_host)
    ping.add_argument("-c", "--count", type=_bounded_number(int, 1, 20), default=4,
                      help="number of requests (1 to 20)")
    ping.add_argument("-W", "--timeout", type=_bounded_number(int, 1, 10), default=2,
                      help="timeout in seconds (1 to 10)")
    ipv6 = sub.add_parser("ipv6", help="check IPv6 DNS and connectivity")
    ipv6.add_argument("--host", type=_nonblank_host, default="cloudflare.com")
    trace = sub.add_parser("trace", help="trace route to a host")
    trace.add_argument("host", type=_native_command_host)
    trace.add_argument("--max-hops", type=_bounded_number(int, 1, 30), default=12,
                       help="maximum hops (1 to 30)")
    trace.add_argument("--timeout", type=_bounded_number(int, 1, 5), default=2,
                       help="timeout in seconds (1 to 5)")
    diagnose = sub.add_parser("diagnose", help="explain common connection problems")
    diagnose.add_argument("host", nargs="?", default="example.com")
    diagnose.add_argument("--timeout", type=_bounded_number(float, 0.5, 10), default=3.0,
                          help="timeout in seconds (0.5 to 10)")
    diagnose.add_argument("--lang", choices=("tg", "ru", "en"), default="tg",
                          help="diagnosis language: tg (Tajik), ru (Russian), en (English)")
    diagnose.add_argument(
        "--status-only", action="store_true",
        help="print and save only the existing status and a fixed caveat; omit report details",
    )
    report_status = sub.add_parser(
        "report-status", help="show just the existing status from one saved local JSON report",
        epilog=_OFFLINE_LOCALE_HELP, formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    report_status.add_argument(
        "file", metavar="FILE",
        help="one local regular UTF-8 JSON report (maximum 1 MiB)",
    )
    report_status.add_argument(
        "--locale", metavar="LOCALE", action="append",
        help="show localized text rather than default JSON: en, tg, ru, uz, tr, es, fr, de, pt, it, id, az, zh, hi, ja",
    )
    _add_version_option(report_status)
    report_status.add_argument(
        "--utf8", action="store_true",
        help="write localized status text or its read error as UTF-8 with LF (requires --locale)",
    )
    guide = sub.add_parser(
        "guide", help="show a static offline local report and privacy guide",
        epilog=_OFFLINE_LOCALE_HELP, formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    guide.add_argument(
        "--locale", metavar="LOCALE", action="append",
        help="guide language: en, tg, ru, uz, tr, es, fr, de, pt, it, id, az, zh, hi, ja (default: en)",
    )
    _add_version_option(guide)
    guide.add_argument(
        "--utf8", action="store_true",
        help="write guide text as UTF-8 with LF, for a UTF-8-aware reader",
    )
    for command in (summary, dns, port, ping, ipv6, trace, diagnose):
        _add_version_option(command)
        report = command.add_argument_group(
            "report options",
            "Saved reports are not redacted. Review hostnames, addresses and error details before sharing.",
        )
        report.add_argument("--json", action="store_true",
                            help="write JSON to stdout; if saving, confirm on stderr")
        destinations = report.add_mutually_exclusive_group()
        destinations.add_argument("--output", metavar="PATH", type=_report_path, action=_SingleReportOutput,
                            help="save one UTF-8 file (.json for JSON, otherwise text); overwrites existing files; no symlinks or special files")
        destinations.add_argument("--output-new", metavar="PATH", type=_report_path, action=_SingleReportOutput,
                                  help="save only to a new filename; never overwrite an existing entry")
        report.add_argument("--save-format", choices=SAVED_REPORT_FORMATS,
                            help="override the saved file format; requires --output or --output-new")

    if len(sys.argv) > 1 and sys.argv[1] == "guide":
        args, extra = parser.parse_known_args()
        if extra:
            parser.error("guide accepts only --locale, --utf8, --help or --version")
        from .local_guide import GUIDE_LOCALES, local_report_guide
        # Validate every supplied locale, not just the last one. A later
        # valid option must not silently hide an earlier invalid value.
        locales = args.locale or ["en"]
        if any(locale not in GUIDE_LOCALES for locale in locales):
            parser.error("guide locale must be one of " + ", ".join(GUIDE_LOCALES))
        _print_offline_text(local_report_guide(locales[-1]), sys.stdout, args.utf8)
        return

    if len(sys.argv) > 1 and sys.argv[1] == "report-status":
        # Do not echo accidentally supplied additional file names in errors.
        args, extra = parser.parse_known_args()
        if extra:
            parser.error("report-status requires exactly one local JSON file")
        # Validate the advertised CLI locale codes before loading any optional
        # report modules or touching the selected file in a partial extraction.
        supported = tuple(code for code, _ in _OFFLINE_LOCALE_NAMES)
        if args.locale and any(locale not in supported for locale in args.locale):
            parser.error("report-status locale must be one of " + ", ".join(supported))
        locale = args.locale[-1] if args.locale else None
        if args.utf8 and locale is None:
            parser.error("report-status --utf8 requires --locale")
        try:
            from .status_locale import localized_report_error, localized_status_text
            from .local_report_status import status_from_local_report
        except ImportError as exc:
            if exc.name not in (
                f"{__package__}.status_locale", f"{__package__}.local_report_status",
                f"{__package__}.report_presentation",
            ):
                raise
            _print_offline_text(
                "Status-only report files are incomplete. Re-extract the complete NetScope source.",
                sys.stderr, args.utf8,
            )
            raise SystemExit(1) from None
        try:
            status = status_from_local_report(args.file)
        except (OSError, ValueError):
            _print_offline_text(localized_report_error(locale), sys.stderr, args.utf8)
            raise SystemExit(1) from None
        if locale is None:
            print_result(status, as_json=True)
        else:
            _print_offline_text(localized_status_text(status["status"], locale), sys.stdout, args.utf8)
        return

    args = parser.parse_args(_output_argv(sys.argv[1:], parser))
    output_new = getattr(args, "output_new", None)
    output = output_new if output_new is not None else getattr(args, "output", None)
    save_format = getattr(args, "save_format", None)
    if save_format is not None and output is None:
        parser.error("--save-format requires --output PATH or --output-new PATH")
    if args.command == "diagnose":
        from .smart import diagnose as run_diagnosis, validate_diagnosis_host
        try:
            host = validate_diagnosis_host(args.host)
        except ValueError as exc:
            diagnose.error(str(exc))
    if args.command in ("summary", "dns", "port", "ping", "ipv6", "trace", "diagnose"):
        _require_native_stdout()
    if output_new is not None:
        try:
            # Resolve all create-only exports before running a diagnostic, including
            # symbols used only after collection. An empty optional module is not
            # the same as an installed writer.
            from .report_publication import (
                PublishedButUnconfirmedError,
                preflight_new_destination,
                publish_new_bytes,
                validate_new_name,
            )
        except ImportError as exc:
            if exc.name != f"{__package__}.report_publication":
                raise
            _print_report_stderr("Create-only report files are incomplete. Re-extract the complete NetScope source.")
            raise SystemExit(1) from None
        if (
            not isinstance(PublishedButUnconfirmedError, type)
            or not issubclass(PublishedButUnconfirmedError, OSError)
            or not all(callable(export) for export in (
                preflight_new_destination, publish_new_bytes, validate_new_name,
            ))
        ):
            _print_report_stderr("Create-only report files are incomplete. Re-extract the complete NetScope source.")
            raise SystemExit(1)
        try:
            validate_new_name(output_new)
            preflight_new_destination(Path(output_new).expanduser())
        except ValueError:
            parser.error("provide a new filename without parent traversal")
        except RuntimeError:
            _print_report_stderr("Could not resolve the new report destination. Use a full path.")
            raise SystemExit(1) from None
        except OSError as exc:
            _print_report_stderr(_new_output_error(exc))
            raise SystemExit(1) from None
    if args.command == "summary":
        data = build_report(getattr(args, "host", "example.com"))
    elif args.command == "dns":
        data = dns_lookup(args.host, socket.AF_INET6 if args.ipv6 else socket.AF_UNSPEC)
    elif args.command == "port":
        data = check_port(args.host, args.port, args.timeout)
    elif args.command == "ping":
        data = ping_host(args.host, args.count, args.timeout)
    elif args.command == "ipv6":
        data = ipv6_check(args.host)
    elif args.command == "trace":
        data = traceroute_host(args.host, args.max_hops, args.timeout)
    elif args.command == "diagnose":
        if args.status_only:
            # A partial source extraction can still show CLI help/version.
            # Check the opt-in presenter before the diagnosis contacts a host.
            try:
                from .report_presentation import status_only_report
            except ImportError as exc:
                if exc.name != f"{__package__}.report_presentation":
                    raise
                _print_terminal(
                    "Status-only report files are incomplete. Re-extract the complete NetScope source.",
                    sys.stderr,
                )
                raise SystemExit(1) from None
        data = run_diagnosis(host, args.timeout, args.lang)
        if args.status_only:
            data = status_only_report(data)
    else:
        parser.print_help()
        return

    as_json = getattr(args, "json", False)
    print_result(data, as_json)
    if output:
        try:
            if output_new is None:
                save_report(data, output, save_format=save_format)
            else:
                save_new_report(data, output, save_format=save_format)
        except OSError as exc:
            if output_new is not None:
                message = _new_output_error(exc)
            elif getattr(args, "status_only", False):
                # Keep local file details out of the status-only interaction.
                message = "Could not save status-only report. Check the local destination."
            else:
                message = f"Could not save report: {exc}"
                if isinstance(exc, (FileNotFoundError, NotADirectoryError)):
                    message += " (Use a report path in an existing folder.)"
            _print_report_stderr(message)
            raise SystemExit(1) from None
        if getattr(args, "status_only", False):
            _print_report_stderr("Saved status-only report.")
        elif output_new is not None:
            if as_json:
                _print_report_stderr("Saved new report.")
            else:
                _print_report_stdout("Saved new report.")
        elif as_json:
            _print_report_stderr(f"Saved report: {output}")
        else:
            _print_report_stdout(f"Saved report: {output}")


def _discard_failed_native_output(failure: _CLIOutputError) -> None:
    # Only the failed native descriptors in this entry process are replaced;
    # never alter a caller's injected stream.
    if failure.failed_native_fds:
        with open(os.devnull, "wb") as sink:
            for fd in failure.failed_native_fds:
                os.dup2(sink.fileno(), fd)


def _run_cli() -> None:
    output_failed = False
    try:
        try:
            try:
                main()
            except _CLIOutputError:
                output_failed = True
                raise
            finally:
                # Catch buffered failures before interpreter shutdown; do
                # not retry an output operation that already failed.
                if not output_failed and not _native_output_absent(1):
                    try:
                        sys.stdout.flush()
                    except OSError as error:
                        _raise_report_stdout_error(error)
        except _CLIOutputError as failure:
            _discard_failed_native_output(failure)
            raise
    except BrokenPipeError:
        # Prevent the interpreter from retrying the failed stdout flush on exit.
        with open(os.devnull, "wb") as sink:
            os.dup2(sink.fileno(), sys.stdout.fileno())
        raise SystemExit(1) from None
    except KeyboardInterrupt:
        try:
            _print_report_stderr("NetScope interrupted.")
        except _CLIOutputError as failure:
            # Cancellation is still cancellation when its warning cannot be
            # delivered. Prevent a failed native stderr shutdown retry.
            _discard_failed_native_output(failure)
        raise SystemExit(130) from None


if __name__ == "__main__":
    _run_cli()
