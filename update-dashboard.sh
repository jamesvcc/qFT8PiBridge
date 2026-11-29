#!/usr/bin/env bash
# Preserve the public upgrade entry point for existing users.
set -euo pipefail
[[ $EUID == 0 ]] || { echo 'Run with sudo'; exit 1; }
cd "$(dirname -- "$0")"
[[ -f /usr/local/lib/qft8/status.py ]] || { echo 'Install appliance first'; exit 1; }
work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT
python3 scripts/manual_files.py "$(cat VERSION)" "$work/manuals"
python3 scripts/build_compat.py "$work" --documents "$work/manuals"
python3 "$work/console/appliance.py" enable-recovery
# Activate recovery before the local updater takes the maintenance lock.
systemctl start qft8-recovery.service
python3 "$work/console/appliance.py" local "$work"
