"""A local HTTPS adapter failure must not discard independent observations."""
from contextlib import ExitStack
import io
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler

from netscope.smart import diagnose


class SmartAdapterLifecycleTests(unittest.TestCase):
    def arrange(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        host = "fixture.invalid"
        dns = {"host": host, "ok": True, "addresses": ["192.0.2.1"], "elapsed_ms": 1}
        tcp = {"host": host, "port": 443, "open": True, "elapsed_ms": 2}
        ping = {"host": host, "ok": False, "error": "ping command not found"}
        self.dns = stack.enter_context(patch("netscope.smart.cli._dns_lookup_with_reason", return_value=(dns, None)))
        self.tcp = stack.enter_context(patch("netscope.smart.cli.check_port", return_value=tcp))
        self.ping = stack.enter_context(patch("netscope.smart.cli.ping_host", return_value=ping))
        self.fetch = stack.enter_context(patch("netscope.smart.urlopen"))
        return host, {"dns": dns, "tcp_443": tcp, "ping": ping}

    def assert_independent(self, result, evidence):
        self.assertEqual({name: result["checks"][name] for name in evidence}, evidence)
        for adapter in (self.dns, self.tcp, self.fetch, self.ping):
            adapter.assert_called_once()
        self.assertEqual(self.fetch.call_args.args[0].get_method(), "HEAD")

    def assert_local_error(self, result):
        self.assertEqual(result["status"], "limited")
        self.assertEqual(result["checks"]["https"], {"checked": True, "ok": False,
            "error": "HTTPS request could not be processed by the local adapter"})
        self.assertNotIn("fixture-config", str(result))

    def test_malformed_local_proxy_does_not_abort_diagnosis(self):
        host, evidence = self.arrange()
        # Exercise the real stdlib configuration parser. It raises before any
        # proxy bypass, DNS or socket operation; do not use system settings.
        adapter = ProxyHandler({})
        self.fetch.side_effect = lambda request, timeout: adapter.proxy_open(
            request, "http:/fixture-config", "https")
        result = diagnose(host)
        self.assert_independent(result, evidence)
        self.assert_local_error(result)

    def test_local_value_error_wrapped_by_urlerror_has_the_same_result(self):
        host, evidence = self.arrange()
        self.fetch.side_effect = URLError(ValueError("fixture-config"))
        result = diagnose(host)
        self.assert_independent(result, evidence)
        self.assert_local_error(result)

    def test_response_close_does_not_replace_observed_status(self):
        host, evidence = self.arrange()
        response = self.fetch.return_value
        response.__enter__.return_value.status = 202
        response.__exit__.side_effect = ValueError("fixture-config")
        result = diagnose(host)
        self.assert_independent(result, evidence)
        self.assertEqual(result["checks"]["https"], {"checked": True, "ok": True, "status_code": 202})
        response.__exit__.assert_called_once()
        self.assertNotIn("fixture-config", str(result))

    def test_http_error_close_does_not_replace_observed_status(self):
        host, evidence = self.arrange()
        stream = io.BytesIO()
        self.addCleanup(stream.close)
        exc = HTTPError("https://" + host, 503, "fixture", {}, stream)
        exc.close = Mock(side_effect=ValueError("fixture-config"))
        self.fetch.side_effect = exc
        result = diagnose(host)
        self.assert_independent(result, evidence)
        self.assertEqual(result["checks"]["https"], {"checked": True, "ok": True, "status_code": 503,
            "note": "The server returned an HTTP error status."})
        exc.close.assert_called_once()
        self.assertNotIn("fixture-config", str(result))

    def test_interruption_is_not_an_adapter_error(self):
        host, _ = self.arrange()
        self.fetch.side_effect = KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            diagnose(host)
        self.dns.assert_called_once()
        self.tcp.assert_called_once()
        self.fetch.assert_called_once()
        self.ping.assert_not_called()

    def test_invalid_user_target_still_fails_before_adapters(self):
        self.arrange()
        with self.assertRaises(ValueError):
            diagnose("https://fixture.invalid/")
        for adapter in (self.dns, self.tcp, self.fetch, self.ping):
            adapter.assert_not_called()
