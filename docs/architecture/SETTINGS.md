# Appliance configuration

The owner's design decision is no authentication, no login, no administrative token and one HTTP port (8080). This is a trusted private LAN appliance: anyone who can reach the console from an allowed LAN address can change the supported settings. Never forward the port, expose it to the Internet or use an untrusted shared LAN. HTTP is not encrypted. Origin and Host checks reduce cross-site browser requests and DNS rebinding; they are not authentication or a defence against another LAN user. Direct clients can supply these headers.

The first browser-write operation is restricted to page selection and rotation interval (3–60 seconds). It uses a service-owned persistent JSON file, never root-owned system configuration. The unprivileged console accepts only a small validated JSON request, revision-checks concurrent edits, retains one previous version in the same atomic file and rate-limits writes. The display consumes the shared snapshot and applies changes without a service restart. Fault/recovery priorities remain effective. A saved setting is not proof of physical display output. No arbitrary command, root helper, service restart, TX action, hardware wiring or network change is exposed.

Enable the feature once after updating the appliance:

```bash
sudo install -d -m 0755 /etc/systemd/system/qft8-appliance.service.d
sudo install -m 0644 systemd/qft8-appliance.service.d/preferences.conf /etc/systemd/system/qft8-appliance.service.d/preferences.conf
sudo systemctl daemon-reload
sudo systemctl restart qft8-appliance.service
sudo systemctl restart qft8-display.service
```

The last restart loads the new display code on existing installations; subsequent preference changes need no restart. The browser's Settings view previews, applies and restores preferences. Existing display.env values seed initial settings; after a successful browser save the overlay takes precedence. The legacy local settings tool refuses changes while the overlay exists. Remove the drop-in and restart the console to disable browser changes and return to the existing environment settings on next display restart; the persisted JSON remains for future re-enablement. The console supports the actual IPv4 address and local hostname on port 8080 for changes. No additional port or credential is used.

Hardware, bridge, network, update and power protection changes remain outside this first browser-write scope. Future changes require narrow capability design and recovery qualification, not a general privileged shell endpoint.

The identity form saves a friendly appliance name and optional station callsign label through the same unprivileged, revision-checked browser boundary. These are presentation labels only; hostname, mDNS, bridge identity and radio settings are not modified. One previous identity is retained. The Hardware view presents board, kernel, architecture, standard configured panel/button/UPS profiles and Linux device nodes. It does not scan buses or automatically select wiring, and custom profile paths are not opened by inventory. Hardware selection and changes require a later capability-specific implementation.

Hardware output preferences select the locally commissioned backend, a software image (128–800 pixels per side, maximum 384000 pixels), or headless output. ST7789 orientation can override the local panel orientation without changing wiring. Optional gesture mappings override only the existing input profile. To enable runtime switching, install systemd/qft8-display.service.d/management.conf under /etc/systemd/system/qft8-display.service.d/, reload systemd and restart the display service. The browser saves desired settings; the independent display reports actual selected backend and fallback status. A failed hardware opening falls back to a virtual image. Existing hardware setup and GPIO assignments remain local. No privileged operations or new wiring are exposed.

Power preferences use the same unprivileged persistence and restore boundary. The managed UPS monitor can pause reads, override the locally confirmed shunt, store nominal capacity, select 2–8 second polling and display an optional three-sample low-voltage advisory. The monitor uses the local I2C profile. A separate full-charge confirmation starts [discharge estimates](../power/COMMISSIONING.md) for the current monitor session. Automatic shutdown is disabled.

The Bridge view reports passive TCP port 13498 listener and established connection evidence separately from unsupported qFT8 session/CAT/audio state. The browser persists proposed bridge name and TX audio level only; it cannot restart the radio service or alter its actual configuration. The local installed bridge maintenance command provides revision-checked show/apply/restore/restart, explicit physical TX inhibition and idle confirmation, checks service-owned listener and absence of active TCP connections before restarting, and attempts rollback on failed activation. See docs/architecture/BRIDGE.md. The transport check is not an RF interlock and a new client can race it.

## Software maintenance

The [confirmed update service](../UPDATES.md) uses a separate local socket. Removing the display preference drop-in does not turn off software updates. Any LAN user with console access can submit an update confirmation.
