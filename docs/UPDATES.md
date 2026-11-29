# Software updates and recovery

Three separate channels: official qFT8 stable, Trixie package updates, and appliance release packages. Candidate installations may see candidates and stable packages; stable installations see stable releases only. No published release is a normal result. Packages are accepted only from the configured public repository with an API-provided SHA-256 digest. This is not an independent signing key.

## Appliance software

The installed compatibility path /usr/local/lib/qft8 becomes a symlink to a complete root-owned directory under /usr/local/lib/qft8-releases. The store is on the same filesystem so Linux renameat2 can atomically exchange a legacy directory and symlink. Subsequent switches use atomic symlink replacement. A previous pointer permits rollback; candidate files are compiled and flushed before activation. Existing static service units must match the package; the updater refuses unplanned unit migrations. The first rc.2 portal update necessarily runs the old updater, so the first atomic migration happens on the next update, or when the new local update entry point is used directly.

Post-install checks require the relevant systemd services, the HTTP health route, fresh telemetry and a brief continuous healthy interval. This does not validate CAT or TX. Power-loss behavior has not been validated on a physical Pi.

## Recovery

- Keep external power connected, stop TX and finish QSOs before maintenance.
- Portal: Maintenance > Restore previous appliance.
- Local: sudo python3 /usr/local/lib/qft8/console/appliance.py rollback
- Inspect systemctl status qft8-controller qft8-admin qft8-health qft8-status and their journals.
- Inspect /usr/local/lib/qft8 and /usr/local/lib/qft8-releases/previous to identify the active and previous version.
- If Wi-Fi fails, create the empty qft8-recovery marker on the SD boot partition and reboot; a functioning saved home profile is still required.

Rollback restores appliance code, not OS packages, upstream qFT8, settings or telemetry. Legacy rollback returns the original real directory. A failed rollback can require local recovery. Use a backup before first migration.
