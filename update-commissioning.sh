#!/usr/bin/env bash
# Update installed helpers and adopt the existing working Wi-Fi profile without switching networks.
set -euo pipefail
[[ $EUID == 0 ]] || { echo 'Run with sudo'; exit 1; }
cd "$(dirname -- "$0")"
[[ -f /etc/qft8/controller.conf && -f /usr/local/lib/qft8/controller.py ]] || { echo 'Install the appliance first'; exit 1; }
interface="$(sed -n 's/^WIFI_IF=//p' /etc/qft8/controller.conf)"
interface="${interface:-wlan0}"
home="${1:-}"
[[ -n "$home" ]] || home="$(nmcli -g GENERAL.CONNECTION device show "$interface")"
[[ -n "$home" && "$home" != -- && "$home" != qft8-hotspot && "$home" != qft8-maintenance && "$home" != *$'\n'* && "$home" != *$'\r'* ]] || { echo 'Specify the existing home Wi-Fi connection profile'; exit 1; }
[[ "$(nmcli -g connection.type connection show id "$home")" == 802-11-wireless ]] || { echo 'Home profile is not Wi-Fi'; exit 1; }
mode="$(nmcli -g 802-11-wireless.mode connection show id "$home")"
[[ "$mode" == infrastructure || "$mode" == -- || -z "$mode" ]] || { echo 'Home profile must be infrastructure Wi-Fi'; exit 1; }
if systemctl is-active --quiet qft8-update.service; then echo 'An update is running; retry after it finishes'; exit 1; fi
work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT
python3 - "$work" "$home" <<'PY'
import pathlib, re, sys
out = pathlib.Path(sys.argv[1])
home = sys.argv[2]
script = pathlib.Path('install.sh').read_text()
for name in ('qft8_hardware.py', 'qft8_network.py', 'controller.py', 'qft8_pages.py', 'qft8_update.py'):
    block = re.search(r"cat > /usr/local/lib/qft8/" + re.escape(name) + r" <<'PY'\n(.*?)\nPY", script, re.S)
    if not block:
        raise SystemExit('Missing helper ' + name)
    code = block.group(1)
    compile(code, name, 'exec')
    (out / name).write_text(code)
config = pathlib.Path('/etc/qft8/controller.conf').read_text().splitlines()
config = [line for line in config if not line.startswith(('HOME_PROFILE=', 'WIFI_CONNECT_TIMEOUT='))]
(out / 'controller.conf').write_text('\n'.join(config + ['HOME_PROFILE=' + home, 'WIFI_CONNECT_TIMEOUT=45']) + '\n')
PY
backup="/var/backups/qft8-commissioning-$(date +%Y%m%d-%H%M%S)"
install -d -m 700 "$backup"
cp -p /etc/qft8/controller.conf /usr/local/lib/qft8/{qft8_hardware.py,qft8_network.py,controller.py,qft8_pages.py,qft8_update.py} /etc/systemd/system/qft8-network.service "$backup/"
nmcli connection modify id "$home" connection.autoconnect yes
if nmcli connection show id qft8-maintenance >/dev/null 2>&1; then
    nmcli connection modify id qft8-maintenance connection.autoconnect no
fi
systemctl stop qft8-controller.service
for name in qft8_hardware.py qft8_network.py controller.py qft8_pages.py qft8_update.py; do
    install -m 644 "$work/$name" "/usr/local/lib/qft8/$name"
done
install -m 644 "$work/controller.conf" /etc/qft8/controller.conf
sed -i 's/^TimeoutStartSec=.*/TimeoutStartSec=160/' /etc/systemd/system/qft8-network.service
systemctl daemon-reload
echo "Home profile: $home"
echo "Backup: $backup"
echo 'No network switch performed. Controller will start on reboot.'
echo 'For recovery, create qft8-recovery on the boot partition before booting.'
