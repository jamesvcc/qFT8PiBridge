#!/usr/bin/env bash
# Migrate an existing supported appliance from a fresh, reviewed checkout.
# Back up private configuration, preserve the current release for rollback,
# and verify the new software without replacing the operating system.
set -euo pipefail
[[ $EUID == 0 ]] || { echo 'Run with sudo: sudo bash migrate.sh' >&2; exit 1; }
cd "$(dirname -- "$0")"
[[ -f /usr/local/lib/qft8/APPLIANCE_VERSION && -f /usr/local/lib/qft8/status.py ]] || {
    echo 'Existing supported appliance not found; use install.sh for a fresh OS.' >&2; exit 1;
}
[[ -f /etc/qft8/controller.conf && -f /etc/qft8/bridge.env ]] || {
    echo 'Installed configuration missing; stop and inspect the existing installation.' >&2; exit 1;
}
echo "Migrating $(cat /usr/local/lib/qft8/APPLIANCE_VERSION) to $(cat VERSION)."
echo 'Before proceeding: finish QSOs, disable TX, use external power and keep a recoverable SD backup.'
# mktemp creates a private directory; manage.py writes a mode-0600 archive.
backup="$(mktemp -d /var/backups/qft8-migration.XXXXXXXX)"
python3 scripts/manage.py backup "$backup/configuration.tar.gz"
# Save the installed unit/configuration metadata locally for recovery.
# No network profile is changed and nothing is uploaded.
tar -czf "$backup/host-configuration.tar.gz" -C / etc/qft8 etc/systemd/system etc/NetworkManager/system-connections boot/firmware/config.txt
chmod 600 "$backup/"*.tar.gz
echo "Private migration backups: $backup (contain credentials; do not share)."
bash update-dashboard.sh
python3 scripts/verify-install.py
echo "Migration verified: $(cat /usr/local/lib/qft8/APPLIANCE_VERSION)."
echo 'Reboot while idle to check normal boot, then verify radio operation.'
