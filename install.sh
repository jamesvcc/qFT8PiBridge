#!/usr/bin/env bash
# Build a compatibility distribution from canonical source, then install.
set -euo pipefail
[[ $EUID == 0 && $# == 1 && -f "$1" ]] || { echo 'Usage: sudo bash install.sh ./config.sh' >&2; exit 1; }
[[ ! -L /usr/local/lib/qft8 ]] || { echo "Versioned installation exists; use sudo bash update-dashboard.sh" >&2; exit 1; }
root="$(cd "$(dirname -- "$0")" && pwd)"
config="$(realpath -- "$1")"
work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT
python3 "$root/scripts/build_compat.py" "$work"
bash "$work/install.sh" "$config"
