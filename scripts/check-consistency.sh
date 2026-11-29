#!/usr/bin/env bash
# Thin wrapper so CI and humans keep one entry point.
# Checks wording invariants the structural validator cannot see.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
exec python3 "$ROOT_DIR/scripts/check_consistency.py" "$@"
