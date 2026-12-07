# Troubleshooting and recovery

Start with the observable symptom. Keep TX disabled while diagnosing radio, time, network or update problems. If an update is running, maintain external power and do not restart services or remove the SD card until it is safe.

## Quick diagnostic matrix

| Symptom | Likely area | First check |
|---|---|---|
| Portal unreachable | WLAN, IP, dashboard | Same network; correct current IP; port 8080 |
| Portal reports stale/connection lost | Dashboard sampler or link | Reconnect; check service and logs |
| Bridge stopped | Upstream process | Bridge service state and journal |
| USB device missing | Cable, OTG port, radio power | Correct data cable and USB inventory |
| Radio detected but no decodes | Audio, radio setup, UTC | qFT8 receive settings and both clocks |
| Incorrect UTC | NTP/device/RTC | Measure offset; verify reference |
| TFT blank | Hardware/backlight/controller | Wake with brief A press; portal state |
| Battery unavailable | UPS profile, sensor, stale telemetry | Correct supported hardware and valid samples |
| Release check failed | Home profile, Internet, GitHub/package | Last release check detail |
| Maintenance busy | Lock or independent job | Wait; inspect job status and service logs |
| Reboot or halt repeatedly | Power, watchdog or low-voltage protection | Stable external power; examine logs |

## Portal or network unavailable

Verify that the client is connected to the appliance's current network. The default portable address is `192.168.50.1`; a home DHCP address can change. A Wi-Fi network without Internet can still support local access.

If SSH works, inspect:

```bash
nmcli -g GENERAL.CONNECTION,IP4.ADDRESS device show wlan0
ip -4 addr
systemctl status qft8-network qft8-controller qft8-status --no-pager
curl -fsS http://127.0.0.1:8080/health
```

A successful local HTTP response establishes listener liveness, not access from another device or radio readiness. Check guest isolation, address resolution and the actual interface. Do not disable the firewall or expose the port publicly as a troubleshooting shortcut.

### Emergency Wi-Fi recovery

If custom network switching makes the Pi unreachable, the boot-partition marker bypasses custom network management.

1. Stop radio operation and power down safely. If you cannot reach the system, use an appropriate local console or physical shutdown when available; avoid pulling power during maintenance.
2. Remove the microSD only once halted and isolated from power.
3. Insert the card in a computer. On its FAT boot partition (often named `bootfs`), create an empty file named exactly `qft8-recovery`, with no extension.
4. On macOS, if the partition is mounted as `bootfs`, for example:

    ```bash
    touch /Volumes/bootfs/qft8-recovery
    ```

5. Eject the card properly, reinsert it and boot. Raspberry Pi OS will manage its saved profiles. If none works, use local access to repair the network.
6. Once access is restored, correct the saved home profile and verify it independently.
7. Remove the marker on the Pi and reboot while idle:

    ```bash
    sudo rm -f /boot/firmware/qft8-recovery
    sudo reboot
    ```

The marker does not reset passwords or restore a deleted profile.

## Bridge or USB failure

Check the upstream service and USB inventory:

```bash
systemctl status qft8-bridge --no-pager
journalctl -u qft8-bridge -b -n 80 --no-pager
lsusb
ls -l /dev/serial/by-id/
cat /proc/asound/cards
```

An empty or missing serial-by-id directory is not necessarily a failure; some devices expose only ttyACM/ttyUSB names. Do not open CAT or audio handles independently while qFT8 owns them. Check the correct radio profile, power, data cable and client settings first.

If the bridge remains stopped after fixing the cause, finish any maintenance, disable TX and restart only that service:

```bash
sudo systemctl restart qft8-bridge
```

Reconnect qFT8 and verify receive and controlled transmit. A running process does not demonstrate CAT or audio function.

## Display, UPS or clock problems

Brief A wakes a dimmed TFT. Verify profile and controller status, header orientation and power; isolate power before reseating boards. A reference display fault need not prevent networking or UPS telemetry. A headless profile does not provide a TFT or buttons.

Check the health service and telemetry files:

