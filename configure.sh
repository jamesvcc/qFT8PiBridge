#!/usr/bin/env bash
# Interactive configuration only; does not switch the active WLAN.
set -euo pipefail
root="$(cd "$(dirname -- "$0")" && pwd)"
exec python3 "$root/scripts/configure.py"
