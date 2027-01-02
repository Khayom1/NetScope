# Reproducible offline diagnostic scenario laboratory

This is a **review-only synthetic laboratory** for NetScope's existing
diagnostic logic. It is not a new endpoint, live network report, browser
test, performance measure, public release or proof of local/remote health.
No real socket, DNS resolver, HTTP request or native ping/traceroute
command is launched. A fixed reserved test hostname and documentation IP
addresses are used only inside injected adapters; no caller can supply a
real target, command, proxy, response body or file path.

The reference implementation was inspected against core review commit
`e57435cd9c6c812d6bcdd4e281a22b19b13b25f1`, tree
`74a651c15825dbb27b91e012103f778c46bf8602`. It invokes real
`smart.diagnose` interpretation and real CLI DNS/TCP/ping/IPv6 adapter
functions with scripted fake low-level outcomes. It does not invent a
report from the expected values. This proposal does not change the frozen
core, the running Web service, or the separate report comparison/history
contract.

## Reproduce a small explicit corpus

Run in a trusted isolated source checkout, with no service or other
threads using NetScope's process-global adapter functions. The laboratory
temporarily installs scoped mocks and restores them at the end. Do not
embed it into a concurrently running diagnostic/Web service.

```sh
PYTHONPATH=. python scripts/replay_scenario_lab.py < tests/fixtures/scenario-lab-v1.json
```

The supplied corpus is synthetic and independently authored. A single
UTF-8 JSON document is accepted, at most 64 KiB and 1–32 cases. The
entire corpus is strictly validated before any replay; malformed JSON,
duplicate keys, excessive depth, extra keys, arbitrary strings and
unsupported choices are not executed. The only input is stdin;
no file is silently opened or modified.

The exact envelope is:

```json
{
  "schema": "netscope-scenario-lab-v1",
  "cases": [{
    "platform": "linux",
    "dns": "ipv4",
    "tcp": "open",
    "https": "http200",
    "ping": "success",
    "expect": {
      "smart_status": "healthy",
      "http_status": 200,
      "gateway": "unavailable"
    }
  }]
}
```

All adapter values are named scripted outcomes, not observations about
your actual connection. The required case input keys are `platform`,
`dns`, `tcp`, `https`, `ping` and nonempty `expect`; `ipv6` is
optional and defaults to `not_requested`.

| Input field | Closed vocabulary |
|---|---|
| platform | linux, darwin, windows |
| dns | ipv4, ipv6, mixed, empty, timeout, permission, temporary |
| tcp | open, refused, timeout, permission, resolver |
| https | http200, http403, http504, tls, cert, timeout, invalid_status |
| ping | success, partial, no_reply, missing, blank, conflicting, interrupted, timeout, permission, decode_error, measured_nonzero |
| ipv6 | not_requested, empty, unreachable, reachable, second_reachable |

An `expect` object may select any nonempty subset of these normalized
fields: `smart_status`, `dns_ok`, `dns_families`, `dns_ipv4_count`,
`dns_ipv6_count`, `dns_reason`, `tcp_open`, `tcp_reason`, `https_ok`,
`http_status`, `https_reason`, `ping_ok`, `loss_percent`,
`ping_evidence`, `ping_reason`, `gateway`, `ipv6_outcome`,
`ipv6_attempts`. Flags are booleans; address counts are 0 or 1;
attempt count is 0–2; HTTP status is 200, 403, 504 or null; loss percent
is an integer 0–100 or null, limited to these synthetic summaries.
`ping_reason` is none, missing, timeout, permission, decode_error,
interrupted, no_measurements or nonzero_exit. `none` does not prove
healthy connectivity. Remaining reason/outcome choices are closed
by the decoder; use the authored corpus as concrete examples.

 The normalized observed values are taken from
actual core return objects and verified against the strict closed
contract; no section simply copies the oracle. Each case has a positional
ordinal. The output contains a SHA-256 fingerprint of the normalized
synthetic input, fixed adapter trace labels, closed normalized evidence
fields, expected-field mismatch names, and pass/mismatch classification.
The hash identifies fixture data; it does not establish publisher
authenticity, genuine native execution, or actual network evidence.

## Interpret a case

