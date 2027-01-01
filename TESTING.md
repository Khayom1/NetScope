# Testing NetScope without paid services

NetScope intentionally does not require GitHub Actions, cloud runners, external CI services, API keys, accounts, or third-party Python packages.

## Android (Termux)

```bash
pkg update
pkg install python git
git clone https://github.com/Khayom1/NetScope.git
cd NetScope
bash scripts/test.sh
```

If you already cloned the repository:

```bash
cd NetScope
git pull
bash scripts/test.sh
```

## Linux, macOS, Windows

Use Python 3.10 or newer:

```bash
python -m compileall -q netscope tests
python -m unittest discover -s tests -v
```

On systems where the Python launcher is `python3`, replace `python` with `python3`.
On Linux, macOS, and Termux, `bash scripts/test.sh` automatically selects a
supported launcher (`python3` or `python`). On Windows without Bash, use
the Python commands above.

## What the test command does

1. Compiles the package and tests to detect syntax errors.
2. Runs the standard-library `unittest` test suite.
3. Exits with a non-zero status if a check fails.

The standard-library suite includes an extracted source archive check for
all 15 offline guide and saved-report status text locales, and both entry
modules without site packages. These commands read only a synthetic local
saved report; the test forbids external socket and subprocess operations.

Two additional disposable-extraction regressions cover missing or empty
status-only modules. `test_report_status_missing_modules.py` checks invalid
arguments before optional imports, fixed re-extraction guidance with valid
arguments and no selected-file access when the required modules are
incomplete. Complete-source controls retain UTF-8 JSON, localized text and
BOM handling. `test_source_archive_status_only_preflight.py` exercises both
CLI entry forms with mocked DNS, TCP, HTTPS and ping adapters: an incomplete
status-only presenter stops the requested diagnosis before adapter dispatch;
complete status-only and ordinary full-diagnosis controls still use their
existing output contracts. No actual network diagnosis is run by either
regression.

