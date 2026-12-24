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
served HTML response; that is not a browser rendering, keyboard, screen
reader, or phone test. Select the intended interface language in a real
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
(`-S -B`), comparing help/version, all 12 static guide languages and
12 saved-report status text languages plus canonical JSON to the source.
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
[Bahasa Indonesia](quick-start-languages.md#id) · [Azərbaycanca](quick-start-languages.md#az).
