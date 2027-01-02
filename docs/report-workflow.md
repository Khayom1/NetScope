# Report interpretation and local workflow

[Main README](../README.md) | [Status sharing in 15 languages](status-sharing.md) | [Platform evidence](platform-verification.md) | [Testing](../TESTING.md)

This reference describes existing ordinary troubleshooting results and local
report handling. It does not add any diagnostic, network collection or
security-assessment capability. Use network checks only on systems you own
or have permission to examine.

## Interpret existing results

Smart diagnosis combines existing DNS resolution, TCP port 443, HTTPS
response and optional ping observations into a bounded headline and
explanations. An individual check is not evidence that every other check
succeeded. Missing ping results do not determine the headline.

| Report status | Meaning |
| --- | --- |
| Healthy (`healthy`) | Both DNS and the HTTPS reachability check passed. A server may still return an HTTP error such as 404 or 503. Read the HTTP finding before concluding that a page works. |
| Limited (`limited`) | Only one of DNS and HTTPS passed. The findings show which check did not pass; an HTTPS response does not cancel a local DNS failure. |
| Problem (`problem`) | Neither DNS nor HTTPS passed. Separate TCP or ping checks can still report a reply without proving that HTTPS works. |

A failed ping is not proof that the internet is down. Firewalls, carriers and
destination servers may block ICMP while DNS, TCP and HTTPS continue to work.
A summary with 100% packet loss is reported as no replies, separately from
an unavailable ping command. The existing ping and route-tracing operations
use platform-specific system utilities: Windows uses `tracert` for route
tracing; Linux, macOS and Android/Termux use the optional `traceroute`
utility. See [installation guidance](../INSTALL.txt) for platform setup.

In the existing interface, expand **Technical details (JSON)** to review
the completed report. In its JSON, read `findings` and
`checks.https.status_code` (when present), not just `status`.
These are observations for the entered address and the recorded run, not a
guarantee that a whole website or the internet is working.

If the recorded status is missing, blank, non-string or unfamiliar, newer
Web revisions display the localized **Recorded status unavailable** label
with neutral styling and announcement. The fixed status-only summary uses
`unavailable`, not `limited`. This is a presentation fallback, not a fourth
network diagnosis outcome. Individual recorded checks may still be useful;
review the original JSON locally rather than infer partial reachability.
Older interfaces may label missing status differently, so consult the
saved report and the source revision before comparing results.

### Individual check cards: recorded failure versus missing evidence

Read the boolean recorded for each check rather than treating all missing
fields as failures:

| Card | Field in the completed JSON |
| --- | --- |
| DNS | `checks.dns.ok` |
| TCP 443 | `checks.tcp_443.open` |
| HTTPS | `checks.https.ok` |

Recent Web revisions show the localized passed or failed label only for
literal JSON `true` or `false`, respectively. A missing check, `null`,
string such as `"false"`, or numeric value is **Result unavailable**
on newer Web revisions, not evidence of a failed or successful check.
Older interfaces may use **Recorded status unavailable** for an
individual card too. The overall diagnosis headline and status-only
summary describe the separately recorded report status, not an
aggregation of these presentation labels. For example, in a report
with no recognized overall status, DNS can still have `ok: true`,
TCP can have `open: false`, and HTTPS can have no recorded outcome.
The headline stays unavailable while the individual cards show passed,
failed and unavailable respectively. Read the original fields rather
than assigning one result to all three.

Ping still uses its existing packet-loss and reply guidance. This change
only affects the presentation; it does not rewrite the JSON or recompute
the overall diagnosis. Older interfaces may show different labels for
missing fields. Check the actual report and source revision when in doubt.

### HTTP and local-service caveats

Smart diagnosis submits an initial HEAD request to Python's
`urllib` opener. The adapter's default redirect handling may follow
a redirect with a GET request, and a redirected request may reach
another destination. NetScope does not add a custom retry or redirect
loop. The recorded status is the response delivered by the adapter,
not necessarily the initial response. The report does not contain
per-request methods, redirect history, or the number of wire requests.
Use diagnostics only where the requests are authorized.

- A received HTTP error still indicates reachability for that HTTPS request.
  DNS and the separate direct TCP result remain independent observations.
- A TCP connection followed by an HTTPS timeout is recorded as a timeout,
  not proof that the whole service is permanently unavailable.
- [HTTP 401](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.5.2)
  reports that the request lacks valid authentication for this resource.
  It does not establish that the connection failed or that an account's
  password is wrong. Open the service normally if sign-in is required.
- [HTTP 403](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.5.4)
  reports that the server understood the request but refused it. The
  response alone does not identify the access rule or reason. Check your
  authorized access or ask the service administrator.
- HTTP 405 means the resource did not allow the method used in that
  request. The existing explanation refers to the initial HEAD method,
  but the recorded response after a redirect may belong to GET.
  NetScope does not initiate a separate browser page-load test or
  establish that a browser load will fail.
- HTTP 407 reports that a proxy requires valid authentication for the
  request, not that the destination account requires sign-in. Check the
  configured proxy or ask its administrator.
- HTTP 410 reports that the requested resource is no longer available
  at that address and is likely gone permanently. It does not establish
  that the whole site is offline. Check for a current address.
