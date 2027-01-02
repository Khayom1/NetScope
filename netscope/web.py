from __future__ import annotations

import io
import json
import re
import socket
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from socket import socket as Socket
from threading import Lock
from typing import Any, TypeVar
from urllib.parse import urlparse

from . import cli
from .smart import diagnose, validate_diagnosis_host

HOST = "127.0.0.1"
PORT = 8765
STATIC_DIR = Path(__file__).with_name("static")
HOST_RE = re.compile(r"^[A-Za-z0-9._:-]{1,253}$")
RATE_LIMIT = 20
RATE_WINDOW = 60
_rate_lock = Lock()
_request_times: dict[str, deque[float]] = {}


def validate_host(value: Any) -> str:
    if not isinstance(value, str):
        raise ValueError("Host must be text.")
    host = value.strip()
    if not host or not HOST_RE.fullmatch(host) or host.startswith("-"):
        raise ValueError("Enter a valid hostname or IP address.")
    if any(part.startswith("-") or part.endswith("-")
           for part in host.split(".") if part):
        raise ValueError("Invalid hostname.")
    return validate_diagnosis_host(host)


_Number = TypeVar("_Number", int, float)


def _bounded_setting(value: Any, kind: type[_Number],
                     minimum: float, maximum: float, message: str) -> _Number:
    # An integer setting must not silently discard the fractional part of a
    # submitted JSON number. Booleans are not numeric diagnostic settings.
    try:
        if isinstance(value, bool) or (kind is int and isinstance(value, float)
                                      and not value.is_integer()):
            raise ValueError
        parsed = kind(value)
    except (ValueError, TypeError, OverflowError):
        raise ValueError(message) from None
    if not minimum <= parsed <= maximum:
        raise ValueError(message)
    return parsed


def _unique_request_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Ambiguous JSON request.")
        result[key] = value
    return result


def _reject_request_constant(_value: str) -> Any:
    raise ValueError("Invalid JSON request.")

# The socket timeout bounds a single I/O operation. The absolute read budget
# additionally covers successive reads of headers and the entire request body.
# Neither timeout is a deadline on the diagnostic itself.
_TRANSPORT_IDLE_SECONDS = 5.0
_REQUEST_READ_SECONDS = 10.0


class _DeadlineInput(io.RawIOBase):
    def __init__(self, raw, connection, deadline, idle_timeout):
        super().__init__()
        self._raw = raw
        self._connection = connection
        self._deadline = deadline
        self._idle_timeout = idle_timeout

    def readable(self):
        return True

    def readinto(self, buf):
        remaining = self._deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("Request read deadline exceeded.")
        self._connection.settimeout(min(self._idle_timeout, remaining))
        return self._raw.readinto(buf)

    def close(self):
        try:
            if not self.closed:
                self._raw.close()
        finally:
            super().close()


