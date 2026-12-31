"""A direct TCP resolver failure is not proof of a closed port (mock only)."""
import socket
import unittest
from unittest.mock import MagicMock, patch
from urllib.error import URLError

from netscope.smart import diagnose


class TcpResolverFindingsTests(unittest.TestCase):
    def test_direct_resolver_failure_is_explained_independently(self):
        for lang, title in (
            ("en", "TCP: the direct connection reported a name-resolution error"),
            ("ru", "TCP: прямое подключение сообщило об ошибке разрешения имени"),
            ("tg", "TCP: пайвасти мустақим хатои ҳалкунии номро хабар дод"),
        ):
            for dns_ok in (True, False):
                for https_ok in (True, False):
                    for failure, resolver_failed in (
                        (socket.gaierror(socket.EAI_AGAIN, "synthetic resolver detail"), True),
                        (socket.gaierror(socket.EAI_NONAME, "synthetic resolver detail"), True),
                        (OSError("synthetic resolver detail"), False),
                    ):
                        with (
                            self.subTest(lang=lang, dns=dns_ok, https=https_ok, typed=resolver_failed),
                            patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": dns_ok}, None)) as dns,
                            patch("netscope.cli.socket.create_connection", side_effect=failure) as tcp,
                            patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                            patch("netscope.smart.urlopen", side_effect=None if https_ok else URLError("fixture")) as https,
                        ):
                            response = MagicMock()
                            response.__enter__.return_value.status = 200
                            https.return_value = response
                            result = diagnose("fixture.invalid", lang=lang)
                        self.assertEqual(result["status"], "healthy" if dns_ok and https_ok else
                                         "limited" if dns_ok or https_ok else "problem")
                        self.assertEqual(result["checks"]["dns"], {"ok": dns_ok})
                        self.assertEqual(result["checks"]["https"]["ok"], https_ok)
                        self.assertFalse(result["checks"]["tcp_443"]["open"])
                        self.assertEqual(result["checks"]["tcp_443"]["error"],
                                         "TCP connection reported a name-resolution error" if resolver_failed else "synthetic resolver detail")
                        matching = [f for f in result["findings"] if f["title"] == title]
                        self.assertEqual(len(matching), int(resolver_failed))
                        self.assertNotIn("synthetic resolver detail", str(matching))
                        for operation in (dns, tcp, ping, https):
                            operation.assert_called_once()
                        self.assertEqual(https.call_args.args[0].get_method(), "HEAD")

    def test_connected_socket_resolver_error_during_cleanup_does_not_change_success(self):
        with (
            patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)),
            patch("netscope.cli.socket.create_connection") as tcp,
            patch("netscope.smart.cli.ping_host", return_value={"ok": True}),
            patch("netscope.smart.urlopen") as https,
        ):
            tcp.return_value.__exit__.side_effect = socket.gaierror(socket.EAI_AGAIN, "fixture cleanup")
            https.return_value.__enter__.return_value.status = 200
            result = diagnose("fixture.invalid")
        self.assertTrue(result["checks"]["tcp_443"]["open"])
        self.assertFalse(any("direct connection reported a name-resolution error" in f["title"] for f in result["findings"]))
        tcp.assert_called_once()
