#!/usr/bin/env bash
# NetScope local test runner. No network access or third-party packages required.
set -eu
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
cd "$ROOT"
python_bin=""
for candidate in python3 python; do
  if command -v "$candidate" >/dev/null 2>&1 &&
     "$candidate" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
    python_bin="$candidate"
    break
  fi
done
if [ -z "$python_bin" ]; then
  echo "ERROR: Python 3.10 or newer is required (python3 or python)." >&2
  echo "Termux: pkg install python" >&2
  exit 1
fi
echo "== NetScope: compile check =="
"$python_bin" -m compileall -q netscope tests
echo
echo "== NetScope: unit tests =="
"$python_bin" -m unittest discover -s tests -v
echo
echo "All local checks passed."