A separate restricted-ASCII output and file-redirection regression checks
the same 15 locales, generic missing-file errors and canonical JSON from both
entry modules in source and extraction. Both the exact locale matrix and
explicit UTF-8 flag are required by default. For a pinned earlier 12-locale
revision set `NETSCOPE_SOURCE_ARCHIVE_EXPECT_LOCALES=12`; only on a revision
before the UTF-8 option set `NETSCOPE_SOURCE_ARCHIVE_EXPECT_UTF8=0`.
The prior locale gate checks exact old help and rejection of unsupported
locale choices, not a silently reduced current test. See
[the restricted-output test instructions](docs/platform-verification.md#reproduce-the-restricted-output-regression).
Actual `-m` source/ZIP entry tests also use a saved report in a separate
Unicode/space directory: they check package provenance, exact selected-file
access and unchanged inputs. The POSIX-only scoped directory-change
regression verifies the caller remains in the original directory. See
[the source-only external-report example](docs/platform-verification.md#use-a-source-only-cli-with-a-report-in-another-folder).
The local report path regression also runs both module entry points from
source and extraction with explicitly selected relative paths, names that
begin with a hyphen, and the existing `--` option terminator. It distinguishes
a literal `--version` file from the version option, checks all 15 localized
status outputs and canonical JSON, and confirms the selected file is opened
only when requested. See the
[relative-path examples](docs/platform-verification.md#relative-paths-and-filenames-beginning-with-a-hyphen).
An independent status-JSON encoding regression tests actual binary stdout
redirection under UTF-8, UTF-8 with BOM and UTF-16. All three streams decode
to the same fixed two fields; the local JSON reader accepts UTF-8 with or
without one leading BOM and rejects UTF-16. It verifies the exact
explicitly selected input/produced-file bytes, no diagnostic subprocess or network, and generic
localized re-open errors. See [status JSON encoding](docs/platform-verification.md#keep-status-json-as-utf-8-without-bom).
Explicit UTF-8 text-output failures are checked using synthetic streams,
an actual closed stdout pipe, and on Linux the local `/dev/full` failing
output device. The latter verifies exit 1 when stdout, localized-error
stderr, or both native destinations fail; the CLI does not repeat the
write against those failed destinations at interpreter shutdown. Custom
streams and library calls are not redirected. A failed write can leave
partial output; discard it rather than treating it as a complete summary.
No site-package installation or real diagnosis is needed.

The maintained documentation also has a repository-local link and anchor
regression. It checks inline Markdown links/images, HTML `href` and `src`
attributes, and referenced local assets in README, root testing/security/
contribution documents and `docs/*.md`. Fenced command examples and external
URLs are not crawled. The README check expects English labels for all 15
installation-guide links and separately checks CLI locales, Web language
tags, and the three-language diagnosis explanation scope. It prevents the
known native-language navigation from returning to the English landing page;
it is not an automatic proof of editorial quality or natural language.

Run the focused check without any network connection:

```bash
python -m unittest discover -s tests -p test_docs_navigation.py -v
```

Only when testing a pinned earlier revision whose README still uses native
labels, explicitly set `NETSCOPE_DOCS_EXPECT_ENGLISH_README=0`. This checks
that the old labels and all 15 guide destinations exist rather than falsely
certifying the new English landing page. The strict default requires the
English README and its actual local English-interface image.

Most tests use mocks and do not need a working internet connection. A passing unit-test suite does not replace manual checks on each supported operating system.

The [platform verification guide](docs/platform-verification.md) gives copyable
Python launcher commands for each documented platform, focused source archive
and UTF-8 checks, observed results, and a checklist for recording new native
device tests. Report skipped tests and unavailable devices separately.

## Optional offline installation smoke test

Check the CLI and start the local web interface without diagnosing any host:

```bash
python -m netscope --version
python -m netscope --help
python -m netscope.web
```

Open both `http://127.0.0.1:8765/api/health` and
`http://127.0.0.1:8765/` on the same device. The health endpoint should return
`"ok": true` and the NetScope version; the main page should display the
interface. A successful health check alone does not confirm that the web page
files were included in your source extraction. If the interface files are
missing, re-extract the complete source, including
`netscope/static/index.html`. These GET requests only contact the local
NetScope service. Do not submit a diagnosis for this offline check. Press
Ctrl+C in the terminal to stop the server.

## Optional offline status-sharing parity regression

If you already have a local Playwright installation and a compatible local
Chromium executable, run this independent test from the source checkout:

```bash
NETSCOPE_PLAYWRIGHT_DIR=/path/to/local/playwright-project \
NETSCOPE_CHROMIUM=/path/to/local/chromium \
NETSCOPE_PYTHON=python3 \
node scripts/test-status-parity.mjs
```

`NETSCOPE_PLAYWRIGHT_DIR` must contain the existing `playwright` dependency
(for example, via its local `node_modules`). Set `NETSCOPE_CHROMIUM` to your
local browser executable, or omit it if the existing Playwright installation
already has Chromium available. Set `NETSCOPE_PYTHON` to a Python executable
(default `python3`). This script does not install any dependencies or
download a browser. It uses a temporary fixture directory and cleans it up.

The test gives the **same four synthetic saved reports** to the real local
`python -m netscope report-status` command and the browser's intercepted
fixture. For the four known output categories (healthy, limited, problem,
unavailable), the full matrix checks four canonical JSON CLI outputs and
60 localized text CLI outputs (15 locales × four categories). It compares
120 browser previews and 120 user-triggered file downloads to those actual
CLI results (15 locales × four categories × two formats), ignoring only
the CLI's terminal line ending. The CLI help locale list and displayed
web language options must match the expected locale matrix exactly.
The actual UI labels must also match the localized sharing guide; the
Chinese selector code `zh` must use semantic `zh-Hans` for the document
and localized text preview, with English for JSON. For a pinned older
12- or nine-locale revision, set `NETSCOPE_STATUS_PARITY_EXPECT_LOCALES=12`
or `9` explicitly (48 or 36 localized CLI outputs; 96 or 72
previews/downloads). The default is 15; missing locales must fail,
rather than lower the coverage silently. Unknown input
status and private fixture sentinels are never echoed in either format. It checks generic filenames, unchanged
saved inputs and completed full report, and zero unmocked requests. Fresh
isolated browser contexts contain three locales each; they use only one
intercepted synthetic report submission per context (20 total in the full
matrix, 16 or 12 for the older 12/9-locale baselines), with no
additional submissions when changing language/format or downloading/clearing.
No browser permissions or download policy are changed.

The CLI has an explicit offline audit guard. Browser requests are
intercepted locally; **no diagnostic or external service is run**. This is a
presentation parity regression, not a live connectivity, native mobile or
security test. The main standard-library Python suite still needs no
Playwright or Chromium.

## Optional network smoke test

This is separate from the offline installation checks. After they pass,
run a live diagnosis only when you intend to contact a destination you own
or have permission to check. For example, replace `HOST` with that destination:

```bash
python -m netscope.cli diagnose HOST
```

## Cost policy

- No paid CI is required to contribute or use NetScope.
- No mandatory cloud service or paid API.
- No external dependency installation for the test suite.
- Local tests run on the user's own device.
