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
