"""Static offline CLI guide. It does not load any report or run diagnostics."""

from textwrap import fill


# Each locale contains only fixed user-facing prose; command examples use
# existing offline entry points and a placeholder local report filename.
_GUIDES = {
    "en": (
        "NetScope — local report guide",
        "This guide prints help only. It opens no report and runs no diagnostics.",
        "Help without a diagnostic:",
        "Read the status of a saved local JSON report:",
        "Replace REPORT.json with one chosen regular UTF-8 JSON object of at most 1 MiB stored on your device. The two examples with a filename read only that report; they do not change it, write another file, or run a diagnostic.",
        "Omit --locale for the original two-field JSON. Use it for human-readable text with the same canonical status code and caveat. A missing or unknown recorded status becomes unavailable; no new status is inferred.",
        "Share only what is needed. Full reports, screenshots and terminal history may contain private addresses or details. A status-only summary is not an anonymized full report, proof of current connectivity, or a security assessment.",
        "The web interface and guides cover nine languages. Diagnostic explanations use Tajik, Russian or English; additional interface locales use English explanations. CLI help and errors remain English.",
    ),
    "tg": (
        "NetScope — роҳнамои ҳисоботи маҳаллӣ",
        "Ин роҳнамо танҳо матни ёриро нишон медиҳад. Ҳисобот кушода ва ташхис иҷро намешавад.",
        "Ёрӣ бе ташхис:",
        "Хондани ҳолати ҳисоботи маҳаллии сабтшудаи JSON:",
        "REPORT.json-ро бо як файли интихобшудаи оддии маҳаллӣ, ки объекти JSON бо UTF-8 ва ҳаҷми то 1 MiB дорад, иваз кунед. Ду намунае, ки номи файл доранд, танҳо ҳамин ҳисоботро мехонанд; онро тағйир намедиҳанд, файли дигар намесозанд ва ташхис намекунанд.",
        "Барои JSON-и аслии думайдонӣ --locale-ро истифода набаред. Онро барои матни хонданбоб бо ҳамон рамзи ҳолат ва огоҳӣ истифода баред. Ҳолати сабтнашуда ё ношинос unavailable мешавад; ҳолати нав муайян намешавад.",
        "Танҳо маълумоти лозимро мубодила кунед. Ҳисоботи пурра, акси экран ва таърихи терминал метавонанд суроғаҳо ё ҷузъиёти махфӣ дошта бошанд. Хулосаи танҳо ҳолат ҳисоботи пурраи беномшуда, тасдиқи пайвасти ҳозира ё арзёбии амниятӣ нест.",
        "Интерфейси веб ва роҳнамоҳо нӯҳ забон доранд. Шарҳҳои ташхис ба тоҷикӣ, русӣ ё англисӣ ҳастанд; забонҳои иловагии интерфейс шарҳи англисиро истифода мебаранд. Ёрӣ ва хатогиҳои CLI ба англисӣ мемонанд.",
    ),
    "ru": (
        "NetScope — руководство по локальному отчёту",
        "Это руководство только показывает справку. Оно не открывает отчёт и не запускает диагностику.",
        "Справка без диагностики:",
        "Чтение статуса сохранённого локального JSON-отчёта:",
        "Замените REPORT.json одним выбранным обычным локальным файлом с объектом JSON в UTF-8 размером до 1 MiB. Два примера с именем файла читают только этот отчёт, не изменяют его, не создают другой файл и не запускают диагностику.",
        "Для исходного двухполевого JSON не указывайте --locale. Эта опция выводит читаемый текст с тем же каноническим кодом статуса и предупреждением. Отсутствующий или неизвестный записанный статус становится unavailable; новый статус не вычисляется.",
        "Передавайте только необходимое. Полные отчёты, снимки экрана и история терминала могут содержать частные адреса или детали. Сводка только со статусом не является анонимизированным полным отчётом, доказательством текущей связи или оценкой безопасности.",
        "Веб-интерфейс и руководства охватывают девять языков. Объяснения диагностики доступны на таджикском, русском или английском; для дополнительных языков интерфейса объяснения английские. Справка и ошибки CLI остаются английскими.",
    ),
    "uz": (
        "NetScope — mahalliy hisobot qo‘llanmasi",
        "Bu qo‘llanma faqat yordam matnini chiqaradi. Hisobotni ochmaydi va diagnostika bajarmaydi.",
        "Diagnostikasiz yordam:",
        "Saqlangan mahalliy JSON hisobotidagi holatni o‘qish:",
        "REPORT.json o‘rniga qurilmangizdagi tanlangan, hajmi 1 MiB dan oshmaydigan oddiy UTF-8 JSON obyekt faylini ko‘rsating. Fayl nomi bor ikki misol faqat shu hisobotni o‘qiydi; uni o‘zgartirmaydi, boshqa fayl yozmaydi va diagnostika bajarmaydi.",
        "Asl ikki maydonli JSON uchun --locale parametrini bermang. U ayni kanonik holat kodi va izoh bilan o‘qiladigan matn chiqaradi. Yo‘q yoki noma’lum qayd etilgan holat unavailable bo‘ladi; yangi holat aniqlanmaydi.",
        "Faqat kerakli ma’lumotni ulashing. To‘liq hisobotlar, ekran tasvirlari va terminal tarixi maxfiy manzillar yoki tafsilotlarni o‘z ichiga olishi mumkin. Faqat holat xulosasi anonimlashtirilgan to‘liq hisobot, joriy ulanish isboti yoki xavfsizlik bahosi emas.",
        "Veb interfeys va qo‘llanmalar to‘qqiz tilni qamrab oladi. Diagnostika izohlari tojik, rus yoki ingliz tilida; qo‘shimcha interfeys tillarida izohlar inglizcha. CLI yordam va xatolari ingliz tilida qoladi.",
    ),
    "tr": (
        "NetScope — yerel rapor kılavuzu",
        "Bu kılavuz yalnızca yardım metni gösterir. Rapor açmaz ve tanılama çalıştırmaz.",
        "Tanılama yapmadan yardım:",
        "Kaydedilmiş yerel JSON raporunun durumunu okuma:",
        "REPORT.json yerine cihazınızdaki seçtiğiniz, en fazla 1 MiB boyutunda normal bir UTF-8 JSON nesne dosyasını belirtin. Dosya adı içeren iki örnek yalnızca bu raporu okur; değiştirmez, başka dosya yazmaz ve tanılama yapmaz.",
        "Özgün iki alanlı JSON için --locale kullanmayın. Bu seçenek aynı kanonik durum kodu ve uyarıyla okunabilir metin verir. Eksik veya bilinmeyen kayıtlı durum unavailable olur; yeni durum çıkarılmaz.",
        "Yalnızca gerekli bilgiyi paylaşın. Tam raporlar, ekran görüntüleri ve terminal geçmişi özel adresler veya ayrıntılar içerebilir. Yalnızca durum özeti, anonimleştirilmiş tam rapor, güncel bağlantı kanıtı veya güvenlik değerlendirmesi değildir.",
        "Web arayüzü ve kılavuzlar dokuz dili kapsar. Tanılama açıklamaları Tacikçe, Rusça veya İngilizcedir; ek arayüz dillerinde açıklamalar İngilizcedir. CLI yardımı ve hataları İngilizce kalır.",
    ),
    "es": (
        "NetScope — guía del informe local",
        "Esta guía solo muestra ayuda. No abre informes ni ejecuta diagnósticos.",
        "Ayuda sin diagnóstico:",
        "Leer el estado de un informe JSON local guardado:",
        "Sustituye REPORT.json por un archivo local normal elegido en tu dispositivo, con un objeto JSON en UTF-8 de hasta 1 MiB. Los dos ejemplos con nombre de archivo solo leen ese informe; no lo modifican, no escriben otro archivo ni ejecutan diagnósticos.",
        "Omite --locale para obtener el JSON original de dos campos. Úsalo para texto legible con el mismo código de estado canónico y advertencia. Un estado registrado ausente o desconocido pasa a unavailable; no se infiere un estado nuevo.",
        "Comparte solo lo necesario. Los informes completos, las capturas y el historial de terminal pueden contener direcciones o detalles privados. Un resumen de solo estado no es un informe completo anonimizado, prueba de conectividad actual ni evaluación de seguridad.",
        "La interfaz web y las guías abarcan nueve idiomas. Las explicaciones de diagnóstico usan tayiko, ruso o inglés; los idiomas adicionales de la interfaz usan explicaciones en inglés. La ayuda y los errores de CLI siguen en inglés.",
    ),
    "fr": (
        "NetScope — guide du rapport local",
        "Ce guide affiche seulement de l’aide. Il n’ouvre aucun rapport et ne lance aucun diagnostic.",
        "Aide sans diagnostic :",
        "Lire le statut d’un rapport JSON local enregistré :",
        "Remplacez REPORT.json par un fichier local ordinaire choisi sur votre appareil, contenant un objet JSON UTF-8 d’au plus 1 MiB. Les deux exemples avec un nom de fichier lisent uniquement ce rapport, sans le modifier, écrire un autre fichier ni lancer de diagnostic.",
        "Omettez --locale pour le JSON original à deux champs. Utilisez cette option pour un texte lisible avec le même code de statut canonique et le même avertissement. Un statut enregistré absent ou inconnu devient unavailable ; aucun nouveau statut n’est déduit.",
        "Ne partagez que le nécessaire. Les rapports complets, captures et historiques de terminal peuvent contenir des adresses ou des détails privés. Un résumé du statut seul n’est ni un rapport complet anonymisé, ni une preuve de connectivité actuelle, ni une évaluation de sécurité.",
        "L’interface web et les guides couvrent neuf langues. Les explications de diagnostic sont en tadjik, russe ou anglais ; les langues supplémentaires de l’interface utilisent les explications anglaises. L’aide et les erreurs CLI restent en anglais.",
    ),
    "de": (
        "NetScope — Leitfaden für lokale Berichte",
        "Dieser Leitfaden zeigt nur Hilfe an. Er öffnet keinen Bericht und startet keine Diagnose.",
        "Hilfe ohne Diagnose:",
        "Status eines gespeicherten lokalen JSON-Berichts lesen:",
        "Ersetzen Sie REPORT.json durch eine ausgewählte reguläre lokale Datei auf Ihrem Gerät, die ein UTF-8-JSON-Objekt von höchstens 1 MiB enthält. Die beiden Beispiele mit Dateinamen lesen nur diesen Bericht; sie ändern ihn nicht, schreiben keine weitere Datei und starten keine Diagnose.",
        "Lassen Sie --locale für das ursprüngliche JSON mit zwei Feldern weg. Die Option liefert lesbaren Text mit demselben kanonischen Statuscode und Hinweis. Ein fehlender oder unbekannter gespeicherter Status wird unavailable; es wird kein neuer Status abgeleitet.",
        "Teilen Sie nur das Nötige. Vollständige Berichte, Screenshots und Terminalverlauf können private Adressen oder Details enthalten. Eine reine Statuszusammenfassung ist weder ein anonymisierter vollständiger Bericht noch ein Nachweis aktueller Konnektivität oder eine Sicherheitsbewertung.",
        "Weboberfläche und Leitfäden umfassen neun Sprachen. Diagnoseerklärungen verwenden Tadschikisch, Russisch oder Englisch; zusätzliche Oberflächensprachen nutzen englische Erklärungen. CLI-Hilfe und Fehler bleiben englischsprachig.",
    ),
    "pt": (
        "NetScope — guia do relatório local",
        "Este guia mostra apenas ajuda. Não abre relatórios nem executa diagnósticos.",
        "Ajuda sem diagnóstico:",
        "Ler o estado de um relatório JSON local salvo:",
        "Substitua REPORT.json por um arquivo local normal escolhido no dispositivo, com um objeto JSON em UTF-8 de até 1 MiB. Os dois exemplos com nome de arquivo leem somente esse relatório; não o alteram, não escrevem outro arquivo nem executam diagnóstico.",
        "Omita --locale para obter o JSON original com dois campos. Use a opção para texto legível com o mesmo código canônico do estado e a ressalva. Um estado registrado ausente ou desconhecido vira unavailable; não se deduz um novo estado.",
        "Compartilhe apenas o necessário. Relatórios completos, capturas e histórico do terminal podem conter endereços ou detalhes privados. Um resumo apenas do estado não é um relatório completo anonimizado, prova de conectividade atual nem avaliação de segurança.",
        "A interface web e os guias abrangem nove idiomas. As explicações de diagnóstico usam tajique, russo ou inglês; os idiomas adicionais da interface usam explicações em inglês. A ajuda e os erros de CLI continuam em inglês.",
    ),
}

GUIDE_LOCALES = tuple(_GUIDES)


def local_report_guide(locale: str = "en") -> str:
    """Return a fixed guide for an allowed locale, with no other input."""
    heading, intro, help_heading, file_heading, file_note, format_note, privacy, languages = _GUIDES[locale]
    def paragraph(text: str) -> str:
        return fill(text, width=76, break_long_words=False, break_on_hyphens=False)

    return "\n".join((
        heading,
        paragraph(intro),
        "",
        help_heading,
        "  python -m netscope --help",
        "  python -m netscope report-status --help",
        "",
        file_heading,
        '  python -m netscope report-status "REPORT.json"',
        f'  python -m netscope report-status "REPORT.json" --locale {locale}',
        paragraph(file_note),
        "",
        paragraph(format_note),
        "",
        paragraph(privacy),
        "",
        paragraph(languages),
    ))
