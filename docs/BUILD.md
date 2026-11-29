# Build and commissioning guide

## Bill of materials

| Part | Specification | Notes |
|---|---|---|
| Raspberry Pi Zero 2 W / WH | 64-bit Raspberry Pi OS Lite Trixie | Use soldered 40-pin header or WH |
| Display | Adafruit Mini PiTFT 1.3-inch 240×240 ST7789 | Verify CE0/DC25/BL22; buttons GPIO23/24 |
| UPS | Waveshare UPS HAT (C), 1000 mAh cell | Confirm actual cell and polarity; I²C 0x43 |
| Storage | Quality high-endurance microSD, 16 GB or larger | Standard Raspberry Pi Imager install; no custom image |
| Radio cable | USB OTG adapter and appropriate USB cable | Data-capable, not charge-only |
| Mechanics | M2.5 standoffs and screws, insulating spacers | Measure stack clearance; keep battery away from screws |
| Optional RTC | 3.3 V DS3231 at I²C 0x68 | No RTC needed for browser synchronisation |

Do not place a Li-ion cell against sharp solder joints, hot components or compress it in an enclosure. Follow the UPS manufacturer's charging and battery instructions. The enclosure source is parametric, not a tested mechanical design.

## First installation

Use Raspberry Pi Imager: Raspberry Pi OS Lite (64-bit), Trixie; set hostname, user, SSH, country and home Wi-Fi. Connect over SSH. Install Git if needed, clone the public repository and run:

```bash
git clone https://github.com/jamesvcc/qFT8PiBridge.git
cd qFT8PiBridge
bash configure.sh
sudo bash install.sh ./config.sh
sudo reboot
```

The local wizard uses the active OS home profile and asks privately for hotspot and bridge credentials. It does not store them in the browser. The normal installer will set up the bridge and all appliance services. Keep config.sh private (mode 600).

## Operation

At home, open http://qFT8.local:8080/ (or your hostname). In portable mode connect to the hotspot and open http://192.168.50.1:8080/. Port 8080 is intentionally unauthenticated; only use on a trusted private network. Button A short: page; hold 3 seconds: switch WLAN. B hold 5 seconds: orderly poweroff. Avoid disconnecting power during shutdown or maintenance. TFT pages: station, CPU/RAM, storage/update, power, UTC, connection. Optional connection QR: install python3-qrcode on home Wi-Fi and restart controller. The connection page contains only URL, no passwords.

Use Overview for passive pre-flight checks. USB serial/audio inventory is not proof of CAT or PTT. qFT8 owns the serial/audio devices, so the console does not open them. Select preferred radio in Settings for a manual label. Confirm operating frequency, mode, power, PTT and SWR in the radio and qFT8 application. Time & sync supports NTP, browser and manual qFT8 RF offset transfer. Always disable TX before clock steps.

Settings: nominal cell capacity, voltage thresholds, delay, low-battery shutdown, watchdog, display timeout, radio label, automatic qFT8 updates. Export/import non-secret JSON; reset does not erase Wi-Fi or bridge credentials. Display timeout/watchdog changes require reboot. Manage home profile/credentials via local Raspberry Pi OS (nmcli/Imager) and private config.sh, not unauthenticated web forms. Do not overwrite working home profiles; retain emergency recovery marker access.

## Commission in this order

- [ ] Record baseline version, home IP, battery readings and service state; copy the SD card contents/configuration if practical.
- [ ] Test normal boot, portal, radio receive and TX using appropriate dummy load or antenna; verify CAT and audio in qFT8.
- [ ] Check TFT orientation, six pages, short/long button actions and backlight.
- [ ] Test force hotspot and rejoin home. Keep access to SD recovery marker; do not run both button and browser network commands at once.
- [ ] Check browser sync against independent UTC; verify NTP recovery and RF offset sign before transferring.
- [ ] Test USB detach/reconnect and bridge crash recovery while TX disabled.
- [ ] Verify battery current direction against known charging/discharging state, voltage against meter, and measured discharge capacity. Observe several discharge cycles before choosing voltage thresholds.
- [ ] Only then enable low-voltage shutdown; test with no radio TX and external power ready. Verify orderly halt before UPS cuts output. Restore defaults if readings are unreliable.
- [ ] Test watchdog separately with local access, never during package updates. Check /dev/watchdog0 and systemd manager RuntimeWatchdogUSec after reboot. The watchdog covers manager/kernel lockup, not every application failure.
- [ ] Scan OS/qFT8 updates; install individually on stable external power; inspect service status afterward. Test appliance rollback using a known previous snapshot.
- [ ] Verify export excludes credentials. Test factory defaults (non-secret settings only).
- [ ] Check mechanical measurements and make a small fit test before printing full enclosure.

## Recovery

SSH to current home IP or hostname. If networking fails, power down safely, create empty qft8-recovery at the root of the SD boot partition, and reboot. This bypasses custom network switching; the OS must still have a working home profile. Remove marker after repair.

To inspect: `systemctl status qft8-bridge qft8-controller qft8-status qft8-admin qft8-health`; use `journalctl -u UNIT -b`. For appliance rollback from SSH: `sudo python3 /usr/local/lib/qft8/console/appliance.py rollback`. Software snapshots do not roll back OS packages or qFT8 upstream application updates. Keep the original SD and configuration backed up. If watchdog causes a boot loop, remove its system.conf.d drop-in from the root filesystem using another Linux system.

## Enclosure

Open hardware/enclosure/qft8-case.scad in OpenSCAD. Measure your actual UPS/TFT stack, display centre, button positions, cable ports, standoff height and battery clearance. Adjust parameters, add button openings and export base/lid individually. This is a design starting point, not a validated fit. Print in PETG or other suitable nonconductive material; use insulating standoffs, ventilation and strain relief. Do not cover display or UPS power switch.

### Hardware profiles

The default `DEVICE_PROFILE=zero2-tft-ups` matches the reference stack. `zero2-headless`, `pi4-headless`, and `pi5-headless` are experimental installation profiles without GPIO buttons or a TFT. Set `UPS_PROFILE=none` for headless use. All require ARM64 Trixie and a supported network interface. Headless profiles are software-tested, not hardware-qualified. Use the portal for network/reboot operations. Changing a profile on an installed appliance requires a controlled local configuration migration; ordinary updates preserve the existing profile.
