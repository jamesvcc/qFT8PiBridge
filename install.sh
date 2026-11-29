#!/usr/bin/env bash
# Interactive first installation, or explicit private config for unattended provisioning.
set -euo pipefail
root="$(cd "$(dirname -- "$0")" && pwd)"
if [[ "${1:-}" == --check || "${1:-}" == --dry-run ]]; then
    shift
    exec python3 "$root/scripts/preflight.py" "$@"
fi
if [[ -e /usr/local/lib/qft8/status.py || -L /usr/local/lib/qft8 ]]; then
    echo 'Appliance already installed; use sudo bash update-dashboard.sh.' >&2
    exit 1
fi
if [[ $# == 0 && $EUID != 0 ]]; then
    [[ ! -e "$root/config.sh" ]] || { echo 'Private config.sh already exists. Review it and run sudo bash install.sh ./config.sh.' >&2; exit 1; }
    python3 "$root/scripts/preflight.py" || echo "Review preflight findings; setup can select a different WLAN/interface."
    bash "$root/configure.sh"
    echo 'The next step installs packages and configures the appliance. Network settings apply on reboot.'
    exec sudo bash "$root/install.sh" "$root/config.sh"
fi
[[ $EUID == 0 && $# == 1 && -f "$1" ]] || { echo 'Usage: bash install.sh (guided) or sudo bash install.sh ./config.sh (explicit private config)' >&2; exit 1; }
config="$(realpath -- "$1")"
work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT
python3 "$root/scripts/build_compat.py" "$work"
install -d -m 700 /var/log/qft8
log="/var/log/qft8/install-$(date -u +%Y%m%dT%H%M%SZ).log"
(umask 077; printf '%s Installation started\n' "$(date -u +%FT%TZ)" > "$log")
trap 'code=$?; printf "%s Installer exit %s\n" "$(date -u +%FT%TZ)" "$code" >> "$log"; rm -rf -- "$work"' EXIT
bash "$work/install.sh" "$config"
printf '%s Provisioning completed\n' "$(date -u +%FT%TZ)" >> "$log"
python3 /usr/local/lib/qft8/console/appliance.py enable-recovery
printf '%s Recovery service enabled; reboot and run scripts/verify-install.py\n' "$(date -u +%FT%TZ)" >> "$log"
echo "Installation stage log: $log"