```bash
systemctl status qft8-controller qft8-health --no-pager
journalctl -u qft8-controller -b -n 80 --no-pager
cat /run/qft8-telemetry/battery.json
```

Do not enable battery protection with invalid or stale readings. Check the reference UPS and I²C configuration. Avoid writing sensor registers or scanning the live bus indiscriminately. If the Pi clock is suspect, follow [Time synchronisation](time.md); do not blindly transfer an RF offset.

## Update problems

See [Updates and recovery](../UPDATES.md) for channel selection, migration and rollback. An empty release channel is a normal result. If the portal reports an error, read the actual last release-check message rather than repeatedly pressing Update.

While on the home network and idle, collect:

```bash
cat /usr/local/lib/qft8/APPLIANCE_VERSION
cat /opt/qft8/VERSION
systemctl status qft8-admin qft8-update qft8-appliance-update qft8-appliance-rollback --no-pager
journalctl -u qft8-appliance-update -b -n 100 --no-pager
```

A oneshot updater may be inactive following a successful run. Inspect the current job and journal. Do not forcibly remove lock files, kill APT or start overlapping upgrades. An OS package failure is not repaired by rolling back appliance code.

## Watchdog or low-voltage reboot/halt

Connect stable external power and inspect the previous boot journal if retained:

```bash
journalctl --list-boots
journalctl -b -1 -p warning --no-pager
```

If accessible, disable the watchdog and automatic low-battery shutdown in **Settings**, save and reboot while idle. If a watchdog boot loop prevents access, use another Linux system to mount the root filesystem of a safely removed card, back it up, and remove only the appliance-created `/etc/systemd/system.conf.d/qft8-watchdog.conf` drop-in from that filesystem. Do not delete unrelated systemd settings. Repair the saved watchdog preference after boot. A Linux root filesystem is generally not writable directly on macOS without suitable support.

## Collect an effective support report

Use **Maintenance → Download sanitised report** and review the downloaded JSON. Record appliance version, upstream qFT8 version, OS/model, hardware profile, radio/interface, network mode, exact error, steps to reproduce and whether it followed an upgrade. Include relevant redacted log excerpts. Do not include `config.sh`, bridge passwords, home Wi-Fi passwords or an entire private journal.

