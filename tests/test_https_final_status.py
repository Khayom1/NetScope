"""Only usable final HTTP status evidence, without external requests."""
import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
from urllib.error import HTTPError

from netscope.cli import main


class FinalStatusTests(unittest.TestCase):
    def test_final_status_adapter_shapes_and_nonfinal_status(self):
        for lang, title in (
            ("en", "HTTPS did not produce a usable HTTP response"),
            ("ru", "HTTPS не получил пригодный ответ HTTP"),
            ("tg", "HTTPS ҷавоби қобили истифодаи HTTP нагирифт"),
        ):
            for code in (100, 101, 199, 200, 204, 302, 404, 503, 599, 600, 999, None, "200", True):
                for raises in (False, True):
                    with (
                        self.subTest(lang=lang, code=code, raises=raises),
                        patch("sys.argv", ["netscope", "diagnose", "fixture.invalid", "--lang", lang, "--json"]),
                        patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)) as dns,
                        patch("netscope.smart.cli.check_port", return_value={"open": True}) as tcp,
                        patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                        patch("netscope.smart.urlopen") as fetch,
                        redirect_stdout(io.StringIO()) as out,
                    ):
                        if raises:
                            fetch.side_effect = HTTPError("https://fixture.invalid/", code, "private fixture", {}, None)
                        else:
                            fetch.return_value.__enter__.return_value.status = code
                        main()
                        result = json.loads(out.getvalue())
                        valid = type(code) is int and 200 <= code <= 599
                        expected = {"checked": True, "ok": valid}
                        if valid:
                            expected["status_code"] = code
                            if raises:
                                expected["note"] = ("The server returned an HTTP error status." if code >= 400 else
                                                    "The HTTP adapter reported this response through an HTTPError exception.")
                        else:
                            expected["error"] = "HTTPS exchange did not produce a usable HTTP response"
                        self.assertEqual(result["checks"]["https"], expected)
                        self.assertEqual(result["status"], "healthy" if valid else "limited")
                        self.assertEqual(sum(f["title"] == title for f in result["findings"]), 0 if valid else 1)
                        self.assertNotIn("private fixture", out.getvalue())
                        for operation in (dns, tcp, ping, fetch):
                            operation.assert_called_once()
                        self.assertEqual(fetch.call_args.args[0].get_method(), "HEAD")


if __name__ == "__main__":
    unittest.main()
