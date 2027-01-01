"""A direct TCP refusal is not proof of a service-wide outage (mock only)."""
import unittest
from unittest.mock import MagicMock, patch
from urllib.error import URLError

from netscope.smart import diagnose


class TcpRefusalFindingsTests(unittest.TestCase):
    def test_direct_refusal_is_explained_independently(self):
        for lang, title in (
            ("en", "TCP: the direct connection reported a refusal"),
            ("ru", "TCP: прямое подключение сообщило об отказе"),
            ("tg", "TCP: пайвасти мустақим рад шуд"),
        ):
            for dns_ok in (True, False):
                for https_ok in (True, False):
                    for failure, refused in (
                        (ConnectionRefusedError(), True),
                        (ConnectionRefusedError("synthetic refusal detail"), True),
                        (OSError("synthetic refusal detail"), False),
                    ):
                        with (
                            self.subTest(lang=lang, dns=dns_ok, https=https_ok, typed=refused),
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
                                         "TCP connection reported a refusal" if refused else "synthetic refusal detail")
                        matching = [f for f in result["findings"] if f["title"] == title]
                        self.assertEqual(len(matching), int(refused))
                        self.assertNotIn("synthetic refusal detail", str(matching))
                        for operation in (dns, tcp, ping, https):
                            operation.assert_called_once()
                        self.assertEqual(https.call_args.args[0].get_method(), "HEAD")

    def test_connected_socket_refusal_during_cleanup_does_not_change_success(self):
        with (
            patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)),
            patch("netscope.cli.socket.create_connection") as tcp,
            patch("netscope.smart.cli.ping_host", return_value={"ok": True}),
            patch("netscope.smart.urlopen") as https,
        ):
            tcp.return_value.__exit__.side_effect = ConnectionRefusedError("fixture cleanup")
            https.return_value.__enter__.return_value.status = 200
            result = diagnose("fixture.invalid")
        self.assertTrue(result["checks"]["tcp_443"]["open"])
        self.assertFalse(any("direct connection reported a refusal" in f["title"] for f in result["findings"]))
        tcp.assert_called_once()
