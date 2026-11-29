#!/usr/bin/env bash
# Install current local checkout transactionally. No OS image, Wi-Fi rewrite or radio reinstall.
set -euo pipefail
[[ $EUID == 0 ]] || { echo 'Run with sudo'; exit 1; }
cd "$(dirname -- "$0")"
if [[ -f /usr/local/lib/qft8/status.py ]]; then
    exec /usr/bin/python3 console/appliance.py local "$PWD"
fi
echo 'Run the initial installer first' >&2; exit 1
