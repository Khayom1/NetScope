# NetScope — quick start / оғози кор

[English](../INSTALL.txt) · [Тоҷикӣ](#tg) · [Русский](#ru) · [Oʻzbekcha](#uz) · [Türkçe](#tr) · [Español](#es) · [Français](#fr) · [Deutsch](#de) · [Português](#pt) · [Italiano](#it) · [Bahasa Indonesia](#id) · [Azərbaycanca](#az) · [简体中文](#zh) · [हिन्दी](#hi) · [日本語](#ja)

These are translations of the source installation and offline setup instructions.
The commands are the same in every language. Translating the guide does not add
languages to the application: smart diagnosis explanations currently support
Tajik, Russian and English (`tg`, `ru`, `en`). CLI help is in English; the web
interface language choices depend on the installed revision. See the
[main README](../README.md), [local test guide](../TESTING.md), and
[platform verification](platform-verification.md) for launcher examples and
actual tested versus unverified environments.
For completed-report sharing, see the [15-language status-sharing guide](status-sharing.md).
When saving status JSON, see [UTF-8 without BOM](platform-verification.md#keep-status-json-as-utf-8-without-bom) for the actual input-encoding compatibility check.
The same three diagnostic-prose languages remain available; other supported
interface locales use English explanations, with an explicit notice. Check
the installed language selector and `guide --help` before using a locale
that an older source revision might not yet include.

## tg

**Тоҷикӣ — оғози кор бо NetScope**

### 1. Омодагӣ

Python 3.10 ё навтар лозим аст. Барои нусхабардории репозиторий Git лозим
мешавад; барои кор бо барнома насби бастаҳои иловагӣ тавассути pip зарур нест.
Дар Android бо Termux фармони `pkg install python git`-ро иҷро кунед.

Агар манбаъро бо Git мегиред:

```bash
git clone https://github.com/Khayom1/NetScope.git
cd NetScope
```

Агар бойгонии манбаъро аллакай боргирӣ карда бошед, онро пурра кушоед.
Терминалро дар ҷузвдоне кушоед, ки дорои `netscope/` ва `README.md` аст.

### 2. Санҷиши насб бе муроҷиат ба сервери беруна

```bash
python --version
python -m netscope --version
python -m netscope --help
```

Агар дар Linux ё macOS фармони Python `python3` бошад, дар ҳамаи фармонҳо
онро ба ҷойи `python` истифода баред. Дар Windows метавонед `py -3`-ро
истифода баред. Фармони якум версияи Python, дуюм версияи NetScope ва сеюм
дастури истифодаи барномаро нишон медиҳад. Дар ин версия `python -m netscope`
бе параметр ҳам дастурро мекушояд; ташхиси шабака оғоз намешавад.

### 3. Интерфейси веби маҳаллӣ (ихтиёрӣ)

```bash
python -m netscope.web
```

Дар браузери **ҳамон дастгоҳ** http://127.0.0.1:8765/ ва
`http://127.0.0.1:8765/api/health`-ро кушоед. Саҳифаи аввал бояд интерфейси
NetScope-ро нишон диҳад, дуюм бошад `"ok": true` ва версияи барномаро.
Агар санҷиши ҳолати сервер муваффақ бошад, вале саҳифа кушода нашавад,
санҷед, ки `netscope/static/index.html` аз бойгонӣ пурра бароварда шудааст.
Барои қатъи сервер дар терминал Ctrl+C-ро пахш кунед.

Барои ин санҷиши маҳаллӣ суроғаи сервери берунаро ворид накунед ва тугмаи
ташхисро назанед. Танҳо маконеро ташхис кунед, ки ба шумо тааллуқ дорад ё
барои санҷишаш иҷозат гирифтаед. Пеш аз фиристодани ҳисобот онро аз назар
гузаронед: дар он суроғаҳо ва дигар маълумоти маҳаллӣ буда метавонанд.

**Забонҳо:** ин тарҷумаи роҳнамои насб аст. Шарҳҳои ташхис ҳоло бо забонҳои
тоҷикӣ, русӣ ва англисӣ дастрасанд (`tg`, `ru`, `en`); дастури терминал
бо забони англисӣ аст. Забонҳои интихобшавандаи интерфейси веб ба версияи
насбшуда вобастаанд.


## ru

**Русский — быстрый старт NetScope**

### 1. Подготовка

Требуется Python 3.10 или новее. Git нужен только для клонирования
репозитория; устанавливать дополнительные пакеты через pip не нужно.
На Android с Termux выполните `pkg install python git`.

Для получения исходного кода через Git:

```bash
git clone https://github.com/Khayom1/NetScope.git
cd NetScope
```

Если архив с исходным кодом уже скачан, распакуйте его полностью.
Откройте терминал в папке, содержащей `netscope/` и `README.md`.

### 2. Проверка установки без обращения к удалённому серверу

```bash
python --version
python -m netscope --version
python -m netscope --help
```

Если в Linux или macOS Python запускается командой `python3`, замените
`python` на неё во всех командах. В Windows можно использовать `py -3`.
Первая команда показывает версию Python, вторая — версию NetScope,
третья — справку. В этой версии `python -m netscope` без аргументов тоже
показывает справку и не запускает сетевую диагностику.

### 3. Локальный веб-интерфейс (необязательно)

```bash
python -m netscope.web
```

В браузере **на том же устройстве** откройте http://127.0.0.1:8765/ и
http://127.0.0.1:8765/api/health. Первая страница должна показать интерфейс
NetScope, вторая — `"ok": true` и версию программы. Если служебная
проверка проходит, но интерфейс не открывается, убедитесь, что при
распаковке сохранился файл `netscope/static/index.html`. Для остановки
сервера нажмите Ctrl+C в терминале.

Для этой локальной проверки не вводите удалённый адрес и не запускайте
диагностику. Проверяйте только собственные системы или системы, на
проверку которых у вас есть разрешение. Перед передачей отчёта проверьте
его содержимое: в нём могут быть адреса и другая локальная информация.

**Языки:** это перевод инструкции по установке. Пояснения диагностики
сейчас доступны на таджикском, русском и английском (`tg`, `ru`, `en`);
справка CLI — на английском. Языки веб-интерфейса зависят от установленной
версии.

## uz

**Oʻzbekcha — NetScope bilan ishlashni boshlash**

### 1. Tayyorgarlik

Python 3.10 yoki undan yangi versiyasi kerak. Git faqat repozitoriyni
klonlash uchun zarur; pip orqali qoʻshimcha paket oʻrnatish shart emas.
Android qurilmasida Termux orqali `pkg install python git` buyrugʻini bajaring.

Manba kodini Git orqali olish uchun:

```bash
git clone https://github.com/Khayom1/NetScope.git
cd NetScope
```

Agar manba kodi arxivini yuklab olgan boʻlsangiz, uni toʻliq arxivdan
chiqaring. Terminalni `netscope/` va `README.md` joylashgan papkada oching.

### 2. Masofaviy serverga ulanmasdan oʻrnatishni tekshirish

```bash
python --version
python -m netscope --version
python -m netscope --help
```

Linux yoki macOS tizimida Python `python3` buyrugʻi bilan ishga tushsa,
barcha buyruqlarda `python` oʻrniga uni yozing. Windows tizimida `py -3`
dan foydalanish mumkin. Birinchi buyruq Python versiyasini, ikkinchisi
NetScope versiyasini, uchinchisi foydalanish boʻyicha yordamni koʻrsatadi.
Ushbu versiyada `python -m netscope` argumentsiz ishlatilsa ham yordam
chiqadi, tarmoq diagnostikasi boshlanmaydi.

### 3. Mahalliy veb-interfeys (ixtiyoriy)

```bash
python -m netscope.web
```

**Xuddi shu qurilmadagi** brauzerda http://127.0.0.1:8765/ va
http://127.0.0.1:8765/api/health manzillarini oching. Birinchi sahifada
NetScope interfeysi, ikkinchisida `"ok": true` va dastur versiyasi
koʻrinishi kerak. Server holati tekshiruvi muvaffaqiyatli boʻlsa-yu,
interfeys ochilmasa, arxivdan `netscope/static/index.html` fayli ham
chiqarilganini tekshiring. Serverni toʻxtatish uchun terminalda Ctrl+C
tugmalarini bosing.

Mahalliy tekshiruvda masofaviy manzil kiritmang va diagnostikani
boshlamang. Faqat oʻzingizga tegishli yoki tekshirishga ruxsat berilgan
tizimlarni tekshiring. Hisobotni yuborishdan oldin uni koʻrib chiqing:
unda manzillar va boshqa mahalliy maʼlumotlar boʻlishi mumkin.

**Tillar:** bu oʻrnatish qoʻllanmasining tarjimasi. Diagnostika izohlari
hozir tojik, rus va ingliz tillarida (`tg`, `ru`, `en`); CLI yordami
ingliz tilida. Veb-interfeys tillari oʻrnatilgan versiyaga bogʻliq.

## tr

**Türkçe — NetScope hızlı başlangıç**

### 1. Hazırlık

Python 3.10 veya daha yeni bir sürüm gerekir. Git yalnızca depoyu
klonlamak için gereklidir; pip ile ek paket kurmanız gerekmez. Android'de
Termux kullanıyorsanız `pkg install python git` komutunu çalıştırın.

Kaynak kodunu Git ile almak için:

```bash
git clone https://github.com/Khayom1/NetScope.git
cd NetScope
```

Kaynak arşivini önceden indirdiyseniz tamamını çıkarın. Terminali
`netscope/` ve `README.md` içeren klasörde açın.

### 2. Uzak sunucuya bağlanmadan kurulumu doğrulama

```bash
python --version
python -m netscope --version
python -m netscope --help
```

Linux veya macOS'ta Python `python3` komutuyla çalışıyorsa tüm komutlarda
`python` yerine onu kullanın. Windows'ta `py -3` kullanabilirsiniz.
İlk komut Python sürümünü, ikincisi NetScope sürümünü, üçüncüsü yardımı
gösterir. Bu sürümde `python -m netscope` parametre olmadan
çalıştırıldığında da yalnızca yardım gösterir; ağ tanılaması başlatmaz.

### 3. Yerel web arayüzü (isteğe bağlı)

```bash
python -m netscope.web
```

**Aynı cihazdaki** tarayıcıda http://127.0.0.1:8765/ ve
http://127.0.0.1:8765/api/health adreslerini açın. İlk sayfa NetScope
arayüzünü, ikincisi `"ok": true` ve program sürümünü göstermelidir.
Sunucu durum denetimi başarılı olduğu hâlde arayüz açılmıyorsa
`netscope/static/index.html` dosyasının arşivden çıkarıldığını doğrulayın.
Sunucuyu durdurmak için terminalde Ctrl+C tuşlarına basın.

Bu yerel denetim için uzak bir adres girmeyin ve tanılama başlatmayın.
Yalnızca size ait veya inceleme izniniz olan sistemleri test edin.
Raporu paylaşmadan önce inceleyin; adresler ve başka yerel bilgiler
içerebilir.

**Diller:** bu metin kurulum kılavuzunun çevirisidir. Tanılama açıklamaları
şu anda Tacikçe, Rusça ve İngilizce (`tg`, `ru`, `en`); CLI yardımı
İngilizcedir. Web arayüzünün dil seçenekleri kurulu sürüme bağlıdır.

## es

**Español — inicio rápido de NetScope**

### 1. Preparación

Necesitas Python 3.10 o una versión posterior. Git solo es necesario para
clonar el repositorio; no hace falta instalar paquetes adicionales con pip.
En Android con Termux, ejecuta `pkg install python git`.

Para obtener el código fuente con Git:

```bash
git clone https://github.com/Khayom1/NetScope.git
cd NetScope
```

Si ya descargaste el archivo de código fuente, extráelo por completo.
Abre una terminal en la carpeta que contiene `netscope/` y `README.md`.

### 2. Comprueba la instalación sin contactar con un servidor remoto

```bash
python --version
python -m netscope --version
python -m netscope --help
```

Si Python se ejecuta como `python3` en Linux o macOS, úsalo en lugar de
`python` en todos los comandos. En Windows puedes usar `py -3`.
El primer comando muestra la versión de Python, el segundo la de NetScope
y el tercero la ayuda. En esta versión, `python -m netscope` sin
argumentos también muestra la ayuda sin iniciar un diagnóstico de red.

### 3. Interfaz web local (opcional)

```bash
python -m netscope.web
```

En el navegador **del mismo dispositivo**, abre http://127.0.0.1:8765/ y
http://127.0.0.1:8765/api/health. La primera página debe mostrar la
interfaz de NetScope y la segunda, `"ok": true` y la versión del programa.
Si la comprobación del estado del servidor funciona pero no aparece la
interfaz, verifica que se haya extraído `netscope/static/index.html`.
Para detener el servidor, pulsa Ctrl+C en la terminal.

No introduzcas una dirección remota ni inicies un diagnóstico durante
esta comprobación local. Examina únicamente sistemas de tu propiedad o
para los que tengas permiso. Revisa el informe antes de compartirlo:
puede contener direcciones y otros datos locales.

**Idiomas:** esta es una traducción de la guía de instalación. Las
explicaciones del diagnóstico están disponibles actualmente en tayiko,
ruso e inglés (`tg`, `ru`, `en`); la ayuda de la CLI está en inglés.
Las opciones de idioma de la interfaz web dependen de la versión instalada.

## fr

**Français — démarrage rapide de NetScope**

### 1. Préparation

Python 3.10 ou une version plus récente est nécessaire. Git est requis
uniquement pour cloner le dépôt ; aucun paquet supplémentaire n'est à
installer avec pip. Sur Android avec Termux, exécutez
`pkg install python git`.

Pour récupérer le code source avec Git :

```bash
git clone https://github.com/Khayom1/NetScope.git
cd NetScope
```

Si vous avez déjà téléchargé l'archive du code source, extrayez-la en
entier. Ouvrez un terminal dans le dossier contenant `netscope/` et
`README.md`.

### 2. Vérifier l'installation sans contacter de serveur distant

```bash
python --version
python -m netscope --version
python -m netscope --help
```

Si Python se lance avec `python3` sous Linux ou macOS, remplacez
`python` par cette commande partout. Sous Windows, vous pouvez utiliser
`py -3`. La première commande affiche la version de Python, la deuxième
celle de NetScope et la troisième l'aide. Dans cette version,
`python -m netscope` sans argument affiche également l'aide sans lancer
de diagnostic réseau.

### 3. Interface web locale (facultatif)

```bash
python -m netscope.web
```

Dans le navigateur **du même appareil**, ouvrez http://127.0.0.1:8765/
et http://127.0.0.1:8765/api/health. La première page doit afficher
l'interface de NetScope, la seconde `"ok": true` et la version du
programme. Si la vérification de l'état du serveur réussit, mais que
l'interface ne s'affiche pas, vérifiez que `netscope/static/index.html`
a bien été extrait. Pour arrêter le serveur, appuyez sur Ctrl+C dans le
terminal.

Lors de cette vérification locale, ne saisissez aucune adresse distante
et ne lancez pas de diagnostic. Testez uniquement des systèmes qui vous
appartiennent ou pour lesquels vous avez reçu une autorisation. Vérifiez
le contenu du rapport avant de le partager : il peut contenir des adresses
et d'autres informations locales.

**Langues :** cette page traduit le guide d'installation. Les explications
de diagnostic sont actuellement disponibles en tadjik, russe et anglais
(`tg`, `ru`, `en`) ; l'aide de la CLI est en anglais. Les langues
proposées par l'interface web dépendent de la version installée.

## de

**Deutsch — NetScope-Schnelleinstieg**

### 1. Vorbereitung

Python 3.10 oder neuer ist erforderlich. Git wird nur zum Klonen des
Repositorys benötigt; zusätzliche Pakete müssen nicht mit pip installiert
werden. Unter Android mit Termux führen Sie `pkg install python git` aus.

So laden Sie den Quellcode mit Git herunter:

```bash
git clone https://github.com/Khayom1/NetScope.git
cd NetScope
```

Wenn Sie das Quellcodearchiv bereits heruntergeladen haben, entpacken
Sie es vollständig. Öffnen Sie ein Terminal in dem Ordner, der
`netscope/` und `README.md` enthält.

### 2. Installation ohne Zugriff auf einen entfernten Server prüfen

```bash
python --version
python -m netscope --version
python -m netscope --help
```

Wenn Python unter Linux oder macOS mit `python3` gestartet wird,
verwenden Sie diesen Befehl überall anstelle von `python`. Unter Windows
können Sie `py -3` verwenden. Der erste Befehl zeigt die Python-Version
an, der zweite die NetScope-Version und der dritte die Hilfe. In dieser
Version zeigt `python -m netscope` ohne Argumente ebenfalls nur die
Hilfe an und startet keine Netzwerkdiagnose.

### 3. Lokale Weboberfläche (optional)

```bash
python -m netscope.web
```

Öffnen Sie im Browser **auf demselben Gerät** http://127.0.0.1:8765/ und
http://127.0.0.1:8765/api/health. Die erste Seite soll die NetScope-Oberfläche
anzeigen, die zweite `"ok": true` und die Programmversion. Wenn die
Statusprüfung des Servers erfolgreich ist, die Oberfläche aber fehlt,
prüfen Sie, ob `netscope/static/index.html` entpackt wurde. Zum Beenden
des Servers drücken Sie im Terminal Ctrl+C.

Geben Sie für diese lokale Prüfung keine entfernte Adresse ein und
starten Sie keine Diagnose. Prüfen Sie nur eigene Systeme oder solche,
für die Sie eine Genehmigung haben. Lesen Sie den Bericht vor der
Weitergabe durch: Er kann Adressen und weitere lokale Informationen
enthalten.

**Sprachen:** Dies ist eine Übersetzung der Installationsanleitung.
Diagnoseerklärungen sind derzeit auf Tadschikisch, Russisch und Englisch
(`tg`, `ru`, `en`) verfügbar; die CLI-Hilfe ist auf Englisch.
Die Sprachauswahl der Weboberfläche hängt von der installierten Version ab.

## pt

**Português — início rápido do NetScope**

### 1. Preparação

É necessário ter o Python 3.10 ou uma versão mais recente. O Git só é
necessário para clonar o repositório; não é preciso instalar pacotes
adicionais via pip. No Android com Termux, execute
`pkg install python git`.

Para obter o código-fonte com o Git:

```bash
git clone https://github.com/Khayom1/NetScope.git
cd NetScope
```

Se você já baixou o arquivo compactado do código-fonte, extraia-o por
completo. Abra um terminal na pasta que contém `netscope/` e
`README.md`.

### 2. Verificar a instalação sem contatar um servidor remoto

```bash
python --version
python -m netscope --version
python -m netscope --help
```

Se o Python for executado como `python3` no Linux ou macOS, use esse
comando no lugar de `python` em todos os exemplos. No Windows, pode usar
`py -3`. O primeiro comando mostra a versão do Python, o segundo a
versão do NetScope e o terceiro a ajuda. Nesta versão,
`python -m netscope` sem argumentos também mostra apenas a ajuda,
sem iniciar um diagnóstico de rede.

### 3. Interface web local (opcional)

```bash
python -m netscope.web
```

No navegador **do mesmo dispositivo**, abra http://127.0.0.1:8765/ e
http://127.0.0.1:8765/api/health. A primeira página deve exibir a
interface do NetScope e a segunda, `"ok": true` e a versão do programa.
Se a verificação do estado do servidor funcionar, mas a interface não
aparecer, confirme que `netscope/static/index.html` foi extraído. Para
encerrar o servidor, pressione Ctrl+C no terminal.

Não informe um endereço remoto nem inicie um diagnóstico durante essa
verificação local. Teste apenas sistemas próprios ou para os quais tenha
permissão. Revise o relatório antes de compartilhá-lo: ele pode conter
endereços e outras informações locais.

**Idiomas:** esta é uma tradução do guia de instalação. As explicações
do diagnóstico estão atualmente disponíveis em tajique, russo e inglês
(`tg`, `ru`, `en`); a ajuda da CLI está em inglês. As opções de idioma
da interface web dependem da versão instalada.


## it

**Italiano — guida rapida a NetScope**

### 1. Preparazione

È necessario Python 3.10 o successivo. Git serve solo per clonare il
repository; non occorre installare pacchetti aggiuntivi con pip.
Su Android, con Termux, esegui `pkg install python git`.

Per ottenere il codice sorgente tramite Git:

```bash
git clone https://github.com/Khayom1/NetScope.git
cd NetScope
```

Se hai già scaricato l'archivio del codice sorgente, estrailo per intero.
Apri il terminale nella cartella che contiene `netscope/` e `README.md`.

### 2. Verifica dell'installazione senza contattare un server remoto

```bash
python --version
python -m netscope --version
python -m netscope --help
```

Se su Linux o macOS Python si avvia con `python3`, usalo al posto di
`python` in tutti i comandi. Su Windows puoi usare `py -3`. Il primo
comando mostra la versione di Python, il secondo quella di NetScope,
il terzo la guida ai comandi. In questa versione, anche
`python -m netscope` senza argomenti mostra la guida senza avviare diagnosi.

### 3. Interfaccia web locale (facoltativa)

```bash
python -m netscope.web
```

Nel browser **dello stesso dispositivo**, apri http://127.0.0.1:8765/ e
http://127.0.0.1:8765/api/health. La prima pagina deve mostrare l'interfaccia
NetScope; la seconda, `"ok": true` e la versione. Se il controllo dello stato
del servizio riesce ma manca l'interfaccia, verifica che sia stato estratto
anche `netscope/static/index.html`. Premi Ctrl+C nel terminale per fermare
il servizio.

Per questa verifica locale non inserire un indirizzo remoto né avviare una
diagnosi. Esamina solo sistemi tuoi o per cui hai un'autorizzazione.
Controlla il rapporto prima di condividerlo: può contenere indirizzi e
altre informazioni locali.

**Lingue:** questa è una traduzione della guida all'installazione. Le
spiegazioni diagnostiche sono in tagico, russo o inglese (`tg`, `ru`, `en`);
per le altre lingue dell'interfaccia, le nuove spiegazioni sono in inglese.
La guida ai comandi è in inglese. Le lingue dell'interfaccia dipendono
dalla versione installata. Se `guide --help` elenca `it`, il comando
`python -m netscope guide --locale it` mostra la guida locale in italiano
senza aprire rapporti o eseguire diagnosi. Vedi anche
[condivisione del solo stato](status-sharing.md#it).

## id

**Bahasa Indonesia — panduan awal NetScope**

### 1. Persiapan

Diperlukan Python 3.10 atau lebih baru. Git hanya diperlukan untuk
mengkloning repositori; tidak perlu memasang paket tambahan melalui pip.
Pada Android dengan Termux, jalankan `pkg install python git`.

Untuk mendapatkan kode sumber dengan Git:

```bash
git clone https://github.com/Khayom1/NetScope.git
cd NetScope
```

Jika sudah mengunduh arsip kode sumber, ekstrak seluruh isinya. Buka
terminal di folder yang berisi `netscope/` dan `README.md`.

### 2. Verifikasi pemasangan tanpa menghubungi server eksternal

```bash
python --version
python -m netscope --version
python -m netscope --help
```

Jika pada Linux atau macOS Python dijalankan dengan `python3`, gunakan
perintah itu sebagai pengganti `python` di semua contoh. Pada Windows
Anda dapat menggunakan `py -3`. Perintah pertama menampilkan versi
Python, yang kedua versi NetScope, dan yang ketiga bantuan perintah.
Pada versi ini, `python -m netscope` tanpa argumen juga hanya
menampilkan bantuan tanpa menjalankan diagnosis jaringan.

### 3. Antarmuka web lokal (opsional)

```bash
python -m netscope.web
```

Di browser **pada perangkat yang sama**, buka http://127.0.0.1:8765/ dan
http://127.0.0.1:8765/api/health. Halaman pertama seharusnya menampilkan
antarmuka NetScope, dan halaman kedua `"ok": true` serta versi program.
Jika pemeriksaan status layanan berhasil tetapi antarmuka tidak muncul,
pastikan `netscope/static/index.html` juga sudah diekstrak. Tekan Ctrl+C
di terminal untuk menghentikan layanan.

Untuk verifikasi lokal ini, jangan masukkan alamat jarak jauh atau
memulai diagnosis. Periksa hanya sistem milik Anda atau yang diizinkan
untuk diperiksa. Tinjau laporan sebelum membagikannya karena laporan
dapat memuat alamat dan informasi lokal lainnya.

**Bahasa:** ini adalah terjemahan panduan pemasangan. Penjelasan diagnosis
tersedia dalam bahasa Tajik, Rusia, dan Inggris (`tg`, `ru`, `en`);
untuk bahasa antarmuka lainnya, penjelasan baru memakai bahasa Inggris.
Bantuan CLI tetap berbahasa Inggris. Pilihan bahasa antarmuka bergantung
pada versi yang terpasang. Jika `guide --help` mencantumkan `id`,
`python -m netscope guide --locale id` menampilkan panduan lokal
dalam bahasa Indonesia tanpa membuka laporan atau menjalankan diagnosis.
Lihat juga [berbagi status saja](status-sharing.md#id).

## az

**Azərbaycanca — NetScope ilə işə başlama**

### 1. Hazırlıq

Python 3.10 və ya daha yeni versiya tələb olunur. Git yalnız repozitorini
klonlamaq üçün lazımdır; pip vasitəsilə əlavə paket quraşdırmaq lazım deyil.
Android-də Termux istifadə edirsinizsə, `pkg install python git` əmrini icra edin.

Mənbə kodunu Git vasitəsilə əldə etmək üçün:

```bash
git clone https://github.com/Khayom1/NetScope.git
cd NetScope
```

Mənbə kodunun arxivini artıq endirmisinizsə, onu tam açın.
Terminalı `netscope/` və `README.md` olan qovluqda açın.

### 2. Uzaq serverə qoşulmadan quraşdırmanı yoxlamaq

```bash
python --version
python -m netscope --version
python -m netscope --help
```

Linux və ya macOS-da Python `python3` əmri ilə işə düşürsə, bütün
nümunələrdə `python` əvəzinə onu yazın. Windows-da `py -3` istifadə
edə bilərsiniz. Birinci əmr Python versiyasını, ikinci NetScope
versiyasını, üçüncü isə əmrlər üzrə köməyi göstərir. Bu versiyada
`python -m netscope` arqumentsiz işlədikdə də yalnız kömək göstərilir,
şəbəkə diaqnostikası başlamır.

### 3. Yerli veb interfeysi (istəyə bağlı)

```bash
python -m netscope.web
```

**Eyni cihazdakı** brauzerdə http://127.0.0.1:8765/ və
http://127.0.0.1:8765/api/health ünvanlarını açın. Birinci səhifədə
NetScope interfeysi, ikincidə `"ok": true` və proqram versiyası görünməlidir.
Xidmətin vəziyyət yoxlaması uğurludursa, lakin interfeys açılmırsa,
`netscope/static/index.html` faylının da arxivdən çıxarıldığını yoxlayın.
Xidməti dayandırmaq üçün terminalda Ctrl+C düymələrini basın.

Bu yerli yoxlama zamanı uzaq ünvan daxil etməyin və diaqnostika
başlatmayın. Yalnız özünüzə məxsus və ya yoxlamağa icazəniz olan
sistemləri yoxlayın. Hesabatı paylaşmazdan əvvəl nəzərdən keçirin:
orada ünvanlar və digər yerli məlumatlar ola bilər.

**Dillər:** bu, quraşdırma bələdçisinin tərcüməsidir. Diaqnostika izahları
tacik, rus və ingilis dillərindədir (`tg`, `ru`, `en`); digər interfeys
dillərində yeni izahlar ingiliscədir. CLI köməyi ingilis dilində qalır.
İnterfeys dilləri quraşdırılmış versiyadan asılıdır. `guide --help`
`az` seçimini göstərirsə, `python -m netscope guide --locale az`
hesabat açmadan və diaqnostika aparmadan yerli bələdçini azərbaycanca
göstərir. Həmçinin [yalnız vəziyyətin paylaşılmasına](status-sharing.md#az) baxın.


## zh

**简体中文 — NetScope 快速入门**

### 1. 准备工作

需要 Python 3.10 或更新版本。使用 Git 克隆仓库时才需要 Git；运行
NetScope 不需要 pip 安装额外的软件包。在 Android 的 Termux 中，可先执行
`pkg install python git`。

如果使用 Git 获取源代码：

```bash
git clone https://github.com/Khayom1/NetScope.git
cd NetScope
```

如果已下载源代码压缩包，请完整解压。在包含 `netscope/` 和
`README.md` 的目录中打开终端。

### 2. 不访问远程主机即可确认安装

```bash
python --version
python -m netscope --version
python -m netscope --help
```

若 Linux 或 macOS 使用 `python3` 启动 Python，请在所有示例中替换
`python`。Windows 上可使用 `py -3`。三个命令分别显示 Python 版本、
NetScope 版本和命令帮助。本源代码版本中，不带参数的
`python -m netscope` 也只显示帮助，不执行网络诊断。

### 3. 本地网页界面（可选）

```bash
python -m netscope.web
```

在**同一台设备**的浏览器中打开 http://127.0.0.1:8765/ 和
http://127.0.0.1:8765/api/health。前一个页面应显示界面；后一个应显示
`"ok": true` 和版本号。如果健康检查成功但界面缺失，请确认完整解压了
`netscope/static/index.html`。在终端按 Ctrl+C 停止服务。

这只是本地安装检查，不要输入远程地址或提交诊断。仅检查您拥有或获准
检查的系统。完整报告可能包含地址和其他本地信息；分享前请先查看。

**语言：** 这是安装指南的翻译。诊断说明仍仅支持塔吉克语、俄语和英语
（`tg`, `ru`, `en`）；其他界面语言的说明会明确回退到英语。CLI 帮助和
用法错误为英语；网页和 CLI 的可选语言取决于实际版本。如果
`guide --help` 列出 `zh`，使用 `python -m netscope guide --locale zh`
可阅读简体中文的本地指南，不打开报告、不执行诊断。另见
[仅分享状态](status-sharing.md#zh)。

## hi

**हिन्दी — NetScope की शुरुआत**

### 1. तैयारी

Python 3.10 या नया संस्करण चाहिए। केवल Git से स्रोत क्लोन करने के लिए Git
ज़रूरी है; NetScope चलाने के लिए pip से अतिरिक्त पैकेज इंस्टॉल करने की ज़रूरत नहीं।
Android पर Termux में `pkg install python git` चलाएँ।

यदि स्रोत Git से लेते हैं:

```bash
git clone https://github.com/Khayom1/NetScope.git
cd NetScope
```

यदि स्रोत आर्काइव पहले से डाउनलोड किया है, तो उसे पूरी तरह निकालें।
उस फ़ोल्डर में टर्मिनल खोलें जिसमें `netscope/` और `README.md` हों।

### 2. दूरस्थ होस्ट से संपर्क किए बिना सेटअप जाँचें

```bash
python --version
python -m netscope --version
python -m netscope --help
```

यदि Linux या macOS पर Python का कमांड `python3` है, तो सभी उदाहरणों में
`python` की जगह वही लिखें। Windows पर `py -3` इस्तेमाल कर सकते हैं।
पहला कमांड Python का संस्करण, दूसरा NetScope का संस्करण और तीसरा सहायता
दिखाता है। इस स्रोत संस्करण में बिना आर्ग्युमेंट `python -m netscope`
भी केवल सहायता दिखाता है; निदान नहीं चलाता।

### 3. स्थानीय वेब इंटरफ़ेस (वैकल्पिक)

```bash
python -m netscope.web
```

**उसी डिवाइस** के ब्राउज़र में http://127.0.0.1:8765/ और
http://127.0.0.1:8765/api/health खोलें। पहले पर इंटरफ़ेस, दूसरे पर
`"ok": true` और संस्करण दिखाई देना चाहिए। यदि स्वास्थ्य जाँच सफल है लेकिन
इंटरफ़ेस नहीं दिखता, तो देखें कि `netscope/static/index.html` भी निकाला गया है।
सेवा बंद करने के लिए टर्मिनल में Ctrl+C दबाएँ।

इस स्थानीय सेटअप जाँच के लिए कोई दूरस्थ पता न डालें और निदान न चलाएँ।
केवल अपने या जिनकी जाँच की अनुमति है, उन सिस्टमों की जाँच करें। पूरी
रिपोर्ट में पते और अन्य स्थानीय जानकारी हो सकती है; साझा करने से पहले देखें।

**भाषाएँ:** यह स्थापना मार्गदर्शिका का अनुवाद है। निदान के स्पष्टीकरण केवल
ताजिक, रूसी और अंग्रेज़ी (`tg`, `ru`, `en`) में हैं; अन्य इंटरफ़ेस भाषाओं में
स्पष्ट सूचना के साथ अंग्रेज़ी में दिखेंगे। CLI सहायता और उपयोग संबंधी त्रुटियाँ
अंग्रेज़ी में हैं; उपलब्ध वेब/CLI भाषाएँ स्थापित संस्करण पर निर्भर हैं।
यदि `guide --help` में `hi` है, तो `python -m netscope guide --locale hi`
रिपोर्ट खोले या निदान चलाए बिना स्थानीय हिन्दी मार्गदर्शिका दिखाता है।
[केवल स्थिति साझा करना](status-sharing.md#hi) भी देखें।

## ja

**日本語 — NetScope のクイックスタート**

### 1. 準備

Python 3.10 以降が必要です。Git はリポジトリをクローンする場合だけ
使用します。NetScope の実行に追加の pip パッケージは不要です。
Android の Termux では `pkg install python git` を実行してください。

Git でソースコードを取得する場合：

```bash
git clone https://github.com/Khayom1/NetScope.git
cd NetScope
```

ソースアーカイブを取得済みの場合は、すべて展開してください。
`netscope/` と `README.md` があるディレクトリで端末を開きます。

### 2. リモートホストに接続せずにセットアップを確認

```bash
python --version
python -m netscope --version
python -m netscope --help
```

Linux や macOS で Python の起動名が `python3` の場合は、すべての例の
`python` を置き換えてください。Windows では `py -3` も使用できます。
最初は Python のバージョン、次は NetScope のバージョン、
最後はコマンドのヘルプを表示します。このソース版では引数なしの
`python -m netscope` もヘルプのみを表示し、診断を実行しません。

### 3. ローカル Web インターフェース（任意）

```bash
python -m netscope.web
```

**同じ端末**のブラウザーで http://127.0.0.1:8765/ と
http://127.0.0.1:8765/api/health を開きます。前者で画面、後者で
`"ok": true` とバージョンを確認します。ヘルスチェックに成功しても
画面がない場合は、`netscope/static/index.html` が展開されているか
確認してください。端末で Ctrl+C を押すとサービスを停止できます。

このローカルセットアップの確認では、リモートアドレスを入力したり、
診断を送信したりしないでください。所有する、または確認を許可された
システムだけを確認してください。完全なレポートにはアドレスなどの
ローカル情報が含まれる可能性があるため、共有前に確認してください。

**言語：** これはインストールガイドの翻訳です。診断の説明はタジク語、
ロシア語、英語（`tg`, `ru`, `en`）のみです。他の画面言語では明示的な
通知とともに英語で表示されます。CLI のヘルプと使用方法のエラーは
英語です。Web/CLI の選択肢は実際のバージョンによります。
`guide --help` に `ja` があれば、`python -m netscope guide --locale ja`
でレポートを開いたり診断したりせず、日本語のローカルガイドを表示
できます。[状態のみの共有](status-sharing.md#ja)も参照してください。
