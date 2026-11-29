#!/usr/bin/env bash
# Install local management console assets and a least-privilege service boundary.
set -euo pipefail
[[ $EUID == 0 ]] || { echo 'Run with sudo'; exit 1; }
cd "$(dirname -- "$0")"
if ! command -v iw >/dev/null; then
    apt-get install -y iw
fi
getent passwd qft8-web >/dev/null || useradd --system --user-group --no-create-home --shell /usr/sbin/nologin qft8-web
install -d -m 755 /usr/local/lib/qft8/console /etc/systemd/system/qft8-status.service.d /etc/systemd/system/qft8-update.service.d
install -m 644 admin.py clock_sync.py settings.py health.py appliance.py /usr/local/lib/qft8/console/
install -m 644 health.service /etc/systemd/system/qft8-health.service
install -m 644 appliance-update.service /etc/systemd/system/qft8-appliance-update.service
install -m 644 appliance-rollback.service /etc/systemd/system/qft8-appliance-rollback.service
install -m 644 ../VERSION /usr/local/lib/qft8/APPLIANCE_VERSION
install -m 644 ../LICENSE ../THIRD_PARTY.md ../MANIFEST.json /usr/local/lib/qft8/
# Establish deterministic public-state permissions before any services start.
install -d -o root -g root -m 0755 /var/lib/qft8
# Root broker needs existing updater helpers on its module search path.
for f in ui.js theme.css manifest.json icon.svg sw.js; do install -m 644 "$f" /usr/local/lib/qft8/console/; done
# Optional local font. No external asset requests at runtime.
for f in signika.woff2; do
    if [[ -f "$f" ]]; then install -m 644 "$f" /usr/local/lib/qft8/console/; fi
done
# Remove legacy dashboard-only credentials from earlier console versions.
rm -f /etc/qft8/admin.token /etc/qft8/console/cert.pem /etc/qft8/console/key.pem
cat > /etc/systemd/system/qft8-admin.service <<'EOF'
[Unit]
Description=qFT8 fixed-action privileged maintenance broker
After=NetworkManager.service
[Service]
Type=simple
User=root
Group=root
RuntimeDirectory=qft8-admin
RuntimeDirectoryMode=0750
Environment=PYTHONPATH=/usr/local/lib/qft8
ExecStart=/usr/bin/python3 /usr/local/lib/qft8/console/admin.py
Restart=on-failure
RestartSec=3
UMask=0027
[Install]
WantedBy=multi-user.target
EOF
cat > /etc/systemd/system/qft8-status.service.d/console.conf <<'EOF'
[Service]
User=qft8-web
Group=qft8-web
EOF
cat > /etc/systemd/system/qft8-update.service.d/maintenance-lock.conf <<'EOF'
[Service]
ExecStart=
ExecStart=/usr/bin/flock -n /run/lock/qft8-maintenance.lock /usr/bin/python3 /usr/local/lib/qft8/qft8_update.py
EOF
systemctl daemon-reload
systemctl enable qft8-admin.service qft8-health.service
if [[ "${1:-}" != --defer ]]; then systemctl restart qft8-admin.service qft8-health.service; fi
echo "Station console: http://$(hostname).local:8080/"
