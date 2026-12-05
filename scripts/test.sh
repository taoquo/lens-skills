#!/usr/bin/env bash
# Run every scripts/test_*.py module and exit non-zero when any of them fails.
# Any argument is passed through to each module, so `bash scripts/test.sh -v` works.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SCRIPT_DIR="$ROOT_DIR/scripts"

shopt -s nullglob
MODULES=("$SCRIPT_DIR"/test_*.py)
shopt -u nullglob

if ((${#MODULES[@]} == 0)); then
  echo "ERROR: no scripts/test_*.py modules found" >&2
  exit 1
fi

status=0
for module in "${MODULES[@]}"; do
  echo "== $(basename "$module")"
  if ! python3 "$module" "$@"; then
    status=1
  fi
done

if ((status != 0)); then
  echo "FAILED: at least one test module reported a failure" >&2
fi
exit "$status"
