# Platform compatibility and offline verification

NetScope's core uses Python 3.10+ and the standard library. Source-based setup
is documented for Linux, macOS, Windows and Android with Termux. An installation
guide in a particular language, emulation, or a successful Python test on
another operating system is not evidence that an actual device has passed.

## Setup and test commands by platform

Start in the complete extracted or cloned source directory containing
`netscope/`, `README.md`, and `tests/`. If you already have Python and the
source archive, you need neither Git nor pip to run these checks. Installing
Python or downloading source may need internet access; the checks below do
not diagnose a remote host.

| Platform | Example Python launcher | Offline standard-library test command | Verification in the record below |
|---|---|---|---|
| Linux | `python3` (or `python` if it starts Python 3.10+) | `bash scripts/test.sh` or the direct Python commands below | Actual Linux Python/CLI and local fixture suite |
| macOS | `python3` | `bash scripts/test.sh` or direct Python | Instructions only; not a native macOS run |
| Windows | `py -3` if installed, otherwise `python` | Direct Python commands; Bash not required | Instructions only; not a native Windows run |
| Android / Termux | `python` or `python3` after installing Python | `bash scripts/test.sh` or direct Python | Instructions only; not a physical Android run |

Verify the selected launcher's version first. Use the same launcher for all
commands, including the tests. For a POSIX shell with `python3`:

```sh
python3 --version
python3 -m netscope --version
python3 -m netscope --help
python3 -m compileall -q netscope tests
python3 -m unittest discover -s tests -v
```

For Windows PowerShell or Command Prompt with the Python launcher:

```text
py -3 --version
py -3 -m netscope --version
py -3 -m netscope --help
py -3 -m compileall -q netscope tests
py -3 -m unittest discover -s tests -v
```

If you use `python` instead, replace the entire `python3` or `py -3` prefix
in each command. On a current source revision both `python -m netscope` and
`python -m netscope.cli` accept `--version` and `--help`. No standalone
`netscope` executable needs to be installed. Do not count skipped tests as
passed ones: certain test-runner fixtures need POSIX Bash and dirname.

## Use a source-only CLI with a report in another folder

A source archive does not install a package into Python's environment.
Running `python -m netscope` directly from a separate report directory may
therefore fail with “No module named netscope”; that is expected for an
uninstalled source-only setup, not a failed network check. If a different
installed package happens to be found instead, that does not establish
which source revision is running. Use the complete trusted source
extraction containing `netscope/` and `README.md`.

You do not need to move the saved report into the source directory or
change global `PYTHONPATH`. Open a terminal in the chosen source directory
and pass the saved report's **explicit absolute path**, quoting spaces and
non-ASCII characters. Check `--version` and the installed
`report-status --help` first; older versions may lack this command or
locale option. The report must be an existing regular local UTF-8 JSON
file within the documented size limit, not a URL or network share.
Do not run any other diagnosis for this setup check.

In a POSIX shell (including a suitable Termux shell), the following form
can be used from the folder holding the saved report while leaving the
caller's working directory unchanged. Replace the sample source directory
and filename with your actual local paths:

```sh
source_dir="/absolute/path/to/NetScope source"
report_file="$PWD/Ҳолат.json"
(cd "$source_dir" && python3 -m netscope --version)
(cd "$source_dir" && python3 -m netscope report-status --help)
(cd "$source_dir" && python3 -m netscope report-status "$report_file" --locale tg)
```

The parentheses scope the directory change to the child shell. The
`&&` prevents a command from running if that directory cannot be entered.
The selected report path was made absolute before changing directories.
Omit `--locale tg` to retain the canonical two-field JSON. Both
`python3 -m netscope` and `python3 -m netscope.cli` are supported local
entry forms. Use your documented Python launcher if it is called
`python` instead of `python3`.

On Windows PowerShell or Command Prompt, open the terminal directly in the
complete extraction and pass the report's quoted absolute path using
your chosen Python launcher. The POSIX subshell syntax above is not a
PowerShell command; native Windows, PowerShell, macOS and Android/Termux
were not available for this compatibility check.

