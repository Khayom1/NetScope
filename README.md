<div align="center">

<img src="assets/netscope-showcase.svg" alt="NetScope animated network diagnostics showcase" width="100%">

# NetScope

### See the path. Understand the problem.

**Local-first network troubleshooting, with source-based setup for Android (Termux), Linux, macOS and Windows**

[![MIT License](https://img.shields.io/badge/license-MIT-64d8c4?style=for-the-badge)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776ab?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Dependencies](https://img.shields.io/badge/dependencies-standard%20library-64d8c4?style=for-the-badge)](#technology)
[![Privacy](https://img.shields.io/badge/privacy-local--first-64d8c4?style=for-the-badge)](#privacy-by-design)

**[Quick start](#quick-start) · [Capabilities](#product-capabilities) · [Languages](#language-coverage) · [Web interface](#mobile-friendly-web-interface) · [Reports](#reports-and-evidence) · [Peer comparison](docs/peer-comparison.md) · [Testing](TESTING.md) · [Security](SECURITY.md)**

**15 interface languages · 15 installation and status-sharing guide languages · 15 offline CLI guide/status-text languages · 3 diagnosis-explanation languages**

[Read the multilingual installation guide](docs/quick-start-languages.md)

</div>

---

## The problem, made understandable

NetScope helps you understand connection problems using a command-line tool
and a mobile-friendly interface running on your own device. It separates
the evidence from the explanation, then lets you review or save a local
report. Start with the offline setup checks; a diagnosis runs only when
you explicitly request one.

No account, mandatory cloud service or third-party Python package is required.
The browser interface uses a local server and supports dark, light and
system appearance. Reports are not uploaded automatically.

**NetScope is a tool for ordinary troubleshooting, not a security scanner.**
Use it only on your own systems or those you are authorized to examine.
A successful check is not a security assessment.

## Product capabilities

| Capability | What NetScope does |
|---|---|
| **Smart diagnosis** | Checks DNS, TCP port 443, HTTPS response and optional ping; classifies common symptoms and suggests next steps. |
| **DNS lookup** | Resolves hostnames and returns the available IP addresses. |
| **TCP connectivity** | Tests whether a selected host and port accept a TCP connection. |
| **Ping** | Reports ICMP reachability and parses packet-loss and latency statistics when the system ping utility is available. |
| **IPv6 diagnostics** | Separates IPv6 DNS record availability from actual TCP/443 connectivity. |
| **Traceroute** | Displays responding route hops when the optional system utility is installed. |
| **Reports** | CLI: readable output and local JSON, TXT or Markdown files; optional status-only diagnostic output. Browser: local JSON download, status-only JSON or localized text copy/download and print/PDF. |
| **Mobile web UI** | Runs a responsive browser interface on the same device through a loopback-only local server. |
| **Multilingual experience** | 15 web-interface, installation-guide, status-sharing guide and offline CLI guide/status-text languages; smart diagnosis explanations in Tajik, Russian and English. See [language coverage](#language-coverage). |

## How the diagnosis works

<ol>
<li><strong>DNS resolution</strong> — can the hostname be resolved to an address?</li>
<li><strong>TCP port 443</strong> — can the device establish a secure-port connection?</li>
<li><strong>HTTPS request</strong> — does the destination return an HTTP response?</li>
<li><strong>Ping</strong> — does ICMP respond, and what latency or packet loss is reported?</li>
<li><strong>Interpretation</strong> — combine the evidence into a bounded diagnosis and suggested next steps.</li>
</ol>

A failed ping is **not** treated as proof that the internet is down. Firewalls, carriers and destination servers can block ICMP while DNS, TCP and HTTPS continue to work. A ping summary with 100% packet loss is reported as no replies, separately from an unavailable ping command.

### Read the status and findings together

The headline summarizes that device's DNS and HTTPS checks for the entered
host. It does not say that the whole site or internet connection is working.

| Report status | Meaning |
|---|---|
| **Healthy** (`healthy`) | Both DNS and the HTTPS reachability check passed. A server may still return an HTTP error such as 404 or 503. Read the HTTP finding before concluding that a page works. |
| **Limited** (`limited`) | Only one of DNS and HTTPS passed. The findings show which check did not pass; an HTTPS response does not cancel a local DNS failure. |
| **Problem** (`problem`) | Neither DNS nor HTTPS passed. The separate TCP or ping checks can still report a reply without proving that HTTPS works. |

In the web interface, expand **Technical details** to see each check. In a
JSON report, look at `findings` and `checks.https.status_code` (if present),
not just `status`. Missing ping results do not determine the headline.

<details>
<summary>Additional reference: interpreting existing results</summary>

If the local DNS check fails but HTTPS receives an HTTP response, smart diagnosis marks the result as limited and explains both observations. A response shows reachability for that request, even when the HTTP status is an error.
When DNS resolves and HTTPS receives a response even though the separate direct TCP/443 check failed, the explanation reports both facts. The HTTPS reachability result and raw TCP result stay separate.
When the direct TCP check connects but the HTTPS library reports a timeout, smart diagnosis names the timeout and suggests retrying rather than treating it as an unspecified failure.
If the HTTPS check returns HTTP 405, NetScope explains that the resource refused its HEAD request. It does not request the page a second time or assume a normal browser load will fail.
If the HTTPS check returns [HTTP 429](https://www.rfc-editor.org/rfc/rfc6585.html#section-4), NetScope explains that the service limited requests and suggests waiting. It does not retry automatically or treat the response as a connection failure.
When the HTTPS check ends on a [redirect status (301, 302, 303, 307 or 308)](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.4), the report distinguishes the received response from a confirmed final page. This explanation does not change how the check handles redirects.
[HTTP 504](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.6.5) is a received HTTPS response: the service reports that its gateway did not get a timely reply from another server. This is different from NetScope waiting for a response and timing out.

</details>

## Quick start

### Requirements

- Python 3.10 or newer.
- Git, if you clone the project; otherwise extract the complete source archive.
- No third-party Python packages are required for the core toolkit.

### Android — Termux

```bash
pkg update
pkg install python git
git clone https://github.com/Khayom1/NetScope.git
cd NetScope
python -m netscope --version
python -m netscope --help
```

### Linux, macOS and Windows (source checkout)

```bash
git clone https://github.com/Khayom1/NetScope.git
cd NetScope
python -m netscope --version
python -m netscope --help
```

From the checkout, `python -m netscope` accepts the same commands and options as
`python -m netscope.cli`. Try `python -m netscope --help` or
`python -m netscope --version` to check the setup without sending any requests.
In this source revision, running the CLI with no arguments also displays help
without sending requests. If an older script relied on a bare invocation to
start a summary, use the explicit `summary` command instead.

For a short offline guide to local reports, privacy and status-only sharing,
run `python -m netscope guide` (English by default) or
`python -m netscope guide --locale tg`. It prints static guidance without
opening a report, writing a file or running diagnostics. If a non-UTF-8
output encoding shows escaped characters, use
`python -m netscope guide --locale tg --utf8` with a UTF-8-aware reader.
The explicit option emits the same guide text as UTF-8 with LF line endings;
it does not change your terminal encoding or guarantee font support.
If the explicit UTF-8 stream cannot accept the complete output, the command
exits with code `1` rather than retrying or silently escaping it. Partial
bytes may already have been delivered; check the exit code before using
the output.

See [INSTALL.txt](INSTALL.txt) for source archives, platform-specific Python launchers, and the offline local-page setup check. The [installation guide is available in 15 languages](docs/quick-start-languages.md). The setup commands above do not run diagnostics.

Ping and route tracing use platform-specific command-line flags. Windows uses its built-in `tracert` command; Linux, macOS and Android/Termux use `traceroute` (install it on Termux with `pkg install traceroute` if it is missing).

## Mobile-friendly web interface

Start the local web interface:

```bash
python -m netscope.web
```

Open **http://127.0.0.1:8765** in a browser on the same device.

The web server binds to loopback only. It is not a public website and is not exposed as a LAN service.

### Language coverage

The current source supports 15 web-interface and installation-guide languages, with distinct coverage for diagnosis explanations:

| Web interface | Installation guide | Smart diagnosis explanations |
| --- | --- | --- |
| Тоҷикӣ — Tajik (`tg`) | [Тоҷикӣ](docs/quick-start-languages.md#tg) | Tajik |
| Русский — Russian (`ru`) | [Русский](docs/quick-start-languages.md#ru) | Russian |
| English (`en`) | [English](INSTALL.txt) | English |
| O‘zbekcha — Uzbek, Latin (`uz-Latn`) | [O‘zbekcha](docs/quick-start-languages.md#uz) | English fallback |
| Türkçe — Turkish (`tr`) | [Türkçe](docs/quick-start-languages.md#tr) | English fallback |
| Español — Spanish (`es`) | [Español](docs/quick-start-languages.md#es) | English fallback |
| Français — French (`fr`) | [Français](docs/quick-start-languages.md#fr) | English fallback |
| Deutsch — German (`de`) | [Deutsch](docs/quick-start-languages.md#de) | English fallback |
| Português — Portuguese (`pt`) | [Português](docs/quick-start-languages.md#pt) | English fallback |
| Italiano — Italian (`it`) | [Italiano](docs/quick-start-languages.md#it) | English fallback |
| Bahasa Indonesia — Indonesian (`id`) | [Bahasa Indonesia](docs/quick-start-languages.md#id) | English fallback |
| Azərbaycanca — Azerbaijani, Latin (`az`) | [Azərbaycanca](docs/quick-start-languages.md#az) | English fallback |
| 简体中文 — Simplified Chinese (`zh`, browser language tag `zh-Hans`) | [简体中文](docs/quick-start-languages.md#zh) | English fallback |
| हिन्दी — Hindi (`hi`) | [हिन्दी](docs/quick-start-languages.md#hi) | English fallback |
| 日本語 — Japanese (`ja`) | [日本語](docs/quick-start-languages.md#ja) | English fallback |

**Translated controls do not imply translated diagnostic prose.** Select a
language in the web interface to translate its controls and status
messages. In the twelve other interface locales, a visible notice explains that
new diagnosis explanations use English. The existing service continues
to generate explanation prose in `tg`, `ru` or `en`; CLI help and usage
errors remain English. The generic saved-report read error follows an explicit
supported `report-status --locale`.
The offline `guide --locale` command and saved-report status text support
15 languages: English (`en`), Tajik (`tg`), Russian (`ru`), Uzbek Latin
(`uz`), Turkish (`tr`), Spanish (`es`), French (`fr`), German (`de`),
Portuguese (`pt`), Italian (`it`), Indonesian (`id`), Azerbaijani
Latin (`az`), Simplified Chinese (`zh`), Hindi (`hi`) and Japanese (`ja`).
The generic saved-report read error follows the same 15 explicit CLI locales.
A completed report retains the language chosen when its check began;
changing the interface language does not translate that report or send
another request. The explanation-language note identifies the language
when it differs from the current interface.
The interface uses locally installed fonts, including language-specific
glyph fallbacks where available; it neither bundles nor downloads fonts.
Unicode and layout checks are local fixture evidence, not certification of
every device's glyph coverage or an independent native-speaker language review.

### Appearance

Choose Dark, Light or System in **Appearance**. System follows the device's
color preference. NetScope remembers these display settings in the browser
when local storage is available; otherwise they apply to the current page.
Changing appearance does not run a new diagnosis.

<p align="center">
  <img src="assets/netscope-mobile-interface.jpg" alt="NetScope's first-visit mobile interface in Tajik, showing language and appearance selectors, an empty address field, and the Diagnose connection button." width="390">
</p>

<sub>Screenshot of the actual first-visit interface in a mobile-sized browser (390 × 844), captured from source revision <code>f3a4249</code> offline without diagnostics. The animated SVG above and the <a href="assets/netscope-preview.png">concept artwork</a> are illustrations, not screenshots or live network dashboards.</sub>

### Use the interface with a keyboard

Use Tab and Shift+Tab to move between the controls. A visible outline marks
the current keyboard focus in either light or dark mode.
Enter or Space activates a focused button or the **Technical details**
disclosure.

After clearing a completed result, focus returns to **Diagnose connection**.
NetScope also follows the browser's text-size preference. You can enlarge
text through your browser's display settings.

### Match a completed report to its address

The **Diagnosis target** caption identifies the address used for the
displayed report. Editing the address field does not change an existing
report or its downloadable JSON. If you type a different address, check the
caption before saving or printing so you don't mistake the earlier result
for a new one. The next diagnosis replaces the displayed report.

### Save JSON from the browser

When a diagnosis finishes, open **Technical details (JSON)** and choose
**Download JSON**. This requests a download of the displayed result without
another network check. The suggested filename is `netscope-report.json`;
it omits the entered address, but the JSON contents can still reveal it.

**Download requested** means NetScope asked the browser to save the file;
it does not confirm the save completed. Check your browser's downloads
to verify the file is present. If you see **Download unavailable**, choose
**Select JSON text** to focus and select the existing full JSON, then use
your browser or device's normal copy action. You can also focus the JSON
area and press Ctrl+A (Command+A on macOS) to select only that area.
Selection does not write to the clipboard, create another file or run a
new check. Full JSON can contain private addresses and other report
details; review it before sharing. Use **Share status only** instead when
just the recorded status is needed.

The displayed result is held in the current page, not a saved report
history. Reloading the page removes the displayed diagnosis, even when
your language and appearance preferences are remembered. Verify you have
a saved copy before reloading if you need those findings later.

Your browser controls where the file is saved. The private file creation
mode used by the command-line tool does not apply to browser downloads.
Review the JSON before sharing it, and check the access permissions of any
saved copy.

### Share just the completed status

Expand **Share status only** beneath the completed result and review
the preview before copying or downloading. In **Summary format**, the
default **JSON (EN)** gives two fixed fields, and **Text**
gives the same canonical status and caveat in the interface language.
The read-only preview adapts to its contents and available space; browsers
without native content-based sizing use a local layout fallback. The summary
text and export bytes are unchanged.
Suggested filenames are `netscope-status.json` and `netscope-status.txt`;
a new check or clear resets the choice to JSON. Both omit addresses and
other report details, do not rerun the diagnosis, and are not anonymized
full reports.
See the [status-sharing guide in 15 languages](docs/status-sharing.md)
for the exact controls, older-version fallback and local saved-JSON
workflow.

### Print a report or save it as a PDF

Use the browser's Print or Save as PDF action after the diagnosis finishes.
The print layout removes controls and keeps the result readable on a white
background, even when the screen uses a dark theme.

Close **Technical details (JSON)** for a shorter printout, or leave it open
to include the raw JSON. Closing it is not redaction: the report heading,
address from the displayed report and findings still print. Review the preview
for private information and check where the browser will save or send the
document.

### Clear a result on a shared screen

After a diagnosis finishes, **Clear result** removes its findings and raw
JSON from the current tab without starting another check. It does not empty
the address field. If the address is private, clear that field separately
before sharing your screen or handing over the device.

This does not delete any report files, screenshots or copies you saved
elsewhere. Review those separately before sending them.

### When the browser cannot complete a diagnosis

If the panel says it cannot reach the **local NetScope service**, check that
NetScope is still running and that the browser is open on the same device.
If the panel cannot read the service response, reload it and try again. These
messages do not tell you whether the site you entered is down.

If the panel itself says **Too many requests**, wait a minute before trying
again. This is a local limit. An **HTTP 429 in the diagnosis findings**,
instead, means an HTTPS response was received and the destination reported
its own request limit.

## Command reference

### Smart diagnosis

```bash
python -m netscope.cli diagnose example.com
python -m netscope.cli diagnose example.com --lang tg
python -m netscope.cli diagnose example.com --lang ru
python -m netscope.cli diagnose example.com --lang en
python -m netscope.cli diagnose example.com --output diagnosis.json
```

### Individual checks

```bash
# Quick report
python -m netscope.cli summary

# DNS lookup
python -m netscope.cli dns github.com
python -m netscope.cli dns github.com --ipv6

# TCP port
python -m netscope.cli port github.com 443

# Ping
python -m netscope.cli ping 1.1.1.1 --count 4

# IPv6 DNS + connectivity
python -m netscope.cli ipv6

# Route tracing (requires the optional traceroute utility)
python -m netscope.cli trace github.com
```

Add `--json` for structured terminal output or `--output PATH` to save a local report. Run `python -m netscope diagnose --help` (or use another subcommand) for help without running diagnostics. See [Reports and evidence](#reports-and-evidence) for using both flags in scripts.

## Reports and evidence

```bash
python -m netscope.cli dns localhost --json --output report.txt
```

- **Terminal:** `--json` puts one JSON document on stdout. With `--output`, the save confirmation goes to stderr. Without `--json`, the confirmation stays on stdout. Readable terminal output indents extra lines beneath their value's field label; JSON and saved reports keep the original values. If the terminal encoding cannot represent some characters, JSON uses Unicode escapes to preserve its values. Readable reports and save messages also escape characters the terminal cannot display; saved files stay in UTF-8. If a pipe closes before diagnostic output can be delivered, the CLI exits with code `1` without a Python traceback.
- **File:** A filename ending in `.json` (case-insensitive) saves JSON. Other filenames save a readable report, even when terminal output is JSON. Use `--save-format json`, `--save-format text`, or `--save-format markdown` with `--output` to override the filename rule. This does not change terminal output. Markdown keeps the original result as a literal code block with a review-before-sharing warning; it does not redact or send anything. Report files use UTF-8 with LF line endings on all platforms. Use different paths if you also redirect stdout to a file. Specify `--output` at most once, or omit it if you do not want a file. A repeated option, an explicitly empty path, or a directory-style path (such as `reports/`, `reports/.`, or `reports/..`) is a usage error (exit `2`) before diagnostics run. To save into an existing folder, include a filename, for example `--output reports/diagnosis.json`.
- **Exit status:** If saving fails (for example, the destination is a directory or its parent does not exist), NetScope prints a save error to stderr and exits with code `1`. If a quoted `~` path cannot be expanded, use a full path. The diagnostic result already printed on stdout is still usable. A successful exit does not mean connectivity passed; examine the result fields. Pressing Ctrl+C cancels with exit code `130` and a short message on stderr.

The [example summary report](report.example.json) shows the output of `summary --json` with synthetic addresses and timings. Its `https_1_1_1_1.open` field reports TCP reachability, not a successful HTTPS response.

### Compare reports over time

A saved report shows what that run observed. It does not refresh when the
connection changes. If you are checking whether a problem still happens,
run a fresh diagnosis on the same device and record the time and network
you used. Save the new report under a different filename if you want to keep
both: saving to the same path replaces the older file.

### Read report timings

These numbers measure different things. In a smart diagnosis JSON report:

| Field | What it measures |
|---|---|
| `duration_ms` | Total time spent on the diagnosis, including all checks and any timeouts. |
| `checks.dns.elapsed_ms` and `checks.tcp_443.elapsed_ms` | Time spent on each individual DNS lookup or TCP connection attempt, including a failed attempt. |
| `checks.ping.statistics.avg_ms` | Average ping round-trip time, if the local command reports it. A missing value is not zero latency. |

A slow ping or timeout can make the diagnosis take longer. None of these
figures measures how long a page takes to load: the HTTPS check asks for
response headers, not the full page.

### Share only what is needed

For a support message, start with only what is needed. If a report is already
open, you can copy its status label without running another check. If you
choose to run a normal diagnosis on a system you are authorized to check,
add `--status-only` to the existing CLI `diagnose` command. It displays
and, with `--output`, saves only the existing summary status and a fixed
caveat. The normal diagnosis runs once; this option changes presentation,
not the checks it performs.

A status-only report contains a fixed `healthy`, `limited`, `problem` or
`unavailable` label and a note that it is not a full report or a security
assessment. It does not contain the address, findings, error text or other
report fields. You can use the usual JSON or readable output options; the
saved file still uses the existing report-saving rules. The local save
confirmation is separate from the shareable output. This is a new short
summary, **not an anonymized full report** or a way to remove information
from an existing file. Review what you share, including any terminal
history that may contain the address you typed.

#### Share the status of an already saved JSON report

To get the same short summary from an existing local JSON report without
running another diagnosis, use:

```bash
python -m netscope report-status REPORT.json
```

Replace `REPORT.json` with the one report file you chose on your device
(quote the path if it contains spaces; use `--` before a name starting
with a dash). If the report is in another directory, launch from your chosen
source folder and pass its quoted absolute path; see the
[source-only local-report example](docs/platform-verification.md#use-a-source-only-cli-with-a-report-in-another-folder).
The command opens only a regular UTF-8 JSON file of at most
1 MiB. URLs, network-share paths, symlinks, directories and other special
files are not accepted; choose a file stored locally, not a remote mount.

By default, only the fixed status code and English caveat are written to
stdout as the original two-field JSON. For human-readable text in a preferred
language, supply an explicit locale:

```bash
python -m netscope report-status REPORT.json --locale tg
```

The text option supports `en` (English), `tg` (Tajik), `ru` (Russian),
`uz` (Uzbek, Latin), `tr` (Turkish), `es` (Spanish), `fr` (French),
`de` (German), `pt` (Portuguese), `it` (Italian), `id` (Indonesian),
`az` (Azerbaijani, Latin), `zh` (Simplified Chinese), `hi` (Hindi) and
`ja` (Japanese). It shows the unchanged canonical
status code alongside a translated label and the same caveat. This is
only a presentation of the stored status, not a translation or new
diagnosis of the full report. CLI help and usage errors remain English.
Omit `--locale` when a script expects the canonical JSON format. For a
UTF-8-aware reader, `python -m netscope report-status REPORT.json --locale tg --utf8`
emits the same localized text (and fixed read-error message on stderr) as
UTF-8 with LF line endings, even if the environment uses a different output
encoding. Without `--utf8`, the original encoding/escape fallback is unchanged.
The option requires a supported explicit locale, never changes JSON or status
codes, and does not create a file or read an additional report.

A report without a recognized summary status produces `unavailable`; its other
fields are not used to make a new diagnosis. This does not verify who
created the file or whether its recorded status is accurate or current.
Unreadable, malformed or oversized files produce the same generic error
(exit `1`) without printing the path or report contents. With an explicit
supported `--locale`, this message is translated; without a locale, the
original English error and canonical JSON output are unchanged. No output
file is created, no input is changed, and no request or diagnostic is made.

For more detailed support, share only a relevant finding or HTTP code
rather than the full report. Before sharing a saved file or screenshot,
review it for hostnames, IP addresses and error text.

The entered host can appear more than once: in the top-level `host`, in the
DNS, TCP and ping results under `checks`, and in raw ping output or error
messages. Also check `checks.dns.addresses` for resolved IP addresses. NetScope
does not anonymize reports. Review a redacted copy before sending it and keep
the original on your device.

## Privacy by design

- **No account** — core diagnostics do not require registration.
- **No telemetry** — no analytics, tracking pixels, or background report uploads.
- **Local web server** — binds to `127.0.0.1` only.
- **Local reports** — files are written only to the destination you specify.
  On POSIX filesystems that honor Unix permissions, new `--output` files give access only to the owner (subject to umask).
  Saving to an existing filename replaces its contents but keeps its permissions.
  To keep an earlier report or start a private one, choose a new filename in your own directory.
  This does not apply to shell redirection of stdout or replace Windows access controls.
- **No mandatory cloud** — no paid API or remote service is required.
- **No root requirement for core checks** — standard DNS, TCP and HTTPS checks use Python's standard library.

Network checks necessarily contact the destination you enter. DNS queries use the resolver configured on your device. NetScope does not make those requests anonymous.

## Security and responsible use

Use NetScope only on systems you own or have explicit permission to test. Its checks are bounded diagnostics, not a penetration test, vulnerability assessment, or guarantee of service availability.

- No arbitrary shell command is accepted by the web API.
- Host and parameter inputs are validated.
- The local web service applies request-size and rate limits.
- Local Host and request Origin checks help prevent unintended cross-origin use.
- The service sends restrictive browser security headers.

Read [SECURITY.md](SECURITY.md) for reporting guidance and security boundaries.

## Testing

Run the repository's local test script:

```bash
bash scripts/test.sh
```

Or run the checks directly:

```bash
python -m compileall -q netscope tests
python -m unittest discover -s tests -v
```

The test suite uses Python's standard library and does not require paid CI or external packages. Unit tests do not replace manual testing on every supported operating system.

See [TESTING.md](TESTING.md) for the test procedure and optional network smoke tests.
The [platform verification guide](docs/platform-verification.md) records actual Linux
CPython 3.12 and 3.13 checkout and extracted-source ZIP checks; other Python versions,
operating systems and physical devices require their own verification.
For this revision, the [restricted-output archive regression](docs/platform-verification.md#reproduce-the-restricted-output-regression)
tests all 15 locales and explicit `--utf8` under ASCII stream encodings by
default. The linked guide documents explicit legacy-revision options. Source-launch provenance
and selected-file access are tested with synthetic local reports. Browser
fixture registration synchronization is a test-only reliability check, not
a change to product networking.

## Technology

- **Language:** Python 3.10+
- **Core:** Python standard library
- **CLI:** argparse
- **Web server:** `http.server`
- **Web interface:** HTML, CSS and vanilla JavaScript
- **Network operations:** socket, urllib, and optional system ping/traceroute utilities
- **Reports:** JSON, TXT and Markdown (CLI); JSON and browser print/PDF (web interface)
- **Tests:** unittest

No frontend framework, database, cloud backend, or third-party Python dependency is required.

## Project structure

```text
NetScope/
├── netscope/
│   ├── cli.py              # Network checks and command-line interface
│   ├── smart.py            # Evidence-based diagnosis and explanations
│   ├── web.py              # Loopback-only local web server
│   └── static/
│       └── index.html      # Responsive multilingual web interface
├── docs/
│   ├── quick-start-languages.md # Localized setup guides
│   ├── peer-comparison.md       # Evidence-based peer reference and UX priorities
│   ├── platform-verification.md # Actual and unverified platform evidence
│   └── status-sharing.md        # Privacy-conscious sharing guide in 15 languages
├── tests/                  # Unit tests
├── scripts/test.sh         # Local quality checks
├── assets/
│   ├── netscope-showcase.svg        # Product illustration
│   ├── netscope-preview.png         # Concept artwork
│   └── netscope-mobile-interface.jpg # Actual first-visit UI screenshot
├── SECURITY.md
├── TESTING.md
└── README.md
```

## Peer comparison and roadmap

NetScope is a deliberately small, local-first troubleshooting tool. Other
open-source projects have different purposes, rich presentation options and
longer deployment histories. Our [peer comparison](docs/peer-comparison.md)
links to their official documentation, records what NetScope already offers,
and separates observed limitations from proposals. GitHub stars are a
visibility signal, not proof of best-in-class quality or feature parity.

Already implemented and verified with local fixtures: improved first-visit
placeholder contrast and language/appearance control height; CLI status-only
output and historic saved-JSON status extraction; browser status-only
copy/download; and a [platform verification guide](docs/platform-verification.md)
with observed Linux results and separate untested environments.

Near-term **proposed** user-experience priorities:

1. Make human-readable browser report export easier while keeping JSON and
   print/PDF options.
2. Add concise localized in-app usage and report-management guidance.
3. Record more actual offline compatibility results by platform and browser.

The implemented changes and remaining acceptance criteria are in the
[peer comparison](docs/peer-comparison.md#priorities-and-acceptance).
The proposed work concerns presentation, documentation and offline quality
checks; it does not expand network measurements or data collection.

## License

NetScope is released under the [MIT License](LICENSE).

<div align="center">

**Built by [Khayom1](https://github.com/Khayom1)**

[Repository](https://github.com/Khayom1/NetScope) · [Issues](https://github.com/Khayom1/NetScope/issues) · [Contributing](CONTRIBUTING.md)

*Network clarity, without the noise.*

</div>