- [HTTP 429](https://www.rfc-editor.org/rfc/rfc6585.html#section-4) in a
  recorded diagnosis means the destination reported its request limit.
  NetScope does not retry automatically. The local interface's own
  **Too many requests** message is a separate local-service limit; wait a
  minute before deciding whether to try again.
- [Redirect statuses](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.4)
  distinguish a received response from a confirmed final page. A code
  appears as a redirect finding only when the adapter reports that
  redirect as the recorded outcome.
  A supporting revision explains HTTP 300 (multiple choices) and HTTP 304
  (Not Modified, ordinarily a conditional-request response) separately.
  Neither establishes a complete page load; 304 does not verify stored
  content. Other recorded redirect codes retain their existing findings.
  If the Python adapter raises an `HTTPError` containing a 2xx or 3xx
  response, the note identifies the adapter exception rather than calling
  the numeric status an HTTP error. The received status, reachability
  evidence, and independent DNS, TCP and ping observations are unchanged.
- [HTTP 504](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.6.5)
  is a received response reporting a gateway timeout, not NetScope's own
  wait for a response timing out.

For either received response, the relevant raw report fields are
`checks.https.ok: true` and `checks.https.status_code: 401` or `403`.
A separate DNS failure may still make the overall report limited.
Newer Smart diagnosis revisions can explain these two codes separately
in English, Russian and Tajik; older versions may use generic 4xx
guidance. Read the actual recorded code in either case. NetScope does
not attempt to sign in, send authentication credentials or retry to
obtain access. Do not use the status as proof of website safety or
successful access to a protected page.

For a received HTTP 407 or 410, read the independently recorded
`checks.https.status_code` and `checks.https.ok`. In the current
urllib adapter, a raised HTTP error records `ok: true` as a received
response, not successful authentication or content retrieval.
Newer Smart diagnosis explanations distinguish proxy authentication
and a resource reported gone in English, Russian and Tajik. Older
revisions may use generic 4xx guidance. Neither response establishes
the cause or duration of an outage, and NetScope does not add a
proxy credential check or retry the old address automatically.

Read `checks.https.error` when the HTTPS check does not record a usable
final HTTP response. Newer source revisions use
`HTTPS request timed out` for a typed timeout with no native description,
and `HTTPS request failed without an error description` for another
failure with an empty description. These are English fallback messages
in the raw report, not new HTTP status codes. Earlier versions may
record an empty string. A nonempty native description is retained up to
240 characters; it is not automatically redacted. These failures have
`ok: false` and no `status_code`; a received HTTP 504 instead has a
recorded status code. Do not infer the cause of a blank native error or
use either message as evidence of the destination's permanent state.
No automatic retry or extra request is added by NetScope's error handling.

A local HTTPS text-encoding failure is different from a timeout,
certificate failure or HTTP response. Newer revisions record
`HTTPS request could not process local text encoding`, `checked: true`,
`ok: false` and no `status_code`, whether the codec exception is direct
or wrapped by the local URL library. They also provide an explanation
in English, Russian or Tajik. The original DNS and TCP observations
remain independent; an encoding error cannot establish remote service
failure or certificate problems. Older revisions may raise a local
exception or retain a wrapped native error description instead.
Check the hostname and local text encoding; keep certificate
verification enabled. No automatic retry or extra probe is added.

An HTTP transport failure during the HTTPS exchange is also distinct
from receiving an HTTP error status. Examples include an unusable status
line, an incomplete response or a disconnection before the HTTP response.
Newer revisions record `HTTPS exchange did not produce a usable HTTP
response`, `checked: true`, `ok: false` and no `status_code` for these
failures, including exceptions wrapped by the local URL library. The
explanation is available in English, Russian and Tajik. Older revisions
may retain a generic native error description or raise a local exception.

The original DNS, TCP and ping observations remain independent. An
unusable response does not establish that the remote service is offline,
that the certificate is invalid, or that a proxy is at fault. Review the
separate checks and the service or proxy normally; keep certificate
verification enabled. The revised error handling itself does not issue an
automatic retry, change the HEAD request, or fetch an alternative target.
The URL opener's existing redirect handling is separate from this.

### Read a usable final HTTP status

Newer source revisions use a final integer status from 200 through 599
as evidence of a received HTTP response, including a 4xx or 5xx result.
This is reachability, not successful page loading or authentication.
The same final-status rule applies whether the local adapter returns a
response object or raises an HTTP error. Earlier adapters could mark a
directly returned 5xx response as failed even though a status was received.
Keep the recorded result of older reports; do not recalculate it.

An informational 1xx status alone is not a usable final response to this
HTTPS check. A non-integer, missing or out-of-range status returned by the
adapter is not a usable final response either. Newer revisions record
`HTTPS exchange did not produce a usable HTTP response`, `ok: false`
and no `status_code`, without adding an HTTP attempt. Earlier revisions
may retain the numeric status, mark an HTTP error with such a code as
reachable, or fail with a local exception. The independent DNS, TCP and
ping observations still apply; the protocol failure is not evidence of
a remote outage or certificate error.

Newer Web cards keep an affirmative HTTPS check with a recorded
nonfinal or malformed status neutral, without changing raw JSON.
A recorded numeric informational status can remain visible beside the
neutral label; malformed non-HTTP values remain in raw evidence only.
An omitted or null status in a legacy report does not invalidate an
otherwise recorded check outcome. The overall recorded diagnosis is
not recomputed from the card.

When a report explicitly records `checks.https.checked: false` or
malformed checked metadata, updated Web cards render the HTTPS outcome
as unavailable, even if `ok` is present. A recorded numeric HTTP
status may still appear as evidence, not confirmation that the check
ran. Legacy reports that omit checked metadata retain their existing
outcome presentation. Older Web revisions may instead show the
recorded Boolean directly. Keep the raw JSON and overall diagnosis
unchanged; inspect the capture source before interpreting the
contradictory fields.

For newer revisions, a raised HTTP response object is closed without
reading the response body. A cleanup error after the recorded final
status does not turn that already received response into an HTTPS
failure, add an error to a successful check, or initiate another request.
Older reports may contain both an affirmative outcome and a cleanup
error; keep that original evidence rather than deleting the error or
assuming the service failed. The recorded status is not evidence that a
complete page loads, and closing a response does not certify that the
browser or network is healthy. No new check or automatic retry is added
by NetScope's response cleanup.

When the adapter returns an unusable status and then fails during response
cleanup, updated revisions preserve the recorded protocol outcome
(`ok: false`, no `status_code`, fixed protocol-failure message).
A cleanup error does not turn the unusable response into a usable status
or a local timeout, and native cleanup text is not substituted for that
message. Earlier revisions could report the cleanup error instead or
include the invalid status. Keep older evidence unchanged; review the
separate DNS and TCP results without assuming a specific remote failure.
This is not a retry, another HEAD request, or a successful page load.

### Distinguish an HTTP response from a local timeout

The HTTPS check can receive HTTP 408 (the server reported that it
did not receive a complete request in time) or HTTP 502 (the gateway or
proxy reported an invalid upstream response). Neither code identifies
the exact failing network component. A received HTTP 504 is similarly
a server-side gateway timeout response, not a local timeout exception.

For a native HTTP error response from the current urllib adapter,
the report retains `checks.https.ok: true` and the actual
`checks.https.status_code: 408` or `502`. Read the code alongside the
DNS and direct TCP results. If the adapter returns a response object
instead of raising an HTTP error, retain the recorded `ok` value;
do not recompute it from the code alone. A local typed HTTPS timeout
has `ok: false`, an `error` and no `status_code`. These differences do
not establish the location or cause of a permanent outage.

Newer revisions also retain a typed local timeout finding when the
independent DNS or direct TCP check failed. An English report may then
say `The separate HTTPS request timed out`. This does not claim that
the direct TCP check connected or identify the component causing the
delay. A typed timeout is different from a generic error whose text
merely contains the word timeout, and different from HTTP 408. Older
revisions may omit this independent finding. Review the original checks
and error together; the absence of that finding does not prove there
was no timeout. The recorded headline remains based on DNS and HTTPS
outcomes, not on the additional explanation. No additional probe or
automatic retry is performed by NetScope.

Newer Smart diagnosis revisions explain the received 408 and 502
codes separately in English, Russian and Tajik; older revisions may
use a generic HTTP explanation. Newer Web cards can show a recorded
integer HTTP code from 100 through 599 alongside the separate
localized HTTPS outcome, such as `Passed · HTTP 408`. An absent or
invalid code is not displayed. Older Web interfaces may omit the
code from the card; read the original JSON. Neither display changes
the raw report, retries a request or certifies the page works.

### Read a certificate verification failure

When DNS and the separate direct TCP check succeed but the HTTPS
check fails with a typed certificate verification error, newer Smart
diagnosis revisions explain the failure separately in English, Russian
and Tajik. Older revisions may retain only generic HTTPS failure guidance.
The recorded HTTPS object remains `checked: true`, `ok: false`, with
`error` and no `status_code`; this is not a received HTTP error response.
The raw description can contain private details; a phrase in that string
alone does not establish the typed certificate error on older reports.

In newer revisions that retain independent certificate findings, the
same typed error is explained even when DNS or the direct TCP check
failed. For example, a failed DNS lookup and a failed TCP check can
coexist with the finding `The separate HTTPS request reported a
certificate verification failure` in an English report. This wording
does not claim that the direct TCP check connected. The separate checks
can use different paths. Earlier revisions may omit this additional
finding; absence of that finding is not proof of a valid certificate.
The original DNS, TCP and HTTPS objects remain separate; the existing
headline remains `problem` if DNS and HTTPS failed, or `limited` if only
HTTPS failed.

The failure does not identify which certificate or trust problem occurred.
Check that the device date and time are correct, inspect the service's
certificate through normal verified access or contact its administrator.
Keep certificate verification enabled. NetScope submits an initial HEAD
request using the adapter's normal certificate verification. It does
not disable verification or add its own retry to obtain a response.
The existing redirect handling is separate from this.

### Read a typed TLS error that is not a certificate-verification error

A supporting revision distinguishes a typed non-certificate TLS error
from a typed certificate verification failure. The English finding is
`HTTPS reported a TLS error` (also available in Russian and Tajik).
It can appear even when the separate DNS or direct TCP checks failed.
The original HTTPS object still records `checked: true`, `ok: false`
and the local error description without a usable HTTP status.
A TLS error does not establish certificate verification failure, a remote
outage, or a particular cause. An untyped error containing the letters
"TLS" does not establish a typed TLS error. A certificate verification
exception takes its own existing finding path. Earlier revisions may
retain generic HTTPS guidance or omit the independent TLS finding;
absence of that finding is not proof that TLS succeeded.

Review the separate recorded checks and normal service or proxy
configuration. Keep certificate verification enabled; no additional
request, retry, or target is added. The primary diagnosis status remains
unchanged. The raw local error may include private details; review it
locally before sharing. Do not infer a specific TLS event from a string
or edit the original JSON.

### Read an HTTPS adapter name-resolution error separately

In supporting revisions, a typed `socket.gaierror` from the HTTPS
adapter (including a wrapped exception) produces the independent English
finding `HTTPS reported a name-resolution error`, with Russian and Tajik
equivalents. This is not a replacement for the recorded standalone DNS
lookup or direct TCP result. The HTTPS request may use a different
resolution path, for example a configured proxy, and the exception does
not identify which name failed. A successful standalone lookup may
coexist with that error. The report does not establish missing DNS
records for the tested hostname or a remote outage.

The HTTPS object retains `checked: true`, `ok: false` and the original
local error without an HTTP status; the primary diagnosis status remains
unchanged. Earlier revisions may retain generic HTTPS guidance or omit
the independent finding. Text containing a resolver-related phrase
does not establish a typed name-resolution error. Keep the original
report, review the independent checks and ordinary HTTPS/proxy settings.
Keep certificate verification enabled. No new lookup, request, retry,
or target is added. Review raw local error text before sharing.

If the browser cannot contact the local NetScope service, check that the
server is still running and the browser is on the same device. If local
response parsing fails, reload the page. Neither local-service message
establishes that the entered destination is down.

### When a local response cannot become a completed report

A browser request failure or unreadable local response is different from
a completed diagnosis with status `problem`. Starting a new diagnosis
clears the preceding displayed report; a failed request does not produce
a new completed report to download or share. Keep previously downloaded
files if you need a record of earlier observations.

Recent Web revisions also require literal JSON success and a report
object with a valid `findings` list before showing a completed result.
An explicitly empty list is allowed; a missing or malformed list is
not proof that nothing was found. Newer interfaces show a localized
note for a recorded empty list instead of leaving the findings panel
blank. No recorded findings is not a claim of a healthy connection;
the original status, checks, findings and other JSON fields remain
unchanged. These validation failures use the
local-response error guidance, rather than a connection-status headline.
Older interfaces may handle unexpected response shapes differently.

For troubleshooting the local Web application, distinguish these synthetic
examples of the response envelope from the report inside it. The table
describes revisions with strict reply validation; it is not a set of
requests to send to a live service.

| Local HTTP result | Example response | What the interface should show |
| --- | --- | --- |
| Successful | `{"ok":true,"result":{"status":"problem","checks":{},"findings":[]}}` | Completed diagnosis with its recorded status; missing checks remain unavailable. |
| Successful | `{"ok":false,"error":"Example error."}` | Contradictory local reply; fixed local-response guidance, not the supplied error text. |
| Failed | `{"ok":false,"error":"Example error."}` | Local request failure, not a network diagnosis. |
| Failed | `{"ok":true,"result":{"findings":[]}}` | Contradictory local reply; no completed report. |
| Successful | `{"ok":true,"result":{"findings":[],"checks":[]}}` | Invalid checks collection on revisions that validate its shape; no completed report. |
| Failed | `{"ok":false,"result":{"findings":[]},"error":"Example error."}` | Newer revisions reject contradictory failure envelopes; fixed local-response guidance, not the supplied error text. |
| Failed | `{"ok":false,"action":"ping","error":"Example error."}` | A failure from another action is not a diagnosis failure; newer revisions show fixed local-response guidance. |
| Successful | `{"ok":true,"result":{"host":"other.invalid","findings":[]}}` | If the submitted target was `fixture.invalid`, newer revisions reject the mismatching recorded host instead of attaching it to that target. |

The `checks` collection is an object keyed by check name, not an array
or scalar. An absent or null collection can mean measurements are
unavailable; this is distinct from a malformed supplied collection.
A missing individual outcome is never converted to a failed check.
The interface does not invent measurements or change recorded status
to make a response valid.

A normal diagnosis records the submitted hostname or IP address after
trimming surrounding whitespace. Enter one host, without a URL, port,
IPv6 brackets or scope identifier. An unscoped IPv6 literal such as
`2001:db8::1` is accepted without brackets; NetScope formats it for HTTPS
internally. Inputs that would make the initial checks refer to different
targets are rejected before diagnosis starts (CLI usage exit 2 or local
Web validation error). Later requests from the URL opener's redirect
handling can reach another destination. A newer Web revision rejects a
different explicitly recorded host and keeps older replies without
a host label usable. The submitted target in the heading must not
be treated as proof that a contradictory response belongs to it.
An inconsistent reply should not produce a new JSON download or
status-only share, and does not prove the remote destination failed.

If the message says the local service is unavailable, check that it is
still running on the same device. If the response could not be read,
reload the local page and use a matching service version. The interface
does not automatically retry either failure. An otherwise valid result
with an unrecognized recorded status is a different case: its status
may be shown as unavailable while its original recorded checks remain
readable. See [status sharing](status-sharing.md) for that fixed fallback.
Do not interpret either condition as confirmed remote connectivity loss.

## Save and read local reports

### CLI output rules

| Option or behavior | Existing contract |
| --- | --- |
| `--json` | One JSON document on stdout. When a file is also saved, confirmation goes to stderr. |
| Readable output | Indents continuation lines under the associated field label. Without `--json`, the save confirmation goes to stdout. JSON and saved reports retain original values. |
| `--output PATH` | Saves one local UTF-8 file with LF line endings. A filename ending in `.json` (case-insensitive) selects JSON; other names select readable text. |
| `--output-new PATH` | Saves one new local UTF-8 file using the same format-selection rules as `--output`; never replaces an existing entry. Mutually exclusive with `--output`. |
| `--save-format` with `json`, `text` or `markdown` | Explicitly overrides the saved-file format; requires either `--output` or `--output-new`. It does not change terminal output. Markdown preserves original results as a literal code block with a review-before-sharing warning. |

The create-only option `--output-new` requires Linux with trusted procfs,
`O_TMPFILE`, hard links and directory fsync on the destination filesystem.
Unsupported systems or filesystems fail without falling back to overwrite
semantics. Its preflight checks the existing path, but does not reserve
the name, disk space or filesystem support; a competing creator may win.
If the CLI warns that the new report was published but final sync or close
failed, inspect the destination before retrying. See [create-only reports](save-new-report.md)
for the full contract and limitations.

If the terminal encoding cannot represent a character, JSON uses Unicode
escapes to preserve its values. Readable report output and save messages
also escape characters the current terminal cannot display. The underlying
saved report remains UTF-8. If report text itself cannot be encoded as
strict UTF-8, NetScope refuses the save with exit 1 before opening the
destination, retaining an existing file and not creating a new file.
This is an encoding preflight, not a guarantee against unrelated
filesystem failures. An early closed output pipe exits with code 1
without a Python traceback. Other native stdout failures while writing the
report body, a readable save confirmation or flushing stdout also exit 1,
with a short error if stderr is available. A failed stream does not confirm
complete terminal output; a separately requested file may already have
been saved before a stream fails.

Specify a report output path at most once, and use separate paths if you
also redirect stdout. An empty or directory-style output path, such as a
name ending in a directory separator or in `.` or `..`, is a usage error
(exit 2) before any diagnosis. Choose an existing parent directory and a
filename; use an absolute path if a quoted tilde cannot be expanded.

When saving fails, the CLI emits a save error to stderr and exits 1. A
diagnostic result already printed to stdout may still be usable; a failed
save does not certify a file. A successful process exit does not indicate
that connectivity passed. Pressing Ctrl+C cancels with code 130 and a short
stderr message.

The [synthetic summary example](../report.example.json) represents ordinary
`summary --json` output with sample addresses and timings, not real device
data. Its `https_1_1_1_1.open` value is a TCP reachability field, not an
HTTPS response confirmation.

### Report snapshots and timing

A saved report shows what a previous run observed. It does not refresh when
the connection changes. Use different filenames if you need to retain old
and new snapshots rather than overwrite them. Record the time, device and
network context when comparing observations.

| Field | What it measures |
| --- | --- |
| `duration_ms` | Total diagnosis time, including check delays and timeouts. |
| `checks.dns.elapsed_ms`, `checks.tcp_443.elapsed_ms` | The corresponding DNS or TCP operation time, including failed attempts. |
| `checks.ping.statistics.avg_ms` | Round-trip time reported by the local ping utility, when available; a missing value is not zero latency. |

Read packet loss and round-trip timing only when those numeric fields are
present in `statistics`. Native utilities can return a partial summary,
localized output or no measurements at all. Current source also omits
unparseable and nonfinite numeric groups rather than guessing a value; the
original decoded command output and return code remain available. A missing
field does not mean zero, and valid independent measurements may still be present.
On a revision with the stricter ping-summary parser, percentages outside
0–100 and timing groups whose minimum, average and maximum are not in
ascending order are omitted. For example, an invalid round-trip group does
not discard a separately valid packet-loss percentage. Equal timings and
zero are valid measurements when the native utility actually reports them.
Older revisions may retain impossible numeric values; check the original
output and revision before comparing reports.

When a native summary explicitly reports 100% packet loss, there are no
successful replies to time. A revision with the total-loss consistency
check keeps the recorded loss and omits contradictory reply RTT fields,
even if that summary includes a zero-valued or nonzero timing group.
The decoded native output is retained for inspection. Older revisions
may still show both; do not interpret those timings as measured latency.

### Separate a native command error from its recorded measurements

The native exit code and the parsed summary describe different things.
`checks.ping.ok` records whether the native utility returned zero, not
whether every packet was received. A nonzero `checks.ping.returncode` does
not itself establish that no replies arrived.

These synthetic examples all use a nonzero exit code:

| Native summary | What remains recorded |
| --- | --- |
| `100% packet loss` | Reported total loss; no reply timing. |
| `25% packet loss` | Reported partial loss; some replies arrived. |
| `0% packet loss` | Reported zero loss, but the native command still failed. |
| `rtt min/avg/max/mdev = 100/175/250/75 ms` | Recorded reply timings; loss percentage unavailable. |
| No recognized summary | No recorded loss or timing; inconclusive command failure. |

Revisions that preserve measured summaries despite command failure show
a separate finding for zero loss or valid RTT on a nonzero exit when
partial loss has not been established. If the recorded average exceeds
150 ms, the latency finding is also available. This is not a successful
command claim, and missing loss must not be read as 0%. Older revisions
can describe these cases inaccurately as no replies; compare the raw
summary and source revision. The DNS/TCP/HTTPS diagnosis headline is
unchanged. Use the original recorded results, and do not retry solely
because this table contains an example.

The Web ping card is a compact human presentation, not a replacement for
`checks.ping.statistics.packet_loss_percent`. In newer Web revisions
that distinguish recorded measurements from command outcome, use these
English labels (translated into the selected interface language):

| Recorded evidence | Web ping card |
| --- | --- |
| Loss is 100%, regardless of command outcome | No reply |
| Loss is greater than 0% and less than 100% | Partial loss (recorded percentage) |
| Loss is 0% and the recorded command outcome is successful | Passed |
| Loss is 0%, or loss is unavailable with a coherent reply timing group; in either case the recorded command outcome is a failure | Measurements recorded; ping error |
| Loss is 0% but `ok` is missing or is not a Boolean, or the recorded exit code is malformed or contradicts it | 0% loss recorded; command outcome unknown |
| Loss is unavailable but a coherent reply timing group exists without a confirmed command failure | Reply timing recorded |
| No usable loss or timing is recorded, but `ok: true` and integer `returncode: 0` agree | Command finished; measurements unavailable |
| Neither a valid loss nor a coherent timing group is recorded, and a zero exit is not confirmed | Result unavailable |

For newer Web revisions, a present exit code must be an integer and
agree with the Boolean outcome; a malformed or contradictory code makes
the command outcome unknown. Older reports that omit the field may still
use the recorded Boolean outcome. Independent loss and RTT measurements
are not discarded because the command outcome is unknown.

A native command can finish with a zero exit while its output contains
no recognized loss or timing summary. The newer smart diagnosis explains
this as **Ping measurements unavailable** in its three prose languages;
the Web card uses **Command finished; measurements unavailable** in the
interface language. Empty `statistics: {}` is not 0% loss. The raw
`ok`, `returncode` and selected output remain unchanged. Older revisions
may show no separate finding or the generic unavailable card. Neither
new label triggers a second ping or changes the DNS/TCP/HTTPS headline.

### Interpret a blank standalone ping result

If both standard output and standard error are empty or whitespace-only,
a completed native ping provides no recorded packet loss or reply timing.
Use the exit code as command evidence, not as a measurement. These are
synthetic examples, not a live ping test:

| Native return code | Recorded outcome |
| --- | --- |
| 0 | `ok: true`, empty output and statistics; measurements unavailable. |
| 1 | `ok: false`, empty output and statistics; newer revisions add `ping command failed without output`. |
| -15 | `ok: false`, empty output and statistics; newer revisions add `ping command was interrupted without output` (POSIX signal outcome). |

Older reports can omit those fixed error descriptions. Review the original
exit code and statistics rather than treating absent text as packet loss.
A timeout before a native result is returned is different: the timeout
error has no completed return code or recorded statistics. This does not
establish whether the destination was reachable. Neither a blank result nor
a timeout requires an automatic retry, and these descriptions do not change
the existing diagnostic headline.

A negative native return code indicates signal termination on POSIX.
In revisions that distinguish interruption from an ordinary command
error, smart diagnosis shows **Local ping command was interrupted** and
retains the already recorded measurements, which may cover only part of
the check. Do not infer which network condition caused the interruption.

For the newer Web card, a coherent negative integer return code and
`ok: false` produce **Command interrupted** without measurements, or
**Measurements recorded; command interrupted** for zero loss or coherent
reply timings. A recorded partial or total loss keeps its percentage or
No reply label with the interruption qualifier. These specific labels
take priority over the generic command-error labels in the table above.
A contradictory or malformed code still cannot confirm interruption.
Older revisions may show a generic command error instead. The raw
statistics and command result are unchanged; no extra probe is launched.

Check the actual `checks.ping.ok` field, `returncode`, `error` and
`statistics` in technical details before interpreting the compact card.
A reply timing group does not establish that every packet arrived; 0%
recorded loss without a Boolean outcome does not establish command
success. The newer labels do not change the stored report, rerun a probe,
or recalculate diagnosis status. Older Web revisions may show the general
unavailable label in these cases.

Recent revisions display
a nonzero partial loss below 0.01% as less than 0.01%, and a partial loss
above 99.99% as greater than 99.99% (using the interface's number
formatting). For example, raw values 0.00001 and 99.99999 are still
partial loss, not 0% or 100%. Ordinary partial loss is rounded for display
to at most two decimal places. The original numeric JSON field is not
rounded by the Web card. Use it and the decoded output when precision
matters; neither the card nor these formatting changes recompute the
diagnosis headline.

Revisions with stricter unit-boundary parsing require a complete native
millisecond suffix for round-trip values. For example, a compact
`round-trip min/avg/max = 1/2/3 ms` summary has an average of 2 ms;
`round-trip min/avg/max = 1/2/3e9 ms` and values labeled seconds are
not valid measurements in these supported summary formats. Likewise,
`msExtra` or `lossExtra` is not a recognized unit or loss label.
A valid independent loss percentage remains recorded if timing is invalid.
Older parsers may accept a partial number or suffix; verify the native
output and source version rather than interpreting it as a real
measurement. Timing and loss fields are omitted when unrecognized, not
converted to another unit. The native return code, raw decoded output,
check count, and DNS/TCP/HTTPS headline rules are unchanged.

Recent parsers also require a whole native decimal packet-loss token.
For example, `25.5% packet loss` and `(25% loss)` retain their recorded
values. A malformed exponent such as `1e2% packet loss` is not 2%,
and a localized comma decimal such as `12,5% packet loss` is not 5%.
These unsupported forms leave the loss field absent rather than
extracting a numeric suffix. A separately valid RTT group can still
be recorded. On older revisions, check the raw summary before relying
on a parsed percentage. A localized Web display is not a promise
that every native terminal language is parsed.

Newer loss parsers also require a recognized native summary prefix at
the start of the line (or a standalone loss fragment). A Linux summary
such as `3 packets transmitted, 2 received, +1 errors, 33.3% packet loss`
records the reported 33.3%; the additional error count is not a separate
loss measurement. Windows `Packets: Sent = 4, Received = 3, Lost = 1 (25% loss)`
records 25%. An error message such as `Utility help: "100% packet loss"`
is not evidence of total loss. Older revisions may parse percentages
from such diagnostic prose, so inspect the original decoded output.
A newer parser can still retain an independent native summary on another
line. Neither the original exit code nor the raw text is rewritten.

More recent versions also validate the end of the loss summary.
`3 packets transmitted, 2 received, 33.3% packet loss, time 2000ms`
is a recognized native Linux summary; the time suffix is not reply RTT.
`(25% loss),` is a supported Windows-style fragment. But
`100% packet loss expected` is a prediction, not measured loss, and
`Packets: Sent = 4, Received = 0, Lost = 4 (100% loss`
has an unclosed parenthesis. Do not use either as evidence of total loss.
Older versions may extract those incomplete or trailing-text percentages;
check the decoded output and the parser version. An independently valid
summary on another line still retains its own measured evidence.

Revisions that recognize the native iputils corruption counter also
accept a summary such as
`4 packets transmitted, 2 received, +1 corrupted, 50% packet loss, time 2001ms`.
The recorded loss is 50%, as printed by the utility. The corruption
counter is not a new public report field and is not used to recalculate
loss or infer an additional failure. See the
[iputils 20240117 summary implementation](https://github.com/iputils/iputils/blob/20240117/ping/ping_common.c).
Older strict parsers may leave the loss unavailable when this counter
appears; older loose parsers may extract the percentage despite malformed
text. Check the original decoded output and exit code, not an assumed
zero or a substituted estimate.

### Read Windows packet counters and rounded percentages together

Revisions that validate complete Windows packet counters reject a
contradictory group. `Packets: Sent = 4, Received = 4, Lost = 1 (25% loss)`
cannot reconcile its counters. A later percentage-consistency check also
rejects `Packets: Sent = 4, Received = 3, Lost = 1 (75% loss)`: the
printed percentage is inconsistent with one lost out of four. By contrast,
`Packets: Sent = 3, Received = 2, Lost = 1 (33% loss)` retains the
printed 33%; ordinary whole-percent rounding or truncation is not a
new measurement. Newer precision-aware revisions check a complete
counter summary at the number of fractional digits it actually prints:
`34% loss` does not describe ordinary rounding or truncation of one lost
out of three, and `24.9% loss` does not agree with one lost out of four.
The parser never substitutes a recalculated percentage.
A standalone fragment such as `(25% loss)` has no counters to cross-check.

For a report produced by an older parser, inspect the original decoded
summary and the native return code before relying on the parsed
percentage. A missing verified percentage is not zero loss. A complete
summary reporting zero transmitted packets supplies no denominator for
a loss fraction. Newer revisions also withhold reply timings for such
a recognized summary; do not infer a healthy connection from zero
transmissions, even if the utility exits successfully. These checks
do not run another ping or alter the raw output.

### Read complete Unix packet counters and percentages together

When a native Unix summary includes both transmitted and received
counts, revisions with counter-consistency validation withhold a loss
percentage that contradicts those counts. For example,
`4 packets transmitted, 3 received, 75% packet loss` does not agree with
one lost out of four, so the loss stays unavailable. A native line such
as `3 packets transmitted, 2 received, 33.3% packet loss` retains its
printed percentage. Common rounding and truncation at the displayed
precision are allowed; for example, `33.3%` and `33.3333%` can both
describe one lost out of three, but `33.4%` cannot. Older revisions
with a fixed one-percentage-point tolerance could retain a contradictory
decimal. The parser does not substitute its calculated percentage.

Duplicate, corrupted and error counts are separate native metadata, not
additional loss measurements. A standalone fragment such as
`2 received, 25% packet loss` does not supply both counts for a
cross-check. Separately valid reply timing remains independent of an
unverified loss percentage. Older revisions may retain a contradictory
percentage; inspect the original decoded summary and return code rather
than relying on the percentage alone. No new ping is needed to interpret
these already recorded fields. See the [iputils summary implementation
at 20240117](https://github.com/iputils/iputils/blob/20240117/ping/ping_common.c).

#### Read a received-only native summary

A received-only fragment has no transmitted-packet count, so no exact
loss fraction can be recalculated. Newer revisions still use its recorded
zero or nonzero reply count to reject an inconsistent total-loss claim:

| Synthetic received-only fragment | Interpretation in newer revisions |
| --- | --- |
| `0 received, 25% packet loss` | Inconsistent loss, no verified reply timing. |
| `0 received, 100% packet loss` | Recorded total loss; no reply timing. |
| `2 received, 100% packet loss` | Inconsistent loss; independently valid reply timing may remain. |
| `2 received, 25% packet loss` | Keep printed loss, without inferring how many were sent. |

Older parsers may retain an inconsistent percentage or reply timing.
Keep the original decoded text and native return code; do not use missing
values as zero, infer a denominator, or treat unrelated warning prose as
a recorded counter. These examples require no new probe.

### Recognize a zero-transmission summary without a percentage

The native iputils implementation also emits a counter-only line when
nothing was transmitted, for example `0 packets transmitted, 0 received`
or `0 packets transmitted, 0 received, +1 errors`. It omits the percentage
and elapsed time in this case (see the [iputils 20240117 summary
implementation](https://github.com/iputils/iputils/blob/20240117/ping/ping_common.c)).
These are not measured zero loss or zero latency. In revisions that
recognize this counter-only form, its presence makes loss and reply timing
unavailable, even if other lines appear to contain measurements. Older
parsers can retain a contradictory timing or loss fragment; consult the
complete recorded summary before interpreting them. A quoted example
in an error or a bare received count does not establish that a native
zero-transmission summary was recorded. Raw output and the native return
code are retained unchanged; no additional network check is made.

### Read compatible BSD summary text without assuming platform support

Newer parser revisions recognize the hyphenated spread label in
`round-trip min/avg/max/std-dev = 1/2/3/0.5 ms`, as emitted by the
[OpenBSD ping summary implementation](https://github.com/openbsd/src/blob/master/sbin/ping/ping.c)
(revision 1.251, December 2025). The report retains minimum, average
and maximum; the fourth number must be valid but is not a new public
measurement. Older parsers may omit those three timing fields even
when the raw line contains them.

That implementation can also print a trailing comma after
`0 packets transmitted, 0 packets received,` without a percentage.
Newer parsers recognize this as zero transmissions, not a measured
zero loss or zero latency, and withhold contradictory timing fragments.
Check the complete native text and exit code if an older report shows
timing in that case.

These are synthetic examples of compatible recorded text. They do not
establish runtime support on OpenBSD or change ping flags, packet
collection, permissions, or the supported platform matrix. Do not run
another probe just to interpret this already recorded report.

### Read only a coherent native timing group

The parser recognizes these existing English-language timing summaries
without adding a new measurement:

| Native summary example | Recorded timing fields |
| --- | --- |
| `round-trip min/avg/max = 1/2/3 ms` | Minimum 1, average 2, maximum 3 ms |
| `rtt min/avg/max/mdev = 1/2/3/0.5 ms` | The same three timings; mdev is not a separate report field |
| `round-trip min/avg/max/stddev = 1/2/3/0.5 ms` | The same three timings; stddev is not a separate report field |
| `Minimum = 1ms, Maximum = 3ms, Average = 2ms` | The same three timings in the Windows field order |

Recent stricter parsers require the Linux/macOS summary header to match
the number of timing values. A declared mdev or stddev needs a valid
finite fourth number; an unlabeled fourth value or a missing declared
value is not accepted. The Windows summary must be a single
comma-separated group, not a combination of separate lines or unrelated
text. Older revisions may extract some values from such malformed
summaries.

Newer timing parsers also require the recognized summary to begin a
native output line, with optional indentation. For example, an error line
`Utility help: "round-trip min/avg/max = 1/2/3 ms"` is quoted diagnostic
text, not a measured reply. The same distinction applies to a quoted
Windows timing group. An actual independent summary line can still be
parsed. Older revisions may extract timings from the quoted text;
the original decoded output and command return code remain available.
A quoted timing example does not establish remote latency.

A complete native timing line also needs a recognized ending in newer
revisions. The synthetic example
`rtt min/avg/max/mdev = 1/2/3/0.5 ms, pipe 2, ipg/ewma 4.500/1.250 ms`
retains just minimum 1, average 2 and maximum 3 ms; the optional
iputils metadata is not an additional measured field in the report.
The suffix order follows the [iputils 20240117 implementation](https://github.com/iputils/iputils/blob/20240117/ping/ping_common.c).
By contrast, `round-trip min/avg/max = 1/2/3 ms estimated` and
`Minimum = 1ms, Maximum = 3ms, Average = 2ms predicted`
are not complete native timing measurements. Older revisions may
accept such prefixes; check the original decoded output and parser version.

A newer numeric-token check also rejects a truncated decimal such as
`rtt min/avg/max/mdev = 1./2/3/0.5 ms`, even though a generic floating-point
conversion might accept it. The English summary parser accepts ASCII
decimal digits, not localized digit characters; a leading-dot fraction
such as `.5` remains usable. An invalid recognized timing group leaves
timings unavailable even alongside an otherwise valid timing group.
Older conversions may accept the malformed digits or truncated decimal.
A separately valid loss percentage, the decoded output and the native
return code remain independent evidence.

Do not infer a minimum, average or maximum from an incomplete group.
A separately valid loss percentage can still be reported. This does not
change what ping sends, its native return code, or the original decoded
output. It also does not establish support for every native language or
utility version. The examples above are synthetic, not a live measurement.

A newer parser also checks for conflicting repeated summaries in the
same decoded output. Repeated identical measurements remain usable;
different recognized measurements within the same group are ambiguous.
For example, `0% packet loss` followed by `100% packet loss` leaves the
loss percentage unavailable, rather than choosing either one.
A valid loss percentage can remain recorded when two timing groups
disagree, such as `round-trip min/avg/max = 1/2/3 ms` and
`round-trip min/avg/max = 4/5/6 ms`. Conversely, an independently
consistent timing group can remain when loss is ambiguous; this is not
proof of a particular loss rate.

Revisions that retain zero-reply context also withhold RTT when a native
summary records zero received packets, or an otherwise valid total-loss
summary conflicts with another loss percentage. For example, these
synthetic lines leave both loss and reply timing unavailable:

```text
4 packets transmitted, 0 received, 100% packet loss
25% packet loss
rtt min/avg/max/mdev = 1/2/3/0.1 ms
```

A malformed percentage alongside explicitly zero received packets does
not verify a reply either. Older parsers may retain an RTT group after
the conflicting percentage is discarded. A quoted or predicted loss
line is not a recorded zero-reply summary. Positive-reply context with
conflicting partial percentages is still evaluated independently.
Inspect the original decoded text; never replace unavailable RTT with
zero or infer a new reachability result from it.

Identical reported min/avg/max values
in repeated groups are not averaged or counted again. No new probe is
run. Inspect the original decoded output and native return code; older
revisions may select the first matching summary. Do not derive an
overall diagnosis from conflicting ping measurements alone.

If native ping output cannot be decoded at all, current source reports
that local error, without a packet-loss or round-trip measurement. The
DNS, TCP and HTTPS observations are still available; no retry is issued
and the headline is unchanged. Read the localized explanation in English,
Tajik or Russian; check the native terminal encoding separately.

A revision with bounded native-launch error handling also reports a local
failure when the operating system cannot start ping (for example, an
invalid executable format). This is distinct from a missing command,
denied permission, a timeout or undecodable output. No packet-loss
or timing measurement is invented; the other completed DNS, TCP and
HTTPS checks and their headline remain available. The command does not
retry or expose the local executable path in this diagnostic. Check the
local utility separately rather than infer that the remote host is down.

### Distinguish native argument encoding from output decoding

A local argument encoding error can occur when preparing the command,
before any usable native response is available. Revisions with the
specific encoding diagnostic distinguish these outcomes:

| Recorded error | Meaning |
| --- | --- |
| `ping command arguments could not be encoded` | The local arguments could not be encoded for ping. |
| `route trace command arguments could not be encoded` | The local arguments could not be encoded for trace. |
| `ping command output could not be decoded` | The native ping output could not be interpreted. |
| `route trace command output could not be decoded` | The native trace output could not be interpreted. |

Older revisions can report an encoding error as an output decoding
error, or raise an exception in revisions without codec-error handling.
Neither establishes packet loss, round-trip time, or destination
reachability. Do not substitute zero for unavailable measurements.
Check the intended hostname and local encoding, and use independently
recorded DNS, TCP, and HTTPS observations. The smart diagnosis explains
the ping encoding error in English, Russian, or Tajik on supporting
revisions; the original diagnostic remains in the raw report. There is
no automatic retry or alternative target.

For ping and traceroute, current source prefers nonblank decoded standard
output and falls back to decoded standard error when standard output is
empty or contains only whitespace. Older revisions may omit the fallback
when standard output contains whitespace. This is the existing selected
command output, not a second diagnostic attempt or a combined transcript.
An error message is not a latency measurement or proof that a route was
traversed; inspect the returned success flag and the available statistics.
Keep native output private unless you have reviewed it for sensitive details.
If the saved route command output cannot be decoded, recent source
returns a local decoding error with `ok: false` and no route output.
This does not establish whether the destination was reached. It does not
retry the route command or invent any hop results; check the local native
utility and terminal encoding separately. Older revisions may handle the
decoding failure differently.

A revision with bounded route-launch errors distinguishes a utility that
was found but is no longer available, permission denial, and other local
start failures. Check the installed utility under the current account;
do not infer that a destination is unreachable from these local errors.

Before invocation, a missing `tracert` (Windows) or `traceroute`
(other supported platforms) is a separate local availability issue.
Newer revisions advise checking installation and PATH for your platform.
Older Linux/macOS reports may suggest the Termux-specific
`pkg install traceroute` command; it is not universal desktop advice.
Follow [the platform setup guide](../INSTALL.txt) instead. A missing
executable has no hop output and does not start a native route command.

If local executable lookup itself fails, newer revisions instead report
`route trace command lookup failed; check local installation and PATH`.
A local filesystem, permission or encoding failure during lookup is not
proof that the utility is absent. Older revisions may surface a local
exception rather than a structured result. Check the intended executable
and the current account's PATH using the platform setup guidance above.
Do not elevate privileges or change PATH indiscriminately; no native
route command was started, and there is no recorded return code or hop
output. The report cannot establish any remote reachability outcome.


| Recorded route error | Interpretation |
| --- | --- |
| `route trace command no longer available` | The command was selected but could not be found when invoked. |
| `route trace command permission denied` | The operating system denied starting the native command. |
| `route trace command could not be started` | Another local native-command launch failure. |

These results have `ok: false` without hop output; there is no automatic
second attempt or fabricated route measurement. They do not include the
local executable path or raw operating-system error. Older revisions can
include native exception details: inspect old full reports before sharing.

### Interpret the native route command outcome

Newer revisions retain the native `returncode` in a completed standalone
`trace --json` result. It describes the utility's outcome, not proof
that the destination was reached. Older reports may omit the code; do not
invent it from the output or the `ok` flag.

| Synthetic recorded result | Interpretation |
| --- | --- |
| `ok: true`, `returncode: 0`, empty output | The native utility completed successfully but supplied no route text. |
| `ok: false`, `returncode: 1`, empty output | The utility failed without output; newer revisions supply the fixed error `route trace command failed without output`. |
| `ok: false`, `returncode: -15`, empty output | A negative native return code indicates interruption by a signal on POSIX systems; newer revisions supply `route trace command was interrupted without output`. |
| `ok: false`, nonzero code, nonempty output | Keep the recorded partial output for inspection; the code alone does not establish the destination's reachability. |

A lookup or launch failure, timeout or decoding failure without a completed
usable response has no recorded return code in this result. Absence
means unavailable, not zero. Preserve the original output and do not
derive hop counts or latency from the exit code. These are synthetic
examples, not a live route test; no follow-up probe is needed just to
interpret an existing report.

A slow ping or timeout can increase total diagnosis time. None of these
fields measures a whole page's download time.

### Read a standalone DNS or TCP failure

The existing `dns` and `port` commands report observations from the
local system, not authoritative DNS record status or a port's permanent
state. Read the recorded success flag and error together:

| Evidence from newer source revisions | Interpretation |
| --- | --- |
| `ok: false`, `addresses: []`, `DNS lookup returned no addresses` | The resolver returned no usable addresses. |
| `ok: false`, `addresses: []`, `IPv6 DNS lookup returned no addresses` | The IPv6-only lookup returned no usable IPv6 addresses. |
| `DNS lookup timed out` or `IPv6 DNS lookup timed out` | The native resolver reported a timeout with no description. |
| `DNS lookup failed without an error description` or `IPv6 DNS lookup failed without an error description` | The native resolver failed but provided no description. |
| `open: false`, `TCP connection timed out` | The native connection attempt reported a timeout; earlier revisions use this fallback only for a blank native description. |
| `open: false`, `TCP connection failed without an error description` | The connection attempt failed but provided no description. |

A missing address does not prove that a hostname has no DNS records.
An unsuccessful TCP connection does not prove that a port is closed:
timeouts and other local or network failures can produce the same flag.
Earlier versions may have an empty error, or an empty address list
without an error. Nonempty native error descriptions are retained, not
translated or replaced for ordinary operating-system failures. These fallback
messages do not retry the operation or add targets. Review the original report
before sharing it.

Newer source revisions distinguish connection establishment from socket
cleanup. If the connection was established but native cleanup then
failed, the direct TCP report retains `open: true`; no failed-connect
error is invented and no retry is made. Older versions may record this
cleanup error as a failed connection. An actual connection or context
entry failure still reports a failed check. A connected socket verifies
only that particular TCP connection, not HTTPS, authentication, or a
complete page load.

A local hostname codec failure is a different case. A revision with
encoding-error handling reports `DNS lookup could not process the hostname encoding`,
`IPv6 DNS lookup could not process the hostname encoding` or
`TCP connection could not process the hostname encoding` for the corresponding
command. This can happen before a DNS query or connection is attempted,
for example when a hostname label cannot be encoded. Check the intended
hostname's spelling and format; the failed flag does not establish a DNS
record's absence or a closed port. Older revisions may instead raise an
encoding exception without producing a structured report. The newer fixed
message replaces native codec exception prose, not a recorded measurement.
No automatic retry or alternative target is introduced.

In the combined `diagnose` report, a newer revision also distinguishes
local DNS hostname-encoding failure in its English, Russian or Tajik
findings. The English title is **DNS: local hostname encoding failed**.
The raw DNS error and its elapsed time remain the recorded local
observations; the new finding does not add a reason field to the JSON.
Older revisions with raw codec handling may show a generic DNS finding
instead. The failed local lookup does not establish that DNS records are
missing or that the network is unavailable. Review TCP and HTTPS
independently: an HTTPS response can still be received on a different
path. No additional request, retry or target substitution is made.

A newer local resolver permission diagnostic is separate from hostname
encoding or a remote DNS failure. In a standalone `dns` check or in
`checks.dns`, a typed permission denial returns `ok: false`, elapsed time
and `DNS lookup access was denied locally`. The combined diagnosis
includes **DNS: local lookup access was denied** in English, Russian or
Tajik without adding a reason field to the raw JSON. This fixed diagnostic
does not establish that DNS records are absent or that the network is down.
Earlier revisions may retain native permission error text and generic
resolution guidance. Review device network permissions with the administrator;
do not weaken existing permissions. The independent TCP and HTTPS results
remain recorded. The existing headline remains based on DNS and HTTPS,
and no new request or retry is added.

In the combined diagnosis, a revision with localized TCP findings also
reports **TCP: local hostname encoding failed** in English, Russian or
Tajik. The raw TCP record retains `open: false`, elapsed time and the
fixed English error above; it does not add a reason field to the JSON.
Earlier revisions with raw TCP codec handling may show a generic TCP
finding instead. This local failure does not establish that port 443 is
closed or unreachable. Check hostname spelling and local text encoding,
and interpret DNS and HTTPS separately. A received HTTPS response can
still coexist with this direct TCP failure. With successful DNS, the
existing headline remains `healthy` if HTTPS succeeds and `limited` if
HTTPS fails. Read the individual findings even with a healthy headline.
No additional request, retry or target substitution is made.

A newer revision distinguishes a typed local socket access denial from a
remote connection failure. In `port` or `diagnose`, the direct TCP record
has `open: false`, elapsed time and `TCP connection access was denied locally`.
This fixed error replaces native permission exception text; older revisions
may retain the original native error. It does not establish whether the remote port is open or closed.
The combined diagnosis includes **TCP: local connection access was denied**
in English, Russian or Tajik, even when the independent DNS or HTTPS check
failed. The recorded headline still depends on DNS and HTTPS, not this
local permission finding. Review those checks and the device's network
permissions with its administrator. Do not weaken existing permissions.
No extra target or retry is added.

### Read a direct TCP timeout separately

A revision with direct TCP timeout handling uses the fixed English
`TCP connection timed out` error for a typed native timeout in `port` or
`checks.tcp_443` (including a nonblank native description). It records
`open: false` and elapsed time. The combined diagnosis includes the English
title **TCP: the direct connection timed out** or its Russian or Tajik
translation even when the separate DNS or HTTPS observation differs.
This is not evidence of a remote refusal, a closed port, or a service
outage; the direct connection did not finish within its time limit.
The recorded primary status and other observations remain unchanged.
Earlier revisions may retain the nonblank native timeout description
and show generic TCP guidance; intermediate revisions use the fixed
fallback for a blank timeout, and still older versions may leave it empty. Similar words in an ordinary untyped error do not
establish a typed timeout. A connected socket with a later cleanup
failure remains a successful direct connection. Review the independent
DNS and HTTPS evidence; no new connection, request, retry or target is added.

### Distinguish an adapter-reported TCP refusal

In supporting source revisions a typed `ConnectionRefusedError` is
recorded as `TCP connection reported a refusal` in the existing direct
`port` or `checks.tcp_443` result, with `open: false` and elapsed time.
The standalone IPv6 result uses `IPv6 TCP connection reported a refusal`
if that is the last failed existing address attempt. The preceding IPv6
DNS result and address order remain unchanged; a later successful
connection still records success. This describes the adapter's reported
outcome, not a universal closed-port verdict or a service outage.
A successful connection is not invalidated by a later cleanup error on
revisions with connection-evidence handling. Ordinary untyped socket
errors retain their existing diagnostics; similar wording is not proof
of a typed refusal. Older versions may preserve native exception text
or report an empty or generic error for a blank native description.
The combined diagnosis can now include **TCP: the direct connection
reported a refusal** in English, Russian or Tajik, even when the separate
HTTPS request received a response. The headline still depends on the
independent DNS and HTTPS checks; a received response may have used a
different path. Review the independent DNS and HTTPS evidence and the
intended local configuration. No extra connection, retry or target is added.

Newer combined-diagnosis revisions also show the explanation
**TCP: the direct connection reported a refusal** (or its Russian or
Tajik translation), independently of the DNS and HTTPS outcomes.
Intermediate revisions may already record the fixed adapter error while
showing only the generic TCP explanation. Do not treat the absence of
the newer explanation as evidence that the adapter did not refuse the
attempt. The explanation cannot establish which component refused the
attempt or whether the separate HTTPS path works. It does not alter the
recorded primary status, the independent observations, or the number
of checks.

### Read a direct TCP adapter name-resolution error separately

A supporting revision uses the fixed English error
`TCP connection reported a name-resolution error` for a typed resolver
exception during the existing direct TCP connection attempt. The direct
report records `open: false` and elapsed time. The combined diagnosis
adds **TCP: the direct connection reported a name-resolution error** or
its Russian or Tajik translation. A successful standalone DNS lookup
can coexist with a separate connection-time resolution error. This does
not prove that a remote port is closed, that DNS records are absent,
or that the independent HTTPS request failed. The primary status and
the other check records remain unchanged. Earlier revisions may retain
native exception text and generic TCP guidance. Similar words in an
untyped error do not establish a typed resolver exception. A connected
socket with a later cleanup error remains a successful connection.
Read the independent DNS and HTTPS evidence and the normal local
resolver configuration; no new connection, request, retry or target
is added.

In a supporting revision, a typed local HTTPS request permission denial
returns `checks.https.checked: true`, `ok: false` and
`HTTPS request access was denied locally`, without a usable HTTP status.
The combined diagnosis explains **HTTPS: local request access was denied**
in English, Russian or Tajik, including when the independent DNS or TCP
check fails. This is a local adapter error, not evidence of a remote outage
or certificate failure. Earlier revisions may retain native exception
text or generic HTTPS guidance. Keep the original report; review device
network permissions with its administrator rather than weakening them.
The existing DNS/HTTPS headline and independent check evidence remain
unchanged; no new request, retry or target is added. Similar words in an
untyped error do not establish a typed permission denial.

### Read a standalone IPv6 result

The existing `ipv6` command first looks up IPv6 addresses, then attempts
TCP port 443 on the returned addresses until one connects. A successful
TCP connection is not a TLS or HTTP page test.

| Recorded fields | Interpretation |
| --- | --- |
| `dns_available: false` | The IPv6 lookup did not return addresses; read `dns_error`. No TCP attempt was made. |
| `dns_available: true`, `connectivity_available: false` | IPv6 addresses were found, but none of the existing TCP attempts connected. Read `error`. |
| `dns_available: true`, `connectivity_available: true` | The address in `tested_address` connected to TCP port 443; other returned addresses may not have been tested. |

If multiple TCP attempts failed, the error field describes the last
attempt, not every address or the cause of the entire failure. A revision
with empty-error handling reports `IPv6 TCP connection timed out` when a
native timeout provides no message, and `IPv6 TCP connection failed` when
another native connection error has no message. A blank resolver error
becomes `IPv6 DNS lookup failed without an error description`, which
does not establish that no IPv6 DNS records exist. Older revisions may
show an empty error field. Other native operating-system error text may be preserved.
An IPv6 lookup that cannot process hostname encoding reports the local
lookup failure in `dns_error` on newer revisions; it does not reach the
TCP stage.

For a typed local resolver permission denial, supporting revisions report
`IPv6 DNS lookup access was denied locally` in `dns_error`.
The lookup has `dns_available: false` and no TCP attempt is made.
This is not evidence that the hostname has no IPv6 records. Older
revisions may retain the native permission error; keep the original
record and review permissions rather than infer a connection outcome.

A typed IPv6 TCP connection timeout uses `IPv6 TCP connection timed out`
in supporting revisions, even when the native exception contains text.
Older revisions may retain nonempty native text, use the empty-error
diagnostic above or leave an empty error. A timeout is a local time limit,
not proof of a remote refusal or outage. The successful preceding DNS
lookup remains recorded; the existing address order and last-error rule
are unchanged. A later connected address remains successful. A timeout
during cleanup after connection does not reverse an established connection
on revisions with post-connection cleanup handling. No extra probes or
retries are added.

After successful resolution, a newer revision can instead report
`IPv6 TCP connection could not process local address encoding` in
`error` if local connection preparation fails. The recorded resolver
result and returned IPv6 addresses remain available. Only the existing
returned addresses are considered: if a later address connects, the
report records that successful address; if all fail, the last error is
shown. The local encoding error does not establish a closed remote port,
and no native codec exception text, additional target or retry is added.
Earlier revisions may raise a local encoding exception at this stage.
Check the local address handling rather than infer general IPv6 failure.

A typed local permission failure on an IPv6 TCP attempt uses
`IPv6 TCP connection access was denied locally` in newer revisions.
If no address connects, the last error describes the last attempted address,
not all returned addresses. The existing order is unchanged and a later successful address remains successful.
Older revisions may retain native permission exception text. Keep existing
permissions intact; a failed local attempt does not establish remote port state.

A typed connection-adapter name-resolution error after successful IPv6
lookup uses `IPv6 TCP connection reported a name-resolution error` in
supporting revisions. The preceding DNS result and returned addresses
remain recorded: this error is not evidence that the hostname has no
IPv6 records or that the remote port is closed. If no address connects,
`error` still describes the last attempted address, and a later successful
address remains successful. Earlier revisions may preserve native
exception text, an empty error or a generic empty-error diagnostic. Review the existing
local resolver/address configuration and keep the separate lookup and
connection evidence distinct. No new address, port, retry or probe is added.

Newer IPv6 checks also retain the first successfully connected address
if socket cleanup fails afterward. They do not advance to another
address merely because cleanup failed. Older versions may instead
record the cleanup failure or advance to a later address; preserve their
recorded fields as historical evidence, not proof that the first address
was unreachable. This does not change the normal existing iteration
when a connection actually fails.

These fields neither certify general IPv6 access nor establish that a
website is unavailable. They do not add retries, ports, or probes. Keep
raw addresses and native errors private unless reviewed for sharing.

### Browser report handling

- In the target input, press Enter once to start a diagnosis. Recent source
  ignores a held-key auto-repeat and IME composition; release the key and
  press it again only when you intend to start a new check. A revision with
  native button repeat protection also ignores repeated Enter activation
  when the diagnosis button has focus; an intentional new press, Space
  activation or click remains available.

- The completed report's **Diagnosis target** identifies the submitted
  address. Editing the entry field does not change the report or its
  downloadable JSON. Reloading clears the displayed snapshot, not disk files.
- **Download JSON** requests the existing full result using the generic
  suggested filename `netscope-report.json`. Confirm the file in the
  browser's download list before clearing the page.
- **Select JSON text** selects the existing full JSON without copying it.
  When the JSON region is focused, Ctrl+A or Command+A selects that region.
  Manual copying requires the normal browser or device copy action.
- **Share status only** provides the fixed canonical JSON or localized text.
  Its generic filenames are `netscope-status.json` and
  `netscope-status.txt`. A new report or clear resets the choice to JSON.
  The existing readonly preview fits its contents, including a local
  layout fallback where native content-based sizing is unavailable.
  On revisions that invalidate closed-panel feedback, closing this
  disclosure clears the visible copy/download notice without altering
  the summary or selected format. A pending clipboard request may have
  completed outside NetScope; reopening the panel does not announce a
  stale result or automatically copy again. Use an explicit new action
  and the currently visible feedback if you want to copy or save again.
- Browser printing removes controls and uses a readable print layout.
  Closing technical details omits raw JSON but does not anonymize other
  printed headings, target or findings.
- **Clear result** removes displayed findings and raw JSON without another
  check. It does not empty the address field, remove previous files or
  screenshots, or delete other copies.

## Share only what is needed

For a completed report, a status-only summary is often sufficient. The
existing CLI `diagnose --status-only` still performs the explicitly
requested diagnosis once; it changes presentation, not which checks run.
With the existing `--output` option, it saves only that short summary using
the same report-saving rules.
The offline `report-status` command instead reads a local previously
saved JSON report without any new diagnosis.

A status-only result has only the fixed `healthy`, `limited`, `problem`
or `unavailable` code and caveat. It does not contain addresses, findings,
error details or other report fields. It is not a full anonymized report
or proof of the saved report's authenticity, accuracy or current status.
For local extraction, UTF-8 output, actual limits and language-specific
examples, see [status sharing](status-sharing.md).

Full reports may include the original host in the top-level `host`, DNS,
TCP and ping results, resolved addresses in `checks.dns.addresses`, and raw
ping output or error messages. Inspect a copy before sharing it, along with
screenshots and terminal history. Keep the original privately.

New CLI output files are owner-only on POSIX filesystems that honor Unix
permissions, subject to umask. An existing file keeps its permissions
while the contents are replaced. Shell redirection, browser downloads and
Windows permissions follow their own platform rules. Choose a new local
filename to retain the previous report and avoid accidental overwrites.

Return to the [main README](../README.md#reports-and-evidence).
