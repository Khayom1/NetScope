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
        "Language support varies across the web interface, guides and diagnosis explanations. Diagnostic explanations use Tajik, Russian or English; additional interface locales use English explanations. CLI help and usage errors remain English. With --locale, the saved-report read error is also translated.",
    ),
    "tg": (
        "NetScope — роҳнамои ҳисоботи маҳаллӣ",
        "Ин роҳнамо танҳо матни ёриро нишон медиҳад. Ҳисобот кушода ва ташхис иҷро намешавад.",
        "Ёрӣ бе ташхис:",
        "Хондани ҳолати ҳисоботи маҳаллии сабтшудаи JSON:",
        "REPORT.json-ро бо як файли интихобшудаи оддии маҳаллӣ, ки объекти JSON бо UTF-8 ва ҳаҷми то 1 MiB дорад, иваз кунед. Ду намунае, ки номи файл доранд, танҳо ҳамин ҳисоботро мехонанд; онро тағйир намедиҳанд, файли дигар намесозанд ва ташхис намекунанд.",
        "Барои JSON-и аслии думайдонӣ --locale-ро истифода набаред. Онро барои матни хонданбоб бо ҳамон рамзи ҳолат ва огоҳӣ истифода баред. Ҳолати сабтнашуда ё ношинос unavailable мешавад; ҳолати нав муайян намешавад.",
        "Танҳо маълумоти лозимро мубодила кунед. Ҳисоботи пурра, акси экран ва таърихи терминал метавонанд суроғаҳо ё ҷузъиёти махфӣ дошта бошанд. Хулосаи танҳо ҳолат ҳисоботи пурраи беномшуда, тасдиқи пайвасти ҳозира ё арзёбии амниятӣ нест.",
        "Дастгирии забонҳо дар интерфейси веб, роҳнамоҳо ва шарҳҳои ташхис фарқ мекунад. Шарҳҳои ташхис ба тоҷикӣ, русӣ ё англисӣ ҳастанд; забонҳои иловагии интерфейс шарҳи англисиро истифода мебаранд. Ёрӣ ва хатогиҳои истифодаи CLI ба англисӣ мемонанд. Бо --locale хатои хондани ҳисоботи сабтшуда низ тарҷума мешавад.",
    ),
    "ru": (
        "NetScope — руководство по локальному отчёту",
        "Это руководство только показывает справку. Оно не открывает отчёт и не запускает диагностику.",
        "Справка без диагностики:",
        "Чтение статуса сохранённого локального JSON-отчёта:",
        "Замените REPORT.json одним выбранным обычным локальным файлом с объектом JSON в UTF-8 размером до 1 MiB. Два примера с именем файла читают только этот отчёт, не изменяют его, не создают другой файл и не запускают диагностику.",
        "Для исходного двухполевого JSON не указывайте --locale. Эта опция выводит читаемый текст с тем же каноническим кодом статуса и предупреждением. Отсутствующий или неизвестный записанный статус становится unavailable; новый статус не вычисляется.",
        "Передавайте только необходимое. Полные отчёты, снимки экрана и история терминала могут содержать частные адреса или детали. Сводка только со статусом не является анонимизированным полным отчётом, доказательством текущей связи или оценкой безопасности.",
        "Языковая поддержка различается для веб-интерфейса, руководств и объяснений диагностики. Объяснения диагностики доступны на таджикском, русском или английском; для дополнительных языков интерфейса объяснения английские. Справка CLI и ошибки использования остаются английскими. С --locale также переводится ошибка чтения сохранённого отчёта.",
    ),
    "uz": (
        "NetScope — mahalliy hisobot qo‘llanmasi",
        "Bu qo‘llanma faqat yordam matnini chiqaradi. Hisobotni ochmaydi va diagnostika bajarmaydi.",
        "Diagnostikasiz yordam:",
        "Saqlangan mahalliy JSON hisobotidagi holatni o‘qish:",
        "REPORT.json o‘rniga qurilmangizdagi tanlangan, hajmi 1 MiB dan oshmaydigan oddiy UTF-8 JSON obyekt faylini ko‘rsating. Fayl nomi bor ikki misol faqat shu hisobotni o‘qiydi; uni o‘zgartirmaydi, boshqa fayl yozmaydi va diagnostika bajarmaydi.",
        "Asl ikki maydonli JSON uchun --locale parametrini bermang. U ayni kanonik holat kodi va izoh bilan o‘qiladigan matn chiqaradi. Yo‘q yoki noma’lum qayd etilgan holat unavailable bo‘ladi; yangi holat aniqlanmaydi.",
        "Faqat kerakli ma’lumotni ulashing. To‘liq hisobotlar, ekran tasvirlari va terminal tarixi maxfiy manzillar yoki tafsilotlarni o‘z ichiga olishi mumkin. Faqat holat xulosasi anonimlashtirilgan to‘liq hisobot, joriy ulanish isboti yoki xavfsizlik bahosi emas.",
        "Veb interfeys, qo‘llanmalar va diagnostika izohlarida til qamrovi farq qiladi. Diagnostika izohlari tojik, rus yoki ingliz tilida; qo‘shimcha interfeys tillarida izohlar inglizcha. CLI yordam matni va foydalanish xatolari ingliz tilida qoladi. --locale bilan saqlangan hisobotni o‘qish xatosi ham tarjima qilinadi.",
    ),
    "tr": (
        "NetScope — yerel rapor kılavuzu",
        "Bu kılavuz yalnızca yardım metni gösterir. Rapor açmaz ve tanılama çalıştırmaz.",
        "Tanılama yapmadan yardım:",
        "Kaydedilmiş yerel JSON raporunun durumunu okuma:",
        "REPORT.json yerine cihazınızdaki seçtiğiniz, en fazla 1 MiB boyutunda normal bir UTF-8 JSON nesne dosyasını belirtin. Dosya adı içeren iki örnek yalnızca bu raporu okur; değiştirmez, başka dosya yazmaz ve tanılama yapmaz.",
        "Özgün iki alanlı JSON için --locale kullanmayın. Bu seçenek aynı kanonik durum kodu ve uyarıyla okunabilir metin verir. Eksik veya bilinmeyen kayıtlı durum unavailable olur; yeni durum çıkarılmaz.",
        "Yalnızca gerekli bilgiyi paylaşın. Tam raporlar, ekran görüntüleri ve terminal geçmişi özel adresler veya ayrıntılar içerebilir. Yalnızca durum özeti, anonimleştirilmiş tam rapor, güncel bağlantı kanıtı veya güvenlik değerlendirmesi değildir.",
        "Dil desteği web arayüzü, kılavuzlar ve tanılama açıklamaları için farklıdır. Tanılama açıklamaları Tacikçe, Rusça veya İngilizcedir; ek arayüz dillerinde açıklamalar İngilizcedir. CLI yardımı ve kullanım hataları İngilizce kalır. --locale ile kaydedilmiş raporu okuma hatası da çevrilir.",
    ),
    "es": (
        "NetScope — guía del informe local",
        "Esta guía solo muestra ayuda. No abre informes ni ejecuta diagnósticos.",
        "Ayuda sin diagnóstico:",
        "Leer el estado de un informe JSON local guardado:",
        "Sustituye REPORT.json por un archivo local normal elegido en tu dispositivo, con un objeto JSON en UTF-8 de hasta 1 MiB. Los dos ejemplos con nombre de archivo solo leen ese informe; no lo modifican, no escriben otro archivo ni ejecutan diagnósticos.",
        "Omite --locale para obtener el JSON original de dos campos. Úsalo para texto legible con el mismo código de estado canónico y advertencia. Un estado registrado ausente o desconocido pasa a unavailable; no se infiere un estado nuevo.",
        "Comparte solo lo necesario. Los informes completos, las capturas y el historial de terminal pueden contener direcciones o detalles privados. Un resumen de solo estado no es un informe completo anonimizado, prueba de conectividad actual ni evaluación de seguridad.",
        "La cobertura de idiomas varía entre la interfaz web, las guías y las explicaciones de diagnóstico. Las explicaciones de diagnóstico usan tayiko, ruso o inglés; los idiomas adicionales de la interfaz usan explicaciones en inglés. La ayuda y los errores de uso de CLI siguen en inglés. Con --locale también se traduce el error de lectura del informe guardado.",
    ),
    "fr": (
        "NetScope — guide du rapport local",
        "Ce guide affiche seulement de l’aide. Il n’ouvre aucun rapport et ne lance aucun diagnostic.",
        "Aide sans diagnostic :",
        "Lire le statut d’un rapport JSON local enregistré :",
        "Remplacez REPORT.json par un fichier local ordinaire choisi sur votre appareil, contenant un objet JSON UTF-8 d’au plus 1 MiB. Les deux exemples avec un nom de fichier lisent uniquement ce rapport, sans le modifier, écrire un autre fichier ni lancer de diagnostic.",
        "Omettez --locale pour le JSON original à deux champs. Utilisez cette option pour un texte lisible avec le même code de statut canonique et le même avertissement. Un statut enregistré absent ou inconnu devient unavailable ; aucun nouveau statut n’est déduit.",
        "Ne partagez que le nécessaire. Les rapports complets, captures et historiques de terminal peuvent contenir des adresses ou des détails privés. Un résumé du statut seul n’est ni un rapport complet anonymisé, ni une preuve de connectivité actuelle, ni une évaluation de sécurité.",
        "Les langues prises en charge diffèrent selon l’interface web, les guides et les explications de diagnostic. Les explications de diagnostic sont en tadjik, russe ou anglais ; les langues supplémentaires de l’interface utilisent les explications anglaises. L’aide et les erreurs d’utilisation de la CLI restent en anglais. Avec --locale, l’erreur de lecture du rapport enregistré est aussi traduite.",
    ),
    "de": (
        "NetScope — Leitfaden für lokale Berichte",
        "Dieser Leitfaden zeigt nur Hilfe an. Er öffnet keinen Bericht und startet keine Diagnose.",
        "Hilfe ohne Diagnose:",
        "Status eines gespeicherten lokalen JSON-Berichts lesen:",
        "Ersetzen Sie REPORT.json durch eine ausgewählte reguläre lokale Datei auf Ihrem Gerät, die ein UTF-8-JSON-Objekt von höchstens 1 MiB enthält. Die beiden Beispiele mit Dateinamen lesen nur diesen Bericht; sie ändern ihn nicht, schreiben keine weitere Datei und starten keine Diagnose.",
        "Lassen Sie --locale für das ursprüngliche JSON mit zwei Feldern weg. Die Option liefert lesbaren Text mit demselben kanonischen Statuscode und Hinweis. Ein fehlender oder unbekannter gespeicherter Status wird unavailable; es wird kein neuer Status abgeleitet.",
        "Teilen Sie nur das Nötige. Vollständige Berichte, Screenshots und Terminalverlauf können private Adressen oder Details enthalten. Eine reine Statuszusammenfassung ist weder ein anonymisierter vollständiger Bericht noch ein Nachweis aktueller Konnektivität oder eine Sicherheitsbewertung.",
        "Die Sprachunterstützung unterscheidet sich zwischen Weboberfläche, Leitfäden und Diagnoseerklärungen. Diagnoseerklärungen verwenden Tadschikisch, Russisch oder Englisch; zusätzliche Oberflächensprachen nutzen englische Erklärungen. CLI-Hilfe und Bedienungsfehler bleiben englischsprachig. Mit --locale wird auch der Lesefehler des gespeicherten Berichts übersetzt.",
    ),
    "pt": (
        "NetScope — guia do relatório local",
        "Este guia mostra apenas ajuda. Não abre relatórios nem executa diagnósticos.",
        "Ajuda sem diagnóstico:",
        "Ler o estado de um relatório JSON local salvo:",
        "Substitua REPORT.json por um arquivo local normal escolhido no dispositivo, com um objeto JSON em UTF-8 de até 1 MiB. Os dois exemplos com nome de arquivo leem somente esse relatório; não o alteram, não escrevem outro arquivo nem executam diagnóstico.",
        "Omita --locale para obter o JSON original com dois campos. Use a opção para texto legível com o mesmo código canônico do estado e a ressalva. Um estado registrado ausente ou desconhecido vira unavailable; não se deduz um novo estado.",
        "Compartilhe apenas o necessário. Relatórios completos, capturas e histórico do terminal podem conter endereços ou detalhes privados. Um resumo apenas do estado não é um relatório completo anonimizado, prova de conectividade atual nem avaliação de segurança.",
        "O suporte a idiomas varia entre a interface web, os guias e as explicações de diagnóstico. As explicações de diagnóstico usam tajique, russo ou inglês; os idiomas adicionais da interface usam explicações em inglês. A ajuda e os erros de uso da CLI continuam em inglês. Com --locale, a mensagem de erro de leitura do relatório salvo também é traduzida.",
    ),
    "it": (
        "NetScope — guida al rapporto locale",
        "Questa guida mostra soltanto informazioni di aiuto. Non apre rapporti e non esegue diagnosi.",
        "Aiuto senza diagnosi:",
        "Leggere lo stato di un rapporto JSON locale salvato:",
        "Sostituisci REPORT.json con un file locale normale scelto sul dispositivo, contenente un oggetto JSON in UTF-8 di massimo 1 MiB. I due esempi con un nome di file leggono soltanto quel rapporto; non lo modificano, non scrivono un altro file e non eseguono diagnosi.",
        "Ometti --locale per ottenere il JSON originale con due campi. Usa questa opzione per un testo leggibile con lo stesso codice di stato canonico e la stessa avvertenza. Uno stato registrato mancante o sconosciuto diventa unavailable; non viene dedotto un nuovo stato.",
        "Condividi solo ciò che serve. I rapporti completi, le schermate e la cronologia del terminale possono contenere indirizzi o dettagli privati. Un riepilogo del solo stato non è un rapporto completo anonimizzato, una prova della connettività attuale o una valutazione della sicurezza.",
        "Il supporto linguistico varia tra interfaccia web, guide e spiegazioni diagnostiche. Le spiegazioni sono in tagico, russo o inglese; per le altre lingue dell’interfaccia sono in inglese. La guida ai comandi e gli errori di utilizzo della CLI restano in inglese. Con --locale viene tradotto anche l’errore di lettura del rapporto salvato.",
    ),
    "id": (
        "NetScope — panduan laporan lokal",
        "Panduan ini hanya menampilkan bantuan. Panduan tidak membuka laporan atau menjalankan diagnosis.",
        "Bantuan tanpa diagnosis:",
        "Membaca status laporan JSON lokal yang tersimpan:",
        "Ganti REPORT.json dengan satu berkas lokal biasa yang Anda pilih di perangkat, berisi objek JSON UTF-8 dengan ukuran paling besar 1 MiB. Dua contoh yang memuat nama berkas hanya membaca laporan tersebut; keduanya tidak mengubahnya, menulis berkas lain, atau menjalankan diagnosis.",
        "Jangan gunakan --locale untuk mendapatkan JSON asli dengan dua bidang. Gunakan opsi itu untuk teks yang mudah dibaca dengan kode status kanonis dan peringatan yang sama. Status tercatat yang tidak ada atau tidak dikenal menjadi unavailable; tidak ada status baru yang disimpulkan.",
        "Bagikan hanya informasi yang diperlukan. Laporan lengkap, tangkapan layar, dan riwayat terminal dapat memuat alamat atau rincian pribadi. Ringkasan status saja bukan laporan lengkap yang dianonimkan, bukti konektivitas saat ini, atau penilaian keamanan.",
        "Dukungan bahasa berbeda untuk antarmuka web, panduan, dan penjelasan diagnostik. Penjelasan menggunakan bahasa Tajik, Rusia, atau Inggris; bahasa antarmuka lainnya menggunakan penjelasan berbahasa Inggris. Bantuan perintah dan pesan kesalahan penggunaan CLI tetap berbahasa Inggris. Dengan --locale, pesan kesalahan saat membaca laporan tersimpan juga diterjemahkan.",
    ),
    "az": (
        "NetScope — yerli hesabat bələdçisi",
        "Bu bələdçi yalnız kömək mətnini göstərir. Hesabat açmır və diaqnostika aparmır.",
        "Diaqnostika aparmadan kömək:",
        "Saxlanmış yerli JSON hesabatının vəziyyətini oxumaq:",
        "REPORT.json əvəzinə cihazınızda seçdiyiniz, ölçüsü ən çox 1 MiB olan və UTF-8 JSON obyekti saxlayan adi yerli faylı göstərin. Fayl adı olan iki nümunə yalnız həmin hesabatı oxuyur; onu dəyişdirmir, başqa fayl yazmır və diaqnostika aparmır.",
        "İki sahəli ilkin JSON üçün --locale seçimini göstərməyin. Bu seçimi eyni kanonik vəziyyət kodu və xəbərdarlıqla oxuna bilən mətn üçün istifadə edin. Qeydə alınmış vəziyyət yoxdursa və ya naməlumdursa, unavailable olur; yeni vəziyyət müəyyən edilmir.",
        "Yalnız lazım olan məlumatı paylaşın. Tam hesabatlar, ekran görüntüləri və terminal tarixçəsi məxfi ünvanlar və ya təfərrüatlar ehtiva edə bilər. Yalnız vəziyyəti göstərən xülasə anonimləşdirilmiş tam hesabat, cari bağlantının sübutu və ya təhlükəsizlik qiymətləndirməsi deyil.",
        "Dil dəstəyi veb interfeysi, bələdçilər və diaqnostika izahları üçün fərqlidir. İzahlar tacik, rus və ya ingilis dillərindədir; digər interfeys dillərində izahlar ingilis dilindədir. CLI əmr köməyi və istifadə xətaları ingilis dilində qalır. --locale ilə saxlanmış hesabatı oxuma xətası da tərcümə olunur.",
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
