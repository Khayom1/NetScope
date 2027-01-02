import errno
import io
import json
import socket
import subprocess
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler
from unittest.mock import patch

from netscope import cli
from netscope.smart import diagnose


class SmartDiagnosisTests(unittest.TestCase):
    def test_unicode_authority_delimiters_are_rejected_before_any_probe(self):
        for char in ("／", "：", "＠", "？", "＃", "℀"):
            host = f"intranet{char}notes.invalid"
            with (
                self.subTest(host=host),
                patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)) as dns,
                patch("netscope.smart.cli.check_port", return_value={"open": True}) as tcp,
                patch("netscope.smart.urlopen") as http,
                patch("netscope.smart.cli.ping_host") as ping,
            ):
                with self.assertRaisesRegex(ValueError, "^Enter a hostname or IP address"):
                    diagnose(host)
                for adapter in (dns, tcp, http, ping):
                    adapter.assert_not_called()

    def test_unicode_authority_preflight_preserves_benign_names(self):
        from netscope.smart import validate_diagnosis_host
        for host in ("café.invalid", "мисол.invalid", "例え.invalid", "１２３.invalid", "2001:db8::1"):
            with self.subTest(host=host):
                self.assertEqual(validate_diagnosis_host(host), host)

    def test_https_head_request_uses_the_expected_authority(self):
        cases = (
            ("device.example.test", "device.example.test"),
            ("192.0.2.1", "192.0.2.1"),
            ("2001:db8::1", "[2001:db8::1]"),
            ("::ffff:192.0.2.1", "[::ffff:192.0.2.1]"),
        )
        for host, authority in cases:
            with (
                self.subTest(host=host),
                patch("netscope.smart.cli._dns_lookup_with_reason",
                      return_value=({"ok": True, "addresses": [host]}, None)) as dns,
                patch("netscope.smart.cli.check_port", return_value={"open": True}) as tcp,
                patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                patch("netscope.smart.urlopen") as request,
            ):
                request.return_value.__enter__.return_value.status = 200
                result = diagnose(host, timeout=2.0)

                request.assert_called_once()
                argument = request.call_args.args[0]
                self.assertEqual(argument.get_method(), "HEAD")
                self.assertEqual(argument.full_url, f"https://{authority}/")
                parts = urlsplit(argument.full_url)
                self.assertEqual(parts.hostname, host)
                self.assertIsNone(parts.port)
                self.assertEqual(request.call_args.kwargs, {"timeout": 2.0})
                dns.assert_called_once_with(host)
                tcp.assert_called_once_with(host, 443, 2.0)
                ping.assert_called_once_with(host, count=3, timeout=2)
                self.assertEqual(result["checks"]["https"]["status_code"], 200)

    @patch("netscope.smart.cli.ping_host", return_value={"ok": False, "error": "blocked"})
    @patch("netscope.smart.urlopen")
    @patch("netscope.smart.cli.check_port", return_value={"open": True, "port": 443})
    @patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True, "addresses": ["192.0.2.1"]}, None))
    def test_healthy_https_even_when_ping_blocked(self, dns, port, urlopen, ping):
        response = urlopen.return_value.__enter__.return_value
        response.status = 200
        result = diagnose("example.com")
        self.assertEqual(result["status"], "healthy")
        self.assertTrue(any("secure connection" in item["title"].lower()
                            for item in result["findings"]))

    @patch("netscope.smart.cli.ping_host", return_value={"ok": False, "error": "blocked"})
    @patch("netscope.smart.urlopen", side_effect=OSError("offline"))
    @patch("netscope.smart.cli.check_port", return_value={"open": False})
    @patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": False, "error": "no dns"}, None))
    def test_dns_failure_is_explained(self, dns, port, urlopen, ping):
        result = diagnose("bad.invalid")
        self.assertEqual(result["status"], "problem")
        self.assertIn("DNS", result["findings"][0]["title"])

    def test_timeout_is_bounded(self):
        with self.assertRaises(ValueError):
            diagnose("example.com", timeout=99)


    @patch("netscope.smart.cli.ping_host", return_value={"ok": False, "error": "blocked"})
    @patch("netscope.smart.urlopen", side_effect=OSError("offline"))
    @patch("netscope.smart.cli.check_port", return_value={"open": False})
    @patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": False, "error": "no dns"}, None))
    def test_diagnosis_supports_three_languages(self, dns, port, urlopen, ping):
        tajik = diagnose("bad.invalid", lang="tg")
        russian = diagnose("bad.invalid", lang="ru")
        english = diagnose("bad.invalid", lang="en")
        self.assertIn("суроғаи IP", tajik["findings"][0]["title"])
        self.assertIn("не удалось", russian["findings"][0]["title"])
        self.assertIn("could not be resolved", english["findings"][0]["title"])

    def test_cli_distinguishes_temporary_dns_failure_and_timeout(self):
        expected = {
            "en": ("could not be resolved", "temporary resolution failure", "timed out",
                   "Try again"),
            "ru": ("не удалось", "временная ошибка", "истекло время ожидания",
                   "Повторите"),
            "tg": ("ёфт нашуд", "хатои муваққатӣ", "ба охир расид",
                   "такрор кунед"),
        }
        fixture_detail = "synthetic resolver failure"
        cases = (
            socket.gaierror(socket.EAI_NONAME, fixture_detail),
            socket.gaierror(socket.EAI_AGAIN, fixture_detail),
            TimeoutError(fixture_detail),
        )
        for lang, (generic, temporary, timeout, retry) in expected.items():
            for i, (failure, title) in enumerate(zip(cases, (generic, temporary, timeout))):
                with (
                    self.subTest(lang=lang, failure=failure),
                    patch("sys.argv", [
                        "netscope", "diagnose", "fixture.test", "--lang", lang, "--json",
                    ]),
                    patch("netscope.cli.socket.getaddrinfo", side_effect=failure) as resolver,
                    patch("netscope.smart.cli.check_port", return_value={"open": False}),
                    patch("netscope.smart.cli.ping_host", return_value={"ok": True}),
                    patch("netscope.smart.urlopen", side_effect=OSError("fixture unavailable")),
                    redirect_stdout(io.StringIO()) as out,
                ):
                    cli.main()
                    resolver.assert_called_once_with(
                        "fixture.test", None, socket.AF_UNSPEC, socket.SOCK_STREAM,
                    )
                    report = json.loads(out.getvalue())
                    self.assertEqual(report["status"], "problem")
                    dns = report["checks"]["dns"]
                    self.assertEqual(set(dns), {"host", "ok", "error", "elapsed_ms"})
                    self.assertFalse(dns["ok"])
                    self.assertEqual(dns["error"], str(failure))
                    self.assertEqual(len(report["findings"]), 1)
                    finding = report["findings"][0]
                    self.assertIn(title, finding["title"])
                    self.assertNotIn(fixture_detail, finding["why"])
                    if i:
                        self.assertIn(retry.lower(), finding["action"].lower())

    @unittest.skipUnless(hasattr(socket, "EAI_FAIL"), "platform does not expose EAI_FAIL")
    def test_cli_distinguishes_resolver_failure_from_a_missing_name(self):
        markers = {
            "en": ("system resolver reported a failure", "does not show that the hostname is wrong"),
            "ru": ("ошибка системной службы DNS", "не означает, что имя хоста неверно"),
            "tg": ("ҳалкунандаи номҳо хато дод", "маънои нодуруст будани номи сомонаро надорад"),
        }
        host = "fixture.test"
        failure = socket.gaierror(socket.EAI_FAIL, "synthetic resolver output")
        for lang, (title, why) in markers.items():
            with (
                self.subTest(lang=lang),
                patch("sys.argv", ["netscope", "diagnose", host, "--lang", lang, "--json"]),
                patch("netscope.cli.socket.getaddrinfo", side_effect=failure) as resolve,
                patch("netscope.smart.cli.check_port", return_value={"open": False}) as connect,
                patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                patch("netscope.smart.urlopen", side_effect=OSError("fixture unavailable")) as fetch,
                redirect_stdout(io.StringIO()) as out,
            ):
                cli.main()
                report = json.loads(out.getvalue())
                self.assertEqual(report["status"], "problem")
                dns = report["checks"]["dns"]
                self.assertEqual(set(dns), {"host", "ok", "error", "elapsed_ms"})
                self.assertFalse(dns["ok"])
                self.assertEqual(dns["error"], str(failure))
                self.assertEqual(len(report["findings"]), 1)
                self.assertIn(title, report["findings"][0]["title"])
                self.assertIn(why, report["findings"][0]["why"])
                resolve.assert_called_once_with(host, None, socket.AF_UNSPEC, socket.SOCK_STREAM)
                connect.assert_called_once_with(host, 443, 3.0)
                ping.assert_called_once_with(host, count=3, timeout=3)
                fetch.assert_called_once()
                self.assertEqual(fetch.call_args.args[0].get_method(), "HEAD")

    def test_cli_reports_mixed_dns_and_https_results(self):
        markers = {
            "en": ("HTTPS responded", "could not be resolved"),
            "ru": ("HTTPS ответил", "не удалось"),
            "tg": ("HTTPS ҷавоб дод", "ёфт нашуд"),
        }
        host = "fixture.test"
        dns = {"host": host, "ok": False, "error": "synthetic DNS failure"}
        tcp = {"host": host, "port": 443, "open": False}
        for lang, (mixed_title, dns_title) in markers.items():
            for code in (200, 403):
                with (
                    self.subTest(lang=lang, code=code),
                    patch("sys.argv", ["netscope", "diagnose", host, "--lang", lang, "--json"]),
                    patch("netscope.smart.cli._dns_lookup_with_reason", return_value=(dns, None)) as resolve,
                    patch("netscope.smart.cli.check_port", return_value=tcp) as connect,
                    patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                    patch("netscope.smart.urlopen") as fetch,
                    redirect_stdout(io.StringIO()) as out,
                ):
                    if code == 200:
                        fetch.return_value.__enter__.return_value.status = code
                    else:
                        fetch.side_effect = HTTPError("https://fixture.test/", code, "Fixture", {}, None)
                    cli.main()
                    report = json.loads(out.getvalue())
                    self.assertEqual(report["status"], "limited")
                    self.assertEqual(report["checks"]["dns"], dns)
                    self.assertEqual(report["checks"]["tcp_443"], tcp)
                    self.assertTrue(report["checks"]["https"]["ok"])
                    self.assertEqual(report["checks"]["https"]["status_code"], code)
                    self.assertIn(mixed_title, report["findings"][0]["title"])
                    self.assertIn(dns_title, report["findings"][1]["title"])
                    self.assertEqual(len(report["findings"]), 2 if code == 200 else 3)
                    if code == 403:
                        self.assertIn("403", report["findings"][2]["title"])
                    for check in (resolve, connect, fetch, ping):
                        check.assert_called_once()

    def test_cli_explains_a_tcp_connection_despite_dns_and_https_failures(self):
        markers = {
            "en": ("TCP port 443 was reachable", "HTTPS request still failed"),
            "ru": ("TCP-порт 443 был доступен", "запрос HTTPS не удался"),
            "tg": ("TCP-порти 443 дастрас буд", "дархости HTTPS муваффақ нашуд"),
        }
        host = "fixture.test"
        dns = {"host": host, "ok": False, "error": "fixture DNS failure"}
        ping = {"host": host, "ok": True}
        for lang, (title, reason) in markers.items():
            for tcp_open in (False, True):
                tcp = {"host": host, "port": 443, "open": tcp_open}
                hdr_error = "fixture HTTPS failure"
                with (
                    self.subTest(lang=lang, tcp_open=tcp_open),
                    patch("sys.argv", ["netscope", "diagnose", host, "--lang", lang, "--json"]),
                    patch("netscope.smart.cli._dns_lookup_with_reason", return_value=(dns, None)) as resolve,
                    patch("netscope.smart.cli.check_port", return_value=tcp) as connect,
                    patch("netscope.smart.cli.ping_host", return_value=ping) as echo,
                    patch("netscope.smart.urlopen", side_effect=OSError(hdr_error)) as fetch,
                    redirect_stdout(io.StringIO()) as out,
                ):
                    cli.main()
                    resolve.assert_called_once_with(host)
                    connect.assert_called_once_with(host, 443, 3.0)
                    echo.assert_called_once_with(host, count=3, timeout=3)
                    fetch.assert_called_once()
                    self.assertEqual(fetch.call_args.args[0].get_method(), "HEAD")
                    self.assertEqual(fetch.call_args.args[0].full_url, f"https://{host}/")
                    self.assertEqual(fetch.call_args.kwargs, {"timeout": 3.0})
                    report = json.loads(out.getvalue())
                    self.assertEqual(report["status"], "problem")
                    self.assertEqual(report["checks"], {
                        "dns": dns, "tcp_443": tcp, "ping": ping,
                        "https": {"checked": True, "ok": False, "error": hdr_error},
                    })
                    self.assertEqual(len(report["findings"]), 2 if tcp_open else 1)
                    if tcp_open:
                        finding = report["findings"][0]
                        self.assertIn(title, finding["title"])
                        self.assertIn(reason, finding["why"])
                    self.assertTrue(report["findings"][-1]["title"].startswith("DNS:"))

    def test_cli_dns_keeps_original_raw_result_for_temporary_failure(self):
        failure = socket.gaierror(socket.EAI_AGAIN, "synthetic resolver failure")
        with (
            patch("sys.argv", ["netscope", "dns", "fixture.test", "--json"]),
            patch("netscope.cli.socket.getaddrinfo", side_effect=failure),
            redirect_stdout(io.StringIO()) as out,
        ):
            cli.main()
        report = json.loads(out.getvalue())
        self.assertEqual(report["host"], "fixture.test")
        self.assertFalse(report["ok"])
        self.assertEqual(report["error"], str(failure))
        self.assertEqual(set(report), {"host", "ok", "error", "elapsed_ms"})

    def test_diagnosis_rejects_unsupported_language(self):
        with self.assertRaises(ValueError):
            diagnose("example.com", lang="fr")


    @patch("netscope.smart.cli.ping_host", return_value={"ok": False, "error": "blocked"})
    @patch("netscope.smart.urlopen", side_effect=OSError("TLS handshake failed"))
    @patch("netscope.smart.cli.check_port", return_value={"open": True, "port": 443})
    @patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True, "addresses": ["192.0.2.1"]}, None))
    def test_open_tcp_port_does_not_mask_failed_https(self, dns, port, urlopen, ping):
        result = diagnose("example.com")
        self.assertEqual(result["status"], "limited")
        self.assertTrue(result["checks"]["tcp_443"]["open"])
        self.assertFalse(result["checks"]["https"]["ok"])
        self.assertIn("TCP port 443 was reachable, but HTTPS failed",
                      result["findings"][0]["title"])

    @patch("netscope.smart.cli.ping_host", return_value={"ok": False, "error": "blocked"})
    @patch("netscope.smart.urlopen")
    @patch("netscope.smart.cli.check_port", return_value={"open": False, "port": 443})
    @patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True, "addresses": ["192.0.2.1"]}, None))
    def test_http_error_response_still_confirms_https_transport(self, dns, port, urlopen, ping):
        urlopen.side_effect = HTTPError(
            "https://example.com/", 503, "Unavailable", {}, None
        )
        result = diagnose("example.com")
        self.assertEqual(result["status"], "healthy")
        self.assertTrue(result["checks"]["https"]["ok"])


    def test_cli_explains_http_errors_without_marking_https_unreachable(self):
        # All network-dependent calls are mocked; .test never goes on the wire.
        expected = {
            ("en", 404): ("returned HTTP", "Check the URL"),
            ("en", 500): ("returned HTTP", "Retry later"),
            ("en", 503): ("returned HTTP", "Retry later"),
            ("ru", 404): ("ответ HTTP", "Проверьте URL"),
            ("ru", 500): ("ответ HTTP", "Повторите попытку позже"),
            ("ru", 503): ("ответ HTTP", "Повторите попытку позже"),
            ("tg", 404): ("ҷавоби HTTP", "Суроға"),
            ("tg", 500): ("ҷавоби HTTP", "Баъдтар такрор кунед"),
            ("tg", 503): ("ҷавоби HTTP", "Баъдтар такрор кунед"),
        }
        missing_page_messages = {
            "en": ("could not find the page at this address", "known working page"),
            "ru": ("страница по этому адресу не найдена", "которая точно работает"),
            "tg": ("саҳифа дар ин суроға ёфт нашуд", "ки кор мекунад"),
        }
        unavailable_messages = {
            "en": ("temporarily unable to handle the request", "when to retry"),
            "ru": ("временно не может обработать запрос", "когда повторить попытку"),
            "tg": ("муваққатан дархостро иҷро карда наметавонад", "вақти такрорро"),
        }
        for (lang, code), (title, action) in expected.items():
            with (
                self.subTest(lang=lang, code=code),
                patch("sys.argv", ["netscope", "diagnose", "fixture.test", "--lang", lang, "--json"]),
                patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)),
                patch("netscope.smart.cli.check_port", return_value={"open": True}),
                patch("netscope.smart.cli.ping_host", return_value={"ok": True}),
                patch("netscope.smart.urlopen", side_effect=HTTPError(
                    "https://fixture.test/", code, "Fixture error",
                    {"Retry-After": "60"} if code == 503 else {}, None
                )) as fetch,
                redirect_stdout(io.StringIO()) as out,
            ):
                cli.main()
                fetch.assert_called_once()
                self.assertEqual(fetch.call_args.args[0].get_method(), "HEAD")
                result = json.loads(out.getvalue())
                self.assertEqual(result["status"], "healthy")
                self.assertTrue(result["checks"]["https"]["ok"])
                self.assertEqual(result["checks"]["https"]["status_code"], code)
                self.assertEqual(len(result["findings"]), 2)
                finding = result["findings"][1]
                self.assertIn(f"{title} {code}", finding["title"])
                self.assertTrue(finding["action"].startswith(action))
                if code == 404:
                    why, next_step = missing_page_messages[lang]
                    self.assertIn(why, finding["why"])
                    self.assertIn(next_step, finding["action"])
                elif code == 503:
                    why, next_step = unavailable_messages[lang]
                    self.assertIn(why, finding["why"])
                    self.assertIn(next_step, finding["action"])
                else:
                    why, next_step = unavailable_messages[lang]
                    self.assertNotIn(why, finding["why"])
                    self.assertNotIn(next_step, finding["action"])

    def test_cli_explains_method_not_allowed_without_inferring_terminal_method(self):
        host = "fixture.test"
        expected = {
            "en": ("starts with HEAD", "different method after a redirect", "Open the original address in a browser"),
            "ru": ("начинает проверку с HEAD", "другой метод после перенаправления", "Откройте исходный адрес в браузере"),
            "tg": ("санҷишро бо HEAD оғоз мекунад", "пас аз равонакунӣ метавонад усули дигарро истифода барад", "Суроғаи аввалро дар браузер кушоед"),
        }
        for lang, (initial, redirect, action) in expected.items():
            # The reporting contract is independent of which redirects urllib
            # follows on this runtime. Simulate the observed terminal response.
            for endpoint, allow in (("fixture.test", "GET"), ("destination.test", "HEAD"),
                                    ("destination.test", "GET")):
                failure = HTTPError(f"https://{endpoint}/", 405, "Method Not Allowed",
                                    {"Allow": allow}, None)
                with (
                    self.subTest(lang=lang, endpoint=endpoint, allow=allow),
                    patch("sys.argv", ["netscope", "diagnose", host, "--lang", lang, "--json"]),
                    patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)),
                    patch("netscope.smart.cli.check_port", return_value={"open": True}),
                    patch("netscope.smart.cli.ping_host", return_value={"ok": True}),
                    patch("netscope.smart.urlopen", side_effect=failure) as fetch,
                    redirect_stdout(io.StringIO()) as out,
                ):
                    cli.main()
                    fetch.assert_called_once()
                    self.assertEqual(fetch.call_args.args[0].get_method(), "HEAD")
                    result = json.loads(out.getvalue())
                    self.assertEqual(result["status"], "healthy")
                    self.assertEqual(result["checks"]["https"], {
                        "checked": True, "ok": True, "status_code": 405,
                        "note": "The server returned an HTTP error status.",
                    })
                    self.assertEqual(len(result["findings"]), 2)
                    finding = result["findings"][1]
                    self.assertIn("405", finding["title"])
                    self.assertIn(initial, finding["why"])
                    self.assertIn(redirect, finding["why"])
                    self.assertTrue(finding["action"].startswith(action))

    def test_native_head_redirect_reports_only_the_observed_response(self):
        handler = HTTPRedirectHandler()
        destination = "https://destination.test/"
        for code in (301, 302, 303, 307, 308):
            def response_for(request, **kwargs):
                # Exercise the installed adapter's decision without opening a URL.
                effective = handler.redirect_request(request, None, code, "fixture",
                                                     {"Location": destination}, destination)
                self.assertEqual(effective.full_url, destination)
                raise HTTPError(destination, 405, "Method Not Allowed", {}, None)

            with (
                self.subTest(code=code),
                patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)),
                patch("netscope.smart.cli.check_port", return_value={"open": True}),
                patch("netscope.smart.cli.ping_host", return_value={"ok": True}),
                patch("netscope.smart.urlopen", side_effect=response_for) as fetch,
            ):
                report = diagnose("fixture.test")
                fetch.assert_called_once()
                self.assertEqual(fetch.call_args.args[0].get_method(), "HEAD")
                # CPython 3.10 lacks a 308 handler: redirect_request raises
                # HTTPError(308) and our synthetic destination is never reached.
                expected = 308 if code == 308 and not hasattr(handler, "http_error_308") else 405
                self.assertEqual(report["checks"]["https"]["status_code"], expected)
                self.assertEqual(report["status"], "healthy")
                self.assertIn(str(expected), report["findings"][1]["title"])

    def test_cli_explains_rate_limited_http_response_without_retrying(self):
        host = "fixture.test"
        expected = {
            "en": ("too many requests", "Wait before trying again"),
            "ru": ("слишком много запросов", "Подождите перед повторной попыткой"),
            "tg": ("дархостҳо аз ҳад зиёд", "Пеш аз такрори санҷиш каме интизор шавед"),
        }
        for lang, (why, action) in expected.items():
            for headers in ({}, {"Retry-After": "60"}):
                with (
                    self.subTest(lang=lang, headers=headers),
                    patch("sys.argv", ["netscope", "diagnose", host, "--lang", lang, "--json"]),
                    patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)),
                    patch("netscope.smart.cli.check_port", return_value={"open": True}),
                    patch("netscope.smart.cli.ping_host", return_value={"ok": True}),
                    patch("netscope.smart.urlopen", side_effect=HTTPError(
                        f"https://{host}/", 429, "Too Many Requests", headers, None
                    )) as fetch,
                    redirect_stdout(io.StringIO()) as out,
                ):
                    cli.main()
                    fetch.assert_called_once()
                    self.assertEqual(fetch.call_args.args[0].get_method(), "HEAD")
                    result = json.loads(out.getvalue())
                    self.assertEqual(result["status"], "healthy")
                    self.assertEqual(result["checks"]["https"], {
                        "checked": True, "ok": True, "status_code": 429,
                        "note": "The server returned an HTTP error status.",
                    })
                    self.assertEqual(len(result["findings"]), 2)
                    finding = result["findings"][1]
                    self.assertIn("429", finding["title"])
                    self.assertIn(why, finding["why"])
                    self.assertTrue(finding["action"].startswith(action))

    def test_cli_distinguishes_an_http_504_response_from_a_local_https_timeout(self):
        host = "fixture.test"
        expected = {
            "en": ("did not get a timely reply from another server", "Check the service's status"),
            "ru": ("не дождался ответа от другого сервера", "Проверьте состояние сервиса"),
            "tg": ("аз сервери дигар сари вақт ҷавоб нагирифт", "Вазъи хадамотро санҷед"),
        }
        for lang, (why, action) in expected.items():
            for code in (504, None, 503):
                failure = (
                    URLError(TimeoutError("fixture local timeout")) if code is None
                    else HTTPError(f"https://{host}/", code, "Fixture", {}, None)
                )
                with (
                    self.subTest(lang=lang, code=code),
                    patch("sys.argv", ["netscope", "diagnose", host, "--lang", lang, "--json"]),
                    patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)),
                    patch("netscope.smart.cli.check_port", return_value={"open": True}),
                    patch("netscope.smart.cli.ping_host", return_value={"ok": True}),
                    patch("netscope.smart.urlopen", side_effect=failure) as fetch,
                    redirect_stdout(io.StringIO()) as out,
                ):
                    cli.main()
                    fetch.assert_called_once()
                    self.assertEqual(fetch.call_args.args[0].get_method(), "HEAD")
                    result = json.loads(out.getvalue())
                    if code is None:
                        self.assertEqual(result["status"], "limited")
                        self.assertEqual(result["checks"]["https"], {
                            "checked": True, "ok": False, "error": "fixture local timeout",
                        })
                        self.assertEqual(len(result["findings"]), 1)
                        self.assertNotIn(why, result["findings"][0]["why"])
                    else:
                        self.assertEqual(result["status"], "healthy")
                        self.assertEqual(result["checks"]["https"], {
                            "checked": True, "ok": True, "status_code": code,
                            "note": "The server returned an HTTP error status.",
                        })
                        self.assertEqual(len(result["findings"]), 2)
                        finding = result["findings"][1]
                        self.assertIn(str(code), finding["title"])
                        if code == 504:
                            self.assertIn(why, finding["why"])
                            self.assertTrue(finding["action"].startswith(action))
                        else:
                            self.assertNotIn(why, finding["why"])

    def test_cli_explains_unresolved_redirect_without_changing_transport_result(self):
        host = "fixture.test"
        expected = {
            "en": ("did not receive a final response", "Open the original address"),
            "ru": ("не получил итогового ответа", "Откройте исходный адрес"),
            "tg": ("ҷавоби ниҳоӣ нагирифт", "Суроғаи аввалро"),
        }
        for lang, (why, action) in expected.items():
            for code, raises in ((301, False), (302, True), (303, False), (307, True),
                                 (308, False), (308, True), (304, True), (200, False)):
                with (
                    self.subTest(lang=lang, code=code, raises=raises),
                    patch("sys.argv", ["netscope", "diagnose", host, "--lang", lang, "--json"]),
                    patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)),
                    patch("netscope.smart.cli.check_port", return_value={"open": True}),
                    patch("netscope.smart.cli.ping_host", return_value={"ok": True}),
                    patch("netscope.smart.urlopen") as fetch,
                    redirect_stdout(io.StringIO()) as out,
                ):
                    # A redirect is only visible here when it remains the reported outcome.
                    # Model both possible adapter shapes without sending requests.
                    raw = {"checked": True, "ok": True, "status_code": code}
                    if raises:
                        fetch.side_effect = HTTPError(f"https://{host}/", code, "Fixture", {}, None)
                        raw["note"] = "The HTTP adapter reported this response through an HTTPError exception."
                    else:
                        fetch.return_value.__enter__.return_value.status = code
                    cli.main()
                    fetch.assert_called_once()
                    self.assertEqual(fetch.call_args.args[0].get_method(), "HEAD")
                    report = json.loads(out.getvalue())
                    self.assertEqual(report["status"], "healthy")
                    self.assertEqual(report["checks"]["https"], raw)
                    if code == 200:
                        self.assertEqual(len(report["findings"]), 1)
                    elif code == 304:
                        self.assertEqual(len(report["findings"]), 2)
                        self.assertIn("Not Modified", report["findings"][1]["why"])
                    else:
                        self.assertEqual(len(report["findings"]), 2)
                        finding = report["findings"][1]
                        self.assertIn(str(code), finding["title"])
                        self.assertIn(why, finding["why"])
                        self.assertTrue(finding["action"].startswith(action))

    def test_cli_distinguishes_typed_https_timeouts_after_tcp_connects(self):
        expected = {
            "en": ("HTTPS request timed out", "Try again", "HTTPS failed"),
            "ru": ("истекло время ожидания", "Повторите", "завершился ошибкой"),
            "tg": ("муҳлати интизории дархости HTTPS", "такрор кунед", "HTTPS ноком шуд"),
        }
        host = "fixture.test"
        raw_detail = "fixture timeout detail"
        cases = (
            (TimeoutError(raw_detail), True),
            (URLError(TimeoutError(raw_detail)), True),
            (URLError(raw_detail), False),
        )
        for lang, (timeout_title, retry, generic_title) in expected.items():
            for failure, is_timeout in cases:
                with (
                    self.subTest(lang=lang, failure=failure),
                    patch("sys.argv", ["netscope", "diagnose", host, "--lang", lang, "--json"]),
                    patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)),
                    patch("netscope.smart.cli.check_port", return_value={"open": True}),
                    patch("netscope.smart.cli.ping_host", return_value={"ok": True}),
                    patch("netscope.smart.urlopen", side_effect=failure) as fetch,
                    redirect_stdout(io.StringIO()) as out,
                ):
                    cli.main()
                    fetch.assert_called_once()
                    result = json.loads(out.getvalue())
                    self.assertEqual(result["status"], "limited")
                    self.assertEqual(result["checks"]["https"], {
                        "checked": True, "ok": False, "error": raw_detail,
                    })
                    self.assertEqual(len(result["findings"]), 1)
                    finding = result["findings"][0]
                    self.assertIn(timeout_title if is_timeout else generic_title, finding["title"])
                    self.assertNotIn(raw_detail, finding["why"])
                    if is_timeout:
                        self.assertIn(retry, finding["action"])

    def test_cli_explains_blank_native_https_failures_without_guessing(self):
        cases = (
            (TimeoutError(), "HTTPS request timed out", True),
            (URLError(TimeoutError()), "HTTPS request timed out", True),
            (OSError(" \t"), "HTTPS request failed without an error description", False),
            (URLError(""), "HTTPS request failed without an error description", False),
            (URLError(None), "HTTPS request failed without an error description", False),
            (OSError("native fixture detail"), "native fixture detail", False),
        )
        for failure, expected, timed_out in cases:
            with (
                self.subTest(failure=failure),
                patch("sys.argv", ["netscope", "diagnose", "fixture.test", "--lang", "en", "--json"]),
                patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)) as dns,
                patch("netscope.smart.cli.check_port", return_value={"open": True}) as tcp,
                patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                patch("netscope.smart.urlopen", side_effect=failure) as fetch,
                redirect_stdout(io.StringIO()) as out,
            ):
                cli.main()
                result = json.loads(out.getvalue())
                self.assertEqual(result["status"], "limited")
                self.assertEqual(result["checks"]["https"], {
                    "checked": True, "ok": False, "error": expected,
                })
                self.assertIn("timed out" if timed_out else "HTTPS failed",
                              result["findings"][0]["title"])
                for attempt in (dns, tcp, ping, fetch):
                    attempt.assert_called_once()

    def test_cli_explains_https_response_despite_failed_direct_tcp_check(self):
        host = "fixture.test"
        expected = {
            "en": ("HTTPS responded, but the direct TCP check failed", "network and HTTPS proxy settings"),
            "ru": ("HTTPS ответил, но прямая проверка TCP не удалась", "настройки сети и HTTPS-прокси"),
            "tg": ("HTTPS ҷавоб дод, аммо санҷиши мустақими TCP ноком шуд", "танзимоти шабака ва проксии HTTPS"),
        }
        dns = {"host": host, "ok": True, "addresses": ["192.0.2.1"]}
        tcp = {"host": host, "port": 443, "open": False, "error": "fixture TCP failure"}
        for lang, (title, action) in expected.items():
            for code in (200, 503):
                with (
                    self.subTest(lang=lang, code=code),
                    patch("sys.argv", ["netscope", "diagnose", host, "--lang", lang, "--json"]),
                    patch("netscope.smart.cli._dns_lookup_with_reason", return_value=(dns, None)) as resolve,
                    patch("netscope.smart.cli.check_port", return_value=tcp) as connect,
                    patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                    patch("netscope.smart.urlopen") as fetch,
                    redirect_stdout(io.StringIO()) as out,
                ):
                    if code == 200:
                        fetch.return_value.__enter__.return_value.status = code
                    else:
                        fetch.side_effect = HTTPError("https://fixture.test/", code, "Fixture", {}, None)
                    cli.main()
                    report = json.loads(out.getvalue())
                    self.assertEqual(report["status"], "healthy")
                    self.assertEqual(report["checks"]["dns"], dns)
                    self.assertEqual(report["checks"]["tcp_443"], tcp)
                    self.assertTrue(report["checks"]["https"]["ok"])
                    self.assertEqual(report["checks"]["https"]["status_code"], code)
                    # The status remains HTTPS-based; the explanation shows the discrepancy.
                    mixed = report["findings"][0]
                    self.assertEqual(mixed["title"], title)
                    self.assertIn("443", mixed["why"])
                    self.assertIn(action, mixed["action"])
                    self.assertEqual(len(report["findings"]), 1 if code == 200 else 2)
                    if code == 503:
                        self.assertIn("503", report["findings"][1]["title"])
                    for probe in (resolve, connect, fetch, ping):
                        probe.assert_called_once()

    def test_cli_distinguishes_tcp_success_from_tcp_failure_when_https_fails(self):
        expected = {
            ("en", True): ("TCP port 443 was reachable", "date and time"),
            ("en", False): ("could not reach TCP port 443", "firewall"),
            ("ru", True): ("TCP-порт 443 доступен", "дату и время"),
            ("ru", False): ("TCP-портом 443 не удалось", "брандмауэра"),
            ("tg", True): ("TCP-порти 443 дастрас буд", "Сана ва вақт"),
            ("tg", False): ("ба TCP-порти 443 муваффақ нашуд", "сипар"),
        }
        for (lang, tcp_open), (title, action) in expected.items():
            with (
                self.subTest(lang=lang, tcp_open=tcp_open),
                patch("sys.argv", ["netscope", "diagnose", "fixture.test", "--lang", lang, "--json"]),
                patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)),
                patch("netscope.smart.cli.check_port", return_value={"open": tcp_open}),
                patch("netscope.smart.cli.ping_host", return_value={"ok": True}),
                patch("netscope.smart.urlopen", side_effect=OSError("fixture HTTPS failure")),
                redirect_stdout(io.StringIO()) as out,
            ):
                cli.main()
                result = json.loads(out.getvalue())
                self.assertEqual(result["status"], "limited")
                self.assertIs(result["checks"]["tcp_443"]["open"], tcp_open)
                self.assertFalse(result["checks"]["https"]["ok"])
                self.assertEqual(len(result["findings"]), 1)
                self.assertIn(title, result["findings"][0]["title"])
                self.assertIn(action, result["findings"][0]["action"])

    def test_cli_reads_partial_ping_summary_even_with_nonzero_exit(self):
        sample = (
            "3 packets transmitted, 2 received, 33.3% packet loss\n"
            "rtt min/avg/max/mdev = 100.0/175.0/250.0/75.0 ms"
        )
        expected = {
            "en": ("Packet loss was reported by ping", "Ping latency is high"),
            "ru": ("Ping обнаружил потерю пакетов", "Высокая задержка Ping"),
            "tg": ("Ping талафи бастаҳои маълумотро нишон дод", "Таъхири Ping баланд аст"),
        }
        for lang, titles in expected.items():
            with self.subTest(lang=lang):
                result = self._cli_with_ping_summary(lang, 1, sample)
                self.assertEqual(result["status"], "healthy")
                ping = result["checks"]["ping"]
                self.assertFalse(ping["ok"])
                self.assertEqual(ping["returncode"], 1)
                self.assertEqual(ping["statistics"]["packet_loss_percent"], 33.3)
                findings = result["findings"][1:]
                self.assertEqual(tuple(item["title"] for item in findings), titles)
                self.assertIn("33.3%", findings[0]["why"])
                self.assertIn("175.0", findings[1]["why"])

    def test_cli_reports_measured_total_ping_loss_in_three_languages(self):
        cases = (
            (1, "3 packets transmitted, 0 received, 100% packet loss"),
            (0, "Packets: Sent = 3, Received = 0, Lost = 3 (100% loss),"),
        )
        expected = {
            "en": "Ping reported no replies",
            "ru": "Ping сообщил, что ответов не было",
            "tg": "Ping хабар дод, ки ҳеҷ ҷавоб нагирифт",
        }
        for lang, title in expected.items():
            for returncode, sample in cases:
                with self.subTest(lang=lang, returncode=returncode):
                    result = self._cli_with_ping_summary(lang, returncode, sample)
                    self.assertEqual(result["status"], "healthy")
                    ping = result["checks"]["ping"]
                    self.assertEqual(ping["returncode"], returncode)
                    self.assertIs(ping["ok"], returncode == 0)
                    self.assertEqual(ping["statistics"]["packet_loss_percent"], 100)
                    self.assertEqual(ping["output"], sample)
                    self.assertEqual(len(result["findings"]), 2)
                    self.assertEqual(result["findings"][1]["title"], title)
                    self.assertIn("100%", result["findings"][1]["why"])
                    self.assertIn("HTTPS", result["findings"][1]["action"])

    def test_cli_retains_reply_measurements_from_failed_ping_command(self):
        cases = (
            ("rtt min/avg/max/mdev = 100/175/250/75 ms",
             {"min_ms": 100.0, "avg_ms": 175.0, "max_ms": 250.0}, True),
            ("0% packet loss", {"packet_loss_percent": 0.0}, False),
            ("0% packet loss\nrtt min/avg/max/mdev = 4/5/6/1 ms",
             {"packet_loss_percent": 0.0, "min_ms": 4.0, "avg_ms": 5.0,
              "max_ms": 6.0}, False),
        )
        expected = {
            "en": ("Ping reported measurements despite an error", "Ping latency is high"),
            "ru": ("Ping сообщил измерения, несмотря на ошибку", "Высокая задержка Ping"),
            "tg": ("Ping бо вуҷуди хато ченакҳоро хабар дод", "Таъхири Ping баланд аст"),
        }
        for lang, (title, latency_title) in expected.items():
            for sample, stats, high in cases:
                with self.subTest(lang=lang, sample=sample):
                    result = self._cli_with_ping_summary(lang, 2, sample)
                    self.assertEqual(result["status"], "healthy")
                    ping = result["checks"]["ping"]
                    self.assertFalse(ping["ok"])
                    self.assertEqual(ping["returncode"], 2)
                    self.assertEqual(ping["statistics"], stats)
                    self.assertEqual(ping["output"], sample)
                    findings = result["findings"][1:]
                    self.assertEqual([item["title"] for item in findings],
                                     [title] + ([latency_title] if high else []))
                    self.assertIn("HTTPS", findings[0]["action"])
                    if high:
                        self.assertIn("175.0", findings[1]["why"])

    def test_cli_distinguishes_signal_termination_from_ping_measurements(self):
        expected = {
            "en": ("Local ping command was interrupted", "Packet loss was reported by ping",
                   "Ping reported no replies"),
            "ru": ("Локальная команда ping прервана", "Ping обнаружил потерю пакетов",
                   "Ping сообщил, что ответов не было"),
            "tg": ("Фармони маҳаллии ping қатъ шуд", "Ping талафи бастаҳои маълумотро нишон дод",
                   "Ping хабар дод, ки ҳеҷ ҷавоб нагирифт"),
        }
        cases = (
            ("", {}, None),
            ("0% packet loss", {"packet_loss_percent": 0.0}, None),
            ("33.3% packet loss", {"packet_loss_percent": 33.3}, 1),
            ("100% packet loss", {"packet_loss_percent": 100.0}, 2),
        )
        for lang, titles in expected.items():
            for sample, stats, extra in cases:
                with self.subTest(lang=lang, statistics=stats):
                    result = self._cli_with_ping_summary(lang, -15, sample)
                    self.assertEqual(result["status"], "healthy")
                    ping = result["checks"]["ping"]
                    self.assertIs(ping["ok"], False)
                    self.assertEqual(ping["returncode"], -15)
                    self.assertEqual(ping["statistics"], stats)
                    self.assertEqual(ping["output"], sample)
                    findings = result["findings"][1:]
                    self.assertEqual([item["title"] for item in findings],
                                     [titles[0]] + ([titles[extra]] if extra else []))
                    self.assertIn("POSIX", findings[0]["why"])
                    self.assertIn("HTTPS", findings[0]["action"])

    def test_cli_separates_inconclusive_ping_from_measured_packet_loss(self):
        sample = "ping: fixture command error (no summary)"
        expected = {
            "en": ("Ping result is inconclusive", "did not report a packet-loss summary"),
            "ru": ("Результат ping неопределён", "не выдала сводку о потерях пакетов"),
            "tg": ("Натиҷаи ping номуайян аст", "хулосаи талафи бастаҳоро надод"),
        }
        for lang, (title, reason) in expected.items():
            with self.subTest(lang=lang):
                result = self._cli_with_ping_summary(lang, 2, sample)
                self.assertEqual(result["status"], "healthy")
                self.assertEqual(result["checks"]["ping"], {
                    "host": "fixture.test", "ok": False, "returncode": 2,
                    "statistics": {}, "output": sample,
                })
                self.assertEqual(len(result["findings"]), 2)
                finding = result["findings"][1]
                self.assertEqual(finding["title"], title)
                self.assertIn(reason, finding["why"])
                self.assertIn("HTTPS", finding["action"])

    def test_cli_localizes_missing_and_timed_out_ping_commands(self):
        expected = {
            "en": (("Local ping command not found", "was not found"),
                   ("Local ping command timed out", "reached its time limit")),
            "ru": (("Команда ping не найдена", "не найдена"),
                   ("Время ожидания команды ping истекло", "истекло время ожидания")),
            "tg": (("Фармони ping ёфт нашуд", "ёфт нашуд"),
                   ("Муҳлати иҷрои фармони ping ба охир расид", "ба охир расид")),
        }
        failures = (
            (FileNotFoundError, "ping command not found"),
            (subprocess.TimeoutExpired(cmd=["ping"], timeout=14), "ping command timed out"),
        )
        for lang, reasons in expected.items():
            for (failure, raw_error), (title, reason) in zip(failures, reasons):
                with (
                    self.subTest(lang=lang, error=raw_error),
                    patch("sys.argv", [
                        "netscope", "diagnose", "fixture.test", "--lang", lang, "--json",
                    ]),
                    patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)),
                    patch("netscope.smart.cli.check_port", return_value={"open": True}),
                    patch("netscope.cli.platform.system", return_value="Linux"),
                    patch("netscope.cli.subprocess.run", side_effect=failure) as run,
                    patch("netscope.smart.urlopen") as request,
                    redirect_stdout(io.StringIO()) as out,
                ):
                    request.return_value.__enter__.return_value.status = 200
                    cli.main()
                    run.assert_called_once()
                    request.assert_called_once()
                    result = json.loads(out.getvalue())
                    self.assertEqual(result["status"], "healthy")
                    self.assertEqual(result["checks"]["ping"]["error"], raw_error)
                    self.assertEqual(len(result["findings"]), 2)
                    self.assertEqual(result["findings"][1]["title"], title)
                    self.assertIn(reason, result["findings"][1]["why"])
                    self.assertNotEqual(result["findings"][1]["why"], raw_error)

    def test_cli_reports_ping_launch_permission_denial(self):
        with (
            patch("sys.argv", ["netscope", "ping", "fixture.test", "--json"]),
            patch("netscope.cli.platform.system", return_value="Linux"),
            patch("netscope.cli.subprocess.run",
                  side_effect=PermissionError(errno.EACCES, "fixture denied", "local-only-ping-path")) as run,
            redirect_stdout(io.StringIO()) as out,
        ):
            cli.main()
            run.assert_called_once()
            self.assertEqual(json.loads(out.getvalue()), {
                "host": "fixture.test", "ok": False, "error": "ping command permission denied",
            })
            self.assertNotIn("local-only-ping-path", out.getvalue())

    def test_cli_diagnosis_localizes_ping_launch_permission_denial(self):
        expected = {
            "en": ("Device denied permission to run ping", "Permission to start", "device administrator"),
            "ru": ("Устройство не разрешило запустить ping", "запретила запуск", "администратора"),
            "tg": ("Дастгоҳ ба иҷрои ping иҷозат надод", "иҷозат надод", "мудири дастгоҳ"),
        }
        for lang, (title, why, action) in expected.items():
            with (
                self.subTest(lang=lang),
                patch("sys.argv", [
                    "netscope", "diagnose", "fixture.test", "--lang", lang, "--json",
                ]),
                patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)),
                patch("netscope.smart.cli.check_port", return_value={"open": True}),
                patch("netscope.cli.platform.system", return_value="Linux"),
                patch("netscope.cli.subprocess.run",
                      side_effect=PermissionError(errno.EACCES, "fixture denied", "local-only-ping-path")) as run,
                patch("netscope.smart.urlopen") as request,
                redirect_stdout(io.StringIO()) as out,
            ):
                request.return_value.__enter__.return_value.status = 200
                cli.main()
                run.assert_called_once_with(
                    ["ping", "-c", "3", "-W", "3", "fixture.test"],
                    capture_output=True, text=True, timeout=14,
                )
                request.assert_called_once()
                report = json.loads(out.getvalue())
                self.assertEqual(report["status"], "healthy")
                self.assertEqual(report["checks"]["ping"]["error"],
                                 "ping command permission denied")
                self.assertEqual(len(report["findings"]), 2)
                self.assertEqual(report["findings"][1]["title"], title)
                self.assertIn(why, report["findings"][1]["why"])
                self.assertIn(action, report["findings"][1]["action"])
                self.assertNotIn("local-only-ping-path", out.getvalue())

    def _cli_with_ping_summary(self, lang, returncode, sample):
        host = "fixture.test"
        with (
            patch("sys.argv", ["netscope", "diagnose", host, "--lang", lang, "--json"]),
            patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)),
            patch("netscope.smart.cli.check_port", return_value={"open": True}),
            patch("netscope.cli.platform.system", return_value="Linux"),
            patch("netscope.cli.subprocess.run",
                  return_value=SimpleNamespace(returncode=returncode, stdout=sample, stderr="")) as run,
            patch("netscope.smart.urlopen") as request,
            redirect_stdout(io.StringIO()) as out,
        ):
            request.return_value.__enter__.return_value.status = 200
            cli.main()
            request.assert_called_once()
            self.assertEqual(request.call_args.args[0].get_method(), "HEAD")
            run.assert_called_once_with(
                ["ping", "-c", "3", "-W", "3", host],
                capture_output=True, text=True, timeout=14,
            )
            return json.loads(out.getvalue())

    def test_cli_healthy_does_not_claim_website_safety_or_full_page_load(self):
        expected = {
            "en": ("does not establish that the website is safe", "full page loads"),
            "ru": ("не доказывает безопасность сайта", "страница загружается полностью"),
            "tg": ("бехатарии сомона", "пурра бор шудани саҳифаро тасдиқ намекунад"),
        }
        host = "fixture.test"
        for lang, (safety, page) in expected.items():
            for code in (200, 404):
                with (
                    self.subTest(lang=lang, code=code),
                    patch("sys.argv", ["netscope", "diagnose", host, "--lang", lang, "--json"]),
                    patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)) as resolve,
                    patch("netscope.smart.cli.check_port", return_value={"open": True}) as tcp,
                    patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                    patch("netscope.smart.urlopen") as request,
                    redirect_stdout(io.StringIO()) as out,
                ):
                    if code == 200:
                        request.return_value.__enter__.return_value.status = code
                    else:
                        request.side_effect = HTTPError(f"https://{host}/", code, "fixture response", {}, None)
                    cli.main()
                    result = json.loads(out.getvalue())
                    self.assertEqual(result["status"], "healthy")
                    self.assertTrue(result["checks"]["https"]["ok"])
                    self.assertEqual(result["checks"]["https"]["status_code"], code)
                    self.assertEqual(len(result["findings"]), 1 if code == 200 else 2)
                    explanation = result["findings"][0]["why"]
                    self.assertIn(safety, explanation)
                    self.assertIn(page, explanation)
                    resolve.assert_called_once_with(host)
                    tcp.assert_called_once_with(host, 443, 3.0)
                    ping.assert_called_once_with(host, count=3, timeout=3)
                    request.assert_called_once()
                    self.assertEqual(request.call_args.args[0].get_method(), "HEAD")

    def test_successful_https_response_has_no_http_error_finding(self):
        with (
            patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)),
            patch("netscope.smart.cli.check_port", return_value={"open": True}),
            patch("netscope.smart.cli.ping_host", return_value={"ok": True}),
            patch("netscope.smart.urlopen") as request,
        ):
            request.return_value.__enter__.return_value.status = 200
            result = diagnose("fixture.test")
        self.assertEqual(result["status"], "healthy")
        self.assertEqual(len(result["findings"]), 1)

