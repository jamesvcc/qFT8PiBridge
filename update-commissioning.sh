#!/usr/bin/env bash
# Apply commissioning fixes to an existing installation without downloading packages or qFT8.
set -euo pipefail
[[ $EUID == 0 ]] || { echo 'Run with sudo'; exit 1; }
cd "$(dirname -- "$0")"
[[ -f /etc/qft8/controller.conf && -f /usr/local/lib/qft8/controller.py ]] || { echo 'Install the appliance first'; exit 1; }
# Stop only the controller; do not change the currently active WLAN.
work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT
python3 - "$work" <<'PY'
import pathlib, re, sys
out = pathlib.Path(sys.argv[1])
script = pathlib.Path('install.sh').read_text()
for name in ('qft8_hardware.py', 'qft8_network.py', 'controller.py'):
    block = re.search(r"cat > /usr/local/lib/qft8/" + re.escape(name) + r" <<'PY'\n(.*?)\nPY", script, re.S)
    if not block:
        raise SystemExit('Missing helper ' + name)
    code = block.group(1)
    compile(code, name, 'exec')
    (out / name).write_text(code)
PY
backup="/var/backups/qft8-commissioning-$(date +%Y%m%d-%H%M%S)"
install -d -m 700 "$backup"
cp -p /etc/qft8/controller.conf /usr/local/lib/qft8/{qft8_hardware.py,qft8_network.py,controller.py} /etc/systemd/system/qft8-network.service "$backup/"
systemctl stop qft8-controller.service
for name in qft8_hardware.py qft8_network.py controller.py; do
    install -m 755 "$work/$name" "/usr/local/lib/qft8/$name"
done
# Match the new default home connection window; leave geometry and credentials intact.
sed -i 's/^WIFI_CONNECT_TIMEOUT=.*/WIFI_CONNECT_TIMEOUT=45/' /etc/qft8/controller.conf
grep -q '^WIFI_CONNECT_TIMEOUT=' /etc/qft8/controller.conf || printf '\nWIFI_CONNECT_TIMEOUT=45\n' >> /etc/qft8/controller.conf
sed -i 's/^TimeoutStartSec=.*/TimeoutStartSec=160/' /etc/systemd/system/qft8-network.service
nmcli connection modify qft8-maintenance ipv4.dhcp-timeout 45
systemctl daemon-reload
systemctl start qft8-controller.service
echo "Updated helpers. Backup: $backup"
echo 'Reboot to retry home Wi-Fi. The hotspot will be available if it fails.'
