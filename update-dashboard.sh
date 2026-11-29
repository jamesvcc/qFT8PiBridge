#!/usr/bin/env bash
# Replace the status page and publish existing UPS readings without reconfiguring networking.
set -euo pipefail
[[ $EUID == 0 ]] || { echo 'Run with sudo'; exit 1; }
cd "$(dirname -- "$0")"
[[ -f /etc/qft8/controller.conf && -f /usr/local/lib/qft8/status.py ]] || { echo 'Install the appliance first'; exit 1; }
if systemctl is-active --quiet qft8-admin.service && /usr/bin/python3 -c 'import json; from pathlib import Path; p=Path("/var/lib/qft8/maintenance.json"); exit(0 if p.exists() and json.loads(p.read_text()).get("phase")=="running" else 1)'; then echo 'Maintenance is running; retry after it finishes'; exit 1; fi
if systemctl is-active --quiet qft8-update.service; then echo 'An update is running; retry after it finishes'; exit 1; fi
work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT
python3 - "$work" <<'PY'
import pathlib, re, sys
out=pathlib.Path(sys.argv[1])
source=pathlib.Path('install.sh').read_text()
for name in ('status.py','controller.py'):
    match=re.search(r"cat > /usr/local/lib/qft8/"+re.escape(name)+r" <<'PY'\n(.*?)\nPY",source,re.S)
    if not match: raise SystemExit('Missing '+name)
    code=match.group(1)
    compile(code,name,'exec')
    (out/name).write_text(code)
PY
backup="$(mktemp -d /var/backups/qft8-dashboard-XXXXXX)"
chmod 700 "$backup"
cp -p /usr/local/lib/qft8/{status.py,controller.py} "$backup/"
install -m 644 "$work/status.py" /usr/local/lib/qft8/status.py
install -m 644 "$work/controller.py" /usr/local/lib/qft8/controller.py
bash console/setup.sh
if ! systemctl restart qft8-status.service qft8-controller.service; then
    cp -p "$backup/"{status.py,controller.py} /usr/local/lib/qft8/
    systemctl restart qft8-status.service qft8-controller.service || true
    echo "Restart failed; restored previous files from $backup" >&2
    exit 1
fi
echo "Dashboard updated. Backup: $backup"
echo 'Allow up to 20 seconds for initial battery data. Open http://qFT8.local:8080/'
