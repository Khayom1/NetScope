# NetScope — peer comparison and user-experience roadmap

**Research checked 24 December 2026.** This is a comparison of representative,
well-known open-source network-troubleshooting projects, not a global
ranking, certification or benchmark of diagnostic accuracy. Their purposes
differ. GitHub stars are rounded public visibility figures from the official
repositories on the research date, not install counts, active users or a
measure of quality. We reviewed public project documentation; we did not
run their network tests.

## Reference projects

| Project | Public GitHub stars | Documented presentation / usability strengths |
| --- | ---: | --- |
| [LibreSpeed](https://github.com/librespeed/speedtest/) (LGPL-3.0) | ~15.4k | Browser-first, mobile-friendly, classic and modern designs. Its [documentation](https://github.com/librespeed/speedtest/blob/master/doc.md) explains optional result sharing and telemetry. Different deployments have different privacy settings; do not assume every service is local or private. |
| [gping](https://github.com/orf/gping) (MIT) | ~12.8k | A compact visual terminal experience, adjustable colors and simpler graph characters, with documented packages for several operating systems. |
| [iperf3](https://github.com/esnet/iperf) (BSD-3-Clause) | ~9.0k | Clear human-readable and structured JSON reporting. [Official ESnet documentation](https://software.es.net/iperf/) explicitly distinguishes supported operating systems from environments where users have reported success. |
| [Trippy](https://github.com/fujiapple852/trippy) (Apache-2.0) | ~8.3k | Customizable terminal presentation, keyboard shortcuts and color themes; its [locale reference](https://trippy.rs/reference/locale/) lists 12 locale entries, including English and Russian but not Tajik. See its [theme reference](https://trippy.rs/reference/theme/). |
| [MTR](https://github.com/traviscross/mtr) (GPL-2.0) | ~3.4k | A portable technical terminal/reporting experience. Its [official manual source](https://github.com/traviscross/mtr/blob/master/man/mtr.8.in) documents readable reports and JSON, CSV and XML formats. |

We use these references for understandable interfaces, report usability,
accessibility, localization and honest installation documentation, not to
copy their measurement methods or add network-scanning capabilities.

## What NetScope already provides

| Area | Current source |
| --- | --- |
| Interface | Responsive local browser page, light/dark/system appearance, persistent language and appearance settings where browser storage permits. |
| Localization | The [15-language installation guides](quick-start-languages.md) include Tajik, Russian, English, Uzbek (Latin), Turkish, Spanish, French, German, Portuguese, Italian, Indonesian, Azerbaijani (Latin), Simplified Chinese, Hindi and Japanese. The current source's interface selector, static offline local-report guide and fixed saved-report status text support the same 15 languages. Diagnosis explanation prose remains Tajik, Russian and English; other interface locales use English explanations with an explicit notice. CLI help and usage errors remain English; the generic saved-report read failure follows an explicit supported locale. |
| Reports | Existing CLI JSON, TXT and Markdown saves, with an opt-in fixed status-only output and offline status extraction from a selected JSON report (unchanged canonical JSON by default; opt-in fixed text in all 15 supported locales); browser JSON download, separate status-only canonical JSON or fixed localized text copy/download and standard print/PDF. The report is a snapshot, not live history. The download request does not guarantee file creation; verify the browser download before clearing or reloading. |
| Accessibility | Native labeled controls, visible keyboard focus, language metadata, responsive reflow, status announcements, text-size support, improved placeholder contrast, 44px preference controls and print layout. Tests cover synthetic viewport, language and accessibility-tree behavior, not every assistive technology or physical device. |
| Privacy | Local-only browser server, no account or background report upload, user-requested file export. Reports may contain private addresses, findings or error text; current full exports are not automatically anonymized. |
| Portability | Python 3.10+ standard-library core; documented source checkout/ZIP setup. Guarded Linux tests exercise extracted source, help/version and loopback static-page setup. See the [platform verification guide](platform-verification.md). Actual Windows, macOS, Android handset, Firefox, WebKit and physical assistive-technology validation must be recorded separately before claiming those checks passed. |

NetScope's Tajik-first experience, small source-based setup and local report
workflow are meaningful differentiators, not proof that it is better than
every other project. See [the language coverage table](../README.md#language-coverage),
[installation instructions](../INSTALL.txt) and [test guide](../TESTING.md).

## Priorities and acceptance

The table distinguishes **implemented and fixture-tested** work from
remaining proposals. Work stays within presentation of an already-produced
local report, privacy, accessibility, documentation or offline tests.

| Priority | Improvement / state | Acceptance criteria (synthetic data only) |
| ---: | --- | --- |
| 1 | First-visit readability and control comfort — implemented | In a read-only Chromium fixture on baseline main `1be4f321`, the dark-theme placeholder contrast was **3.904:1** versus **4.608:1** in light mode (390 × 844, three original UI locales); language and appearance selectors were 38 CSS pixels tall. Aim for at least 4.5:1 contrast in both themes per [WCAG 2.2 SC 1.4.3](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html), and a comfortable 44 CSS pixel control height where practical (a design target, not a claim that 38px violates [SC 2.5.8](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum)). Earlier mocked Chromium tests across nine locales verified minimum placeholder contrast of 7.748:1 (dark) and 8.233:1 (light), shortest selector height 44px, narrow/reflow and forced-color layouts without diagnoses. Actual device testing is separate. |
| 2 | Local browser status-only sharing — implemented | The CLI and browser now share the same fixed status vocabulary and caveat. An explicit user action exports only a fixed, already displayed status label and a caveat that this is not a full report. Do not include address, raw fields, free-text findings or hidden metadata; do not call it a fully anonymized report. Synthetic sentinel tests verify both the local copy and downloaded summary, original full report unchanged, with no additional request or upload. See the [15-language sharing guide](status-sharing.md); actual OS clipboard and handset behavior are separate checks. |
| 3 | Human-readable browser report export — proposed | Offer a local readable TXT/Markdown presentation of existing report values alongside JSON and print/PDF, with a privacy warning. Preserve Unicode and source JSON; distinguish a requested download from a confirmed save. Verify local files from synthetic fixtures across all UI locales. No automatic export or upload. |
| 4 | Localized interface guidance — proposed | Explain that informational capability cards are not separate web actions. Provide concise help for appearance, keyboard navigation, report review/save, clearing and snapshot lifetime. All supported UI locales must have accurate help; switching language or opening help must never start a check. Verify keyboard traversal and narrow layouts. |
| 5 | Honest offline compatibility matrix — guide implemented; native testing outstanding | Record exact source revision, platform/browser, fixture-based help/version, local static-page setup, mocked Unicode file/report tests and observed outcomes. Distinguish tested, untested and known limitations; never claim success for unavailable devices or browsers. No live network test is required for this acceptance. |

These priorities do not change the scope of authorized diagnostics. They do
not call for new network collection, remote analysis, discovery, scanning
or detection. No telemetry, cloud upload or paid service is needed to
validate the proposed presentation work.
