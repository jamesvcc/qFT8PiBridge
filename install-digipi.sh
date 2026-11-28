#!/usr/bin/env bash
set -euo pipefail
[[ $# == 1 && -f "$1" ]] || { echo "Usage: sudo bash $0 ./config.sh" >&2; exit 1; }
# Configuration is trusted Bash, just like the upstream installer.
source -- "$1"
[[ "${HARDWARE_PROFILE:-}" == digipi ]] || { echo 'Set HARDWARE_PROFILE=digipi in your private config' >&2; exit 1; }
exec bash "$(dirname -- "$0")/install.sh" "$1"
