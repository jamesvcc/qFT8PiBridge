# Local data and privacy

The appliance collects local station and system information: hostname, Wi-Fi profile/SSID and addresses, USB serial/audio identifiers, system and service state, update history, clock provenance and battery/CPU telemetry. The unauthenticated console exposes this to reachable clients by design. Keep it on a trusted network.

- NetworkManager retains Wi-Fi credentials; /etc/qft8/bridge.env holds the bridge credential. Keep backups and config.sh private, preferably encrypted at rest. Never post them to an issue.
- Volatile telemetry lives in /run; persistent history in /var/lib/qft8/health.sqlite3 retains up to 10,080 minute samples (roughly seven days when continuously operating). Other maintenance and OS journal state has separate retention.
- Preview local deletion with sudo python3 scripts/manage.py clear-history; add --apply to clear recorded samples. New sampling continues. This is logical deletion, not secure erasure of SD media or old backups.
- Review the diagnostic JSON before sharing. It is reduced, not anonymised.
- Outbound communications include GitHub releases, configured APT repositories and OS time servers. The separately licensed qFT8 application has its own features and network communications; consult its upstream documentation. No cloud telemetry service is implemented by this wrapper.

For disposal, retire the appliance, remove private backups you no longer need, and follow appropriate media sanitisation procedures. No GDPR conformity claim is made.
