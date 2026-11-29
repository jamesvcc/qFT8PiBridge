#!/usr/bin/env bash
# Adopt an existing infrastructure profile without altering the running WLAN.
set -euo pipefail
[[ $EUID == 0 ]] || { echo 'Run with sudo'; exit 1; }
[[ -f /etc/qft8/controller.conf ]] || { echo 'Install the appliance first'; exit 1; }
exec 9>/run/lock/qft8-maintenance.lock
flock -n 9 || { echo 'Maintenance busy; retry when idle'; exit 1; }
interface="$(sed -n 's/^WIFI_IF=//p' /etc/qft8/controller.conf)"
interface="${interface:-wlan0}"
home="${1:-}"
[[ -n "$home" ]] || home="$(nmcli --escape no -g GENERAL.CONNECTION device show "$interface")"
[[ -n "$home" && "$home" != -- && "$home" != qft8-hotspot && "$home" != qft8-maintenance && "$home" != *$'\n'* && "$home" != *$'\r'* ]] || { echo 'Specify an existing home Wi-Fi profile'; exit 1; }
[[ "$(nmcli -g connection.type connection show id "$home")" == 802-11-wireless ]] || { echo 'Profile is not Wi-Fi'; exit 1; }
mode="$(nmcli -g 802-11-wireless.mode connection show id "$home")"
[[ "$mode" == infrastructure || "$mode" == -- || -z "$mode" ]] || { echo 'Profile is not infrastructure'; exit 1; }
backup="$(mktemp -d /var/backups/qft8-network-XXXXXX)"
chmod 700 "$backup"
cp -p /etc/qft8/controller.conf "$backup/"
nmcli connection modify id "$home" connection.autoconnect yes
if nmcli connection show id qft8-maintenance >/dev/null 2>&1; then
  nmcli connection modify id qft8-maintenance connection.autoconnect no
fi
python3 - "$home" <<'PY'
from pathlib import Path
import os,sys
p=Path('/etc/qft8/controller.conf')
lines=[x for x in p.read_text().splitlines() if not x.startswith('HOME_PROFILE=')]
t=p.with_suffix('.tmp')
t.write_text('\n'.join(lines+['HOME_PROFILE='+sys.argv[1]])+'\n')
t.chmod(p.stat().st_mode&0o777)
os.replace(t,p)
PY
echo "Saved home profile; no network switch performed. Reboot when idle. Backup: $backup"
