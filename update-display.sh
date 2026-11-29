#!/usr/bin/env bash
# Apply only the HADARS display palette and always-on setting.
set -euo pipefail
[[ $EUID == 0 ]] || { echo 'Run with sudo'; exit 1; }
cd "$(dirname -- "$0")"
[[ -f /etc/qft8/controller.conf && -f /usr/local/lib/qft8/qft8_hardware.py ]] || { echo 'Install the appliance first'; exit 1; }
if systemctl is-active --quiet qft8-update.service; then echo 'An update is running; retry after it finishes'; exit 1; fi
work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT
python3 - "$work" <<'PY'
import pathlib, re, sys
out = pathlib.Path(sys.argv[1])
script = pathlib.Path('install.sh').read_text()
block = re.search(r"cat > /usr/local/lib/qft8/qft8_hardware.py <<'PY'\n(.*?)\nPY", script, re.S)
if not block:
    raise SystemExit('Missing display helper')
code = block.group(1)
compile(code, 'qft8_hardware.py', 'exec')
(out / 'qft8_hardware.py').write_text(code)
config = pathlib.Path('/etc/qft8/controller.conf').read_text().splitlines()
config = [line for line in config if not line.startswith('OLED_DIM_AFTER=')]
(out / 'controller.conf').write_text('\n'.join(config + ['OLED_DIM_AFTER=0']) + '\n')
PY
backup="$(mktemp -d /var/backups/qft8-display-XXXXXX)"
chmod 700 "$backup"
cp -p /etc/qft8/controller.conf /usr/local/lib/qft8/qft8_hardware.py "$backup/"
install -m 644 "$work/qft8_hardware.py" /usr/local/lib/qft8/qft8_hardware.py
install -m 644 "$work/controller.conf" /etc/qft8/controller.conf
systemctl restart qft8-controller.service
echo "HADARS display installed; always-on backlight. Backup: $backup"
