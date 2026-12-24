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

from netscope.local_report_status import MAX_LOCAL_REPORT_BYTES, status_from_local_report
from netscope.status_locale import STATUS_TEXT_LOCALES, localized_report_error, localized_status_text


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
    "zh": (
        "状态", ("可访问", "部分可访问", "存在问题", "记录的状态不可用"),
        "仅包含状态；这不是完整的诊断报告，也不是安全评估。",
    ),
    "hi": (
        "स्थिति", ("उपलब्ध", "आंशिक उपलब्धता", "समस्या", "दर्ज स्थिति उपलब्ध नहीं है"),
        "केवल स्थिति; यह पूरी निदान रिपोर्ट या सुरक्षा आकलन नहीं है।",
    ),
    "ja": (
        "状態", ("アクセス可能", "一部アクセス可能", "問題あり", "記録された状態は利用できません"),
        "状態のみの概要です。完全な診断レポートやセキュリティ評価ではありません。",
    ),
}


# The generic failure is fixed, irrespective of the filename or error type.
EXPECTED_ERRORS = {
    "en": "Could not read a local JSON report. Choose one regular UTF-8 JSON file no larger than 1 MiB.",
    "tg": "Ҳисоботи маҳаллии JSON хонда нашуд. Як файли оддии JSON-и UTF-8-ро бо ҳаҷми на бештар аз 1 MiB интихоб кунед.",
    "ru": "Не удалось прочитать локальный JSON-отчёт. Выберите один обычный JSON-файл в UTF-8 размером не более 1 MiB.",
    "uz": "Mahalliy JSON hisobotini o‘qib bo‘lmadi. Hajmi 1 MiB dan oshmaydigan bitta oddiy UTF-8 JSON faylini tanlang.",
    "tr": "Yerel JSON raporu okunamadı. Boyutu en fazla 1 MiB olan normal bir UTF-8 JSON dosyası seçin.",
    "es": "No se pudo leer el informe JSON local. Elige un único archivo JSON normal en UTF-8 de 1 MiB como máximo.",
    "fr": "Impossible de lire le rapport JSON local. Choisissez un seul fichier JSON ordinaire en UTF-8 d’au plus 1 MiB.",
    "de": "Der lokale JSON-Bericht konnte nicht gelesen werden. Wählen Sie eine reguläre UTF-8-JSON-Datei mit höchstens 1 MiB.",
    "pt": "Não foi possível ler o relatório JSON local. Escolha um único arquivo JSON normal em UTF-8 de até 1 MiB.",
    "it": "Impossibile leggere il rapporto JSON locale. Scegli un solo file JSON normale in UTF-8 di massimo 1 MiB.",
    "id": "Laporan JSON lokal tidak dapat dibaca. Pilih satu berkas JSON UTF-8 biasa berukuran paling besar 1 MiB.",
    "az": "Yerli JSON hesabatını oxumaq mümkün olmadı. Ölçüsü ən çox 1 MiB olan bir adi UTF-8 JSON faylı seçin.",
    "zh": "无法读取本地 JSON 报告。请选择一个不超过 1 MiB 的普通 UTF-8 JSON 文件。",
    "hi": "स्थानीय JSON रिपोर्ट नहीं पढ़ी जा सकी। अधिकतम 1 MiB की एक सामान्य UTF-8 JSON फ़ाइल चुनें।",
    "ja": "ローカルの JSON レポートを読み取れませんでした。1 MiB 以下の通常の UTF-8 JSON ファイルを 1 つ選んでください。",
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

    def test_fixed_translations_cover_exactly_fifteen_locales_and_all_existing_codes(self):
        self.assertEqual(STATUS_TEXT_LOCALES, tuple(EXPECTED))
        for locale in STATUS_TEXT_LOCALES:
            for code in CODES:
                with self.subTest(locale=locale, code=code):
                    self.assertEqual(localized_status_text(code, locale) + "\n",
                                     expected_line(locale, code))
                    self.assert_no_private_fields(localized_status_text(PRIVATE[0], locale))
                    self.assertEqual(localized_status_text(PRIVATE[0], locale) + "\n",
                                     expected_line(locale, "unavailable"))

    def test_actual_both_cli_launchers_fifteen_locales_times_four_statuses(self):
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

    def test_fixed_generic_error_text_default_and_all_locales(self):
        self.assertEqual(tuple(EXPECTED_ERRORS), STATUS_TEXT_LOCALES)
        self.assertEqual(localized_report_error(), EXPECTED_ERRORS["en"])
        for locale in STATUS_TEXT_LOCALES:
            with self.subTest(locale=locale):
                self.assertEqual(localized_report_error(locale), EXPECTED_ERRORS[locale])
                self.assert_no_private_fields(localized_report_error(locale))

    def test_actual_both_cli_launchers_localize_only_generic_read_failure(self):
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        cases = (
            ("missing", None),
            ("malformed", b'{"status":"healthy"'),
            ("non-utf8", b'{"status":"healthy","note":"\xff"}'),
            ("oversized", b" " * (MAX_LOCAL_REPORT_BYTES + 1)),
        )
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / (PRIVATE[4] + ".json")
            for case, data in cases:
                if data is not None:
                    path.write_bytes(data)
                for module in ("netscope", "netscope.cli"):
                    default = self.invoke(path, module=module, env=env)
                    self.assertEqual(default.returncode, 1)
                    self.assertEqual(default.stdout, b"")
                    self.assertEqual(default.stderr, (EXPECTED_ERRORS["en"] + "\n").encode("utf-8"))
                    for locale in STATUS_TEXT_LOCALES:
                        with self.subTest(locale=locale, case=case, module=module):
                            result = self.invoke(path, "--locale", locale, module=module, env=env)
                            self.assertEqual(result.returncode, default.returncode)
                            self.assertEqual(result.stdout, b"")
                            self.assertEqual(result.stderr, (EXPECTED_ERRORS[locale] + "\n").encode("utf-8"))
                            self.assert_no_private_fields(result.stderr.decode("utf-8"))
                            if data is None:
                                self.assertEqual(list(Path(folder).iterdir()), [])
                            else:
                                self.assertEqual(path.read_bytes(), data)
                                self.assertEqual(list(Path(folder).iterdir()), [path])
                if data is not None:
                    path.unlink()

    def test_localized_read_failure_never_retries_or_echoes_exception(self):
        for locale in STATUS_TEXT_LOCALES:
            for failure in (OSError(PRIVATE[3]), ValueError(PRIVATE[6])):
                with self.subTest(locale=locale, failure=type(failure).__name__):
                    stdout, stderr = io.StringIO(), io.StringIO()
                    with (
                        patch.object(sys, "argv", ["netscope", "report-status", PRIVATE[4],
                                     "--locale", locale]),
                        patch("netscope.local_report_status.status_from_local_report",
                              side_effect=failure) as read,
                        patch("netscope.smart.diagnose") as diagnose,
                        patch("netscope.cli.build_report") as summary,
                        patch("netscope.cli.save_report") as save,
                        redirect_stdout(stdout), redirect_stderr(stderr),
                        self.assertRaises(SystemExit) as context,
                    ):
                        runpy.run_module("netscope", run_name="__main__", alter_sys=True)
                    read.assert_called_once_with(PRIVATE[4])
                    for function in (diagnose, summary, save):
                        function.assert_not_called()
                    self.assertEqual(context.exception.code, 1)
                    self.assertEqual(stdout.getvalue(), "")
                    self.assertEqual(stderr.getvalue(), EXPECTED_ERRORS[locale] + "\n")
                    self.assert_no_private_fields(stderr.getvalue())

    def test_localized_error_ascii_terminal_fallback(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / (PRIVATE[4] + ".json")
            env = os.environ.copy()
            env["PYTHONIOENCODING"] = "ascii"
            for locale in STATUS_TEXT_LOCALES:
                with self.subTest(locale=locale):
                    result = self.invoke(path, "--locale", locale, env=env)
                    self.assertEqual(result.returncode, 1)
                    self.assertEqual(result.stdout, b"")
                    self.assertEqual(result.stderr, (EXPECTED_ERRORS[locale] + "\n").encode("ascii", "backslashreplace"))
                    self.assert_no_private_fields(result.stderr.decode("ascii"))
                    self.assertFalse(path.exists())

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
