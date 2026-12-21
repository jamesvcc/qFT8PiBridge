# Bridge maintenance

The single-port, no-login console shows systemd process status and passive TCP listener/established connection counts at port 13498, the default qFT8 bridge port. A port-level observation does not verify ownership, qFT8 session state, CAT, audio or transmission. Settings → Bridge Configuration reads the installed name and TX audio drive (1–100). Apply changes and Restore previous require explicit confirmation, physical RF inhibition and idle clients. The constrained maintenance worker serialises writes against installation, validates the revision and restarts the bridge with rollback on failure. No saved draft is imported.

On a physically attended, idle station, use the installed root-owned command:

```bash
sudo python3 -I /opt/qft8-appliance/current/src/qft8_appliance/bridge.py show
```

Use the current revision printed by show in the local apply command. The command previews old and new values and requires interactive confirmation after physically inhibiting RF transmission, disabling TX and disconnecting all clients. The local tool uses the existing installer lock, validates the exact environment fields, preserves the PipeWire configuration, refuses unknown service-owned listener state or active TCP sockets, writes a private backup, restarts only the bridge and verifies its service-owned listener. A failed activation attempts rollback. For restore or restart use the same command with action restore or restart and the current --expect revision.

The connection guard is a point-in-time check, not an atomic session lock or RF interlock. Keep clients disconnected throughout. A disconnected client does not establish idle RF. Password changes and software updates can restart the bridge. Boot-transaction recovery for bridge settings and live browser activation require further qualification. Automated tests do not transmit RF.

## Maintenance checks

The worker checks fresh qFT8 status again after service probes, then samples TCP connections immediately before allowing maintenance. A missing second sample or a new client blocks the change. The local bridge command takes its final TCP sample after reading qFT8 status. Always inhibit RF and leave clients disconnected throughout maintenance. A client could still arrive after a check.

The Pi inspects every LINK_LOST record in the bounded upstream response. Active loss, malformed rows or an unreadable fault list block maintenance. Each supplied row must have a printable, non-blank code and component without surrounding whitespace, plus a Boolean active flag. Other well-formed codes remain private. A missing list remains compatible with earlier responses. The public history contains at most 16 events and reserves space for an active loss when one exists. It excludes free text.

If an installation is interrupted, inspect existing bridge settings without changing them. Complete recovery before applying or restoring settings or issuing a local restart. The local command and the maintenance worker check for pending recovery records under the installation lock.

## Layered radio and audio diagnostics

The Radio view associates serial and USB ALSA candidates with their parent USB device using sysfs topology (vendor/product identifiers, manufacturer and product, not serial numbers). An optional independent observer runs as the existing qft8-bridge account and reads the PipeWire PulseAudio-compatible server's endpoint lists and defaults with pactl. It does not create streams, open serial ports, run CAT commands, set defaults, change audio levels or start qFT8. Null and monitor endpoints are distinguished from USB endpoints; suspended status alone is not failure. A snapshot expires after 35 seconds. Endpoint presence is not proof that qFT8 opened it or that audio is flowing.

After an idle-station software update, enable the optional observer:

```bash
sudo install -m 0644 systemd/qft8-radio-audio.service /etc/systemd/system/qft8-radio-audio.service
sudo systemctl daemon-reload
sudo systemctl enable --now qft8-radio-audio.service
```

The Radio view works with Linux-only evidence when the observer is absent. Disable the optional service with `sudo systemctl disable --now qft8-radio-audio.service`. Do not infer a specific radio model from USB product strings; multiple interfaces may share the same device parent. No upstream device selection parameters have been assumed.

## Local status on qFT8 3.47

The installer enables the local information server on the Pi. Keep access set to `device`. The trusted LAN console shows selected status fields to everyone who can reach it.

For a legacy 3.47 installation without the installer-managed override, disable TX, disconnect clients and keep SSH open. Check `systemctl cat qft8-bridge.service` first if you have customised the start command. Preserve your own options.

```bash
sudo install -d -m 0755 /etc/systemd/system/qft8-bridge.service.d
sudo tee /etc/systemd/system/qft8-bridge.service.d/info-local.conf >/dev/null <<'UNIT'
[Service]
ExecStart=
ExecStart=/opt/qft8/current/qFT8 --bridge --name ${BRIDGE_NAME} --tx-volume ${TX_VOLUME} --info-port 13502 --info-access device
UNIT
sudo systemctl daemon-reload
sudo systemctl restart qft8-bridge.service
sleep 15
sudo ss -ltnp 'sport = :13502'
curl -fsS http://127.0.0.1:13502/health
```

Expect loopback listeners only and a health state of `ok`. Open Radio and connect one client. In the Pi Zero 2 W and QMX captures the iPhone opened serial and both audio streams. The Mac running 3.47 also supplied frequency, CAT, audio level, decode counts and clock offset. The console follows each client's reported capabilities.

To revert or before downgrading to a version without these options, make the station idle again, remove only the drop-in created above and reload the service.

```bash
sudo rm /etc/systemd/system/qft8-bridge.service.d/info-local.conf
sudo systemctl daemon-reload
sudo systemctl restart qft8-bridge.service
```


## Dedicated bridge packaging

Beta 1.1.0-beta.2 obtains the upstream dedicated bridge from a stable versioned release. A root-owned compatibility launcher retains the existing service command and strips only its leading legacy `--bridge` switch. The system OpenJDK 21 Headless runtime runs the verified JAR as the existing bridge account. The same API v1, credentials, encrypted transport and radio/device ownership apply. The installer validates the service-owned information listener and actual API version after switching. The API and client remain independent of the Java distribution; physical CAT/audio and client interoperability require separate qualification.

Maintenance in beta.3 and later handles explicit HTTP 429 from the loopback information API by discarding the incomplete sample and waiting 1.1 seconds before a fresh status/health pair, within a three-attempt bound. Ordinary telemetry remains non-retrying. A known unsafe or incomplete status, other HTTP failures, invalid data, link faults, and persistent throttling never establish idle. Existing listener ownership and socket rechecks remain mandatory.


## Configuration inspection

[Dedicated bridge option coverage](BRIDGE_OPTIONS.md) records the evidence and remaining discovery work. The profile response adds schema metadata and validated previous values from the same restricted environment parser. The worker still accepts exactly two settings. The browser displays configured values only. The exporter explicitly selects the TX level and schema version. No new port, process or data flow to another host is required. A legacy name beginning with a hyphen remains readable. Rename it before applying changes. The installer rejects new ambiguous names.

## Beta 9 · Bridge configuration

Beta 9 replaces the legacy drop-in on local install or first extended apply with the managed argument launcher. The original ports are defaults. See [option and endpoint handling](BRIDGE_OPTIONS.md). Do not manually add the earlier override to a managed station.
