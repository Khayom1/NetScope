<div align="center">

<img src="assets/netscope-showcase.svg" alt="NetScope connection-diagnostics illustration" width="100%">

# NetScope

**Local-first network troubleshooting for the command line and a mobile-friendly browser interface.**

[MIT License](LICENSE)  |  Python 3.10+  |  Standard-library core  |  No account required

[Quick start](#quick-start) | [Capabilities](#product-capabilities) | [Web interface](#mobile-friendly-web-interface) | [Languages](#language-coverage) | [Reports](#reports-and-evidence) | [Testing](#testing)

</div>

## Overview

NetScope helps you investigate ordinary connection problems, interpret the
evidence, and keep reports on your own device. Its command-line tool and
loopback-only web interface require no account, paid API, or third-party
Python dependency for the core application.

Start with the offline setup checks. Actual network checks contact their
destinations and configured resolver when you explicitly run them.
NetScope is not a security scanner, a guarantee of connectivity, or a
security assessment.

## Product capabilities

| Capability | What you can do |
| --- | --- |
| Smart diagnosis | Review existing DNS, TCP, HTTPS and optional ping results with bounded explanations. |
| Individual checks | Use the existing DNS, TCP, ping, IPv6 and route-tracing commands as needed. Optional system utilities are required for some checks. |
| Local reports | Read terminal output or save JSON, TXT or Markdown. Review the same completed report in the browser, download its JSON, or print it. |
| Privacy-conscious sharing | Share only the recorded status and a fixed caveat, or extract that status from one saved local JSON report without another diagnosis. |
| Responsive web interface | Use a same-device browser with light, dark or system appearance, keyboard navigation and readable report previews. |
| Language support | 15 interface languages, installation guides, status-sharing guides, and offline CLI guide/status-text languages. Diagnostic explanations have a separate three-language scope. |

See the [report reference](docs/report-workflow.md) for existing result
interpretation, timing fields, output formats and important limitations.

## Quick start

### Requirements

- Python 3.10 or newer.
- Git for a source checkout, or the complete extracted source archive.
- No additional Python packages or root access for the core application.

The documented setup covers Android (Termux), Linux, macOS and Windows.
Actual platform verification is listed separately under [Testing](#testing).

### Get the source

If you use Git:

```bash
git clone https://github.com/Khayom1/NetScope.git
cd NetScope
```

Alternatively, extract the complete source archive and open a terminal in
the folder containing `netscope/` and `README.md`. On Android with Termux,
install the required Python and Git packages first, as described in
[INSTALL.txt](INSTALL.txt). Source acquisition and package installation may
use the internet; the following CLI setup checks do not run diagnostics.

### Check the local setup

From the source directory:

```bash
python -m netscope --version
python -m netscope --help
python -m netscope guide
```

Running the CLI without arguments also displays help. The two entry forms,
`python -m netscope` and `python -m netscope.cli`, both use the existing local
CLI. If your launcher is named `python3`, substitute that name.

For a saved-report workflow, confirm that the current source supports the
specific commands you intend to use before selecting a file:

```bash
python -m netscope report-status --help
python -m netscope guide --help
```

These help commands need no report, host, or network check. The version
number alone does not identify every source revision. If either command
is absent, check the source checkout and consult the
[offline source instructions](docs/platform-verification.md#use-a-source-only-cli-with-a-report-in-another-folder)
rather than starting a diagnostic or installing another package.

The static guide opens no report and runs no diagnosis. To preserve its
English text as explicit UTF-8 with LF line endings for a UTF-8-aware reader:

```bash
python -m netscope guide --locale en --utf8
```

The option does not change your terminal encoding or guarantee font
support. If the explicit output stream cannot accept the complete text,
the command exits with code 1 without retrying. Partial bytes may already
have been delivered; check the exit code before using the output.

**Platform-specific steps:** [Installation instructions](INSTALL.txt) |
[Installation guides in 15 languages](docs/quick-start-languages.md) |
[Offline platform verification](docs/platform-verification.md)

## Mobile-friendly web interface

Start the local web server:

```bash
python -m netscope.web
```

Open **http://127.0.0.1:8765** in a browser on the same device. The server
binds only to loopback; it is not a public website or LAN service.

<p align="center">
  <img src="assets/netscope-mobile-interface-en.jpg" alt="Actual NetScope first-visit interface with English selected, dark theme, and an empty address field." width="390">
</p>

<p align="center"><sub>Actual English interface in a fresh 390 x 844 browser viewport, captured from source revision <code>ad2751e</code> with no diagnosis or external request. The opening SVG is an illustration, not live network data. <a href="assets/netscope-mobile-interface.jpg">Earlier localized screenshot</a> | <a href="assets/netscope-preview.png">Concept artwork</a></sub></p>

### Appearance and accessibility

Use the **Appearance** selector for Dark, Light or System. Preferences are
remembered when browser storage is available. Changing language, appearance
or text size does not repeat a check.

Use Tab and Shift+Tab for navigation, Enter or Space to activate a focused
control, and the browser's text-size preference to enlarge text. In the target field,
recent source starts only on a distinct Enter press, not a held-key repeat
or an input-method composition event. After
clearing a completed result, focus returns to **Diagnose connection**.
When the current address differs from the submitted one, or the recorded
explanation language differs from the interface, the existing report shows
a note. Recent source revisions include both visible notes in the result's
accessible description. This is tested markup and script behavior, not a
certification of any particular screen reader.

### Manage a completed report

| Action | What happens |
| --- | --- |
| Review the result | The **Diagnosis target** caption identifies the address originally checked. Editing the address field does not change the existing result. |
| Download JSON | Open **Technical details (JSON)** and choose **Download JSON**. The browser controls the save location. **Download requested** is not confirmation; verify the file. |
| Select JSON text | Focus the JSON region or choose **Select JSON text**. Ctrl+A or Command+A within that region selects only its existing text. Selection does not write to the clipboard. Copy manually if desired. |
| Share status only | Expand **Share status only**, then review the two-field JSON or localized text before explicitly copying or downloading it. |
| Print or save PDF | The print layout removes controls. Closing technical details only omits the raw JSON from the printout; other private findings may still print. |
| Clear or reload | **Clear result** removes the current findings and raw JSON, not the address field or previously saved files. Reloading also discards the displayed result. |

These actions reuse the completed report; they do not initiate another
network check. Full JSON and printed reports are not automatically
anonymized. When you need only the recorded status, prefer the status-only
summary. See [Reports and evidence](#reports-and-evidence).

### When the local interface cannot complete a check

The Web interface requires JavaScript. If scripts are disabled, its
local-page notice explains that no check can start. A Diagnose connection
button that remains disabled during local page initialization is not a
diagnosis of the entered address. Reload the local page once; if the
action is still unavailable, use the command-line help without running a
network check:

```sh
python -m netscope --help
python -m netscope diagnose --help
```

If NetScope cannot reach its local service, confirm that the server is
still running and the browser is on the same device. If the response
cannot be read, reload the page. A local service error does not establish
that the entered website is down. See the [report reference](docs/report-workflow.md)
for the distinction between local rate limiting and a received HTTP response.

## Language coverage

15 languages are available for the web interface, installation guides,
status-sharing guides, static offline CLI guide and saved-status text.
The generic saved-report read error follows the same explicit CLI locale.
The offline commands `guide --help` and `report-status --help` list the
English language names alongside their CLI codes without reading a report.
Use the CLI codes below, not the Web tags `uz-Latn` or `zh-Hans`.

| Language | CLI locale | Web language tag | Installation guide | Diagnosis explanations |
| --- | --- | --- | --- | --- |
| English | `en` | `en` | [English](INSTALL.txt) | English |
| Tajik | `tg` | `tg` | [Tajik](docs/quick-start-languages.md#tg) | Tajik |
| Russian | `ru` | `ru` | [Russian](docs/quick-start-languages.md#ru) | Russian |
| Uzbek (Latin script) | `uz` | `uz-Latn` | [Uzbek](docs/quick-start-languages.md#uz) | English fallback |
| Turkish | `tr` | `tr` | [Turkish](docs/quick-start-languages.md#tr) | English fallback |
| Spanish | `es` | `es` | [Spanish](docs/quick-start-languages.md#es) | English fallback |
| French | `fr` | `fr` | [French](docs/quick-start-languages.md#fr) | English fallback |
| German | `de` | `de` | [German](docs/quick-start-languages.md#de) | English fallback |
| Portuguese | `pt` | `pt` | [Portuguese](docs/quick-start-languages.md#pt) | English fallback |
| Italian | `it` | `it` | [Italian](docs/quick-start-languages.md#it) | English fallback |
| Indonesian | `id` | `id` | [Indonesian](docs/quick-start-languages.md#id) | English fallback |
| Azerbaijani (Latin script) | `az` | `az` | [Azerbaijani](docs/quick-start-languages.md#az) | English fallback |
| Simplified Chinese | `zh` | `zh-Hans` | [Simplified Chinese](docs/quick-start-languages.md#zh) | English fallback |
| Hindi | `hi` | `hi` | [Hindi](docs/quick-start-languages.md#hi) | English fallback |
| Japanese | `ja` | `ja` | [Japanese](docs/quick-start-languages.md#ja) | English fallback |

**Localized controls are not translated diagnostic prose.** Smart diagnosis
explanations are available only in English, Tajik and Russian. The other
12 interface languages explicitly disclose their English explanation fallback.
A completed report retains the language selected when its check began.
Web request-validation errors are also English, distinct from localized
interface guidance. CLI help and usage errors remain English; localized status text retains
the same canonical status code.

The application uses installed fonts and local language-specific fallbacks.
It neither bundles nor downloads fonts. Automated Unicode, layout and
local glyph checks do not certify every device or font, or replace independent
native-speaker editorial review.

## Command reference

Discover supported command options without starting diagnostics:

```bash
python -m netscope diagnose --help
python -m netscope report-status --help
python -m netscope guide --help
```

The existing network-check commands are `summary`, `diagnose`, `dns`,
`port`, `ping`, `ipv6` and `trace`. Their individual help pages describe
their supported inputs and options. An explicitly supplied host must not be
empty or whitespace-only; invalid input is rejected before a check or report
write. Use network checks only on systems you own or have permission to examine.

The existing offline report commands are `guide` (static help) and
`report-status` (one selected saved JSON report). These do not run network
checks. The [localized sharing guide](docs/status-sharing.md) contains
language-specific instructions and examples.

## How the diagnosis works

The existing smart diagnosis headline combines DNS resolution and HTTPS
reachability. It does not prove that the entire website or internet
connection is working.

The HTTPS check submits an initial HEAD request to Python's URL opener.
Its default redirect handling may issue further requests, including GET.
The recorded HTTP status is the response delivered by the adapter, not
necessarily the original address's response. NetScope adds no custom
retry or redirect loop.

### Read the status and findings together

| Recorded status | Interpretation |
| --- | --- |
| `healthy` | DNS and HTTPS reachability passed; a received HTTP error may still be present. |
| `limited` | Only one of DNS and HTTPS passed. Read the findings to distinguish them. |
| `problem` | Neither passed. A separate TCP or ping result may still be available. |

Missing ping results do not determine the headline. An absent numeric ping
measurement is not zero latency or zero packet loss. A failed ping is not
proof that the internet is down. Review the findings and check details, not
just the status. The [report reference](docs/report-workflow.md#interpret-existing-results)
preserves the detailed result and HTTP-response explanations.

## Reports and evidence

### Choose a report format

| Format or action | Purpose |
| --- | --- |
| Readable CLI output | A human-readable view of the existing values. |
| CLI JSON | Structured output through `--json`. |
| Local CLI file | Use the existing `--output PATH` option. The default follows the filename; `--save-format` can explicitly select JSON, text or Markdown when saving. |
| Browser JSON or print/PDF | Save the completed result locally through the browser's existing controls. |
| Status-only summary | Keep just the fixed status and caveat. The canonical JSON contains no addresses or other report fields. |

The full [report-saving reference](docs/report-workflow.md#save-and-read-local-reports)
covers filename and format rules, stdout/stderr behavior, failure exit
codes, encodings and file-overwrite cautions.

The [synthetic example report](report.example.json) illustrates existing
summary JSON, not a live measurement.

### Compare reports over time

Saved reports are snapshots; they do not refresh with the connection.
Keep separate filenames to preserve earlier observations. See the
[report snapshot and timing reference](docs/report-workflow.md#report-snapshots-and-timing).

### Read report timings

Individual check timings, ping round-trip times and total diagnosis duration
measure different things. None measures the full page-load time. The
[report reference](docs/report-workflow.md#report-snapshots-and-timing) explains the fields.

### Share only what is needed

A status-only summary includes a recorded status code and a fixed caveat.
It is not a full anonymized report, proof of current connectivity, or a
security assessment. A normal diagnosis with the existing `--status-only`
option still performs that requested diagnosis once when the required source
files are available; it only changes output presentation.

The message **Status-only report files are incomplete. Re-extract the complete NetScope source.**
means the source extraction is incomplete. Restore it before retrying.
This is an installation error, not a network result: `report-status` has not
opened the selected report, and
`diagnose --status-only` has not started the diagnosis. See
[installation instructions](INSTALL.txt).

For a report that is already saved, no new check is necessary. To try the
workflow before choosing any private file, use the [fictional status-only
example and offline walkthrough](docs/status-sharing.md#try-without-a-private-report).

#### Share the status of an already saved JSON report

From the chosen source directory, use one selected local file:

```bash
python -m netscope report-status "REPORT.json"
python -m netscope report-status "REPORT.json" --locale en --utf8
```

Replace `REPORT.json` with your own report's filename. Quote paths with
spaces and use `--` before a name starting with a dash. If the file is in
another folder, pass its quoted absolute path from the chosen source
directory; see the [source-only local-report example](docs/platform-verification.md#use-a-source-only-cli-with-a-report-in-another-folder).

- Input is one regular local UTF-8 JSON file of at most 1 MiB. The current
  reader accepts UTF-8 with or without one leading BOM, but not UTF-16.
  URLs, network shares, symlinks, directories and special files are not accepted.
- With no locale, output is the original two-field canonical JSON. An
  explicit locale selects human-readable fixed status text; `--utf8`
  preserves that text and the generic read error as UTF-8/LF and requires
  an explicit supported locale for this command.
- Missing or unrecognized recorded status gives `unavailable`. No new
  status is inferred, no report is created, and the selected input is not
  changed.
- Invalid or unreadable input files give a fixed generic error and exit 1
  without printing the file path or contents. Invalid command arguments
  return exit 2. An incomplete explicit
  output stream also exits 1; discard partial output.

See the [status-sharing guide in 15 languages](docs/status-sharing.md)
for localized instructions, exact controls, older-version guidance and
format/privacy limits. If you receive a status-only JSON file, see the
[recipient workflow](docs/status-sharing.md#read-a-received-status-only-json)
to read the same fixed status in your language without requesting the
original full report. Full reports may include hostnames, addresses,
findings and error details. Review the contents, screenshots and terminal
history before sharing anything.

## Privacy by design

- **Local application:** core functionality needs no account, mandatory cloud
  service, paid API, telemetry or background report upload.
- **Loopback server:** the web interface listens on `127.0.0.1` only.
- **User-selected saves:** the CLI writes reports only to the explicit output
  path. On POSIX filesystems that honor Unix permissions, a newly created
  output file is owner-only, subject to umask. Existing files retain their
  permissions while contents are replaced. Browser downloads and shell
  redirection follow their own platform rules.
- **No anonymity claim:** requested network checks reach their destinations
  and configured DNS resolver. Full reports are not automatically redacted.

## Security and responsible use

For security boundaries and reporting, read [SECURITY.md](SECURITY.md).
The existing local service does not accept arbitrary shell commands and
includes input validation, request-size and rate limits, local Host/Origin
checks, and restrictive browser security headers. These safeguards do not
turn the tool into a security assessment.

## Testing

Run the standard-library checks locally:

```bash
bash scripts/test.sh
```

Or use the Python checks directly:

```bash
python -m compileall -q netscope tests
python -m unittest discover -s tests -v
```

### Recorded offline verification

The source revision **`ad2751e`**, verified on December 24, 2026, passed the
following local tests. This is fixture evidence, not a live connectivity
benchmark or a certification for every operating system.

| Verification | Observed evidence |
| --- | --- |
| Native Linux | CPython 3.12 and 3.13, 158 tests per checkout and per independently extracted source ZIP. |
| Restricted-output archive | All 15 locales, canonical JSON and explicit UTF-8 under ASCII output streams; selected-file access and source-module provenance checked with synthetic files. |
| Offline Chromium | 1,746 grouped mocked browser checks, including 480 status-preview layouts and 120 accessible manual JSON selection layouts. |
| Status-sharing parity | 120 exact previews and 120 exact status-only downloads compared with actual local CLI output, independently on both Python versions. |
| Local glyphs | Resident Simplified Chinese, Hindi and Japanese glyph usage observed in Chromium; fonts are not bundled or fetched by the application. |

Browser regression tests use an existing local Playwright/Chromium
installation and fully intercepted fixtures. The standard-library test
suite requires no third-party packages. See [TESTING.md](TESTING.md) and
[platform verification](docs/platform-verification.md) for exact commands,
legacy-revision options and actual versus unverified environments.

Native Windows, macOS, physical Android/Termux devices, other Python
versions, other browsers, physical assistive technology and independent
native-speaker translation review require separate evidence. No live
network diagnosis was part of the recorded offline verification.

## Technology

| Component | Implementation |
| --- | --- |
| Core and CLI | Python 3.10+, standard library, argparse |
| Local web service | `http.server`, loopback only |
| Browser interface | HTML, CSS and vanilla JavaScript |
| Existing report files | JSON, TXT and Markdown; browser JSON and print/PDF |
| Local test suite | unittest and optional mocked-browser verification |

No frontend framework, database or mandatory backend service is required.

## Project structure

| Path | Responsibility |
| --- | --- |
| `netscope/cli.py`, `netscope/smart.py` | Existing CLI and diagnosis explanations |
| `netscope/web.py`, `netscope/static/index.html` | Local service and responsive interface |
| `docs/` | Installation, report workflow, privacy, platform and peer reference |
| `tests/`, `scripts/` | Local regression suites |
| `assets/` | Product illustration, concept artwork and actual interface screenshots |

## Peer comparison and roadmap

NetScope is a small, local-first troubleshooting toolkit. Other projects
have different purposes and deployment histories. The
[peer comparison](docs/peer-comparison.md) links to official references
and separates established capabilities from proposed improvements.
GitHub stars are a visibility signal, not proof of superiority or parity.

Current presentation and compatibility priorities are documented in the
[roadmap and acceptance criteria](docs/peer-comparison.md#priorities-and-acceptance).
Proposed work includes accessible browser report presentation, localized
in-app guidance and more offline platform evidence, not additional network
measurements or data collection.

## License

Released under the [MIT License](LICENSE).

<div align="center">

**Built by [Khayom1](https://github.com/Khayom1)**

[Repository](https://github.com/Khayom1/NetScope) | [Issues](https://github.com/Khayom1/NetScope/issues) | [Contributing](CONTRIBUTING.md)

*Network clarity, without the noise.*

</div>