| Scripted/observed evidence | What this checks, and does not prove |
|---|---|
| DNS timeout, permission or temporary failure | Exact local adapter failure, not missing authoritative DNS records or proof a host is offline |
| Independently received HTTP 403 or 504 | Receipt of an HTTP response, not successful page load or proof of a local outage |
| TCP refusal versus TLS certificate failure | Separate local adapter observations, not confirmation of the underlying remote cause |
| Ping blank/missing/timeout/permission/decoding/interruption | Unavailable measurement; fixed recorded reason remains distinct, not 100% packet loss |
| Simulated measured total loss, partial reply, zero-loss/nonzero exit, or conflicting zero exit with total loss | Keeps observed statistics separate from native command outcome; does not silently invent a healthy result |
| IPv4/IPv6 mixed DNS and IPv6 retry | Simulated address families and ordered fake attempts; no real IPv6 connectivity proof |
| Local gateway | Always **unavailable**. The inspected diagnostic does not measure the gateway. Never infer it from other checks. |

Platform choices select **scripted** Linux, macOS or Windows command
shapes. They do not execute those operating systems. No Android/Termux,
physical device or native platform support is certified by the lab.
The trace records the fake DNS, TCP, HTTPS and ping calls and optional
IPv6 DNS and first/second connection attempt. The actual Smart status is
reported for that synthetic evidence only; it is not a general health
score. An unavailable field is not missing permission to run a real probe.

A pass means every explicitly selected oracle field matches the actual
normalized synthetic replay. A mismatch gives its fixed field names and
the recorded actual observation; see the explicit input for expected
values. No overall score, generated network recommendation, actual
diagnostic report or private adapter output is emitted. Runtime failures
do not become a successful report or partial evidence.

Exit codes: 0 all synthetic contracts match; 1 at least one mismatch;
3 invalid input, unexpected replay failure or output-write failure.
A failed output is not retried. The command prints one local JSON record,
not a public report. The ordinary NetScope commands and Web service are
unchanged.

## Compatibility boundary

The same synthetic corpus can be replayed against another **explicitly
selected and reviewed** source version in a separate isolated process.
Compare the same fixed evidence contract and note any differing or
unsupported results. A matching script output cannot certify real
network reachability, OS behavior, browser or device UI, live diagnostic
success, hosted CI, or release readiness. This lab deliberately cannot
contact a service or execute a native diagnostic command.

## Compare two explicitly supplied synthetic replay outputs

This separate compatibility command consumes **only** the lab-result
schema above, not ordinary NetScope reports, saved-report history,
application output, or URLs. It never runs either selected source version.

First choose the same reviewed synthetic corpus and run it separately in
two trusted isolated source checkouts. Select the resulting two JSON
objects yourself. Supply one wrapper with exactly `corpus`, `before` and
`after` keys (the corpus object and the two lab-result objects) through
stdin, at most 256 KiB including all three objects:

```sh
PYTHONPATH=. python scripts/compare_scenario_lab.py < docs/examples/scenario-lab-compat-input.json
```

The [complete synthetic compatibility example](examples/scenario-lab-compat-input.json)
contains a single explicitly selected scenario. The recorded outputs were
obtained independently from the exact645 review core and the separate
bff60901 review-only future reliability core; they have the same normalized
evidence. This demonstrates compatibility of the scripted fixture, not
equivalence of all code paths or actual platform/network behavior.

The comparator validates both result structures and ties them to the
explicitly supplied corpus's normalized identity, ordinal counts, closed
observation fields and trace, including within-adapter consistency (for
example, address-family counts must agree with the DNS flag, and measured
loss is not labelled unavailable). It preserves actual cross-probe conflicts
and a recorded contradictory ping without inferring network health.
It recomputes each mismatch list and
status/counts against the selected oracle rather than trusting caller
flags. Inputs that cannot be verified structurally are noncomparable;
there are no partial difference claims. A valid comparison identifies only
changed synthetic observation field names and changes in fixed trace
order. Equal does not mean that DNS, TCP or a remote service is working.

The result is structural validation of supplied synthetic records, **not
authentication that a particular core produced them**. A caller could
fabricate a well-formed self-consistent record. Keep the separate guarded
source-execution evidence when provenance matters. There is no real
device or native platform certification. Exit 0 equal, 1 different, 2
noncomparable, 3 malformed wrapper or failed output.
