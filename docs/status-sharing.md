# NetScope — share only a completed status

[English](#en) · [Тоҷикӣ](#tg) · [Русский](#ru) · [Oʻzbekcha](#uz) · [Türkçe](#tr) · [Español](#es) · [Français](#fr) · [Deutsch](#de) · [Português](#pt)

[Installation in nine languages](quick-start-languages.md) · [Main README](../README.md#share-only-what-is-needed) · [Platform evidence](platform-verification.md)

## en

**English — send less information**

- **Open report:** expand **Share status only** under a completed result.
  Review the two-field preview. Choose **Copy status-only JSON** or
  **Download status-only JSON** (suggested filename `netscope-status.json`).
  If the browser cannot copy or download, select and copy the displayed text.
  Check the downloaded file before sharing it. These actions use the
  completed result; they do not rerun diagnostics or send the report.
  Editing the address field does not change that result.
- **Already saved JSON:** check the installed help, then read one local
  report as shown in the [common commands](#commands). The file must be a
  regular UTF-8 JSON object, at most 1 MiB, on local storage. Do not select
  a URL, network share, symlink or remote mount. The command prints just
  the summary, without modifying the input or writing another file.
  An unreadable or invalid file gives a generic error.
- **Before sending:** only the recorded status and a fixed English
  caveat are included, not addresses or other report details. This is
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

- **Ҳисоботи кушода:** дар натиҷаи анҷомшуда бахши **Танҳо ҳолатро мубодила кунед**-ро кушоед. Ду майдони JSON-ро хонед. **Нусхабардории JSON-и танҳо ҳолат** ё **Боргирии JSON-и танҳо ҳолат**-ро интихоб кунед (`netscope-status.json`). Агар ин амалҳо дастрас набошанд, матни нишоншударо интихоб ва нусхабардорӣ кунед. Файли боргирифтаро пеш аз фиристодан санҷед. Ташхис аз нав оғоз намешавад ва ҳисобот худкор фиристода намешавад. Тағйири суроға дар майдон натиҷаи пешинаро иваз намекунад.
- **JSON-и захирашуда:** дастури версияи насбшударо санҷед ва аз [фармонҳои умумӣ](#commands) истифода баред. Танҳо файли оддии маҳаллии дорои объекти JSON бо UTF-8, то 1 MiB. URL, ҷузвдони шабакавӣ, пайванди рамзӣ ё диски дурдастро интихоб накунед. Фармон хулосаро чоп мекунад; файли аслиро тағйир намедиҳад ва файли нав намесозад. Барои файли хонданашаванда ё нодуруст хатои умумӣ нишон дода мешавад.
- **Пеш аз фиристодан:** танҳо рамзи ҳолати сабтшуда ва огоҳии собити англисӣ дохил мешаванд. Суроғаҳо ва ҷузъиёти дигар нестанд. Ин ҳисоботи пурраи беномшуда, тасдиқи пайвасти ҳозира ё арзёбии амниятӣ нест. Аслиро махфӣ нигоҳ доред; аксҳои экран, таърихи терминал ва ҳисоботи пурраро ҷудогона аз назар гузаронед. Дастури CLI ва рамзҳои содиршаванда англисӣ мемонанд.

Бахш танҳо баъди анҷоми ташхис намоён аст, на ҳангоми интизорӣ, хато ё пас аз поккунӣ. Агар дар версияи кӯҳна `report-status` ё ин бахш набошад, танҳо ҳолати намоёнро нависед, на ҳисоботи пурраро. `diagnose --status-only` ташхисро як бор иҷро мекунад ва танҳо шакли пешниҳоди натиҷаро маҳдуд мекунад.

## ru

**Русский — передавайте меньше данных**

- **Открытый отчёт:** раскройте **Поделиться только статусом** под завершённым результатом. Проверьте два поля JSON. Выберите **Копировать JSON только со статусом** или **Скачать JSON только со статусом** (`netscope-status.json`). Если действие недоступно, выделите и скопируйте показанный текст. Проверьте скачанный файл перед отправкой. Диагностика не повторяется, отчёт автоматически не отправляется. Изменение адреса в поле не меняет уже полученный результат.
- **Сохранённый JSON:** проверьте справку установленной версии и используйте [общие команды](#commands). Выберите обычный локальный файл с объектом JSON в UTF-8 размером не более 1 MiB. Не выбирайте URL, сетевую папку, символическую ссылку или удалённый диск. Команда выводит сводку, не меняет исходный файл и не создаёт новый. Нечитаемый или неверный файл вызывает общее сообщение об ошибке.
- **Перед отправкой:** передаются только записанный статус и фиксированное предупреждение на английском, без адресов и иных деталей. Это не обезличенный полный отчёт, не подтверждение текущего подключения и не оценка безопасности. Храните оригинал у себя; снимки экрана, историю терминала и полный отчёт проверяйте отдельно. Справка CLI и экспортируемые коды остаются на английском.

Раздел доступен только для завершённого результата, не во время ожидания, ошибки или после очистки. Если в старой версии нет этого раздела или `report-status`, передайте только видимый статус, а не полный отчёт. `diagnose --status-only` выполняет одну диагностику и ограничивает представление результата.

## uz

**Oʻzbekcha — kamroq maʼlumot ulashing**

- **Ochiq hisobot:** yakunlangan natijada **Faqat holatni ulashish** boʻlimini oching. JSON ning ikki maydonini tekshiring. **Faqat holat JSON faylini nusxalash** yoki **Faqat holat JSON faylini yuklab olish** ni tanlang (`netscope-status.json`). Amal ishlamasa, koʻrsatilgan matnni belgilab nusxalang. Yuklangan faylni yuborishdan oldin tekshiring. Diagnostika qayta ishlamaydi, hisobot avtomatik yuborilmaydi. Maydondagi manzilni oʻzgartirish oldingi natijani oʻzgartirmaydi.
- **Saqlangan JSON:** oʻrnatilgan versiya yordamini tekshirib, [umumiy buyruqlardan](#commands) foydalaning. Mahalliy saqlashdagi odatiy UTF-8 JSON obyekt fayli, koʻpi bilan 1 MiB boʻlishi kerak. URL, tarmoq papkasi, ramziy havola yoki masofaviy diskni tanlamang. Buyruq xulosani chiqaradi, asl faylni oʻzgartirmaydi va yangisini yaratmaydi. Oʻqib boʻlmaydigan yoki yaroqsiz faylda umumiy xato chiqadi.
- **Yuborishdan oldin:** faqat qayd etilgan holat va ingliz tilidagi oʻzgarmas izoh, manzillar va boshqa tafsilotlarsiz. Bu anonimlashtirilgan toʻliq hisobot, joriy ulanish tasdigʻi yoki xavfsizlik bahosi emas. Asl nusxani maxfiy saqlang; skrinshotlar, terminal tarixi va toʻliq hisobotni alohida tekshiring. CLI yordami va eksport kodlari ingliz tilida qoladi.

Boʻlim faqat yakunlangan natijada koʻrinadi, kutishda, xatoda yoki tozalashdan keyin emas. Eski versiyada bu boʻlim yoki `report-status` boʻlmasa, toʻliq hisobotni emas, faqat koʻrinayotgan holatni ulashing. `diagnose --status-only` diagnostikani bir marta bajaradi, natija taqdimotini cheklaydi.

## tr

**Türkçe — daha az bilgi paylaşın**

- **Açık rapor:** tamamlanan sonucun altında **Yalnızca durumu paylaş** bölümünü açın. İki JSON alanını inceleyin. **Yalnızca durum JSON’unu kopyala** veya **Yalnızca durum JSON’unu indir** seçeneğini kullanın (`netscope-status.json`). İşlem kullanılamıyorsa gösterilen metni seçip kopyalayın. İndirilen dosyayı paylaşmadan önce kontrol edin. Tanılama tekrarlanmaz, rapor otomatik gönderilmez. Adres alanını düzenlemek önceki sonucu değiştirmez.
- **Kaydedilmiş JSON:** kurulu sürümün yardımını kontrol edip [ortak komutları](#commands) kullanın. Yerel depolamada en fazla 1 MiB boyutunda, UTF-8 JSON nesnesi içeren normal bir dosya seçin. URL, ağ paylaşımı, sembolik bağlantı veya uzak disk seçmeyin. Komut özeti yazdırır, kaynak dosyayı değiştirmez ve yeni dosya oluşturmaz. Okunamayan veya geçersiz dosya genel hata verir.
- **Göndermeden önce:** yalnızca kaydedilen durum ve sabit İngilizce açıklama bulunur; adresler veya başka ayrıntılar yoktur. Bu, anonimleştirilmiş tam rapor, güncel bağlantının doğrulanması veya güvenlik değerlendirmesi değildir. Asıl raporu özel tutun; ekran görüntülerini, terminal geçmişini ve tam raporu ayrıca inceleyin. CLI yardımı ve dışa aktarılan kodlar İngilizce kalır.

Bölüm yalnızca tamamlanmış sonuçta görünür; bekleme, hata veya temizleme sonrasında görünmez. Eski sürümde bölüm veya `report-status` yoksa tam rapor yerine görünen durumu paylaşın. `diagnose --status-only` bir tanılama çalıştırır, sonucu sunma biçimini sınırlar.

## es

**Español — comparte menos información**

- **Informe abierto:** despliega **Compartir solo el estado** debajo del resultado completado. Revisa los dos campos JSON. Elige **Copiar JSON de solo estado** o **Descargar JSON de solo estado** (`netscope-status.json`). Si la acción no está disponible, selecciona y copia el texto mostrado. Revisa el archivo descargado antes de compartirlo. No se repite el diagnóstico ni se envía automáticamente el informe. Editar el campo de dirección no cambia el resultado anterior.
- **JSON guardado:** consulta la ayuda de la versión instalada y usa los [comandos comunes](#commands). Elige un archivo normal local con un objeto JSON en UTF-8 y de hasta 1 MiB. No elijas una URL, recurso de red, enlace simbólico o unidad remota. El comando imprime el resumen sin modificar ni crear archivos. Un archivo ilegible o inválido genera un error genérico.
- **Antes de enviar:** solo se incluye el estado registrado y una advertencia fija en inglés, sin direcciones ni otros detalles. No es un informe completo anonimizado, una prueba de conectividad actual ni una evaluación de seguridad. Conserva el original en privado; revisa por separado las capturas, el historial de la terminal y el informe completo. La ayuda de la CLI y los códigos exportados siguen en inglés.

El panel solo aparece tras completar el resultado, no durante la espera, ante un error o después de borrar. Si falta en una versión anterior o no existe `report-status`, comparte el estado visible en lugar del informe completo. `diagnose --status-only` ejecuta un diagnóstico y limita la presentación del resultado.

## fr

**Français — partagez moins d'informations**

- **Rapport ouvert :** dépliez **Partager uniquement le statut** sous le résultat terminé. Vérifiez les deux champs JSON. Choisissez **Copier le JSON du statut seul** ou **Télécharger le JSON du statut seul** (`netscope-status.json`). Si l'action n'est pas disponible, sélectionnez et copiez le texte affiché. Vérifiez le fichier téléchargé avant de le partager. Le diagnostic n'est pas relancé et le rapport n'est pas envoyé automatiquement. Modifier le champ d'adresse ne change pas le résultat précédent.
- **JSON enregistré :** consultez l'aide de la version installée et utilisez les [commandes communes](#commands). Choisissez un fichier ordinaire local contenant un objet JSON en UTF-8 de 1 MiB maximum. Ne choisissez ni URL, ni partage réseau, ni lien symbolique, ni disque distant. La commande affiche le résumé, sans modifier le fichier source ni en créer un autre. Un fichier illisible ou invalide produit une erreur générique.
- **Avant l'envoi :** seuls le statut enregistré et un avertissement fixe en anglais sont inclus, sans adresse ni autre détail. Ce n'est ni un rapport complet anonymisé, ni une preuve de connexion actuelle, ni une évaluation de sécurité. Gardez l'original privé ; vérifiez séparément les captures d'écran, l'historique du terminal et le rapport complet. L'aide CLI et les codes exportés restent en anglais.

Le panneau apparaît uniquement pour un résultat terminé, pas pendant l'attente, en cas d'erreur ou après effacement. Si cette ancienne version n'a pas ce panneau ni `report-status`, partagez le statut visible plutôt que le rapport complet. `diagnose --status-only` lance un diagnostic et limite la présentation du résultat.

## de

**Deutsch — weniger Informationen weitergeben**

- **Geöffneter Bericht:** öffnen Sie **Nur den Status teilen** unter dem abgeschlossenen Ergebnis. Prüfen Sie die zwei JSON-Felder. Wählen Sie **Nur-Status-JSON kopieren** oder **Nur-Status-JSON herunterladen** (`netscope-status.json`). Falls die Aktion nicht verfügbar ist, markieren und kopieren Sie den angezeigten Text. Prüfen Sie die heruntergeladene Datei vor der Weitergabe. Die Diagnose wird nicht wiederholt, der Bericht nicht automatisch versendet. Änderungen im Adressfeld verändern das frühere Ergebnis nicht.
- **Gespeichertes JSON:** prüfen Sie die Hilfe der installierten Version und verwenden Sie die [gemeinsamen Befehle](#commands). Wählen Sie eine gewöhnliche lokale Datei mit einem UTF-8-JSON-Objekt von höchstens 1 MiB. Verwenden Sie keine URL, Netzwerkfreigabe, symbolische Verknüpfung oder Remote-Laufwerke. Der Befehl gibt die Zusammenfassung aus, ändert die Quelldatei nicht und erstellt keine neue. Eine unlesbare oder ungültige Datei löst eine allgemeine Fehlermeldung aus.
- **Vor dem Senden:** enthalten sind nur der gespeicherte Status und ein fester englischsprachiger Hinweis, keine Adressen oder weiteren Details. Dies ist weder ein anonymisierter vollständiger Bericht noch ein Nachweis aktueller Konnektivität oder eine Sicherheitsbewertung. Bewahren Sie das Original privat auf; prüfen Sie Screenshots, Terminalverlauf und vollständige Berichte gesondert. CLI-Hilfe und exportierte Codes bleiben englischsprachig.

Der Bereich erscheint nur bei einem abgeschlossenen Ergebnis, nicht während der Wartezeit, bei Fehlern oder nach dem Löschen. Fehlt in einer älteren Version der Bereich oder `report-status`, teilen Sie nur den sichtbaren Status statt des vollständigen Berichts. `diagnose --status-only` führt eine Diagnose aus und beschränkt die Ergebnisdarstellung.

## pt

**Português — compartilhe menos informações**

- **Relatório aberto:** expanda **Compartilhar apenas o estado** abaixo do resultado concluído. Revise os dois campos JSON. Escolha **Copiar JSON apenas com o estado** ou **Baixar JSON apenas com o estado** (`netscope-status.json`). Se a ação não estiver disponível, selecione e copie o texto exibido. Confira o arquivo baixado antes de compartilhar. O diagnóstico não é repetido e o relatório não é enviado automaticamente. Editar o campo de endereço não altera o resultado anterior.
- **JSON salvo:** consulte a ajuda da versão instalada e use os [comandos comuns](#commands). Escolha um arquivo normal local que contenha um objeto JSON em UTF-8 de até 1 MiB. Não escolha URL, compartilhamento de rede, link simbólico ou unidade remota. O comando imprime o resumo sem alterar o arquivo original nem criar um novo. Arquivo ilegível ou inválido gera um erro genérico.
- **Antes de enviar:** são incluídos apenas o estado registrado e uma ressalva fixa em inglês, sem endereços ou outros detalhes. Não é um relatório completo anonimizado, comprovação da conectividade atual ou avaliação de segurança. Mantenha o original privado; revise separadamente capturas de tela, histórico do terminal e relatório completo. A ajuda CLI e os códigos exportados continuam em inglês.

O painel aparece apenas para resultados concluídos, não durante a espera, em caso de erro ou após limpar. Se a versão antiga não tiver o painel ou `report-status`, compartilhe somente o estado visível, não o relatório completo. `diagnose --status-only` executa um diagnóstico e limita a apresentação do resultado.

## Commands

Commands are shared by all nine translations. Use `python3` or `py -3`
instead of `python` if that is your installed Python launcher.
Only the second command reads a file; neither command starts a diagnosis
in a revision with the `report-status` subcommand. Check that help
lists this command before using it.

```bash
python -m netscope --help
python -m netscope report-status "REPORT.json"
```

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
