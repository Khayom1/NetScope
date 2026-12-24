"""Fixed localized text for status-only presentation of an existing report."""

from .report_presentation import status_only_report


# The labels describe the recorded status, not new diagnostic observations.
# The scalar status codes always remain the existing English machine values.
_STATUS_TEXT = {
    "en": (
        "Status",
        {
            "healthy": "Healthy",
            "limited": "Limited",
            "problem": "Problem",
            "unavailable": "Recorded status unavailable",
        },
        None,
    ),
    "tg": (
        "Ҳолат",
        {
            "healthy": "Дастрас",
            "limited": "Қисман дастрас",
            "problem": "Мушкил",
            "unavailable": "Ҳолати сабтшуда дастрас нест",
        },
        "Ин танҳо ҳолат аст, на ҳисоботи пурраи ташхисӣ ва на арзёбии амниятӣ.",
    ),
    "ru": (
        "Статус",
        {
            "healthy": "Доступно",
            "limited": "Частично доступно",
            "problem": "Проблема",
            "unavailable": "Записанный статус недоступен",
        },
        "Только статус; это не полный диагностический отчёт и не оценка безопасности.",
    ),
    "uz": (
        "Holat",
        {
            "healthy": "Mavjud",
            "limited": "Qisman mavjud",
            "problem": "Muammo",
            "unavailable": "Qayd etilgan holat mavjud emas",
        },
        "Faqat holat; bu to‘liq diagnostika hisoboti yoki xavfsizlik bahosi emas.",
    ),
    "tr": (
        "Durum",
        {
            "healthy": "Erişilebilir",
            "limited": "Kısmi erişim",
            "problem": "Sorun",
            "unavailable": "Kayıtlı durum mevcut değil",
        },
        "Yalnızca durum; tam bir tanılama raporu veya güvenlik değerlendirmesi değildir.",
    ),
    "es": (
        "Estado",
        {
            "healthy": "Accesible",
            "limited": "Parcial",
            "problem": "Problema",
            "unavailable": "Estado registrado no disponible",
        },
        "Solo el estado; no es un informe completo de diagnóstico ni una evaluación de seguridad.",
    ),
    "fr": (
        "Statut",
        {
            "healthy": "Accessible",
            "limited": "Partiel",
            "problem": "Problème",
            "unavailable": "Statut enregistré indisponible",
        },
        "Statut uniquement ; il ne s’agit ni d’un rapport de diagnostic complet ni d’une évaluation de sécurité.",
    ),
    "de": (
        "Status",
        {
            "healthy": "Erreichbar",
            "limited": "Teilweise",
            "problem": "Problem",
            "unavailable": "Gespeicherter Status nicht verfügbar",
        },
        "Nur der Status; dies ist weder ein vollständiger Diagnosebericht noch eine Sicherheitsbewertung.",
    ),
    "pt": (
        "Estado",
        {
            "healthy": "Acessível",
            "limited": "Parcial",
            "problem": "Problema",
            "unavailable": "Estado registrado indisponível",
        },
        "Apenas o estado; não é um relatório completo de diagnóstico nem uma avaliação de segurança.",
    ),
    "it": (
        "Stato",
        {
            "healthy": "Accessibile",
            "limited": "Parziale",
            "problem": "Problema",
            "unavailable": "Stato registrato non disponibile",
        },
        "Solo lo stato; non è un rapporto diagnostico completo né una valutazione della sicurezza.",
    ),
    "id": (
        "Status",
        {
            "healthy": "Dapat diakses",
            "limited": "Terbatas",
            "problem": "Masalah",
            "unavailable": "Status tercatat tidak tersedia",
        },
        "Hanya status; ini bukan laporan diagnostik lengkap atau penilaian keamanan.",
    ),
    "az": (
        "Vəziyyət",
        {
            "healthy": "Əlçatandır",
            "limited": "Qismən əlçatan",
            "problem": "Problem",
            "unavailable": "Qeydə alınmış vəziyyət mövcud deyil",
        },
        "Yalnız vəziyyət; bu, tam diaqnostika hesabatı və ya təhlükəsizlik qiymətləndirməsi deyil.",
    ),
    "zh": (
        "状态",
        {
            "healthy": "可访问",
            "limited": "部分可访问",
            "problem": "存在问题",
            "unavailable": "记录的状态不可用",
        },
        "仅包含状态；这不是完整的诊断报告，也不是安全评估。",
    ),
    "hi": (
        "स्थिति",
        {
            "healthy": "उपलब्ध",
            "limited": "आंशिक उपलब्धता",
            "problem": "समस्या",
            "unavailable": "दर्ज स्थिति उपलब्ध नहीं है",
        },
        "केवल स्थिति; यह पूरी निदान रिपोर्ट या सुरक्षा आकलन नहीं है।",
    ),
    "ja": (
        "状態",
        {
            "healthy": "アクセス可能",
            "limited": "一部アクセス可能",
            "problem": "問題あり",
            "unavailable": "記録された状態は利用できません",
        },
        "状態のみの概要です。完全な診断レポートやセキュリティ評価ではありません。",
    ),
}

STATUS_TEXT_LOCALES = tuple(_STATUS_TEXT)


# One fixed read-failure message, without exception details or input paths.
# Keep the no-locale/English wording exactly as in the previous CLI.
_LOCAL_REPORT_ERRORS = {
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


def localized_report_error(locale: str | None = None) -> str:
    """Return only the fixed generic read-error text for a validated locale."""
    return _LOCAL_REPORT_ERRORS[locale or "en"]


def localized_status_text(status: str, locale: str) -> str:
    """Translate fixed presentation only; never echo unknown status values."""
    summary = status_only_report({"status": status})
    code = summary["status"]
    heading, labels, note = _STATUS_TEXT[locale]
    return f"{heading}: {code} ({labels[code]})\n{note or summary['note']}"
