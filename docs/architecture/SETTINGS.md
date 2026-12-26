# Appliance configuration

The owner's design decision is no authentication, no login, no administrative token and one HTTP port (8080). This is a trusted private LAN appliance: anyone who can reach the console from an allowed LAN address can change the supported settings. Never forward the port, expose it to the Internet or use an untrusted shared LAN. HTTP is not encrypted. Origin and Host checks reduce cross-site browser requests and DNS rebinding; they are not authentication or a defence against another LAN user. Direct clients can supply these headers.

The first browser-write operation is restricted to page selection and rotation interval (3–60 seconds). It uses a service-owned persistent JSON file, never root-owned system configuration. The unprivileged console accepts only a small validated JSON request, revision-checks concurrent edits, retains one previous version in the same atomic file and rate-limits writes. The display consumes the shared snapshot and applies changes without a service restart. Fault/recovery priorities remain effective. A saved setting is not proof of physical display output. This page preference endpoint has no privileged operations.

Enable the feature once after updating the appliance:

```bash
sudo install -d -m 0755 /etc/systemd/system/qft8-appliance.service.d
sudo install -m 0644 systemd/qft8-appliance.service.d/preferences.conf /etc/systemd/system/qft8-appliance.service.d/preferences.conf
sudo systemctl daemon-reload
sudo systemctl restart qft8-appliance.service
sudo systemctl restart qft8-display.service
```

The last restart loads the new display code on existing installations; subsequent preference changes need no restart. The browser's Settings view previews, applies and restores preferences. Existing display.env values seed initial settings; after a successful browser save the overlay takes precedence. The legacy local settings tool refuses changes while the overlay exists. Remove the drop-in and restart the console to disable browser changes and return to the existing environment settings on next display restart; the persisted JSON remains for future re-enablement. The console supports the actual IPv4 address and local hostname on port 8080 for changes. No additional port or credential is used.


The identity form saves a friendly appliance name and optional station callsign label through the same unprivileged, revision-checked browser boundary. These are presentation labels only; hostname, mDNS, bridge identity and radio settings are not modified. One previous identity is retained.

Hardware output preferences select the locally commissioned backend, a software image (128–800 pixels per side, maximum 384000 pixels), or headless output. ST7789 orientation can override the local panel orientation without changing wiring. Optional gesture mappings override only the existing input profile. To enable runtime switching, install systemd/qft8-display.service.d/management.conf under /etc/systemd/system/qft8-display.service.d/, reload systemd and restart the display service. The browser saves desired settings; the independent display reports actual selected backend and fallback status. A failed hardware opening falls back to a virtual image. Existing hardware setup and GPIO assignments remain local. No privileged operations or new wiring are exposed.

The managed UPS monitor uses a fixed 1,000 mAh Waveshare C preset, with pause, calibration, sample interval and low-voltage advisory in Settings. The installer enables managed preferences.

Settings → Bridge Configuration reads and applies installed name, TX audio level and [dedicated 3.50 options](BRIDGE_OPTIONS.md) through the locked worker. Confirm RF inhibition and disconnect all clients before apply or restore. The local installed bridge maintenance command provides revision-checked show/apply/restore/restart, explicit physical TX inhibition and idle confirmation, checks service-owned listener and absence of active TCP connections before restarting, and attempts rollback on failed activation. See docs/architecture/BRIDGE.md. The transport check is not an RF interlock and a new client can race it.

## Software maintenance

The [confirmed update service](../UPDATES.md) uses a separate local socket. Removing the display preference drop-in does not turn off software updates. Any LAN user with console access can submit an update confirmation.

## Passwords

Run the local installer once to refresh the socket worker. Enable browser preferences as above. Settings → Passwords accepts 8–63 ASCII letters, digits or `. ! @ # _ + ? = -`. The console sends the new password over HTTP and leaves the stored value hidden in this form. Beta 9 adds an explicit HTTP reveal of the managed bridge password under Bridge Configuration. See [extended settings](BRIDGE_OPTIONS.md). Use unique passwords on a private network.

Change the hotspot password on the home LAN. The recovery helper refuses changes on an active or forced hotspot, reloads the private profile and verifies it with NetworkManager. On failure it attempts to restore the profile. Home Wi-Fi profiles stay unchanged.

Changing the qFT8 3.47 password requires an idle bridge. Keep TX disabled and clients disconnected until verification finishes. The maintenance worker writes a root-only environment file, restarts the service and checks the listener. Reconnect with the new password to verify the login. To revert to upstream password handling while idle, remove only the console override and its file, then restart.

```bash
sudo rm -f /etc/systemd/system/qft8-bridge.service.d/90-console-password.conf
sudo rm -f /etc/qft8-appliance/bridge-password.env
sudo systemctl daemon-reload
sudo systemctl restart qft8-bridge.service
```

The Beta worker uses the same stop and verification sequence as maintenance for confirmed profile changes. It always requires disconnected clients because the profile includes TX drive. After verifying shutdown it saves the previous file and atomically replaces the active one. Failed verification triggers a further strict check if the service is live. If isolation cannot be re-established, keep RF inhibited and use SSH to inspect both files before any restart. An older worker retains its previous restart procedure until upgraded.

## Radio Face

The existing console serves GET /api/paper-catalogue on demand. POST /api/paper-preview accepts a values object and a source of demo, live or standby. It returns a 250 × 122 PNG without writing. POST /api/settings/paper accepts revision with either values or test set to true. Use the current revision from /api/status. The server rejects incompatible slots, unexpected fields, invalid types, stale revisions and rapid writes. The trusted LAN can read and change preferences over unencrypted HTTP. The editor does not commission hardware.

Values use version 2, interval in seconds, flip as a Boolean and six named slots. See [Radio Face](../display/RADIO_FACE.md) for defaults, recovery and capability rules.

### UPS profile (Beta 11)

The existing power.json revisioned current/previous record adds profile (local, none, waveshare-c, geekworm-x306-v1.3) and nominal_capacity_mah (null or 100–10000 whole mAh). Local is the backward-compatible choice resolved from the locally commissioned sensor profile, otherwise external power. Waveshare cannot be activated remotely without local commissioning. Old records migrate in memory; new saves use atomic writes. The fixed Waveshare 1000 mAh capacity remains unchanged. See [upgrade/rollback](../power/X306-V1.3.md#upgrade-and-rollback).