Report reproducible appliance defects in the [repository issues](https://github.com/jamesvcc/qFT8PiBridge/issues). For upstream qFT8 application behaviour, consult the upstream project first.

## Safe mode for optional hardware or automation faults

The boot marker `qft8-safe-mode` is distinct from the network-only `qft8-recovery` marker. Create an empty file on the boot partition using the same safe SD removal procedure above. On the Pi, the marker path is `/boot/firmware/qft8-safe-mode`.

After reboot, safe mode suppresses custom network selection, physical display/button use by the controller, automatic upstream qFT8 update requests, automatic USB bridge restarts and automatic low-voltage shutdown. The OS uses its existing saved WLAN profiles. The upstream bridge, management portal and health monitoring still run. This is not a rescue OS, and does not disable the separately configured systemd hardware watchdog. Use stable external power; physical button shutdown is unavailable in safe mode.

When repairs are complete, remove the safe-mode marker while idle and reboot:

```bash
sudo rm -f /boot/firmware/qft8-safe-mode
sudo reboot
```

Verify safe mode and boot recovery helper status in **Radio & system**.

## Clean Trixie audio and recovery

The installer requires `pulseaudio-utils` alongside PipeWire, PipeWire-Pulse and WirePlumber. Existing appliances can install it with `sudo apt install pulseaudio-utils` while idle; the rc.2 updater also attempts additive dependency remediation on supported upgrades. Do not install a competing PulseAudio daemon.

### Isolate the failing layer

Disable TX at the radio and client, disable VOX/data VOX, disconnect operating clients and finish all maintenance. Do not send test audio to the radio, open CAT independently, reset USB or bypass the upstream fail-safe.

```bash
lsusb
lsusb -t
cat /proc/asound/cards
arecord -l
aplay -l
ls -l /dev/snd/
sudo journalctl -k -b -n 100 --no-pager
```

These commands list devices; they do not play or record audio. On Pi 5, use a normal USB-A host port and a known-good data cable to the radio's USB connector. Do not assume the Pi's USB-C power connector is the correct radio host port. Compare USB enumeration before and after a controlled reconnect while TX is inhibited. Serial detection alone is not audio detection.

Run audio-server queries in the same user session as the bridge (not root's session):

```bash
bridge_user=$(systemctl show -p User --value qft8-bridge.service)
# Continue only if bridge_user is the expected non-root service account.
bridge_uid=$(id -u "$bridge_user")
# Continue only if bridge_uid is nonzero.
bridge_audio() {
    sudo runuser -u "$bridge_user" -- env \
        XDG_RUNTIME_DIR="/run/user/$bridge_uid" \
        DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$bridge_uid/bus" \
        PULSE_SERVER="unix:/run/user/$bridge_uid/pulse/native" "$@"
}
bridge_audio pactl info
bridge_audio pactl list short sources
bridge_audio pactl list short sinks
bridge_audio pactl --format=json list sources
bridge_audio pactl --format=json list sinks
bridge_audio wpctl status
```

| Finding | Next action |
|---|---|
| No USB audio-class interface | Check radio power, connector, cable and USB host enumeration. Do not restart the audio server repeatedly. |
| USB audio interface but no USB ALSA capture/playback pair | Check `lsusb -t`, kernel messages and `snd_usb_audio` binding. Do not reload live drivers. |
| ALSA pair present but no physical source/sink for the same card | Check the bridge user's PipeWire/WirePlumber session, profile and device properties. Dummy output, monitors and HDMI do not count. |
| Physical pair visible, bridge fails to start | Inspect the bridge journal and upstream version. |
| Physical pair visible, bridge active but qFT8 reports no audio | Compare the upstream device listing and client selection; a device-opening/configuration fault is possible, not proven. |
| Multiple USB audio cards or missing mapping metadata | Identify the intended card locally; do not assume an unrelated USB headset is the radio. |

### Explicit recovery

Use **Settings → Recover audio and restart bridge** only while idle with TX disabled and all clients disconnected. Recovery refuses established TCP sessions or an unknown TCP session state (an empty session list is not proof of TX safety). It checks USB and ALSA before stopping the bridge; missing hardware is reported without restarting services. Otherwise it restarts only the bridge user's existing audio services, allows bounded discovery retries and attempts to start the bridge again even if audio recovery fails. A successful job means an OS-level physical USB pair was visible and systemd reported the bridge active, not that qFT8 opened the intended radio. A failed job may still have restored the bridge service; check its state.

The latest explicit recovery result is historical, not live. **Maintenance → Download sanitised report** includes its timestamp, fixed result code and before/after counts, with `null` for unavailable or unrun checks. It excludes raw device names, paths, journal text and addresses from the new record. The Radio & system tab retains the existing compatibility tools, TCP sessions and bounded journal counters.

### Upstream device enumeration (operator only)

If the OS pair is present but the client still reports no sound, use the upstream `--list-devices` command only during a separate, supervised maintenance window. Disable TX and VOX at the radio, disconnect clients, check no updater or maintenance is running, and stop the controller and bridge before running the command to prevent device contention. Retain the original service states and restore them after the check; do not run this command concurrently with the bridge.

```bash
bridge_audio timeout 15s /opt/qft8/qFT8 --list-devices
```

Compare its output with the actual USB source and sink above, using the correct radio profile and current device identifiers. USB card indices may change. If qFT8 cannot list the physical devices despite the OS inventory, investigate upstream enumeration or permissions. If it lists them but the client cannot open them, investigate selection and application/session errors. Review the local output before sharing. Reconnect with TX disabled, confirm receive waterfall, decoding and CAT, and complete the separate supervised TX commissioning procedure before transmitting.

Automatic USB-return bridge restart remains opt-in. No new background recovery or USB reset is introduced. An absent TCP session does not establish TX state.