class Handler(BaseHTTPRequestHandler):
    server_version = "NetScope"
    sys_version = ""
    rbufsize = 0
    timeout = _TRANSPORT_IDLE_SECONDS

    def setup(self):
        super().setup()
        self._read_deadline = time.monotonic() + _REQUEST_READ_SECONDS
        # Use a buffer above the deadline-aware stream, not below it, so every
        # actual read of the OS stream is bounded by the remaining budget.
        self.rfile = io.BufferedReader(
            _DeadlineInput(self.rfile, self.connection, self._read_deadline, self.timeout))

    def handle(self):
        try:
            super().handle()
        except (ConnectionError, TimeoutError):
            # Expected peer departure. Do not write another HTTP response.
            self.close_connection = True

    def _dispatch_allowed(self) -> bool:
        deadline = getattr(self, "_read_deadline", None)
        if ((deadline is not None and time.monotonic() >= deadline) or
                getattr(getattr(self, "server", None), "admission_stopped", False)):
            self.close_connection = True
            return False
        return True

    def _send(self, status: int, payload: bytes, content_type: str) -> None:
        try:
            if hasattr(self, "_read_deadline"):
                # Output has its own bounded inactivity interval even after a
                # long-running diagnostic; a vanished peer must not trigger
                # another response (including timeout-setting failures).
                self.connection.settimeout(self.timeout)
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy",
                             "default-src 'self'; script-src 'self' 'unsafe-inline'; "
                             "style-src 'self' 'unsafe-inline'; connect-src 'self'; "
                             "img-src 'self' data:; object-src 'none'; base-uri 'none'; "
                             "frame-ancestors 'none'")
            self.send_header("Permissions-Policy",
                             "camera=(), microphone=(), geolocation=()")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(payload)
        except OSError:
            # The connection can vanish while headers or body are written.
            # Do not attempt another response on an unusable transport.
            self.close_connection = True

    def _json(self, status: int, data: dict[str, Any]) -> None:
        # Native error details can contain surrogateescaped bytes. Escape
        # those code units as JSON strings without losing the recorded result
        # or changing the ordinary multilingual UTF-8 response.
        try:
            payload = json.dumps(data, ensure_ascii=False, allow_nan=False).encode(
                "utf-8", errors="backslashreplace")
        except (ValueError, TypeError, OverflowError, RecursionError):
            # Serialization failed before response headers were sent. Return
            # a valid, generic service error, not an invalid JSON document
            # or an internal exception masquerading as a client error.
            status = 500
            payload = b'{"ok": false, "error": "Diagnostic failed unexpectedly."}'
        self._send(status, payload, "application/json; charset=utf-8")

    def _matches_local_authority(self, authority: str) -> bool:
        match = re.fullmatch(r"(?:127\.0\.0\.1|localhost):([0-9]+)",
                             authority, flags=re.IGNORECASE | re.ASCII)
        if match:
            try:
                return int(match.group(1)) == self.server.server_port
            except ValueError:
                pass
        return False

    def _check_host(self) -> bool:
        # Host is one authority field, not a URL. Retain multiplicity from
        # the parsed HTTP headers and accept only the actual local port.
        values = self.headers.get_all("Host", [])
        valid = (len(values) == 1
                 and self._matches_local_authority(values[0].strip(" \t")))
        if not valid:
            self._json(403, {"ok": False, "error": "Invalid local Host."})
        return valid

    def _check_origin(self) -> bool:
        values = self.headers.get_all("Origin", [])
        if not values:
            return True
        valid = False
        if len(values) == 1:
            origin = values[0].strip(" \t")
            if origin[:7].lower() == "http://":
                valid = self._matches_local_authority(origin[7:])
        if not valid:
            self._json(403, {"ok": False, "error": "Invalid request origin."})
        return valid

    def _route_path(self) -> str | None:
        try:
            # A URL fragment is not part of an HTTP request target.
            if "#" in self.path:
                raise ValueError
            return urlparse(self.path).path
        except ValueError:
            self._json(400, {"ok": False, "error": "Invalid request target."})
            return None

    def _allow_request(self) -> bool:
        with _rate_lock:
            now = time.monotonic()
            history = _request_times.setdefault(self.client_address[0], deque())
            while history and now - history[0] >= RATE_WINDOW:
                history.popleft()
            if len(history) >= RATE_LIMIT:
                return False
            history.append(now)
            return True

    def do_GET(self) -> None:
        if not self._check_host():
            return
        path = self._route_path()
        if path is None:
            return
        if path == "/api/health":
            self._json(200, {"ok": True, "name": "NetScope", "version": cli.VERSION})
            return
        if path not in ("/", "/index.html"):
            self._json(404, {"ok": False, "error": "Not found"})
            return
        try:
            page = (STATIC_DIR / "index.html").read_bytes()
        except OSError:
            self._json(500, {"ok": False, "error": "Web interface files are missing"})
            return
        self._send(200, page, "text/html; charset=utf-8")

    def do_POST(self) -> None:
        if not self._check_host() or not self._check_origin():
            return
        if self.headers.get("Sec-Fetch-Site") == "cross-site":
            self._json(403, {"ok": False, "error": "Cross-site request blocked."})
            return
        path = self._route_path()
        if path is None:
            return
        if path != "/api/run":
            self._json(404, {"ok": False, "error": "Not found"})
            return
        if not self._allow_request():
            self._json(429, {"ok": False, "error": "Too many requests. Wait one minute."})
            return
        try:
            if self.headers.get_all("Transfer-Encoding", []):
                raise ValueError("Transfer-Encoding is not supported.")
            lengths = self.headers.get_all("Content-Length", [])
            if (len(lengths) != 1
                    or not re.fullmatch(r"[0-9]+", lengths[0].strip(" \t"))):
                raise ValueError("Invalid request size.")
            length = int(lengths[0].strip(" \t"))
            if length < 1 or length > 16_384:
                raise ValueError("Invalid request size.")
            raw_body = self.rfile.read(length)
            if len(raw_body) != length:
                raise ValueError("Incomplete request body.")
            try:
                body = json.loads(raw_body, object_pairs_hook=_unique_request_object,
                                  parse_constant=_reject_request_constant)
            except (ValueError, RecursionError):
                raise ValueError("Invalid or ambiguous JSON request.") from None
            if not isinstance(body, dict):
                raise ValueError("Invalid request.")
            if not self._dispatch_allowed():
                return
            action = body.get("action")
            host = validate_host(body.get("host", ""))
            if action == "diagnose":
                timeout = _bounded_setting(
                    body.get("timeout", 3), float, 0.5, 10,
                    "timeout must be between 0.5 and 10 seconds",
                )
                lang = body.get("lang", "en")
                if lang not in ("en", "ru", "tg"):
                    raise ValueError("Choose a supported language: en, ru or tg.")
                operation, args = diagnose, (host, timeout, lang)
            elif action == "summary":
                operation, args = cli.build_report, (host,)
            elif action == "dns":
                operation, args = cli.dns_lookup, (host,)
            elif action == "port":
                message = "Port must be 1–65535 and timeout 0.5–10 seconds."
                port = _bounded_setting(body.get("port", 443), int, 1, 65535, message)
                timeout = _bounded_setting(body.get("timeout", 3), float, 0.5, 10, message)
                operation, args = cli.check_port, (host, port, timeout)
            elif action == "ping":
                message = "Ping count must be 1–10 and timeout 1–5 seconds."
                count = _bounded_setting(body.get("count", 4), int, 1, 10, message)
                timeout = _bounded_setting(body.get("timeout", 2), int, 1, 5, message)
                operation, args = cli.ping_host, (host, count, timeout)
            elif action == "ipv6":
                operation, args = cli.ipv6_check, (host,)
            elif action == "trace":
                message = "Max hops must be 1–30 and timeout 1–5 seconds."
                hops = _bounded_setting(body.get("max_hops", 12), int, 1, 30, message)
                timeout = _bounded_setting(body.get("timeout", 2), int, 1, 5, message)
                operation, args = cli.traceroute_host, (host, hops, timeout)
            else:
                raise ValueError("Unknown diagnostic action.")
        except OSError:
            # Read inactivity or a disconnected client is a transport
            # outcome, not a failed diagnostic. Close without retrying.
            self.close_connection = True
            return
        except (ValueError, TypeError) as exc:
            self._json(400, {"ok": False, "error": str(exc)})
            return

        # A shutdown/read deadline may occur during input validation while
        # already-buffered bytes remain available. Recheck at the actual
        # dispatch boundary; no claim of canceling an operation already started.
        if not self._dispatch_allowed():
            return
        # Input is validated before the diagnostic executes. A failure in
        # the diagnostic implementation is not a client validation error.
        try:
            result = operation(*args)
        except Exception:
            self._json(500, {"ok": False, "error": "Diagnostic failed unexpectedly."})
            return
        # Encoding/response delivery has its own one-response semantics.
        self._json(200, {"ok": True, "action": action, "result": result})

    def log_message(self, fmt: str, *args: Any) -> None:
        try:
            print("[NetScope]", fmt % args)
        except (OSError, UnicodeError):
            # Optional terminal logging must not prevent a local response.
            pass