if __name__ == "__main__":
    unittest.main()


class SuccessfulPingWithoutMeasurementsTests(unittest.TestCase):
    def test_native_zero_exit_without_parsed_summary_is_reported_separately(self):
        expected = {
            "en": "Ping measurements unavailable",
            "ru": "Измерения ping недоступны",
            "tg": "Ченакҳои ping дастрас нестанд",
        }
        for lang, title in expected.items():
            for sample in ("", "synthetic untranslated native summary"):
                with (
                    self.subTest(lang=lang, sample=sample),
                    patch("sys.argv", ["netscope", "diagnose", "fixture.test", "--lang", lang, "--json"]),
                    patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)),
                    patch("netscope.smart.cli.check_port", return_value={"open": True}),
                    patch("netscope.smart.urlopen") as urlopen,
                    patch("netscope.cli.platform.system", return_value="Linux"),
                    patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                        stdout=sample, stderr="", returncode=0)) as ping,
                    redirect_stdout(io.StringIO()) as out,
                ):
                    urlopen.return_value.__enter__.return_value.status = 200
                    cli.main()
                    ping.assert_called_once()
                    urlopen.assert_called_once()
                    result = json.loads(out.getvalue())
                    self.assertEqual(result["status"], "healthy")
                    self.assertEqual(result["checks"]["ping"], {
                        "host": "fixture.test", "ok": True, "returncode": 0,
                        "statistics": {}, "output": sample,
                    })
                    self.assertEqual(len(result["findings"]), 2)
                    self.assertEqual(result["findings"][-1]["title"], title)
                    if sample:
                        self.assertNotIn(sample, result["findings"][-1]["why"])
