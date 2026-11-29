#!/usr/bin/env bash
# Install local management console assets and a least-privilege service boundary.
set -euo pipefail
[[ $EUID == 0 ]] || { echo 'Run with sudo'; exit 1; }
cd "$(dirname -- "$0")"
if ! command -v openssl >/dev/null || ! command -v iw >/dev/null; then
    apt-get install -y openssl iw
fi
getent passwd qft8-web >/dev/null || useradd --system --user-group --no-create-home --shell /usr/sbin/nologin qft8-web
install -d -m 755 /usr/local/lib/qft8/console /etc/systemd/system/qft8-status.service.d /etc/systemd/system/qft8-update.service.d
install -d -m 750 -o root -g qft8-web /etc/qft8/console
install -m 644 admin.py /usr/local/lib/qft8/console/admin.py
# Root broker needs existing updater helpers on its module search path.
for f in ui.js theme.css manifest.json icon.svg sw.js; do install -m 644 "$f" /usr/local/lib/qft8/console/; done
# Optional genuine brand assets, supplied by the club. No external asset requests at runtime.
for f in logo.png signika.woff2; do
    if [[ -f "$f" ]]; then install -m 644 "$f" /usr/local/lib/qft8/console/; fi
done
if [[ ! -s /etc/qft8/admin.token ]]; then
    (umask 077; openssl rand -hex 24 > /etc/qft8/admin.token)
fi
chmod 600 /etc/qft8/admin.token
if [[ ! -s /etc/qft8/console/cert.pem || ! -s /etc/qft8/console/key.pem ]]; then
    host="$(hostname)"
    [[ "$host" =~ ^[A-Za-z0-9-]+$ ]] || { echo 'Invalid hostname for TLS'; exit 1; }
    ap="$(sed -n 's/^AP_IP=//p' /etc/qft8/controller.conf)"
    [[ "$ap" =~ ^[0-9.]+$ ]] || { echo 'Invalid AP address'; exit 1; }
    (umask 077; openssl req -x509 -newkey rsa:2048 -nodes -days 365 -subj "/CN=$host.local" \
        -addext "subjectAltName=DNS:$host.local,DNS:$host,IP:$ap" \
        -keyout /etc/qft8/console/key.pem -out /etc/qft8/console/cert.pem)
fi
chown root:qft8-web /etc/qft8/console/{key,cert}.pem
chmod 640 /etc/qft8/console/{key,cert}.pem
cat > /etc/systemd/system/qft8-admin.service <<'EOF'
[Unit]
Description=qFT8 fixed-action privileged maintenance broker
After=NetworkManager.service
[Service]
Type=simple
User=root
Group=qft8-web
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
systemctl enable qft8-admin.service
if [[ "${1:-}" != --defer ]]; then systemctl start qft8-admin.service; fi
echo 'HTTPS console: https://' "$(hostname).local:8443"
echo 'Administrator token: sudo cat /etc/qft8/admin.token'
