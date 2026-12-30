# NetScope — share only a completed status

[English](#en) · [Тоҷикӣ](#tg) · [Русский](#ru) · [Oʻzbekcha](#uz) · [Türkçe](#tr) · [Español](#es) · [Français](#fr) · [Deutsch](#de) · [Português](#pt) · [Italiano](#it) · [Bahasa Indonesia](#id) · [Azərbaycanca](#az) · [简体中文](#zh) · [हिन्दी](#hi) · [日本語](#ja)

[Installation in 15 languages](quick-start-languages.md) · [Main README](../README.md#share-only-what-is-needed) · [Platform evidence](platform-verification.md)

## en

**English — send less information**

- **Open report:** expand **Share status only** under a completed result.
  Review the two-field preview. Choose **Copy status-only JSON** or
  **Download status-only JSON** (suggested filename `netscope-status.json`).
  If the browser cannot copy or download, select and copy the displayed text.
  Check the downloaded file before sharing it. These actions use the
  completed result; they do not rerun diagnostics or send the report.
  Editing the address field does not change that result.
  On versions with **Summary format**, **JSON (EN)** remains the default.
  Choose **Text** to show the same two-line status in your interface
  language, then **Copy status-only text** or **Download status-only text**
  (suggested filename `netscope-status.txt`). The format resets to JSON
  when a new check starts or the result is cleared; a language change
  translates the text preview without a new check. Without the selector,
  use the original JSON preview.
- **Already saved JSON:** check the installed help, then read one local
  report as shown in the [common commands](#commands). The file must be a
  regular UTF-8 JSON object, at most 1 MiB, on local storage. Do not select
  a URL, network share, symlink or remote mount. The command prints just
  the summary, without modifying the input or writing another file.
  An unreadable or invalid file gives a generic error.
- **Choose JSON or text:** omit `--locale` for the original two-field
  JSON with its fixed English note, especially when a script expects
  JSON. If `report-status --help` lists `--locale`, use
  `python -m netscope report-status "REPORT.json" --locale en` for
  two human-readable lines (label plus caveat). The canonical status
  code is unchanged, and this is not a translation of the full report.
  In older revisions, omit the unsupported option.
- **Received a status-only JSON:** keep only the received local
  `netscope-status.json` if the recorded status is enough. If installed
  help lists both options, run
  `python -m netscope report-status "netscope-status.json" --locale en --utf8`.
  No original full report or new diagnosis is needed. Text and PDF exports
  are for reading, not JSON input. See the [recipient workflow](#read-a-received-status-only-json).
- **Before sending:** only the recorded status and caveat are included,
  not addresses or other report details. This is
  not a redacted full report, proof of current connectivity or a
  security assessment. Keep the original private. Review separately
  any screenshot, terminal history or full report you intend to send.
  The CLI help and exported status codes remain English.

The browser control appears only for a completed result, not during a
pending check, an error or after clearing. If your older installation
does not have this panel or the `report-status` command, use the
existing displayed status label and do not send the full report by
default. The existing opt-in `diagnose --status-only` option is different:
it runs a diagnosis once and narrows its presentation.

## tg

**Тоҷикӣ — маълумоти камтар фиристед**

- **Ҳисоботи кушода:** дар натиҷаи анҷомшуда бахши **Танҳо ҳолатро мубодила кунед**-ро кушоед. Ду майдони JSON-ро хонед. **Нусхабардории JSON-и танҳо ҳолат** ё **Боргирии JSON-и танҳо ҳолат**-ро интихоб кунед (`netscope-status.json`). Агар ин амалҳо дастрас набошанд, матни нишоншударо интихоб ва нусхабардорӣ кунед. Файли боргирифтаро пеш аз фиристодан санҷед. Ташхис аз нав оғоз намешавад ва ҳисобот худкор фиристода намешавад. Тағйири суроға дар майдон натиҷаи пешинаро иваз намекунад. Дар версияи дорои **Шакли хулоса**, **JSON (EN)** пешфарз аст. **Матн**, баъдан **Нусхабардории матни ҳолат** ё **Боргирии матни ҳолат**-ро интихоб кунед (`netscope-status.txt`). Матни ду сатр бо забони интерфейс аст; иваз кардани забон ташхиси нав намегузаронад. Оғози санҷиши нав ё поккунии натиҷа шаклро ба JSON бармегардонад. Агар интихоб набошад, аз пешнамоиши JSON истифода баред.
- **JSON-и захирашуда:** дастури версияи насбшударо санҷед ва аз [фармонҳои умумӣ](#commands) истифода баред. Танҳо файли оддии маҳаллии дорои объекти JSON бо UTF-8, то 1 MiB. URL, ҷузвдони шабакавӣ, пайванди рамзӣ ё диски дурдастро интихоб накунед. Фармон хулосаро чоп мекунад; файли аслиро тағйир намедиҳад ва файли нав намесозад. Барои файли хонданашаванда ё нодуруст хатои умумӣ нишон дода мешавад.
- **JSON ё матн:** агар барнома JSON-ро интизор бошад, `--locale` нагузоред: JSON-и ду майдон бо огоҳии собити англисӣ мемонад. Агар `report-status --help` ин хосиятро дошта бошад, `python -m netscope report-status "REPORT.json" --locale tg` ду сатри матни тоҷикиро нишон медиҳад. Рамзи аслии ҳолат тағйир намеёбад; ин тарҷумаи тамоми ҳисобот нест. Дар версияи кӯҳна хосияти дастгиринашавандаро нагузоред.
- **JSON-и танҳо ҳолати гирифташуда:** агар ҳолати сабтшуда кофӣ бошад, танҳо файли маҳаллии гирифташудаи `netscope-status.json`-ро нигоҳ доред. Агар дар дастури версияи насбшуда ҳар ду хосият бошанд, `python -m netscope report-status "netscope-status.json" --locale tg --utf8`-ро иҷро кунед. Ҳисоботи пурраи аслӣ ё ташхиси нав лозим нест. Матн ва PDF барои хондананд, на барои ворид кардани JSON. Ба [роҳнамои гиранда](#read-a-received-status-only-json) нигаред.
- **Пеш аз фиристодан:** танҳо рамзи ҳолати сабтшуда ва огоҳӣ дохил мешаванд. Суроғаҳо ва ҷузъиёти дигар нестанд. Ин ҳисоботи пурраи беномшуда, тасдиқи пайвасти ҳозира ё арзёбии амниятӣ нест. Аслиро махфӣ нигоҳ доред; аксҳои экран, таърихи терминал ва ҳисоботи пурраро ҷудогона аз назар гузаронед. Дастури CLI ва рамзҳои содиршаванда англисӣ мемонанд.

Бахш танҳо баъди анҷоми ташхис намоён аст, на ҳангоми интизорӣ, хато ё пас аз поккунӣ. Агар дар версияи кӯҳна `report-status` ё ин бахш набошад, танҳо ҳолати намоёнро нависед, на ҳисоботи пурраро. `diagnose --status-only` ташхисро як бор иҷро мекунад ва танҳо шакли пешниҳоди натиҷаро маҳдуд мекунад.

## ru

**Русский — передавайте меньше данных**

- **Открытый отчёт:** раскройте **Поделиться только статусом** под завершённым результатом. Проверьте два поля JSON. Выберите **Копировать JSON только со статусом** или **Скачать JSON только со статусом** (`netscope-status.json`). Если действие недоступно, выделите и скопируйте показанный текст. Проверьте скачанный файл перед отправкой. Диагностика не повторяется, отчёт автоматически не отправляется. Изменение адреса в поле не меняет уже полученный результат. Если доступен **Формат сводки**, по умолчанию выбран **JSON (EN)**. Выберите **Текст**, затем **Копировать текст статуса** или **Скачать текст статуса** (`netscope-status.txt`). Две строки используют язык интерфейса; смена языка не запускает проверку. Новая проверка или очистка результата возвращает формат JSON. Если выбора нет, используйте исходный JSON.
- **Сохранённый JSON:** проверьте справку установленной версии и используйте [общие команды](#commands). Выберите обычный локальный файл с объектом JSON в UTF-8 размером не более 1 MiB. Не выбирайте URL, сетевую папку, символическую ссылку или удалённый диск. Команда выводит сводку, не меняет исходный файл и не создаёт новый. Нечитаемый или неверный файл вызывает общее сообщение об ошибке.
- **JSON или текст:** для программы, ожидающей JSON, не добавляйте `--locale`: сохраняются два исходных поля и фиксированное английское предупреждение. Если `report-status --help` содержит этот параметр, `python -m netscope report-status "REPORT.json" --locale ru` выводит две строки по-русски. Канонический код статуса не меняется; это не перевод полного отчёта. В старой версии пропустите неподдерживаемый параметр.
- **Полученный JSON только со статусом:** если достаточно записанного статуса, сохраните только полученный локальный `netscope-status.json`. Если справка установленной версии содержит оба параметра, выполните `python -m netscope report-status "netscope-status.json" --locale ru --utf8`. Исходный полный отчёт и новая диагностика не нужны. Текст и PDF предназначены для чтения, а не для ввода JSON. См. [инструкцию для получателя](#read-a-received-status-only-json).
- **Перед отправкой:** передаются только записанный статус и предупреждение, без адресов и иных деталей. Это не обезличенный полный отчёт, не подтверждение текущего подключения и не оценка безопасности. Храните оригинал у себя; снимки экрана, историю терминала и полный отчёт проверяйте отдельно. Справка CLI и экспортируемые коды остаются на английском.

Раздел доступен только для завершённого результата, не во время ожидания, ошибки или после очистки. Если в старой версии нет этого раздела или `report-status`, передайте только видимый статус, а не полный отчёт. `diagnose --status-only` выполняет одну диагностику и ограничивает представление результата.

## uz

**Oʻzbekcha — kamroq maʼlumot ulashing**

- **Ochiq hisobot:** yakunlangan natijada **Faqat holatni ulashish** boʻlimini oching. JSON ning ikki maydonini tekshiring. **Faqat holat JSON faylini nusxalash** yoki **Faqat holat JSON faylini yuklab olish** ni tanlang (`netscope-status.json`). Amal ishlamasa, koʻrsatilgan matnni belgilab nusxalang. Yuklangan faylni yuborishdan oldin tekshiring. Diagnostika qayta ishlamaydi, hisobot avtomatik yuborilmaydi. Maydondagi manzilni oʻzgartirish oldingi natijani oʻzgartirmaydi. **Qisqa hisobot formati** mavjud boʻlsa, **JSON (EN)** standart tanlovdir. **Matn**, keyin **Holat matnini nusxalash** yoki **Holat matnini yuklab olish** ni tanlang (`netscope-status.txt`). Ikki qator interfeys tilida; til oʻzgarishi diagnostikani boshlamaydi. Yangi tekshiruv yoki tozalash formatni JSON ga qaytaradi. Tanlov boʻlmasa, JSON koʻrinishidan foydalaning.
- **Saqlangan JSON:** oʻrnatilgan versiya yordamini tekshirib, [umumiy buyruqlardan](#commands) foydalaning. Mahalliy saqlashdagi odatiy UTF-8 JSON obyekt fayli, koʻpi bilan 1 MiB boʻlishi kerak. URL, tarmoq papkasi, ramziy havola yoki masofaviy diskni tanlamang. Buyruq xulosani chiqaradi, asl faylni oʻzgartirmaydi va yangisini yaratmaydi. Oʻqib boʻlmaydigan yoki yaroqsiz faylda umumiy xato chiqadi.
- **JSON yoki matn:** skript JSON kutsa, `--locale` qoʻshmang: ikki maydon va inglizcha oʻzgarmas izoh saqlanadi. Agar `report-status --help` bu parametrni koʻrsatsa, `python -m netscope report-status "REPORT.json" --locale uz` ikki qator oʻzbekcha matn chiqaradi. Asl holat kodi oʻzgarmaydi; bu toʻliq hisobot tarjimasi emas. Eski versiyada qoʻllab-quvvatlanmagan parametrni ishlatmang.
- **Faqat holatni oʻz ichiga olgan qabul qilingan JSON:** qayd etilgan holat yetarli boʻlsa, faqat qabul qilingan mahalliy `netscope-status.json` faylini saqlang. Oʻrnatilgan versiya yordamida ikkala parametr ham koʻrsatilgan boʻlsa, `python -m netscope report-status "netscope-status.json" --locale uz --utf8` buyrugʻini bajaring. Asl toʻliq hisobot yoki yangi diagnostika kerak emas. Matn va PDF oʻqish uchun, JSON kiritish uchun emas. [Qabul qiluvchi uchun yoʻriqnoma](#read-a-received-status-only-json) bilan tanishing.
- **Yuborishdan oldin:** faqat qayd etilgan holat va izoh, manzillar va boshqa tafsilotlarsiz. Bu anonimlashtirilgan toʻliq hisobot, joriy ulanish tasdigʻi yoki xavfsizlik bahosi emas. Asl nusxani maxfiy saqlang; skrinshotlar, terminal tarixi va toʻliq hisobotni alohida tekshiring. CLI yordami va eksport kodlari ingliz tilida qoladi.

Boʻlim faqat yakunlangan natijada koʻrinadi, kutishda, xatoda yoki tozalashdan keyin emas. Eski versiyada bu boʻlim yoki `report-status` boʻlmasa, toʻliq hisobotni emas, faqat koʻrinayotgan holatni ulashing. `diagnose --status-only` diagnostikani bir marta bajaradi, natija taqdimotini cheklaydi.

## tr

**Türkçe — daha az bilgi paylaşın**

- **Açık rapor:** tamamlanan sonucun altında **Yalnızca durumu paylaş** bölümünü açın. İki JSON alanını inceleyin. **Yalnızca durum JSON’unu kopyala** veya **Yalnızca durum JSON’unu indir** seçeneğini kullanın (`netscope-status.json`). İşlem kullanılamıyorsa gösterilen metni seçip kopyalayın. İndirilen dosyayı paylaşmadan önce kontrol edin. Tanılama tekrarlanmaz, rapor otomatik gönderilmez. Adres alanını düzenlemek önceki sonucu değiştirmez. **Özet biçimi** varsa varsayılan **JSON (EN)** seçilidir. **Metin** seçin, ardından **Durum metnini kopyala** veya **Durum metnini indir** (`netscope-status.txt`). İki satır arayüz dilini kullanır; dili değiştirmek tanılamayı çalıştırmaz. Yeni kontrol veya sonucu temizlemek biçimi JSON'a döndürür. Seçim yoksa JSON önizlemesini kullanın.
- **Kaydedilmiş JSON:** kurulu sürümün yardımını kontrol edip [ortak komutları](#commands) kullanın. Yerel depolamada en fazla 1 MiB boyutunda, UTF-8 JSON nesnesi içeren normal bir dosya seçin. URL, ağ paylaşımı, sembolik bağlantı veya uzak disk seçmeyin. Komut özeti yazdırır, kaynak dosyayı değiştirmez ve yeni dosya oluşturmaz. Okunamayan veya geçersiz dosya genel hata verir.
- **JSON veya metin:** bir betik JSON bekliyorsa `--locale` eklemeyin; iki özgün alan ve sabit İngilizce açıklama korunur. `report-status --help` bu seçeneği listeliyorsa `python -m netscope report-status "REPORT.json" --locale tr` iki satırlık Türkçe metin verir. Asıl durum kodu değişmez; bu tam rapor çevirisi değildir. Eski sürümde desteklenmeyen seçeneği kullanmayın.
- **Alınan yalnızca durum JSON’u:** kaydedilmiş durum yeterliyse yalnızca aldığınız yerel `netscope-status.json` dosyasını saklayın. Kurulu sürümün yardımında iki seçenek de listeleniyorsa `python -m netscope report-status "netscope-status.json" --locale tr --utf8` komutunu çalıştırın. Özgün tam rapor veya yeni bir tanılama gerekmez. Metin ve PDF okumak içindir, JSON girdisi değildir. [Alıcı için yönergeye](#read-a-received-status-only-json) bakın.
- **Göndermeden önce:** yalnızca kaydedilen durum ve açıklama bulunur; adresler veya başka ayrıntılar yoktur. Bu, anonimleştirilmiş tam rapor, güncel bağlantının doğrulanması veya güvenlik değerlendirmesi değildir. Asıl raporu özel tutun; ekran görüntülerini, terminal geçmişini ve tam raporu ayrıca inceleyin. CLI yardımı ve dışa aktarılan kodlar İngilizce kalır.

Bölüm yalnızca tamamlanmış sonuçta görünür; bekleme, hata veya temizleme sonrasında görünmez. Eski sürümde bölüm veya `report-status` yoksa tam rapor yerine görünen durumu paylaşın. `diagnose --status-only` bir tanılama çalıştırır, sonucu sunma biçimini sınırlar.

## es

**Español — comparte menos información**

- **Informe abierto:** despliega **Compartir solo el estado** debajo del resultado completado. Revisa los dos campos JSON. Elige **Copiar JSON de solo estado** o **Descargar JSON de solo estado** (`netscope-status.json`). Si la acción no está disponible, selecciona y copia el texto mostrado. Revisa el archivo descargado antes de compartirlo. No se repite el diagnóstico ni se envía automáticamente el informe. Editar el campo de dirección no cambia el resultado anterior. Si está disponible **Formato del resumen**, **JSON (EN)** es el valor predeterminado. Selecciona **Texto**, luego **Copiar texto del estado** o **Descargar texto del estado** (`netscope-status.txt`). Las dos líneas usan el idioma de la interfaz; cambiarlo no inicia un diagnóstico. Una comprobación nueva o borrar el resultado restablece JSON. Si no hay selector, usa la vista previa JSON.
- **JSON guardado:** consulta la ayuda de la versión instalada y usa los [comandos comunes](#commands). Elige un archivo normal local con un objeto JSON en UTF-8 y de hasta 1 MiB. No elijas una URL, recurso de red, enlace simbólico o unidad remota. El comando imprime el resumen sin modificar ni crear archivos. Un archivo ilegible o inválido genera un error genérico.
- **JSON o texto:** si un script espera JSON, omite `--locale`: conserva los dos campos originales y la advertencia fija en inglés. Si `report-status --help` incluye esta opción, `python -m netscope report-status "REPORT.json" --locale es` muestra dos líneas en español. El código de estado original no cambia; no se traduce el informe completo. En una versión anterior, omite la opción incompatible.
- **JSON de solo estado recibido:** si basta con el estado registrado, conserva únicamente el archivo local recibido `netscope-status.json`. Si la ayuda de la versión instalada incluye ambas opciones, ejecuta `python -m netscope report-status "netscope-status.json" --locale es --utf8`. No necesitas el informe completo original ni un diagnóstico nuevo. El texto y PDF son para leer, no entradas JSON. Consulta la [guía para quien recibe el archivo](#read-a-received-status-only-json).
- **Antes de enviar:** solo se incluye el estado registrado y una advertencia, sin direcciones ni otros detalles. No es un informe completo anonimizado, una prueba de conectividad actual ni una evaluación de seguridad. Conserva el original en privado; revisa por separado las capturas, el historial de la terminal y el informe completo. La ayuda de la CLI y los códigos exportados siguen en inglés.

El panel solo aparece tras completar el resultado, no durante la espera, ante un error o después de borrar. Si falta en una versión anterior o no existe `report-status`, comparte el estado visible en lugar del informe completo. `diagnose --status-only` ejecuta un diagnóstico y limita la presentación del resultado.

## fr

**Français — partagez moins d'informations**

- **Rapport ouvert :** dépliez **Partager uniquement le statut** sous le résultat terminé. Vérifiez les deux champs JSON. Choisissez **Copier le JSON du statut seul** ou **Télécharger le JSON du statut seul** (`netscope-status.json`). Si l'action n'est pas disponible, sélectionnez et copiez le texte affiché. Vérifiez le fichier téléchargé avant de le partager. Le diagnostic n'est pas relancé et le rapport n'est pas envoyé automatiquement. Modifier le champ d'adresse ne change pas le résultat précédent. Si **Format du résumé** est disponible, **JSON (EN)** reste le choix par défaut. Choisissez **Texte**, puis **Copier le texte du statut** ou **Télécharger le texte du statut** (`netscope-status.txt`). Les deux lignes suivent la langue de l'interface ; changer la langue ne lance pas de diagnostic. Une nouvelle vérification ou l'effacement rétablit JSON. Sans sélecteur, utilisez l'aperçu JSON.
- **JSON enregistré :** consultez l'aide de la version installée et utilisez les [commandes communes](#commands). Choisissez un fichier ordinaire local contenant un objet JSON en UTF-8 de 1 MiB maximum. Ne choisissez ni URL, ni partage réseau, ni lien symbolique, ni disque distant. La commande affiche le résumé, sans modifier le fichier source ni en créer un autre. Un fichier illisible ou invalide produit une erreur générique.
- **JSON ou texte :** si un script attend du JSON, omettez `--locale` : les deux champs d’origine et l’avertissement fixe en anglais sont conservés. Si `report-status --help` propose cette option, `python -m netscope report-status "REPORT.json" --locale fr` affiche deux lignes en français. Le code de statut canonique reste inchangé ; le rapport complet n'est pas traduit. Sur une ancienne version, omettez l'option non prise en charge.
- **JSON reçu contenant uniquement le statut :** si le statut enregistré suffit, conservez uniquement le fichier local reçu `netscope-status.json`. Si l’aide de la version installée indique les deux options, exécutez `python -m netscope report-status "netscope-status.json" --locale fr --utf8`. Le rapport complet d’origine et un nouveau diagnostic ne sont pas nécessaires. Le texte et le PDF sont destinés à la lecture, pas à une entrée JSON. Consultez le [guide pour le destinataire](#read-a-received-status-only-json).
- **Avant l'envoi :** seuls le statut enregistré et un avertissement sont inclus, sans adresse ni autre détail. Ce n'est ni un rapport complet anonymisé, ni une preuve de connexion actuelle, ni une évaluation de sécurité. Gardez l'original privé ; vérifiez séparément les captures d'écran, l'historique du terminal et le rapport complet. L'aide CLI et les codes exportés restent en anglais.

Le panneau apparaît uniquement pour un résultat terminé, pas pendant l'attente, en cas d'erreur ou après effacement. Si cette ancienne version n'a pas ce panneau ni `report-status`, partagez le statut visible plutôt que le rapport complet. `diagnose --status-only` lance un diagnostic et limite la présentation du résultat.

## de

**Deutsch — weniger Informationen weitergeben**

- **Geöffneter Bericht:** öffnen Sie **Nur den Status teilen** unter dem abgeschlossenen Ergebnis. Prüfen Sie die zwei JSON-Felder. Wählen Sie **Nur-Status-JSON kopieren** oder **Nur-Status-JSON herunterladen** (`netscope-status.json`). Falls die Aktion nicht verfügbar ist, markieren und kopieren Sie den angezeigten Text. Prüfen Sie die heruntergeladene Datei vor der Weitergabe. Die Diagnose wird nicht wiederholt, der Bericht nicht automatisch versendet. Änderungen im Adressfeld verändern das frühere Ergebnis nicht. Ist **Zusammenfassungsformat** verfügbar, ist **JSON (EN)** voreingestellt. Wählen Sie **Text**, dann **Statustext kopieren** oder **Statustext herunterladen** (`netscope-status.txt`). Die zwei Zeilen folgen der Oberflächensprache; ein Sprachwechsel startet keine Diagnose. Eine neue Prüfung oder das Löschen setzt das Format auf JSON zurück. Ohne Auswahl nutzen Sie die JSON-Vorschau.
- **Gespeichertes JSON:** prüfen Sie die Hilfe der installierten Version und verwenden Sie die [gemeinsamen Befehle](#commands). Wählen Sie eine gewöhnliche lokale Datei mit einem UTF-8-JSON-Objekt von höchstens 1 MiB. Verwenden Sie keine URL, Netzwerkfreigabe, symbolische Verknüpfung oder Remote-Laufwerke. Der Befehl gibt die Zusammenfassung aus, ändert die Quelldatei nicht und erstellt keine neue. Eine unlesbare oder ungültige Datei löst eine allgemeine Fehlermeldung aus.
- **JSON oder Text:** erwartet ein Skript JSON, lassen Sie `--locale` weg; die zwei ursprünglichen Felder und der feste englische Hinweis bleiben erhalten. Wenn `report-status --help` die Option aufführt, zeigt `python -m netscope report-status "REPORT.json" --locale de` zwei deutsche Textzeilen an. Der kanonische Statuscode bleibt gleich; der vollständige Bericht wird nicht übersetzt. Lassen Sie die nicht unterstützte Option bei älteren Versionen weg.
- **Empfangenes Nur-Status-JSON:** Wenn der aufgezeichnete Status genügt, behalten Sie nur die empfangene lokale Datei `netscope-status.json`. Falls die Hilfe der installierten Version beide Optionen aufführt, führen Sie `python -m netscope report-status "netscope-status.json" --locale de --utf8` aus. Der ursprüngliche vollständige Bericht und eine neue Diagnose sind nicht nötig. Text und PDF sind zum Lesen, nicht als JSON-Eingabe gedacht. Siehe [Anleitung für Empfänger](#read-a-received-status-only-json).
- **Vor dem Senden:** enthalten sind nur der gespeicherte Status und ein Hinweis, keine Adressen oder weiteren Details. Dies ist weder ein anonymisierter vollständiger Bericht noch ein Nachweis aktueller Konnektivität oder eine Sicherheitsbewertung. Bewahren Sie das Original privat auf; prüfen Sie Screenshots, Terminalverlauf und vollständige Berichte gesondert. CLI-Hilfe und exportierte Codes bleiben englischsprachig.

Der Bereich erscheint nur bei einem abgeschlossenen Ergebnis, nicht während der Wartezeit, bei Fehlern oder nach dem Löschen. Fehlt in einer älteren Version der Bereich oder `report-status`, teilen Sie nur den sichtbaren Status statt des vollständigen Berichts. `diagnose --status-only` führt eine Diagnose aus und beschränkt die Ergebnisdarstellung.

## pt

**Português — compartilhe menos informações**

- **Relatório aberto:** expanda **Compartilhar apenas o estado** abaixo do resultado concluído. Revise os dois campos JSON. Escolha **Copiar JSON apenas com o estado** ou **Baixar JSON apenas com o estado** (`netscope-status.json`). Se a ação não estiver disponível, selecione e copie o texto exibido. Confira o arquivo baixado antes de compartilhar. O diagnóstico não é repetido e o relatório não é enviado automaticamente. Editar o campo de endereço não altera o resultado anterior. Se houver **Formato do resumo**, **JSON (EN)** é o padrão. Escolha **Texto**, depois **Copiar texto do estado** ou **Baixar texto do estado** (`netscope-status.txt`). As duas linhas usam o idioma da interface; mudar o idioma não inicia diagnóstico. Uma nova verificação ou limpar o resultado restaura o formato JSON. Sem o seletor, use a prévia JSON.
- **JSON salvo:** consulte a ajuda da versão instalada e use os [comandos comuns](#commands). Escolha um arquivo normal local que contenha um objeto JSON em UTF-8 de até 1 MiB. Não escolha URL, compartilhamento de rede, link simbólico ou unidade remota. O comando imprime o resumo sem alterar o arquivo original nem criar um novo. Arquivo ilegível ou inválido gera um erro genérico.
- **JSON ou texto:** se um script espera JSON, omita `--locale`: os dois campos originais e a ressalva fixa em inglês são preservados. Se `report-status --help` listar essa opção, `python -m netscope report-status "REPORT.json" --locale pt` mostra duas linhas em português. O código canônico do estado não muda; o relatório completo não é traduzido. Em versões antigas, omita a opção não suportada.
- **JSON recebido apenas com o estado:** se o estado registrado for suficiente, guarde apenas o arquivo local recebido `netscope-status.json`. Se a ajuda da versão instalada listar as duas opções, execute `python -m netscope report-status "netscope-status.json" --locale pt --utf8`. O relatório completo original e um novo diagnóstico não são necessários. Texto e PDF são para leitura, não para entrada JSON. Consulte o [guia para quem recebe o arquivo](#read-a-received-status-only-json).
- **Antes de enviar:** são incluídos apenas o estado registrado e uma ressalva, sem endereços ou outros detalhes. Não é um relatório completo anonimizado, comprovação da conectividade atual ou avaliação de segurança. Mantenha o original privado; revise separadamente capturas de tela, histórico do terminal e relatório completo. A ajuda CLI e os códigos exportados continuam em inglês.

O painel aparece apenas para resultados concluídos, não durante a espera, em caso de erro ou após limpar. Se a versão antiga não tiver o painel ou `report-status`, compartilhe somente o estado visível, não o relatório completo. `diagnose --status-only` executa um diagnóstico e limita a apresentação do resultado.


## it

**Italiano — condividi meno informazioni**

- **Rapporto aperto:** espandi **Condividi solo lo stato** sotto il risultato completato. Controlla i due campi JSON. Seleziona **Copia il JSON del solo stato** o **Scarica il JSON del solo stato** (`netscope-status.json`). Se l'azione non è disponibile, seleziona e copia il testo mostrato. Verifica il file scaricato prima di condividerlo. La diagnosi non viene ripetuta e il rapporto non viene inviato automaticamente. Modificare l'indirizzo nel campo non cambia il risultato precedente. Se è disponibile **Formato del riepilogo**, **JSON (EN)** è l'opzione predefinita. Seleziona **Testo**, quindi **Copia il testo dello stato** o **Scarica il testo dello stato** (`netscope-status.txt`). Le due righe seguono la lingua dell'interfaccia; cambiare lingua non avvia una diagnosi. Una nuova verifica o la cancellazione del risultato ripristina il formato JSON. Senza il selettore, usa l'anteprima JSON.
- **JSON salvato:** consulta la guida della versione installata e i [comandi comuni](#commands). Scegli un file locale normale contenente un oggetto JSON in UTF-8 di massimo 1 MiB. Non selezionare URL, condivisioni di rete, collegamenti simbolici o unità remote. Il comando stampa il riepilogo senza modificare il file originale né crearne uno nuovo. Un file illeggibile o non valido genera un errore generico.
- **JSON o testo:** se uno script si aspetta il JSON, ometti `--locale` per conservare i due campi originali e l'avvertenza fissa in inglese. Se `report-status --help` elenca `it`, `python -m netscope report-status "REPORT.json" --locale it` mostra due righe in italiano. Il codice di stato canonico non cambia; non è una traduzione del rapporto completo. Nelle versioni precedenti ometti l'opzione non supportata.
- **JSON ricevuto con il solo stato:** se lo stato registrato è sufficiente, conserva solo il file locale ricevuto `netscope-status.json`. Se la guida della versione installata elenca entrambe le opzioni, esegui `python -m netscope report-status "netscope-status.json" --locale it --utf8`. Non servono il rapporto completo originale né una nuova diagnosi. Testo e PDF sono da leggere, non da usare come input JSON. Consulta la [guida per chi riceve il file](#read-a-received-status-only-json).
- **Prima di inviare:** sono inclusi solo lo stato registrato e l'avvertenza, senza indirizzi o altri dettagli. Non è un rapporto completo anonimizzato, una prova della connettività attuale o una valutazione della sicurezza. Conserva l'originale in privato; controlla separatamente schermate, cronologia del terminale e rapporti completi. La guida della CLI, gli errori di utilizzo e i codici esportati restano in inglese.

Il pannello è visibile solo con un risultato completato, non durante l'attesa, in caso di errore o dopo averlo cancellato. Se non sono disponibili il pannello o `report-status`, condividi solo lo stato visibile, non l'intero rapporto. `diagnose --status-only` è diverso: esegue una diagnosi e ne limita la presentazione.

## id

**Bahasa Indonesia — bagikan lebih sedikit informasi**

- **Laporan terbuka:** perluas **Bagikan status saja** di bawah hasil yang telah selesai. Periksa dua bidang JSON. Pilih **Salin JSON khusus status** atau **Unduh JSON khusus status** (`netscope-status.json`). Jika tindakan tidak tersedia, pilih dan salin teks yang ditampilkan. Periksa berkas unduhan sebelum membagikannya. Diagnosis tidak dijalankan ulang dan laporan tidak dikirim otomatis. Mengubah alamat di kolom isian tidak mengubah hasil sebelumnya. Jika tersedia **Format ringkasan**, **JSON (EN)** adalah pilihan awal. Pilih **Teks**, lalu **Salin teks status** atau **Unduh teks status** (`netscope-status.txt`). Kedua baris mengikuti bahasa antarmuka; mengganti bahasa tidak menjalankan diagnosis. Pemeriksaan baru atau penghapusan hasil mengembalikan format ke JSON. Jika tidak ada pemilih, gunakan pratinjau JSON.
- **JSON tersimpan:** lihat bantuan versi terpasang dan [perintah umum](#commands). Pilih satu berkas lokal biasa berisi objek JSON UTF-8 berukuran paling besar 1 MiB. Jangan pilih URL, folder jaringan, tautan simbolis, atau drive jarak jauh. Perintah menampilkan ringkasan tanpa mengubah sumber atau membuat berkas baru. Berkas yang tidak dapat dibaca atau tidak valid menghasilkan pesan kesalahan umum.
- **JSON atau teks:** jika skrip mengharapkan JSON, jangan gunakan `--locale` agar dua bidang asli dan peringatan tetap dalam bahasa Inggris. Jika `report-status --help` mencantumkan `id`, `python -m netscope report-status "REPORT.json" --locale id` menampilkan dua baris berbahasa Indonesia. Kode status kanonis tidak berubah; seluruh laporan tidak diterjemahkan. Pada versi lama, abaikan opsi yang belum didukung.
- **JSON khusus status yang diterima:** jika status tercatat sudah cukup, simpan hanya berkas lokal `netscope-status.json` yang diterima. Jika bantuan versi terpasang mencantumkan kedua opsi, jalankan `python -m netscope report-status "netscope-status.json" --locale id --utf8`. Laporan lengkap asli dan diagnosis baru tidak diperlukan. Teks dan PDF untuk dibaca, bukan sebagai masukan JSON. Lihat [panduan penerima berkas](#read-a-received-status-only-json).
- **Sebelum mengirim:** hanya status tercatat dan peringatan yang disertakan, tanpa alamat atau rincian lain. Ini bukan laporan lengkap yang dianonimkan, bukti konektivitas saat ini, atau penilaian keamanan. Simpan laporan asli secara pribadi; periksa tangkapan layar, riwayat terminal, dan laporan lengkap secara terpisah. Bantuan CLI, pesan kesalahan penggunaan, dan kode yang diekspor tetap berbahasa Inggris.

Panel hanya muncul untuk hasil yang selesai, bukan saat menunggu, terjadi kesalahan, atau setelah hasil dihapus. Jika panel atau `report-status` tidak tersedia, bagikan hanya status yang terlihat, bukan laporan lengkap. `diagnose --status-only` berbeda: perintah itu menjalankan diagnosis dan membatasi penyajian hasil.

## az

**Azərbaycanca — daha az məlumat paylaşın**

- **Açıq hesabat:** tamamlanmış nəticənin altında **Yalnız vəziyyəti paylaş** bölməsini açın. JSON-un iki sahəsini yoxlayın. **Yalnız vəziyyət JSON-unu kopyala** və ya **Yalnız vəziyyət JSON-unu endir** seçin (`netscope-status.json`). Əməl mümkün deyilsə, göstərilən mətni seçin və kopyalayın. Endirilmiş faylı paylaşmazdan əvvəl yoxlayın. Diaqnostika təkrarlanmır, hesabat avtomatik göndərilmir. Ünvan sahəsini dəyişmək əvvəlki nəticəni dəyişdirmir. **Xülasə formatı** varsa, **JSON (EN)** ilkin seçimdir. **Mətn**, sonra **Vəziyyət mətnini kopyala** və ya **Vəziyyət mətnini endir** seçin (`netscope-status.txt`). İki sətir interfeys dilindədir; dilin dəyişməsi diaqnostika başlatmır. Yeni yoxlama və ya nəticəni təmizləmək formatı JSON-a qaytarır. Seçim yoxdursa, JSON önizləməsindən istifadə edin.
- **Saxlanmış JSON:** quraşdırılmış versiyanın köməyinə və [ümumi əmrlərə](#commands) baxın. Ölçüsü ən çox 1 MiB olan UTF-8 JSON obyekti saxlayan adi yerli faylı seçin. URL, şəbəkə qovluğu, simvolik keçid və ya uzaq disk seçməyin. Əmr xülasəni göstərir, ilkin faylı dəyişdirmir və yeni fayl yaratmır. Oxunmayan və ya etibarsız fayl üçün ümumi xəta göstərilir.
- **JSON və ya mətn:** skript JSON gözləyirsə, iki ilkin sahəni və sabit ingiliscə xəbərdarlığı saxlamaq üçün `--locale` seçimini göstərməyin. `report-status --help` `az` seçimini göstərirsə, `python -m netscope report-status "REPORT.json" --locale az` iki sətir azərbaycanca mətn göstərir. Kanonik vəziyyət kodu dəyişmir; bu, bütün hesabatın tərcüməsi deyil. Köhnə versiyada dəstəklənməyən seçimdən istifadə etməyin.
- **Yalnız vəziyyəti ehtiva edən qəbul edilmiş JSON:** qeydə alınmış vəziyyət kifayətdirsə, yalnız qəbul etdiyiniz yerli `netscope-status.json` faylını saxlayın. Quraşdırılmış versiyanın köməyində hər iki seçim göstərilirsə, `python -m netscope report-status "netscope-status.json" --locale az --utf8` əmrini icra edin. İlkin tam hesabat və ya yeni diaqnostika lazım deyil. Mətn və PDF oxumaq üçündür, JSON girişi deyil. [Faylı qəbul edən şəxs üçün təlimata](#read-a-received-status-only-json) baxın.
- **Göndərməzdən əvvəl:** yalnız qeydə alınmış vəziyyət və xəbərdarlıq daxil edilir; ünvanlar və başqa təfərrüatlar yoxdur. Bu, anonimləşdirilmiş tam hesabat, cari bağlantının sübutu və ya təhlükəsizlik qiymətləndirməsi deyil. İlkin hesabatı məxfi saxlayın; ekran görüntülərini, terminal tarixçəsini və tam hesabatı ayrıca nəzərdən keçirin. CLI köməyi, istifadə xətaları və ixrac olunan kodlar ingiliscə qalır.

Bölmə yalnız tamamlanmış nəticədə görünür; gözləmə, xəta və təmizləmə zamanı görünmür. Bölmə və ya `report-status` yoxdursa, tam hesabatı deyil, yalnız görünən vəziyyəti paylaşın. `diagnose --status-only` fərqlidir: bir diaqnostika apararaq nəticənin təqdimatını məhdudlaşdırır.

## zh

**简体中文 — 只分享必要的信息**

- **已打开的报告：** 在已完成的结果下展开 **仅分享状态**，查看两个字段的预览。选择 **复制仅状态 JSON** 或 **下载仅状态 JSON**（文件名 `netscope-status.json`）。如浏览器无法复制或下载，可手动选择并复制预览中的文字。分享前查看下载的文件。这些操作只使用已经完成的结果；不会再次诊断或发送报告。修改地址栏不会更改该结果。如果存在 **摘要格式** 选项，**JSON (EN)** 为默认值；选择 **文本** 可显示界面语言的两行状态，再选择 **复制状态文本** 或 **下载状态文本**（文件名 `netscope-status.txt`）。切换语言不启动诊断；新检查开始或清除结果时格式重置为 JSON。旧版本没有格式选择时，使用原来的 JSON 预览。
- **已保存的 JSON：** 查看安装版本的帮助和 [共同命令](#commands)，选择一个普通本地 UTF-8 JSON 对象文件，大小不超过 1 MiB。不要选择 URL、网络共享、符号链接或远程挂载。命令只读取并显示摘要，不修改原报告或创建另一文件。不可读或无效的文件会得到通用错误。
- **JSON 或文本：** 如果脚本需要 JSON，省略 `--locale`，以保留原始两个字段和固定英语提示。如果 `report-status --help` 先列出 `zh`，`python -m netscope report-status "REPORT.json" --locale zh` 会显示两行简体中文，规范状态代码不变；这不是整份报告的翻译。旧版本中请省略不支持的选项。诊断说明仍仅支持塔吉克语、俄语、英语，其他界面语言明确回退英语。
- **收到仅状态 JSON：** 如果记录的状态已足够，只需保留收到的本地 `netscope-status.json` 文件。如果已安装版本的帮助列出这两个选项，请运行 `python -m netscope report-status "netscope-status.json" --locale zh --utf8`。无需原始完整报告或重新诊断。文本和 PDF 供阅读，不是 JSON 输入。参见[接收者指南](#read-a-received-status-only-json)。
- **发送之前：** 仅包含记录的状态和提示，不含地址或其他报告细节。这不是匿名化的完整报告、当前连接状态的证明或安全评估。妥善保存原报告，并单独检查截图、终端历史记录和完整报告。CLI 帮助、用法错误和导出的代码仍为英语；明确指定支持的语言时，通用读取错误也会本地化。

面板仅在成功获得已完成结果时出现，不会出现在等待、错误或清空之后。如果旧版本没有该面板或 `report-status`，只分享已显示的状态文字，不默认分享完整报告。`diagnose --status-only` 则不同：它会执行一次诊断并限制结果的呈现。简体中文在语言选择器中为 `简体中文`，本地 CLI 代码为 `zh`；中文文本使用语义标签 `zh-Hans`，JSON 仍为英语。

## hi

**हिन्दी — केवल आवश्यक जानकारी साझा करें**

- **खुली रिपोर्ट:** पूरा परिणाम मिलने पर **केवल स्थिति साझा करें** खोलें। दो फ़ील्ड का पूर्वावलोकन देखें। **केवल स्थिति वाला JSON कॉपी करें** या **केवल स्थिति वाला JSON डाउनलोड करें** चुनें (फ़ाइल `netscope-status.json`)। यदि ब्राउज़र कॉपी/डाउनलोड नहीं कर सकता, तो दिख रहे पाठ को चुनकर कॉपी करें। साझा करने से पहले फ़ाइल देखें। इससे निदान फिर नहीं चलता और रिपोर्ट भेजी नहीं जाती; पता बदलने से पूरा परिणाम नहीं बदलता। यदि **सारांश का प्रारूप** है, तो **JSON (EN)** डिफ़ॉल्ट है। **टेक्स्ट** चुनकर इंटरफ़ेस की भाषा में दो पंक्तियाँ तथा **स्थिति का टेक्स्ट कॉपी करें** या **स्थिति का टेक्स्ट डाउनलोड करें** उपयोग करें (फ़ाइल `netscope-status.txt`)। भाषा बदलने पर नया निदान नहीं चलता। नई जाँच या परिणाम मिटाने पर JSON वापस आता है। पुराने संस्करण में चयन न हो, तो मूल JSON पूर्वावलोकन उपयोग करें।
- **सहेजा गया JSON:** स्थापित संस्करण की सहायता और [साझा कमांड](#commands) देखें। अधिकतम 1 MiB का UTF-8 JSON ऑब्जेक्ट रखने वाली एक सामान्य स्थानीय फ़ाइल चुनें। URL, नेटवर्क शेयर, सांकेतिक लिंक या दूरस्थ माउंट न चुनें। कमांड सारांश दिखाता है; मूल फ़ाइल नहीं बदलता, नई फ़ाइल नहीं लिखता। अमान्य या अपठनीय फ़ाइल पर सामान्य त्रुटि मिलती है।
- **JSON या टेक्स्ट:** स्क्रिप्ट JSON माँगती है तो `--locale` न दें, जिससे मूल दो फ़ील्ड और निश्चित अंग्रेज़ी सूचना रहें। यदि `report-status --help` में `hi` है, तो `python -m netscope report-status "REPORT.json" --locale hi` दो पंक्तियाँ हिन्दी में दिखाता है। मानक स्थिति कोड जस का तस रहता है; पूरी रिपोर्ट का अनुवाद नहीं होता। पुराने संस्करण में असमर्थित विकल्प न दें। निदान के स्पष्टीकरण ताजिक, रूसी और अंग्रेज़ी तक सीमित हैं; अन्य भाषाओं में स्पष्ट अंग्रेज़ी फ़ॉलबैक है।
- **प्राप्त केवल-स्थिति वाला JSON:** यदि दर्ज स्थिति पर्याप्त है, तो केवल प्राप्त स्थानीय `netscope-status.json` फ़ाइल रखें। यदि स्थापित संस्करण की सहायता में दोनों विकल्प हों, तो `python -m netscope report-status "netscope-status.json" --locale hi --utf8` चलाएँ। मूल पूरी रिपोर्ट या नया निदान आवश्यक नहीं है। टेक्स्ट और PDF पढ़ने के लिए हैं, JSON इनपुट के लिए नहीं। [फ़ाइल पाने वाले व्यक्ति की मार्गदर्शिका](#read-a-received-status-only-json) देखें।
- **भेजने से पहले:** केवल दर्ज स्थिति और सूचना शामिल हैं, पते या दूसरे विवरण नहीं। यह गुमनाम की हुई पूरी रिपोर्ट, अभी कनेक्टिविटी का प्रमाण या सुरक्षा आकलन नहीं है। मूल रिपोर्ट निजी रखें; स्क्रीनशॉट, टर्मिनल इतिहास और पूरी रिपोर्ट अलग से जाँचें। CLI सहायता, उपयोग त्रुटियाँ और निर्यात किए गए कोड अंग्रेज़ी में हैं; स्पष्ट रूप से समर्थित भाषा देने पर सामान्य फ़ाइल-पठन त्रुटि भी स्थानीयकृत होती है।

पैनल केवल पूर्ण सफल परिणाम में दिखता है, प्रतीक्षा, त्रुटि या साफ़ करने के बाद नहीं। पुराने संस्करण में पैनल या `report-status` न हो, तो पूरी रिपोर्ट के बजाय दिख रही स्थिति ही साझा करें। `diagnose --status-only` अलग है: वह एक निदान चलाकर प्रस्तुति सीमित करता है। भाषा चयनकर्ता में `हिन्दी` तथा CLI में `hi` है; JSON अंग्रेज़ी में रहता है।

## ja

**日本語 — 必要な情報だけを共有する**

- **開いているレポート：** 完了した結果の下にある **状態のみを共有** を展開し、2 フィールドのプレビューを確認します。**状態のみの JSON をコピー** または **状態のみの JSON をダウンロード**（ファイル名 `netscope-status.json`）を選択します。ブラウザーでコピー/ダウンロードできない場合はプレビューの文字を選択してコピーしてください。共有前にファイルを確認します。これらの操作で再診断やレポート送信は行われません。アドレス欄を編集しても完了した結果は変わりません。**概要の形式** がある場合は **JSON (EN)** が既定です。**テキスト** を選ぶと画面言語の 2 行を表示し、**状態テキストをコピー** または **状態テキストをダウンロード**（ファイル名 `netscope-status.txt`）が使えます。言語の変更で診断は行われません。新しい確認や結果の消去で JSON に戻ります。旧版に選択肢がなければ元の JSON プレビューを使用します。
- **保存した JSON：** インストール済みのヘルプと [共通コマンド](#commands) を確認し、1 MiB 以下の UTF-8 JSON オブジェクトを含む通常のローカルファイルを 1 つ選びます。URL、ネットワーク共有、シンボリックリンク、リモートマウントは選択しません。コマンドは概要を表示するだけで、元のレポートの変更や新規ファイルの作成はしません。無効または読み取れないファイルには一般的なエラーを返します。
- **JSON またはテキスト：** スクリプトが JSON を必要とする場合は `--locale` を省略し、元の 2 フィールドと固定の英語の注意を維持します。`report-status --help` に `ja` があれば、`python -m netscope report-status "REPORT.json" --locale ja` は日本語の 2 行を表示します。正規の状態コードは変わらず、完全なレポートを翻訳するものではありません。旧版では未対応のオプションを省略してください。診断の説明はタジク語、ロシア語、英語のみで、他の画面言語では明示的に英語に戻ります。
- **受け取った状態のみの JSON：** 記録済みの状態だけで十分なら、受け取ったローカルの `netscope-status.json` だけを保管します。インストール済みバージョンのヘルプに両方のオプションがあれば、`python -m netscope report-status "netscope-status.json" --locale ja --utf8` を実行してください。元の完全なレポートや新たな診断は不要です。テキストと PDF は閲覧用であり、JSON 入力ではありません。[受け取り側のガイド](#read-a-received-status-only-json) を参照してください。
- **送信する前に：** 記録された状態と注意事項だけが含まれ、アドレスや他のレポート詳細は含まれません。匿名化した完全レポート、現在の接続の証明、セキュリティ評価ではありません。元レポートは非公開で保管し、スクリーンショット、端末の履歴、完全なレポートは個別に確認してください。CLI のヘルプ、使用方法のエラー、出力コードは英語のままです。対応言語を明示した場合、一般的なファイル読み取りエラーもその言語になります。

パネルは正常に完了した結果だけに表示され、処理中、エラー、消去後には表示されません。旧版にパネルや `report-status` がなければ、完全なレポートではなく表示済みの状態だけを共有してください。`diagnose --status-only` は別機能で、診断を 1 回行って結果の表示範囲を限定します。言語選択は `日本語`、CLI のコードは `ja` です。JSON は英語のままです。

## Commands

Commands are shared by all 15 translations. Use `python3` or `py -3`
instead of `python` if that is your installed Python launcher.
The first help command does not read a report or start diagnostics.
When the installed help lists `report-status`, check its options next:

```bash
python -m netscope --help
python -m netscope report-status --help
```

### Try without a private report

The repository includes [status-only.example.json](../status-only.example.json),
a fictional two-field status-only summary. It contains the fixed status
`limited` and the canonical caveat, not an address or a measured result.
From the extracted or cloned source folder, try these existing offline
commands before selecting any private report:

```bash
python -m netscope report-status "status-only.example.json"
python -m netscope report-status "status-only.example.json" --locale en --utf8
```

The first command displays the same two-field JSON; if the installed help
lists `--locale` and `--utf8`, the second displays the fixed English status
text. Replace `en` with one of the 15 supported codes
below to try another language. No new diagnosis, request or report file is
created. The example is deliberately fictional: its `limited` value is
not evidence about your device, connection or any destination.

The existing [report.example.json](../report.example.json) is a different
synthetic example of general summary output; it has no recorded top-level
`status` field. Reading that file with `report-status` displays
`unavailable`, not a failed connectivity verdict. Keep the original
examples unchanged and use your own saved JSON report only when you are
ready to review its recorded status.

### Read a received status-only JSON

A recipient can use a received **status-only JSON** file without asking
for the original full report. Review that the file is the intended local
`netscope-status.json` containing just the recorded status and fixed
caveat. If it is in another folder, use its quoted local path from the
chosen source directory.

```bash
python -m netscope report-status "netscope-status.json"
python -m netscope report-status "netscope-status.json" --locale en --utf8
```

The first command returns the same canonical two-field summary. If the
installed help lists `--locale` and `--utf8`, the second displays that
recorded status in fixed English text. Replace `en` with the recipient's
supported locale below; no full report, network request or repeat diagnosis
is needed. It reads only the selected regular local JSON file and does not
modify it or write another file. Keep the recorded code and caveat together.

The two-line `netscope-status.txt` export and printed PDF are for human
reading, not JSON input. Renaming text or PDF to end in `.json` does not
convert its contents. If a fixed code is all you need, share or retain the
status-only JSON rather than requesting the complete report. This cannot
recover any fields that were left out, verify who produced the summary,
or establish current connectivity. A recorded `unavailable` value remains
`unavailable`; no new status is inferred.

### Use your own saved report

For machine-readable JSON, omit the locale. For human-readable text, use an
explicit supported locale if that option is listed; `--locale en` also
selects text, not JSON.

```bash
python -m netscope report-status "REPORT.json"
python -m netscope report-status "REPORT.json" --locale tg
```

Supported locale codes: `en`, `tg`, `ru`, `uz` (Latin script), `tr`,
`es`, `fr`, `de`, `pt`, `it`, `id`, `az` (Azerbaijani Latin),
`zh` (Simplified Chinese), `hi` (Hindi), `ja` (Japanese).
The translations are supplied here even when an older installed version
has fewer interface or CLI locales. The browser and CLI lists are separate; only their actually available options are supported by that installed revision. Check the actual installed selector
and help before selecting one. The report-status examples with a filename
read just the one selected local report. They do not perform a diagnostic,
make a request, write a report or modify the input. The existing regular
UTF-8 JSON-object input limit of 1 MiB applies to every selected file.
CLI help and usage errors stay English. Invalid locale or arguments return
exit `2`; unreadable, malformed or oversized input returns exit `1` with
one fixed generic read-error message, translated when an explicit supported
locale is supplied. No-locale output and the original English error are
unchanged; neither form prints the input path or report contents.

If a non-UTF-8 output encoding shows escaped characters, add
`--utf8` with an explicit supported locale (for example,
`python -m netscope report-status "REPORT.json" --locale tg --utf8`).
For a UTF-8-aware terminal or reader, this preserves the same text on stdout
and the generic read error on stderr as UTF-8 with LF line endings.
It cannot change the terminal font or decode settings. Without `--utf8`,
the original encoding/escape fallback remains in effect; the option does
not apply to canonical JSON or other commands. If an output stream cannot
accept the complete explicit UTF-8 text, exit `1` indicates a failure, with
a fixed generic message on stderr if available. The command does not retry.
Partial output may remain, so do not use it as a complete summary.

If you choose to save stdout in a file, use a distinct new destination,
for example from the local source directory:

```bash
python -m netscope report-status "REPORT.json" > "status-only.json"
```

The shell, not NetScope, opens the redirection destination before the
command reads the input. Never redirect stdout into the selected report
or a link to it: the original can be truncated before validation. A
separate new output file can also be empty or incomplete on failure;
check the exit code before sharing. The command itself remains read-only.

Replace `REPORT.json` with the one existing local report file you intend to
summarize. The two-field JSON below is synthetic; valid recorded statuses
are `healthy`, `limited`, and `problem`. All other or absent status values
produce `unavailable`, not a new diagnosis. A status-only summary does
not establish whether its source report is authentic, accurate or current.

```json
{
  "status": "limited",
  "note": "Status only; not a full diagnostic report or a security assessment."
}
```

The same synthetic saved status with `--locale tg` displays exactly two
human-readable lines:

```text
Ҳолат: limited (Қисман дастрас)
Ин танҳо ҳолат аст, на ҳисоботи пурраи ташхисӣ ва на арзёбии амниятӣ.
```

The code `limited` stays identical in both formats. Neither output
contains addresses, other report fields, timestamps or raw errors.
Text is for readers, not a JSON report file to supply to `report-status`.
Keep your original local JSON report if you need it again.