Тоҷикӣ: файлро ба ҷузвдони барнома кӯчондан лозим нест. Роҳи пурраи
файли интихобшударо дар нохунак гузоред ва фармонро аз ҷузвдони аслии
NetScope иҷро кунед. `--locale tg` матни тоҷикӣ медиҳад; барои JSON
онро истифода набаред. Ин санҷиши нави шабака нест.

The focused [source-archive test](#reproduce-the-utf-8-and-extracted-source-checks)
also uses the actual `-m` entry modules from checkout and a UTF-8/space-path
source extraction, with a separate Unicode report folder. An isolated
import lookup confirms the unrelated folder alone does not supply the
uninstalled package. The local test checks package/entry provenance,
canonical JSON, localized guide/status text, generic missing-file errors,
exactly the selected file open when required, no unrelated report-folder
enumeration and no socket or diagnostic subprocess activity. A POSIX
subshell regression additionally checks the original caller directory
and both synthetic input files remain unchanged. This is an offline
source-launch/selected-input check, not installation, device or network
verification.

### Relative paths and filenames beginning with a hyphen

A quoted relative path is resolved from the current working directory of
the selected source-only CLI, not automatically from your report folder.
If you are already in the intended source directory and know the location
of a nearby local report, this explicitly selected relative path works:

```sh
python3 -m netscope report-status "../Saved reports/Report.json"
```

Replace the path with one you intended to read. If you change directories,
resolve the intended path first as in the absolute-path example above.
When Windows source and report folders are on different drives, use the
quoted absolute path instead of a relative one.

For a relative file or folder whose name begins with `-`, use the existing
`--` option terminator **before** the filename. Put all options (including
`--locale` and the supported `--utf8` flag) before that terminator:

```sh
python3 -m netscope report-status -- "-Saved reports/Report.json"
python3 -m netscope report-status --locale en --utf8 -- "-Saved reports/Report.json"
```

In a POSIX shell, an explicit `./` prefix is another way to select a relative
path beginning with a hyphen. The `--` form also avoids ambiguity with a
literal name like `--version`: without the terminator, that spelling asks
for the program version, not the contents of the file. A successful version
or help command is not a report-status result. NetScope never guesses,
searches for, renames or creates the selected report.

The commands read the same explicitly selected local regular JSON file;
default JSON and localized status text are unchanged. Check installed
`report-status --help` before using newer output options. Ordinary quoting
preserves spaces and Unicode characters; POSIX and Windows shell quoting
and native launcher behavior can differ (the regression was run on Linux,
not native Windows/macOS/Android).

The focused path regression exercises the actual two local module entries
from source checkout and a complete package extraction, with relative
Unicode/space paths, option-like filenames, flags before `--`, all 15
localized output choices, generic missing-file errors and the unchanged
canonical JSON. It confirms one selected file open for a successful read,
zero opens for usage/version-only cases, unchanged synthetic inputs and no
network or diagnostic process.

## Check both documented command entry points

From the complete extracted source, run both version commands with the
same interpreter:

```sh
python3 -m netscope --version
python3 -m netscope.cli --version
```

They should report the same version and both exit successfully. One
successful command does not establish that both launchers were extracted.
The offline source-archive fixture deliberately removes
`netscope/__main__.py` from a disposable extraction: the explicit
`netscope.cli` command still reports its version, while the package
entry fails without a version result. Re-extract the complete source
rather than interpreting one successful version command as proof of
a complete installation. Neither command runs a network diagnosis.

## Check the local page, not just the health endpoint

From the same source directory, optionally start the local service with your
chosen launcher:

```sh
python3 -m netscope.web
```

On Windows the corresponding command is `py -3 -m netscope.web`. Open
`http://127.0.0.1:8765/api/health` on the same device and look for `"ok": true`
and the version. Also open `http://127.0.0.1:8765/` and check that the actual
interface is displayed. Health can succeed when static files are missing.
The complete archive must include `netscope/static/index.html`. Press
Ctrl+C to stop the server. Do not submit a diagnosis for this offline smoke.

The Python fixture suite exercises a local loopback service and checks the
served HTML response at both page routes. A second disposable extraction
without `index.html` verifies that health still returns HTTP 200 while
both page routes return HTTP 500 with a generic missing-files message;
this illustrates why both onboarding checks matter. The fixture does not
submit a diagnosis. These HTTP checks are not browser rendering, keyboard,
screen reader, or phone tests. Select the intended interface language in a real
browser if you are verifying presentation and record the browser and language
actually checked. Interface language choices and diagnostic explanation
languages are separate; see the [current usage guide](../README.md).

## Reproduce the UTF-8 and extracted-source checks

These focused standard-library tests use a temporary source archive,
synthetic mocked report data and a local service, not a live destination:

```sh
python3 -m unittest discover -s tests -p 'test_source_archive_cli.py' -v
python3 -m unittest discover -s tests -p 'test_localized_quickstart.py' -v
```

Use the documented launcher substitution on Windows or Termux. The tests
check source extraction in a path containing spaces and Cyrillic text,
normal CLI entry points, mock report content in UTF-8, the local setup page,
and the installed documentation's language navigation. The offline archive
regression also executes both CLI entry modules without site packages
(`-S -B`), comparing help/version, all 15 static guide languages and
15 saved-report status text languages plus canonical JSON to the source.
The default requires exact 15-locale registry and help coverage; for an
explicitly pinned older 12-locale source set
`NETSCOPE_SOURCE_ARCHIVE_EXPECT_LOCALES=12`. The older check also requires
the three newly documented locale choices to be absent from help and rejected
without output, not silently rendered in another language.
It feeds one local synthetic saved report, forbids socket/subprocess
operations, and checks the input and extracted files remain unchanged. A passing UTF-8 test
does not guarantee that every platform terminal/font displays every script.

## Recorded offline evidence — 2026-12-24

The recorded local environment was Linux x86-64, Python 3.12.16. The exact
source baseline was
[76afa48eb8b409a292470bed346569395e4595b0](https://github.com/Khayom1/NetScope/commit/76afa48eb8b409a292470bed346569395e4595b0),
with the documentation and corresponding link test for this record applied.
The local Git source ZIP was extracted into a separate directory with spaces
and Cyrillic characters. Both `python3 -m netscope` and
`python3 -m netscope.cli` reported NetScope 0.3.0 and identical help. The
compile check and all 105 guarded standard-library tests passed in that
extraction, with no skips. The fixture tests cover mocked UTF-8 output and
the loopback setup page. This checks the source-distribution process without
a pip installation. See the associated documentation commit for the exact
change; future revisions need their own evidence.

No live diagnostic targets were contacted. No Windows, macOS, physical
Android/Termux handset or browser-rendering verification was performed for
this record. These are unverified here, not known failures. Native ping,
traceroute, console encoding, browser downloads, and physical accessibility
also require separate platform-specific observations.

## Additional Linux source-ZIP compatibility record — 2026-12-24

After the 12-language offline guide and status-text expansion, the local
Linux x86-64 environment had two actual Python interpreters. The exact
source baseline was
[64303b5b9c2c6615d21d3002d000696aac8b3a2d](https://github.com/Khayom1/NetScope/commit/64303b5b9c2c6615d21d3002d000696aac8b3a2d)
with the additional source-archive regression and documentation applied.
A complete local Git source ZIP was extracted under a directory named
`NetScope source Хатлон`, independently of the checkout. The compile and
guarded standard-library fixture suites gave these results:

| Actual Python interpreter | Checkout | Extracted complete source ZIP |
|---|---|---|
| CPython 3.12.16 | Compile passed; 141/141 tests, no skips | Compile passed; 141/141 tests, no skips |
| CPython 3.13.5 | Compile passed; 141/141 tests, no skips | Compile passed; 141/141 tests, no skips |

These were two native Linux interpreter versions, not two operating
systems. The new package-only source ZIP test also checks 30 fixed offline
commands: bare help, explicit help, version, guide and status help,
canonical saved-status JSON, 12 static guides and 12 localized saved-status
texts. Both extracted entry modules match each source CLI output; the
synthetic saved report and extracted package files are unchanged. Its
`-B -S` child processes use no site packages and explicitly refuse socket
or diagnostic subprocess actions. The full suite's local-service checks
use loopback and synthetic fixtures only.

To reproduce from a downloaded complete source archive, select an actual
installed Python 3.10+ launcher and use the commands above. For an existing
Git checkout, a local source ZIP may also be created without a remote
request (use a new archive file outside the checkout):

```text
git archive --format=zip --output=../NetScope-source.zip HEAD
```

Extract it into a new directory and repeat the same compile/unittest
checks there. Record each interpreter's real `--version`. Do not infer
Python 3.10 or 3.11 runtime verification from these 3.12/3.13 results;
neither interpreter was available in this record. Windows, native macOS,
physical Android/Termux and handset performance remain unverified here.
No live network diagnoses, external dependency installation, browser
rendering or native ping/traceroute utility checks were included in this
additional compatibility record.

## Read localized text when a terminal is not UTF-8

If Tajik, Russian, or other non-ASCII text appears as literal
`\u0440` or similar escapes, the default command is preserving the
characters safely for your terminal's output encoding. This is not a
failed diagnosis. Use a UTF-8-aware terminal or text editor. The Web
interface and the [15 installation guides](quick-start-languages.md) provide
another way to read the localized instructions. A font may still lack
some glyphs even if encoding is correct.

For example, with existing Python in a POSIX shell, request actual UTF-8
text and redirect it to an unused local filename. These commands show
static guidance or a selected saved status only; neither runs a diagnosis:

```sh
PYTHONIOENCODING=utf-8 python3 -m netscope guide --locale tg > guide-tg.txt
PYTHONIOENCODING=utf-8 python3 -m netscope report-status "REPORT.json" --locale tg > status-tg.txt
```

The examples use ordinary shell redirection (`>` replaces an existing
file), so choose new output names and keep the input file separate.
Open the output using UTF-8. Replace `tg` with your preferred supported
locale: `en`, `tg`, `ru`, `uz`, `tr`, `es`, `fr`, `de`, `pt`, `it`,
`id`, `az`, `zh`, `hi`, or `ja` (only when the installed help lists that locale).
On revisions whose installed command help lists `--utf8`,
that explicit flag is an alternative for these fixed human-text commands;
`report-status --utf8` requires `--locale`. Omit the flag on older releases
and omit both options for canonical status JSON. The flag does not change
the status or read a new report. See the [sharing guide](status-sharing.md)
for privacy and format caveats. Windows shell redirection and native terminal
encodings depend on the shell/version and are not verified by this example.

### Keep status JSON as UTF-8 without BOM

A shell or editor may re-encode redirected JSON output as UTF-16
or prepend a UTF-8 byte order mark (BOM). The local
`report-status` reader accepts a UTF-8 JSON object with or without one
leading BOM, counted within the 1 MiB file limit. UTF-16, multiple BOMs and
invalid UTF-8 are rejected. These are input-format errors, not a change in
the recorded status or a failed network diagnosis. Older revisions may
require UTF-8 without BOM.

From your chosen complete source directory, use a byte-preserving POSIX
shell redirection and a fresh local output filename. For example, given
an already saved regular UTF-8 report (replace the path with the one you
intend to read):

```sh
PYTHONIOENCODING=utf-8 python3 -m netscope report-status "REPORT.json" > status-utf8.json
python3 -m netscope report-status status-utf8.json
```

Check the first command's exit status before using the second. The shell
opens the output, and `>` can replace an existing file even if the command
fails. Keep the original separately. Omit `--locale` and `--utf8` for
canonical JSON: the explicit `--utf8` flag is a human-text output option,
not an input-encoding converter or a JSON-format switch. The per-command
environment setting selects UTF-8 without a BOM for Python's own output
stream without changing global configuration. A shell or wrapper that
decodes/re-encodes the stream can still change the saved file.

Use a UTF-8-aware editor with its “UTF-8 without BOM” (ordinary UTF-8)
encoding if you save or copy JSON manually. Do not rename a text or PDF
file to JSON or replace an original report to try to fix encoding. If a
copy uses the wrong encoding, reopen it using the correct encoding in an
editor and save a **new** UTF-8-without-BOM copy only if you know it contains
the intended JSON. The CLI does not auto-detect other encodings, repair, translate or
overwrite the selected input; it returns a generic local file error. Do not request
a full private report or run another diagnosis simply to correct encoding.

Тоҷикӣ: барои JSON рамзгузории UTF-8 бе BOM-ро интихоб кунед. Файли аслиро
иваз накунед. `--utf8` танҳо барои матни инсонӣ аст, на барои табдили
файли воридотӣ.

The focused offline test uses actual child stdout redirection with
`PYTHONIOENCODING=utf-8`, `utf-8-sig` and `utf-16`. All three successful
initial outputs decode to the same two fields, but the first two can
be read by the local UTF-8 JSON reader. UTF-16 is rejected. The test explicitly
selects each produced file and verifies the same UTF-8 result or the
generic rejection, checks the localized output flag does not change
input decoding, and preserves the input and every generated byte.
Both module entries run from checkout and complete source extraction.
No additional source discovery or diagnosis runs.

```sh
python3 -m unittest discover -s tests -p 'test_status_json_encoding.py' -v
```

This is an actual Linux Python stream/byte test, not a native Windows or
PowerShell redirection test. Shell versions and encodings differ; do
not assume the POSIX example or its byte behavior applies to native
PowerShell, Command Prompt, macOS or Android/Termux.

### Reproduce the restricted-output regression

The source-archive suite above includes an independent ASCII-output
regression. It uses `LC_ALL=C`, disables Python UTF-8 locale coercion,
sets `PYTHONIOENCODING=ascii`, and confirms both actual child streams
have ASCII encoding. It redirects stdout and stderr to temporary local
files and checks exact escaped bytes for 15 guides, 15 saved-status texts
and 15 generic missing-file errors, as well as the unchanged canonical
two-field JSON. Both entry modules run from the source and the package
extracted into a Unicode/space path (184 default-output child invocations
for the full locale matrix). The synthetic
report is unchanged, no private fixture marker is echoed and no socket or
diagnostic subprocess is allowed.

Current versions require the explicit UTF-8 gate by default (the following
POSIX shell example sets it explicitly):

```sh
NETSCOPE_SOURCE_ARCHIVE_EXPECT_UTF8=1 python3 -m unittest discover -s tests -p 'test_source_archive_cli.py' -v
```

This gate requires exact UTF-8/LF output for those same localized
success and failure cases despite the ASCII stream, and checks rejection
of `report-status --utf8` without a locale (368 child invocations in total
for the full 15-locale regression). It fails if the flag is missing.
A pinned 12-locale revision with the UTF-8 option uses
`NETSCOPE_SOURCE_ARCHIVE_EXPECT_LOCALES=12` (296 restricted-output
invocations, exact old registry and help required). Only for an even
older revision before the explicit UTF-8 flag, set
`NETSCOPE_SOURCE_ARCHIVE_EXPECT_UTF8=0` as well to check its original
escaped text and JSON contract. Neither prior expectation is inferred
automatically. Test each actual installed interpreter separately.

## Record a new platform result

For future tests, record what actually ran rather than marking every
documented platform as passing:

```text
Source commit:
OS, version, architecture / device:
Python version and launcher:
Help/version and source extraction: pass / fail / not run
Compile and unittest: passed / failed / skipped counts
Mocked UTF-8 source archive fixture: pass / fail / not run
Local health and main page: observed result
Browser/version, selected locale (if actually used):
Known limitations or unavailable checks:
Live diagnostics: not part of this offline verification
```

Keep local paths, hostnames and other private details out of public test logs.
For instructions in your preferred language, return to the
[localized installation guides](quick-start-languages.md):

[English](../INSTALL.txt) · [Тоҷикӣ](quick-start-languages.md#tg) ·
[Русский](quick-start-languages.md#ru) · [Oʻzbekcha](quick-start-languages.md#uz) ·
[Türkçe](quick-start-languages.md#tr) · [Español](quick-start-languages.md#es) ·
[Français](quick-start-languages.md#fr) · [Deutsch](quick-start-languages.md#de) ·
[Português](quick-start-languages.md#pt) · [Italiano](quick-start-languages.md#it) ·
[Bahasa Indonesia](quick-start-languages.md#id) · [Azərbaycanca](quick-start-languages.md#az) ·
[简体中文](quick-start-languages.md#zh) · [हिन्दी](quick-start-languages.md#hi) ·
[日本語](quick-start-languages.md#ja).
