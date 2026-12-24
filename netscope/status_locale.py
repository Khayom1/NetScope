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
}

STATUS_TEXT_LOCALES = tuple(_STATUS_TEXT)


def localized_status_text(status: str, locale: str) -> str:
    """Translate fixed presentation only; never echo unknown status values."""
    summary = status_only_report({"status": status})
    code = summary["status"]
    heading, labels, note = _STATUS_TEXT[locale]
    return f"{heading}: {code} ({labels[code]})\n{note or summary['note']}"
