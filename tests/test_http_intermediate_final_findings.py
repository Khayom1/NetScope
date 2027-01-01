"""Interpret received 3xx status independently of the adapter's exception shape."""
import io
import json
import socket
import subprocess
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import HTTPDefaultErrorHandler

from netscope import cli


ADAPTER_NOTE = "The HTTP adapter reported this response through an HTTPError exception."
ERROR_NOTE = "The server returned an HTTP error status."
EXPECTED = {
    "en": ("multiple choices", "Not Modified", "conditional request", "complete page"),
    "ru": ("несколько вариантов", "Not Modified", "условный запрос", "полную загрузку"),
    "tg": ("якчанд интихоб", "Not Modified", "дархости шартӣ", "пурра бор"),
}


class IntermediateFinalStatusFindingsTests(unittest.TestCase):
    def diagnose(self, *, lang, code, raised, dns_ok=True, tcp_ok=False, ping_code=-15, ping_output="3 packets transmitted, 2 received, 33.3% packet loss"):
        body = io.BytesIO(b"synthetic unread body")
        # Use the standard library's response exception handler itself, purely
        # in memory, including non-4xx/5xx statuses the handler can carry.
        def report_status(request, **kwargs):
            return HTTPDefaultErrorHandler().http_error_default(request, body, code, "fixture response", {})
        with (
            patch("sys.argv", ["netscope", "diagnose", "fixture.invalid", "--lang", lang, "--json"]),
            patch("netscope.cli.socket.getaddrinfo", side_effect=None if dns_ok else socket.gaierror(socket.EAI_AGAIN, "fixture"),
                  return_value=[(socket.AF_INET,socket.SOCK_STREAM,6,"",("192.0.2.12",0))]) as dns,
            patch("netscope.cli.socket.create_connection", side_effect=None if tcp_ok else ConnectionRefusedError("fixture refusal")) as tcp,
            patch("netscope.smart.urlopen", side_effect=report_status if raised else None) as https,
            patch("netscope.cli.platform.system", return_value="Linux"),
            patch("netscope.cli.subprocess.run", return_value=subprocess.CompletedProcess([],ping_code,ping_output,"")) as ping,
            redirect_stdout(io.StringIO()) as out,
        ):
            https.return_value.__enter__.return_value.status=code
            cli.main()
        for operation in (dns,tcp,https,ping): operation.assert_called_once()
        self.assertEqual(https.call_args.args[0].get_method(),"HEAD")
        if raised: self.assertTrue(body.closed)
        else: body.close()
        result=json.loads(out.getvalue())
        self.assertEqual(result["status"],"healthy" if dns_ok else "limited")
        self.assertEqual(result["checks"]["dns"]["ok"],dns_ok)
        self.assertIs(result["checks"]["tcp_443"]["open"],tcp_ok)
        self.assertEqual(result["checks"]["ping"]["returncode"],ping_code)
        self.assertEqual(result["checks"]["ping"]["output"],ping_output)
        expected={"checked":True,"ok":True,"status_code":code}
        if raised: expected["note"]=ERROR_NOTE if code>=400 else ADAPTER_NOTE
        self.assertEqual(result["checks"]["https"],expected)
        return result

    def test_non_error_status_preserves_class_when_adapter_raises(self):
        # A redirect exception is a transport response and does not recategorize
        # the returned numeric status as a client or server error.
        for lang in EXPECTED:
            for code in (200, 204, 301, 302, 303, 305, 306, 307, 308, 403, 503):
                with self.subTest(lang=lang, code=code):
                    self.diagnose(lang=lang,code=code,raised=True)

    def test_multiple_choices_and_not_modified_are_not_inferred_page_loads(self):
        for lang,(choices,modified,conditional,complete) in EXPECTED.items():
            for code in (300,304):
                for raised in (False,True):
                    # Pair responses with independent observations: interrupted
                    # partial ping and unsuccessful direct TCP; then missing
                    # DNS resolution with successful TCP and an empty ping result.
                    for dns_ok,tcp_ok,ping_code,ping_output,expected_stats in (
                        (True,False,-15,"3 packets transmitted, 2 received, 33.3% packet loss",{"packet_loss_percent":33.3}),
                        (False,True,0,"synthetic untranslated summary",{}),
                        (True,True,2,"0% packet loss",{"packet_loss_percent":0.0}),
                    ):
                        with self.subTest(lang=lang,code=code,raised=raised,dns=dns_ok,tcp=tcp_ok,ping=ping_code):
                            result=self.diagnose(lang=lang,code=code,raised=raised,dns_ok=dns_ok,tcp_ok=tcp_ok,ping_code=ping_code,ping_output=ping_output)
                            self.assertEqual(result["checks"]["ping"]["statistics"],expected_stats)
                            matching=[f for f in result["findings"] if f"HTTP {code}" in f["title"]]
                            self.assertEqual(len(matching),1)
                            reason=matching[0]["why"]
                            self.assertIn(choices if code==300 else modified,reason)
                            if code==304: self.assertIn(conditional,reason)
                            self.assertIn(complete,reason)


if __name__=="__main__": unittest.main()
