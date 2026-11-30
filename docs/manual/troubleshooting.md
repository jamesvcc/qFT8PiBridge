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

With TX disabled, disconnect clients and check `lsusb`, `cat /proc/asound/cards`, `pactl list short sources`, `pactl list short sinks` and `/opt/qft8/qFT8 --list-devices`. Run the last three as the bridge user. Dummy output and monitor sources are not physical radio capture. A running service does not establish CAT, audio or session health. USB card numbers can change. Prefer the physical USB source rather than its monitor; reselect playback when the index changes.

If hardware appears in Linux but the bridge cannot open audio, stop the bridge and controller, restart user audio services (`systemctl --user restart pipewire pipewire-pulse wireplumber`), verify devices, then start bridge and controller. The advanced console offers an explicit audio recovery action. Never restart an active QSO or bypass the upstream fail-safe. If lsusb shows no radio, investigate USB power, cable, radio and host enumeration independently.

The Radio & system tab shows compatibility-tool availability, established TCP sessions and counts from the latest 300 bridge journal lines. They are a bounded diagnostic window, not lifetime totals or a TX-state indicator. The sanitised report includes these counts without journal text or addresses.

Automatic USB-return bridge restart is opt-in from rc.4. Use explicit audio recovery while the transmitter is disabled and operating clients are disconnected. An absent TCP session does not establish TX state.
