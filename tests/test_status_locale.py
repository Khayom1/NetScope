"""Verify opt-in localized text from existing local JSON reports, entirely offline."""

import io
import json
import os
import runpy
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from netscope.local_report_status import status_from_local_report
from netscope.status_locale import STATUS_TEXT_LOCALES, localized_status_text


CODES = ("healthy", "limited", "problem", "unavailable")
PRIVATE = (
    "private-host-fixture.invalid", "192.0.2.88", "2001:db8::88",
    "private-error-fixture", "private-path-fixture", "private-ping-fixture",
    "private-finding-fixture", "private-identifier-fixture", "private-locale-fixture",
)
NOTE = "Status only; not a full diagnostic report or a security assessment."
# Stable language contracts: canonical codes never depend on presentation.
EXPECTED = {
    "en": ("Status", ("Healthy", "Limited", "Problem", "Recorded status unavailable"), NOTE),
    "tg": (
        "Ҳолат", ("Дастрас", "Қисман дастрас", "Мушкил", "Ҳолати сабтшуда дастрас нест"),
        "Ин танҳо ҳолат аст, на ҳисоботи пурраи ташхисӣ ва на арзёбии амниятӣ.",
    ),
    "ru": (
        "Статус", ("Доступно", "Частично доступно", "Проблема", "Записанный статус недоступен"),
        "Только статус; это не полный диагностический отчёт и не оценка безопасности.",
    ),
    "uz": (
        "Holat", ("Mavjud", "Qisman mavjud", "Muammo", "Qayd etilgan holat mavjud emas"),
        "Faqat holat; bu to‘liq diagnostika hisoboti yoki xavfsizlik bahosi emas.",
    ),
    "tr": (
        "Durum", ("Erişilebilir", "Kısmi erişim", "Sorun", "Kayıtlı durum mevcut değil"),
        "Yalnızca durum; tam bir tanılama raporu veya güvenlik değerlendirmesi değildir.",
    ),
    "es": (
        "Estado", ("Accesible", "Parcial", "Problema", "Estado registrado no disponible"),
        "Solo el estado; no es un informe completo de diagnóstico ni una evaluación de seguridad.",
    ),
    "fr": (
        "Statut", ("Accessible", "Partiel", "Problème", "Statut enregistré indisponible"),
        "Statut uniquement ; il ne s’agit ni d’un rapport de diagnostic complet ni d’une évaluation de sécurité.",
    ),
    "de": (
        "Status", ("Erreichbar", "Teilweise", "Problem", "Gespeicherter Status nicht verfügbar"),
        "Nur der Status; dies ist weder ein vollständiger Diagnosebericht noch eine Sicherheitsbewertung.",
    ),
    "pt": (
        "Estado", ("Acessível", "Parcial", "Problema", "Estado registrado indisponível"),
        "Apenas o estado; não é um relatório completo de diagnóstico nem uma avaliação de segurança.",
    ),
    "it": (
        "Stato", ("Accessibile", "Parziale", "Problema", "Stato registrato non disponibile"),
        "Solo lo stato; non è un rapporto diagnostico completo né una valutazione della sicurezza.",
    ),
    "id": (
        "Status", ("Dapat diakses", "Terbatas", "Masalah", "Status tercatat tidak tersedia"),
        "Hanya status; ini bukan laporan diagnostik lengkap atau penilaian keamanan.",
    ),
    "az": (
        "Vəziyyət", ("Əlçatandır", "Qismən əlçatan", "Problem", "Qeydə alınmış vəziyyət mövcud deyil"),
        "Yalnız vəziyyət; bu, tam diaqnostika hesabatı və ya təhlükəsizlik qiymətləndirməsi deyil.",
    ),
}


def expected_line(locale, code):
    heading, labels, caveat = EXPECTED[locale]
    return f"{heading}: {code} ({labels[CODES.index(code)]})\n{caveat}\n"


def fixture(status):
    return {
        "status": status,
        "host": PRIVATE[0],
        "checks": {
            "dns": {"addresses": [PRIVATE[1], PRIVATE[2]]},
            "ping": {"error": PRIVATE[3], "output": PRIVATE[5]},
        },
        "findings": [{"title": PRIVATE[6], "why": PRIVATE[0], "action": PRIVATE[4]}],
        "identifier": PRIVATE[7],
        "path": PRIVATE[4],
    }


