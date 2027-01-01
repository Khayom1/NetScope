"""Retain direct TCP refusal in Smart findings, independently of DNS/HTTPS."""
import unittest
from unittest.mock import MagicMock, patch
from urllib.error import URLError

from netscope.smart import diagnose


class TcpRefusalFindingTests(unittest.TestCase):
    def test_direct_refusal_is_explained_independently(self):
        for lang, title in (
            ("en", "TCP: the direct connection reported a refusal"),
            ("ru", "TCP: при прямом подключении получен отказ"),
            ("tg", "TCP: рад шудани пайвасти мустақим хабар дода шуд"),
        ):
            for dns_ok in (True, False):
                for https_ok in (True, False):
                    for failure, refused in (
                        (ConnectionRefusedError(), True),
                        (ConnectionRefusedError("synthetic adapter detail"), True),
                        (OSError("synthetic refusal-like detail"), False),
                    ):
                        with (
                            self.subTest(lang=lang, dns=dns_ok, https=https_ok, failure=type(failure)),
                            patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": dns_ok}, None)) as dns,
                            patch("netscope.cli.socket.create_connection", side_effect=failure) as tcp,
                            patch("netscope.smart.urlopen", side_effect=None if https_ok else URLError("fixture failure")) as https,
                            patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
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
                                             "TCP connection reported a refusal" if refused else str(failure))
                            matching = [item for item in result["findings"] if item["title"] == title]
                            self.assertEqual(len(matching), int(refused))
                            if matching:
                                self.assertNotIn("synthetic adapter detail", str(matching))
                                self.assertIn("DNS", matching[0]["action"])
                                self.assertIn("HTTPS", matching[0]["action"])
                            for operation in (dns, tcp, https, ping):
                                operation.assert_called_once()
                            self.assertEqual(https.call_args.args[0].get_method(), "HEAD")

    def test_refusal_while_closing_does_not_erase_connected_result(self):
        with (
            patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)),
            patch("netscope.cli.socket.create_connection") as tcp,
            patch("netscope.smart.urlopen") as https,
            patch("netscope.smart.cli.ping_host", return_value={"ok": True}),
        ):
            tcp.return_value.__exit__.side_effect = ConnectionRefusedError("synthetic cleanup detail")
            https.return_value.__enter__.return_value.status = 200
            result = diagnose("fixture.invalid")
        self.assertTrue(result["checks"]["tcp_443"]["open"])
        self.assertNotIn("error", result["checks"]["tcp_443"])
        self.assertEqual(result["status"], "healthy")
        self.assertEqual(len(result["findings"]), 1)
        tcp.assert_called_once()


if __name__ == "__main__":
    unittest.main()