class NetScopeServer(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 16
    allow_reuse_address = True
    # The listener backlog bounds connections waiting in the kernel, not
    # workers already running. Keep a distinct per-instance ceiling for those.
    max_active_requests = 8

    def __init__(self, *args, **kwargs):
        self._admission_lock = Lock()
        self._active_requests: set[Socket] = set()
        self._admission_closed = False
        super().__init__(*args, **kwargs)

    def verify_request(self, request: Socket, client_address) -> bool:
        try:
            if not super().verify_request(request, client_address):
                return False
            # Called by BaseServer before ThreadingMixIn creates a worker. On
            # False the dispatcher closes the socket without parsing any bytes.
            with self._admission_lock:
                if self._admission_closed or len(self._active_requests) >= self.max_active_requests:
                    return False
                self._active_requests.add(request)
                return True
        except BaseException as admission_error:
            # BaseServer calls verify_request outside its worker-start cleanup
            # block. If verification itself raises (including interruption
            # during registration), no worker owns this accepted transport.
            # Release exactly this lease and close once. Normal True/False
            # returns leave ownership with BaseServer/ThreadingMixIn as before.
            try:
                self.shutdown_request(request)
            except BaseException as cleanup_error:
                # Preserve the original interruption or verification error and
                # retain the cleanup cause; do not retry a possibly closed socket.
                raise admission_error from cleanup_error
            raise

    def shutdown_request(self, request: Socket) -> None:
        try:
            super().shutdown_request(request)
        finally:
            # BaseServer calls this both for rejected sockets (no lease to
            # release) and for worker-start failures. Handler completion and
            # errors arrive here via ThreadingMixIn's finally block as well.
            with self._admission_lock:
                self._active_requests.discard(request)

    @property
    def admission_stopped(self) -> bool:
        with self._admission_lock:
            return self._admission_closed

    def stop_admission(self) -> tuple[Socket, ...]:
        """Stop accepting work; return live transports once, without taking close ownership."""
        with self._admission_lock:
            if self._admission_closed:
                return ()
            self._admission_closed = True
            return tuple(self._active_requests)


def main() -> None:
    server = NetScopeServer((HOST, PORT), Handler)
    print(f"NetScope Web v{cli.VERSION}")
    print(f"Open http://{HOST}:{PORT} in your browser")
    print("Local-only server. Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping NetScope Web...")
    finally:
        try:
            # Gate new work and interrupt outstanding transport I/O. The worker
            # remains the sole owner of socket close and its admission slot.
            for connection in server.stop_admission():
                try:
                    connection.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass  # Concurrently released by its worker, already gone.
        finally:
            server.server_close()


if __name__ == "__main__":
    main()
