"""Worker capacity and ownership under the real socketserver dispatch lifecycle.

Uses synthetic connections and manually scheduled worker callbacks. No OS
socket, remote probe, socket data, timer, or client traffic is involved.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, redirect_stdout
import io
import socketserver
import threading
import unittest
from unittest.mock import MagicMock, Mock, patch

from netscope import web
from netscope.web import Handler, NetScopeServer


ADDRESS = ("127.0.0.1", 10000)


class TinyServer(NetScopeServer):
    max_active_requests = 2


class WebWorkerAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.socket_factory = self.stack.enter_context(patch("socket.socket"))
        self.stack.enter_context(patch("subprocess.Popen", side_effect=AssertionError(
            "native probes are not used in admission tests")))
        self.workers = []
        self.server = self.make_server()

    def make_server(self):
        server = TinyServer(ADDRESS, Handler, bind_and_activate=False)
        server.finish_request = Mock()
        server.handle_error = Mock()
        self.addCleanup(server.server_close)
        return server

    def dispatch(self, server=None, start_error=None):
        """Use BaseServer's accept/verify/start/failure/close path unchanged."""
        server = self.server if server is None else server
        connection = Mock(spec_set=["shutdown", "close"])
        test = self

        class DeferredThread:
            def __init__(self, *, target, args):
                self.daemon = False
                self.target = target
                self.args = args

            def start(self):
                if start_error:
                    raise start_error
                test.workers.append(lambda: self.target(*self.args))

        with (patch.object(server, "get_request", return_value=(connection, ADDRESS)),
              patch.object(socketserver.threading, "Thread", DeferredThread)):
            server._handle_request_noblock()
        return connection

    def closed_once(self, connection):
        connection.shutdown.assert_called_once()
        connection.close.assert_called_once_with()

    def test_full_server_rejects_before_spawning_and_does_not_free_occupied_slot(self):
        first, second = self.dispatch(), self.dispatch()
        excess, also_excess = self.dispatch(), self.dispatch()
        self.assertEqual(len(self.workers), 2)
        for rejected in (excess, also_excess):
            self.closed_once(rejected)
        self.server.finish_request.assert_not_called()
        second.close.assert_not_called()
        self.workers.pop(0)()
        self.closed_once(first)
        self.server.finish_request.assert_called_once_with(first, ADDRESS)
        replacement = self.dispatch()
        self.assertEqual(len(self.workers), 2)
        for worker in self.workers:
            worker()
        self.closed_once(second)
        self.closed_once(replacement)

    def test_capacity_is_per_server_not_shared_by_instances(self):
        self.dispatch()
        self.dispatch()
        self.closed_once(self.dispatch())
        other = self.make_server()
        other_connection = self.dispatch(other)
        self.assertEqual(len(self.workers), 3)
        self.workers[-1]()
        other.finish_request.assert_called_once_with(other_connection, ADDRESS)
        self.closed_once(other_connection)

    def test_existing_verify_rejection_still_precedes_admission(self):
        with patch.object(socketserver.TCPServer, "verify_request", return_value=False):
            rejected = self.dispatch()
        self.assertEqual(self.workers, [])
        self.closed_once(rejected)
        self.dispatch()
        self.dispatch()
        self.assertEqual(len(self.workers), 2)

    def test_interrupted_verification_after_insert_closes_before_main_returns(self):
        interruption = KeyboardInterrupt("synthetic verification interrupted")
        class InterruptAfterInsert(set):
            def add(self, connection):
                super().add(connection)
                raise interruption
        connection = Mock(spec_set=["shutdown", "close"])
        self.server._active_requests = InterruptAfterInsert()
        with (patch.object(self.server, "get_request", return_value=(connection, ADDRESS)),
              patch.object(self.server, "process_request") as start,
              patch.object(self.server, "serve_forever", side_effect=self.server._handle_request_noblock),
              patch.object(web, "NetScopeServer", return_value=self.server),
              redirect_stdout(io.StringIO()) as output):
            web.main()
        self.assertIn("Stopping NetScope Web", output.getvalue())
        self.assertTrue(self.server.admission_stopped)
        self.closed_once(connection)
        self.assertEqual(len(self.server._active_requests), 0)
        self.assertEqual(self.server.stop_admission(), ())
        self.server.socket.close.assert_called_once_with()
        start.assert_not_called()
        self.server.finish_request.assert_not_called()

    def test_verification_cleanup_fault_preserves_original_and_live_worker(self):
        live = self.dispatch()
        interruption = KeyboardInterrupt("synthetic verification interrupted")
        cleanup = OSError("synthetic close failed after closing")
        class InterruptAfterInsert(set):
            def add(self, connection):
                super().add(connection)
                raise interruption
        self.server._active_requests = InterruptAfterInsert(self.server._active_requests)
        failed = Mock(spec_set=["shutdown", "close"])
        failed.close.side_effect = cleanup
        with (patch.object(self.server, "get_request", return_value=(failed, ADDRESS)),
              patch.object(self.server, "process_request") as start,
              self.assertRaises(KeyboardInterrupt) as observed):
            self.server._handle_request_noblock()
        self.assertIs(observed.exception, interruption)
        self.assertIs(observed.exception.__cause__, cleanup)
        self.closed_once(failed)
        start.assert_not_called()
        self.assertEqual(set(self.server._active_requests), {live})
        live.shutdown.assert_not_called()
        live.close.assert_not_called()
        self.server._active_requests = set(self.server._active_requests)
        replacement = self.dispatch()
        self.assertEqual(len(self.workers), 2)
        for worker in self.workers:
            worker()
        self.closed_once(live)
        self.closed_once(replacement)
        self.assertFalse(self.server._active_requests)

    def test_super_verification_exception_closes_unstarted_transport(self):
        failure = ValueError("synthetic verification failed")
        connection = Mock(spec_set=["shutdown", "close"])
        with (patch.object(socketserver.TCPServer, "verify_request", side_effect=failure),
              patch.object(self.server, "get_request", return_value=(connection, ADDRESS)),
              patch.object(self.server, "process_request") as start,
              self.assertRaises(ValueError) as observed):
            self.server._handle_request_noblock()
        self.assertIs(observed.exception, failure)
        self.closed_once(connection)
        self.assertFalse(self.server._active_requests)
        start.assert_not_called()

    def test_thread_start_failure_is_closed_once_and_releases_its_own_slot(self):
        self.dispatch()
        failed = self.dispatch(start_error=RuntimeError("fixture"))
        self.server.handle_error.assert_called_once_with(failed, ADDRESS)
        self.closed_once(failed)
        self.dispatch()
        self.closed_once(self.dispatch())
        self.assertEqual(len(self.workers), 2)

    def test_handler_failure_releases_its_own_slot(self):
        first, second = self.dispatch(), self.dispatch()
        self.server.finish_request.side_effect = ValueError("fixture")
        self.workers.pop(0)()
        self.closed_once(first)
        self.server.handle_error.assert_called_once_with(first, ADDRESS)
        second.close.assert_not_called()
        self.dispatch()
        self.closed_once(self.dispatch())
        self.assertEqual(len(self.workers), 2)

    def test_close_error_releases_slot_and_does_not_close_a_different_connection(self):
        first, second = self.dispatch(), self.dispatch()
        first.close.side_effect = OSError("synthetic close error")
        with self.assertRaises(OSError):
            self.workers.pop(0)()
        self.closed_once(first)
        second.close.assert_not_called()
        self.dispatch()
        self.closed_once(self.dispatch())
        self.assertEqual(len(self.workers), 2)

    def test_slot_remains_reserved_until_close_finishes(self):
        first, second = self.dispatch(), self.dispatch()
        first.close.side_effect = lambda: self.closed_once(self.dispatch())
        self.workers.pop(0)()
        self.assertEqual(len(self.workers), 1)
        self.closed_once(first)
        second.close.assert_not_called()
        replacement = self.dispatch()
        self.assertEqual(len(self.workers), 2)
        self.workers[-1]()
        self.closed_once(replacement)

    def test_pre_dispatch_check_holds_limit_across_concurrent_callers(self):
        requests = [MagicMock() for _ in range(4)]
        ready = threading.Barrier(len(requests))
        def go(request):
            ready.wait(timeout=10)
            return self.server.verify_request(request, ADDRESS)
        with ThreadPoolExecutor(max_workers=len(requests)) as executor:
            decisions = list(executor.map(go, requests))
        self.assertEqual(decisions.count(True), self.server.max_active_requests)
        for connection in requests:
            self.server.shutdown_request(connection)
            self.closed_once(connection)

    def test_stop_snapshot_only_contains_live_owners_and_is_idempotent(self):
        finished, live = self.dispatch(), self.dispatch()
        self.workers.pop(0)()
        self.closed_once(finished)
        self.assertFalse(self.server.admission_stopped)
        self.assertEqual(self.server.stop_admission(), (live,))
        self.assertTrue(self.server.admission_stopped)
        self.assertEqual(self.server.stop_admission(), ())
        self.closed_once(self.dispatch())
        # Taking a snapshot must not close a socket being handled.
        live.close.assert_not_called()
        self.workers.pop(0)()
        self.closed_once(live)
        self.closed_once(self.dispatch())
        self.assertEqual(self.workers, [])

    def test_stopping_idle_server_does_not_stop_other_instance(self):
        other = self.make_server()
        self.assertEqual(self.server.stop_admission(), ())
        self.closed_once(self.dispatch())
        self.assertFalse(other.admission_stopped)
        other_conn = self.dispatch(other)
        self.workers.pop(0)()
        self.closed_once(other_conn)
