#!/usr/bin/env bash
# Interactive first installation, or explicit private config for unattended provisioning.
set -euo pipefail
root="$(cd "$(dirname -- "$0")" && pwd)"
if [[ "${1:-}" == --check || "${1:-}" == --dry-run ]]; then
    shift
    exec python3 "$root/scripts/preflight.py" "$@"
fi
resume=0
if [[ "${1:-}" == --resume ]]; then
    [[ $EUID == 0 ]] || { echo "Run resume using sudo" >&2; exit 1; }
    resume=1; shift
fi
pending=/var/lib/qft8-install/pending
if [[ $resume == 0 && ( -e /usr/local/lib/qft8/status.py || -L /usr/local/lib/qft8 || -e "$pending" ) ]]; then
    echo 'Appliance installed or provisioning interrupted; use the documented update or --resume procedure.' >&2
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
exec 8>/run/lock/qft8-install.lock
flock -n 8 || { echo "Another installer is running" >&2; exit 1; }
if [[ $resume == 0 && ( -e /usr/local/lib/qft8/status.py || -L /usr/local/lib/qft8 || -e "$pending" ) ]]; then
    echo "Appliance installed or provisioning interrupted" >&2; exit 1
fi
if [[ $resume == 1 ]]; then
    [[ -f "$pending" && ! -L /usr/local/lib/qft8 ]] || { echo "No resumable fresh installation" >&2; exit 1; }
    [[ "$(cat "$pending")" == "$(cat "$root/VERSION")" ]] || { echo "Resume using the same appliance version" >&2; exit 1; }
fi
work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT
python3 "$root/scripts/manual_files.py" "$(cat "$root/VERSION")" "$work/manuals"
python3 "$root/scripts/build_compat.py" "$work" --documents "$work/manuals"
install -d -m 700 /var/log/qft8
log="/var/log/qft8/install-$(date -u +%Y%m%dT%H%M%SZ).log"
(umask 077; printf '%s Installation started\n' "$(date -u +%FT%TZ)" > "$log")
trap 'code=$?; printf "%s Installer exit %s\n" "$(date -u +%FT%TZ)" "$code" >> "$log"; rm -rf -- "$work"' EXIT
install -d -m 700 /var/lib/qft8-install
python3 "$root/scripts/host_state.py" begin
# Record an interrupted fresh install without retaining credentials.
(umask 077; cat "$root/VERSION" > "$pending")
bash "$work/install.sh" "$config"
printf '%s Provisioning completed\n' "$(date -u +%FT%TZ)" >> "$log"
python3 /usr/local/lib/qft8/console/appliance.py enable-recovery
printf '%s Recovery service enabled; reboot and run scripts/verify-install.py\n' "$(date -u +%FT%TZ)" >> "$log"
python3 "$root/scripts/host_state.py" finish
rm -f -- "$pending"
echo "Installation stage log: $log"
