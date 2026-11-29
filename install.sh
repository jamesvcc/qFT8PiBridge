#!/usr/bin/env bash
# Interactive first installation, or explicit private config for unattended provisioning.
set -euo pipefail
root="$(cd "$(dirname -- "$0")" && pwd)"
if [[ -e /usr/local/lib/qft8/status.py || -L /usr/local/lib/qft8 ]]; then
    echo 'Appliance already installed; use sudo bash update-dashboard.sh.' >&2
    exit 1
fi
if [[ $# == 0 && $EUID != 0 ]]; then
    [[ ! -e "$root/config.sh" ]] || { echo 'Private config.sh already exists. Review it and run sudo bash install.sh ./config.sh.' >&2; exit 1; }
    bash "$root/configure.sh"
    echo 'The next step installs packages and configures the appliance. Network settings apply on reboot.'
    exec sudo bash "$root/install.sh" "$root/config.sh"
fi
[[ $EUID == 0 && $# == 1 && -f "$1" ]] || { echo 'Usage: bash install.sh (guided) or sudo bash install.sh ./config.sh (explicit private config)' >&2; exit 1; }
config="$(realpath -- "$1")"
work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT
python3 "$root/scripts/build_compat.py" "$work"
bash "$work/install.sh" "$config"
python3 /usr/local/lib/qft8/console/appliance.py enable-recovery