class LocalizedStatusTests(unittest.TestCase):
    def assert_no_private_fields(self, text):
        for sentinel in PRIVATE:
            self.assertNotIn(sentinel, text)

    def invoke(self, *args, module="netscope", env=None):
        return subprocess.run(
            [sys.executable, "-m", module, "report-status", *map(str, args)],
            capture_output=True, timeout=10, check=False, env=env,
        )

    def test_fixed_translations_cover_exactly_twelve_locales_and_all_existing_codes(self):
        self.assertEqual(STATUS_TEXT_LOCALES, tuple(EXPECTED))
        for locale in STATUS_TEXT_LOCALES:
            for code in CODES:
                with self.subTest(locale=locale, code=code):
                    self.assertEqual(localized_status_text(code, locale) + "\n",
                                     expected_line(locale, code))
                    self.assert_no_private_fields(localized_status_text(PRIVATE[0], locale))
                    self.assertEqual(localized_status_text(PRIVATE[0], locale) + "\n",
                                     expected_line(locale, "unavailable"))

    def test_actual_both_cli_launchers_twelve_locales_times_four_statuses(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / ("Маълумоти " + PRIVATE[4] + ".json")
            for locale in STATUS_TEXT_LOCALES:
                for index, code in enumerate(CODES):
                    source = code if index < 3 else PRIVATE[0]
                    data = json.dumps(fixture(source), ensure_ascii=False).encode("utf-8")
                    path.write_bytes(data)
                    for module in ("netscope", "netscope.cli"):
                        with self.subTest(locale=locale, code=code, module=module):
                            env = os.environ.copy()
                            env["PYTHONIOENCODING"] = "utf-8"
                            result = self.invoke(path, "--locale", locale,
                                                 module=module, env=env)
                            self.assertEqual(result.returncode, 0, result.stderr)
                            self.assertEqual(result.stdout, expected_line(locale, code).encode("utf-8"))
                            self.assertEqual(result.stderr, b"")
                            self.assert_no_private_fields(result.stdout.decode("utf-8"))
                            self.assertEqual(path.read_bytes(), data)
                            self.assertEqual(list(Path(folder).iterdir()), [path])

    def test_default_canonical_json_bytes_unchanged(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "ordinary.json"
            for source, code in (("healthy", "healthy"), ("limited", "limited"),
                                 ("problem", "problem"), (PRIVATE[0], "unavailable")):
                with self.subTest(code=code):
                    path.write_text(json.dumps(fixture(source)), encoding="utf-8")
                    result = self.invoke(path)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    canonical = json.dumps({"status": code, "note": NOTE}, indent=2) + "\n"
                    self.assertEqual(result.stdout, canonical.encode("utf-8"))
                    self.assertEqual(result.stderr, b"")

    def test_invalid_locale_is_a_generic_usage_error_before_file_access(self):
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            patch.object(sys, "argv", ["netscope", "report-status", PRIVATE[4],
                         "--locale", PRIVATE[8]]),
            patch("netscope.local_report_status.status_from_local_report") as read,
            redirect_stdout(stdout), redirect_stderr(stderr),
            self.assertRaises(SystemExit) as context,
        ):
            runpy.run_module("netscope", run_name="__main__", alter_sys=True)
        read.assert_not_called()
        self.assertEqual(context.exception.code, 2)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("report-status locale must be one of", stderr.getvalue())
        self.assert_no_private_fields(stderr.getvalue())

    def test_localized_invalid_file_uses_same_generic_error(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / (PRIVATE[4] + ".json")
            data = b'{"status":"healthy"'
            path.write_bytes(data)
            default = self.invoke(path)
            self.assertEqual(default.returncode, 1)
            for locale in STATUS_TEXT_LOCALES:
                with self.subTest(locale=locale):
                    result = self.invoke(path, "--locale", locale)
                    self.assertEqual(result.returncode, default.returncode)
                    self.assertEqual(result.stdout, b"")
                    self.assertEqual(result.stderr, default.stderr)
                    self.assert_no_private_fields(result.stderr.decode("utf-8"))
                    self.assertEqual(path.read_bytes(), data)

    def test_text_variant_reuses_one_local_read_without_diagnosis_or_save(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "report.json"
            path.write_text(json.dumps(fixture("limited")), encoding="utf-8")
            for locale in STATUS_TEXT_LOCALES:
                with self.subTest(locale=locale):
                    stdout, stderr = io.StringIO(), io.StringIO()
                    with (
                        patch.object(sys, "argv", ["netscope", "report-status", str(path), "--locale", locale]),
                        patch("netscope.local_report_status.status_from_local_report",
                              wraps=status_from_local_report) as read,
                        patch("netscope.smart.diagnose") as diagnose,
                        patch("netscope.cli.build_report") as summary,
                        patch("netscope.cli.dns_lookup") as dns,
                        patch("netscope.cli.check_port") as port,
                        patch("netscope.cli.ping_host") as ping,
                        patch("netscope.cli.traceroute_host") as trace,
                        patch("netscope.cli.ipv6_check") as ipv6,
                        patch("netscope.cli.save_report") as save,
                        redirect_stdout(stdout), redirect_stderr(stderr),
                    ):
                        runpy.run_module("netscope", run_name="__main__", alter_sys=True)
                    read.assert_called_once_with(str(path))
                    for function in (diagnose, summary, dns, port, ping, trace, ipv6, save):
                        function.assert_not_called()
                    self.assertEqual(stdout.getvalue(), expected_line(locale, "limited"))
                    self.assertEqual(stderr.getvalue(), "")

    def test_ascii_terminal_fallback_preserves_status_code_without_crashing(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "report.json"
            path.write_text(json.dumps(fixture("problem")), encoding="utf-8")
            env = os.environ.copy()
            env["PYTHONIOENCODING"] = "ascii"
            result = self.invoke(path, "--locale", "tg", env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, expected_line("tg", "problem").encode("ascii", "backslashreplace"))
            self.assertEqual(result.stderr, b"")
            self.assert_no_private_fields(result.stdout.decode("ascii"))

    def test_locale_option_does_not_apply_to_live_diagnostic_commands(self):
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            patch.object(sys, "argv", ["netscope", "diagnose", PRIVATE[0], "--locale", "tg"]),
            patch("netscope.smart.diagnose") as diagnose,
            redirect_stdout(stdout), redirect_stderr(stderr),
            self.assertRaises(SystemExit) as context,
        ):
            runpy.run_module("netscope", run_name="__main__", alter_sys=True)
        diagnose.assert_not_called()
        self.assertEqual(context.exception.code, 2)
        self.assertEqual(stdout.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
