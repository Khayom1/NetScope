# NetScope — quick start / оғози кор

[English](../INSTALL.txt) · [Тоҷикӣ](#tg) · [Русский](#ru) · [Oʻzbekcha](#uz) · [Türkçe](#tr) · [Español](#es) · [Français](#fr) · [Deutsch](#de) · [Português](#pt)

These are translations of the source installation and offline setup instructions.
The commands are the same in every language. Translating the guide does not add
languages to the application: smart diagnosis explanations currently support
Tajik, Russian and English (`tg`, `ru`, `en`). CLI help is in English; the web
interface language choices depend on the installed revision. See the
[main README](../README.md), [local test guide](../TESTING.md), and
[platform verification](platform-verification.md) for launcher examples and
actual tested versus unverified environments.
For completed-report sharing, see the [nine-language status-sharing guide](status-sharing.md).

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
