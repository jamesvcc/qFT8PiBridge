# Historical rc.2 reference — not current installation instructions

# qFT8 Pi Bridge

**A battery-powered, portable Wi-Fi radio bridge for qFT8.**

[![MIT Licence](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Platform](https://img.shields.io/badge/platform-Raspberry%20Pi%20OS%20Trixie-A22846)
![Architecture](https://img.shields.io/badge/architecture-ARM64-blue)
![Status](https://img.shields.io/badge/status-experimental-orange)

A dedicated Raspberry Pi Zero 2 W appliance connecting USB radio audio and CAT to qFT8 over Wi-Fi. At home it joins your configured network; in the field it creates its own password-protected hotspot. A colour display, two physical buttons and optional battery telemetry provide local operation without a keyboard or monitor.

> [!IMPORTANT]
> Experimental development software. The hardware-specific implementation and network selection require physical acceptance testing. Offline tests are provided, but no passing full-suite or hardware results are claimed. Do not rely on this software for unattended transmission or battery protection.

## Contents

- [Architecture](#architecture)
- [Hardware](#hardware)
- [Installation](#installation)
- [Configuration](#configuration)
- [Operating the bridge](#operating-the-bridge)
- [Display and battery](#display-and-battery)
- [Radio compatibility](#radio-compatibility)
- [Updates and maintenance](#updates-and-maintenance)
- [Troubleshooting](#troubleshooting)
- [Security and safety](#security-and-safety)
- [Development and validation](#development-and-validation)
- [Credits and licence](#credits-and-licence)

## Architecture

```mermaid
flowchart LR
    R["USB radio"] <-->|Audio and CAT| P["Pi Zero 2 W<br/>Native qFT8 bridge"]
    P <-->|Home LAN or portable hotspot| C["qFT8 client"]
    P --> D["240 x 240 TFT"]
    B["Physical buttons"] --> P
    U["Waveshare UPS HAT C"] -->|5 V and I2C| P
    P <-->|Home network| G["Official qFT8 releases"]
```

The Pi provides the bridge, not a standalone FT8 operating interface. The client remains responsible for the operating interface, digital-mode processing and logging. The official ARM64 qFT8 executable is downloaded and verified during installation; no Java runtime or JAR launcher is required.

## Hardware

This fork has one standard appliance configuration:

| Component | Specification |
| --- | --- |
| Raspberry Pi | Zero 2 W / Zero 2 WH |
| OS | Raspberry Pi OS Lite, 64-bit Trixie |
| Display | Adafruit Mini PiTFT 1.3-inch, 240 × 240 ST7789 |
| Controls | Two active-low onboard buttons |
| UPS | Waveshare UPS HAT (C), optional |
| Radio | USB data/OTG connection, with suitable audio/CAT interface |
| RTC | Optional DS3231, disabled by default |

The original OLED implementation is preserved for reference on [upstream-original](https://github.com/jamesvcc/qFT8PiBridge/tree/upstream-original). This fork's standard installation is the TFT appliance. Matching assembled hardware can be reused without expected physical modifications; confirm the exact panel and UPS model before testing.

### GPIO and wiring

| Signal | BCM GPIO | Physical pin |
| --- | --- | --- |
| SPI MOSI | 10 | 19 |
| SPI clock | 11 | 23 |
| SPI CE0 | 8 | 24 |
| TFT data/command | 25 | 22 |
| Backlight | 22 | 15 |
| Button A (page/network) | 23 | 16 |
| Button B (wake/shutdown) | 24 | 18 |
| UPS/RTC SDA | 2 | 3 |
| UPS/RTC SCL | 3 | 5 |

The display uses software reset and userspace SPI with MADCTL 0xC0, a 240 × 240 viewport at RAM row 80 and a conservative 16 MHz SPI clock; do not enable a conflicting framebuffer overlay. The UPS uses I²C, separate from the display. See [Adafruit pinouts](https://learn.adafruit.com/adafruit-mini-pitft-135x240-color-tft-add-on-for-raspberry-pi/pinouts) and [Waveshare documentation](https://www.waveshare.com/wiki/UPS_HAT_(C)).

## Installation

### 1. Prepare a fresh microSD card

Keep the existing SD card intact for rollback. Use [Raspberry Pi Imager](https://www.raspberrypi.com/software/) to install Raspberry Pi OS Lite **64-bit Trixie**. Set a hostname such as `qft8-bridge`, a normal user/password or SSH key, your home 2.4 GHz Wi-Fi credentials, country GB (or your local country), and enable SSH. Boot the Pi and connect over SSH, or use a local console.

```bash
ssh YOUR_USERNAME@qft8-bridge.local
```

If mDNS is unavailable, use the IP assigned by your router. The installer changes NetworkManager profiles and may interrupt Wi-Fi; a local console is preferable when possible. Do not install over another appliance OS.

### 2. Download the project

```bash
sudo apt update
sudo apt install -y git
git clone https://github.com/jamesvcc/qFT8PiBridge.git
cd qFT8PiBridge
```

### 3. Set private credentials

```bash
cp config.example.sh config.sh
chmod 600 config.sh
nano config.sh
```

Replace all CHANGE_ME values: portable hotspot password and qFT8 bridge password. The installer adopts the active Raspberry Pi Imager Wi-Fi profile (or an explicit HOME_PROFILE) without asking for its password again. Keep the Wi-Fi country correct. The configuration is trusted Bash executed with administrative privileges; never commit or share the private file.

### 4. Install and reboot

```bash
sudo bash install.sh ./config.sh
sudo reboot
```

The installer verifies OS and architecture, installs dependencies, downloads the official qFT8 executable with SHA-256 verification, configures NetworkManager, PipeWire, SPI/I²C and systemd. Services are enabled for the next boot. Reboot is required.

### 5. Connect

At home, connect the qFT8 client to the same LAN and use the bridge name/password and IP shown on the screen as required by the client. In the field, join the `qFT8-Bridge` hotspot and use `192.168.50.1`. See [qFT8 documentation](https://qft8.com/) for client-specific steps. Begin with receive-only operation and confirm timing, CAT and audio.

## Configuration

| Setting | Default/example | Purpose |
| --- | --- | --- |
| AP_SSID | qFT8-Bridge | Portable hotspot name |
| AP_PASSWORD | Required | Hotspot password, 8–63 characters |
| HOME_PROFILE | Empty (auto-detect active Wi-Fi) | Existing NetworkManager infrastructure profile name |
| BRIDGE_NAME | qFT8-Bridge | qFT8 bridge identity |
| BRIDGE_PASSWORD | Required | Bridge password, at least 7 characters |
| COUNTRY | GB | WLAN regulatory country |
| WIFI_IF | wlan0 | WLAN interface |
| WIFI_CONNECT_TIMEOUT | 45 | Home activation timeout in seconds (5–60) |
| AP_IP | 192.168.50.1 | Hotspot IPv4 address |
| TX_VOLUME | 100 | qFT8 transmit audio setting; adjust per radio |
| UPS_PROFILE | waveshare-c | Waveshare telemetry; none disables this driver |
| RTC_ENABLED | 0 | Enable DS3231 overlay only if fitted |
| OLED_DIM_AFTER | 0 | Always-on display; positive seconds enable timeout (legacy internal setting name) |
| TFT_ROTATION | 180 | 0, 90, 180 or 270 degrees |
| TFT_Y_OFFSET | 80 | Panel RAM offset, 0 or 80 |
| RADIO_MATCH | Empty | Optional USB serial identity substring |

Change the private configuration and rerun the installer to apply changes. RTC disable does not remove an existing overlay.

## Operating the bridge

### Home-first networking

```mermaid
flowchart TD
    B[Boot] --> H[Try saved home Wi-Fi]
    H --> V{Connected with IPv4?}
    V -->|Yes| L[Home network]
    V -->|No or timeout| A[Portable hotspot]
    L -->|Connection lost| A
    A -->|Button A held 3 seconds| H
```

A dedicated boot service requests an initial Wi-Fi scan and explicitly tries the home profile before the hotspot; the hotspot has autonomous activation disabled, while the existing OS Wi-Fi profile retains autoconnect. It is not recreated or reconfigured with new credentials. The default home attempt allows 45 seconds for NetworkManager activation, plus command and startup overhead. A usable IPv4 connection is required. If the home network is absent, credentials fail or DHCP fails, the service attempts the hotspot. If neither network is usable the controller retries hotspot recovery.

When already in hotspot mode, the appliance does not automatically scan and switch back to home Wi-Fi, avoiding deliberate disruption of field QSOs. Reboot or hold button A to retry home Wi-Fi. A lost home connection falls back to the hotspot. Returning home during field operation does not itself trigger a switch.

| Button | Short press (over 50 ms, up to 1 s) | Long press |
| --- | --- | --- |
| A | Wake display, or next status page | 3 s: toggle home/hotspot |
| B | Wake display | 5 s: request orderly shutdown |

Intermediate hold durations are ignored. Network commands may delay handling queued actions. Wait for Linux to halt before switching off the UPS; shutdown does not guarantee physical power removal.

Home connection triggers the existing official update mechanism. Accurate UTC is required for FT8; verify timing on both the Pi and client before operating, especially after an offline boot. If an optional DS3231 is installed, enable RTC_ENABLED and initialise it only after correct UTC is established.

## Display and battery

Three status pages show bridge state, radio presence, network mode/IP; CPU/RAM/temperature/clock; and storage, WLAN signal, uptime and last update. Statistics refresh approximately every five seconds; CPU averages fill over five minutes. Update, recovery and shutdown messages replace normal status temporarily. The screen begins when the controller starts.

The display stays on by default. Set OLED_DIM_AFTER to a positive number of seconds to enable idle backlight power saving; either button wakes it. This is binary backlight switching, not PWM dimming. The colour theme uses HADARS orange (#E67202), blue-grey (#D5E0EB) and charcoal (#1F1F1F), with high-contrast green/blue/red status text. DejaVu Sans is used for the installed display font.

### Waveshare UPS HAT (C)

| Property | Value |
| --- | --- |
| Battery | 3.7 V nominal, 1,000 mAh LiPo |
| Output | 5 V, manufacturer rating up to 1.8 A |
| Monitor | INA219, bus 1, address 0x43 |
| Shunt | 0.1 ohm |

The controller reads measurement registers approximately every 15 seconds; no INA219 configuration or calibration registers are written.

```text
qFT8 BRIDGE v<version>
Bridge: running
Radio: detected
WLAN: HOME NETWORK
192.168.1.42

Battery: ~75%  3.90V
Charging  +125mA
A: Page/WLAN  B: Wake/Off
```

Percentage is a linear estimate from 3.0–4.2 V, not a fuel-gauge measurement. Current is signed: above +20 mA is charging; below −20 mA is discharging; otherwise idle. Verify polarity and voltage against the actual board. A provisional LOW warning appears at or below 3.4 V while discharging, when the display is visible. Automatic low-voltage shutdown, runtime estimation and external-power detection are not implemented. Use the manual shutdown control and do not rely on the estimate to prevent battery damage.

## Radio compatibility

The following are intended hardware validation targets, not certified compatibility:

| Radio | Interface |
| --- | --- |
| QRP Labs QMX+, QMX, QDX | Native USB audio/CAT |
| Icom IC-7300 / Mk II | USB audio/CAT |
| Xiegu G90 | DE-19 |
| PebbleHF | Interface dependent |

Generic USB serial monitoring covers ttyACM, ttyUSB and stable by-id identities. RADIO_MATCH filters monitoring, not qFT8 radio selection. Detection is not proof of functioning CAT, PTT or audio. Use the correct client configuration, verify RF levels on a dummy load and follow local licence conditions. TX_VOLUME=100 is intended as a starting point for QRP Labs radios, not a universal level or RF-power setting.

## Updates and maintenance

Official stable ARM64 qFT8 releases are selected from the [release API](https://api.github.com/repos/lquesada/qFT8/releases/latest). Published SHA-256 metadata is required. One update check is requested per client WLAN connection; there is no periodic polling while continuously connected. Download occurs while the bridge runs; installation restarts it and attempts rollback on failed service startup. A startup check is not a radio-contact test. Avoid switching networks or updating during a QSO.

This does not update the appliance installer itself. To update this repository's software:

```bash
cd qFT8PiBridge
git status
git pull --ff-only
sudo bash install.sh ./config.sh
sudo reboot
```

Back up the SD card and private configuration first. A rerun is a full reconfiguration, not transactional; do not run concurrently with automatic updates. Original saved Wi-Fi profiles are retained; the selected home profile retains autoconnect and other profiles are not changed. Automatic executable rollback does not restore an interrupted full installation.

## Troubleshooting

The qFT8 dashboard is available at http://192.168.50.1:8080/ in hotspot mode, or the assigned home IP/hostname on port 8080. It is responsive and self-contained (no CDN or cloud requests), with live station, radio, network, UPS, service and software update information. A background sampler aims to refresh every five seconds and keeps up to 120 samples in RAM for CPU and temperature graphs. UPS values come from the controller's existing 15-second measurements; stale readings are not reported as current. `/api/status` returns cached JSON and `/health` only checks HTTP availability, not radio or system health. The web service remains unprivileged and does not access I2C directly; maintenance actions are handled by the fixed-action broker. Do not expose it outside a trusted LAN.

| Service | Purpose |
| --- | --- |
| qft8-network.service | Boot home-first network selection |
| qft8-bridge.service | Native qFT8 |
| qft8-controller.service | Display, buttons, network recovery and USB monitoring |
| qft8-update.service | Official update and rollback |
| qft8-status.service | Read-only HTTP status |

```bash
systemctl status qft8-network qft8-bridge qft8-controller qft8-status
sudo journalctl -u qft8-network -b --no-pager
sudo journalctl -u qft8-controller -b -n 50 --no-pager
sudo journalctl -u qft8-bridge -b -n 50 --no-pager
sudo journalctl -u qft8-update -n 50 --no-pager
nmcli connection show
nmcli device status
cat /opt/qft8/VERSION
lsusb
ls -l /dev/spidev0.0 /dev/i2c-1
ls -l /dev/ttyACM* /dev/ttyUSB* /dev/serial/by-id/
```

| Symptom | Check |
| --- | --- |
| Home connection fails | SSID, credentials, 2.4 GHz availability, WPA compatibility, DHCP, network journal (now includes nmcli failure details) |
| Hotspot unavailable | NetworkManager, regulatory country, network/controller journal |
| TFT blank | Short press, SPI device, correct panel, reboot, controller journal |
| TFT rotated/cropped | TFT_ROTATION and TFT_Y_OFFSET |
| UPS unavailable | Correct UPS, I²C device, UPS_PROFILE, reboot |
| Radio absent | OTG data cable, serial devices and RADIO_MATCH |
| Audio/CAT fails | Client radio configuration, PipeWire, permissions, radio settings |
| Update fails | Internet, release assets, checksums and updater logs |

Manual network recovery from a local console (may disconnect SSH):

```bash
sudo nmcli connection up qft8-hotspot
# Or explicitly attempt home:
sudo nmcli --wait 45 connection up id "$(sed -n 's/^HOME_PROFILE=//p' /etc/qft8/controller.conf)"
```

UPS read-only probe:

```bash
sudo env PYTHONPATH=/usr/local/lib/qft8 python3 -c \
  'from qft8_hardware import waveshare_c_read; print(waveshare_c_read())'
```

Installed paths: /etc/qft8 for configuration, /usr/local/lib/qft8 for helpers, /opt/qft8 for executable/version/previous executable, /var/lib/qft8/last-update.json for update history, /run/qft8-update for temporary progress/lock. Journald limits are configured to 64 MiB persistent and 16 MiB runtime. Roll back the appliance by safely powering off and swapping back to the original SD card.

## Security and safety

- SSH is enabled; HTTP status listens on all IPv4 interfaces without encryption/authentication. Keep the appliance on trusted networks and do not port-forward it to the Internet.
- Use unique credentials and protect config.sh and /etc/qft8/bridge.env. Git ignore does not remove secrets already committed.
- The bridge runs as the installing normal user with CAP_SYS_ADMIN for the upstream serial workaround. This broad capability is not strong isolation. The controller, updater and installer perform privileged operations.
- Published checksums detect mismatches but are not independent signatures or protection from upstream compromise.
- Use manufacturer-approved battery and power arrangements, verify time and radio levels, and keep experimental operation attended.

## Development and validation

The main installer embeds its runtime helpers. The standard configuration is config.example.sh. Tests extract and compile the embedded Python without executing the privileged installer.

```bash
sudo apt install -y python3 python3-pil fonts-dejavu-core
bash -n install.sh
bash -n config.example.sh
python3 -B tests/run.py
```

The test suite covers release checks, rollback, buttons, system stats, display rendering, USB monitoring, UPS decoding and home-first network decisions. Mocked tests do not validate systemd, NetworkManager, radio operation or hardware.

### Acceptance checklist

- [ ] Fresh install and boot with home Wi-Fi available
- [ ] Boot without home Wi-Fi; automatic hotspot
- [ ] Wrong home password / DHCP failure; hotspot recovery
- [ ] Loss of home connection; hotspot recovery
- [ ] No unsolicited switch from active hotspot to home
- [ ] Manual network toggle, display geometry and both buttons
- [ ] Correct battery voltage and current polarity
- [ ] Time synchronisation, receive, CAT and controlled transmit for each radio
- [ ] Manual shutdown, measured battery runtime and update rollback

Record hardware revisions, OS, installed qFT8 version and Git commit. Remaining work includes physical acceptance, automatic low-battery shutdown, runtime estimation and CI. Internal legacy display code is retained for development continuity but is not a supported configuration in this fork.

## Credits and licence

Derived from [OomJan/qFT8PiBridge](https://github.com/OomJan/qFT8PiBridge). The [official qFT8 project](https://github.com/lquesada/qFT8) and [qft8.com](https://qft8.com/) provide the independently distributed executable and client documentation. This project and its predecessor used AI-assisted development (OpenAI ChatGPT/Codex); independent review and testing are required.

The installer and support files are licensed under the [MIT Licence](LICENSE). qFT8 itself is downloaded separately and remains subject to its upstream licence.

### Commissioning update for existing installations

If the appliance is already installed, the [update-commissioning.sh](update-commissioning.sh) helper applies the display and Wi-Fi commissioning fixes without downloading packages or the qFT8 executable. Transfer a current clone over the hotspot if the Pi has no Internet connection. Run `sudo bash update-commissioning.sh 'YOUR_EXISTING_HOME_PROFILE'` from the clone, then reboot. Omit the argument when already connected to the working home profile. The helper backs up the previous installed files, retains credentials, enables autoconnect on the original home profile and does not change the active network. It leaves the controller stopped until reboot. The updated home timeout is 45 seconds; set `WIFI_CONNECT_TIMEOUT=45` in your private config before any later full reinstall.

### Display-only update

For an existing installation, run `git pull --ff-only` followed by `sudo bash update-display.sh`. This compiles and installs only the display hardware helper, sets the installed backlight timeout to zero and restarts the controller. It does not reinstall qFT8, change network profiles, or require a reboot. Backups are saved under /var/backups. Set OLED_DIM_AFTER=0 in your private config.sh as well before a future full installer run.

### Emergency Wi-Fi recovery

If neither Wi-Fi mode is accessible, shut down safely, remove the SD card and create an empty file named `qft8-recovery` (no extension) on the FAT boot partition using your Mac or PC. Reinsert and boot. The custom boot selector and controller Wi-Fi switching/recovery are bypassed; Raspberry Pi OS manages Wi-Fi with its existing profiles. This cannot fix invalid credentials or hardware failure. Remove the marker and reboot to resume normal appliance networking. Keep the original working profile and its credentials intact.

### Dashboard-only update

For an existing installation, run `git pull --ff-only` and `sudo bash update-dashboard.sh` while not operating. The script backs up and replaces the dashboard and controller helpers, restarts those two services, and does not change Wi-Fi profiles, display settings or the qFT8 executable. A controller restart can request the usual automatic qFT8 update on a connected home network. No reboot is required. Visit `http://qFT8.local:8080/` (or the actual hostname). Battery telemetry may take up to 20 seconds to appear. History resets when the status service restarts. The dashboard is unauthenticated and intended only for trusted local networks.

## Station management console

All monitoring and maintenance controls are available at HTTP port 8080 on the home network and portable hotspot. No administrator token, login or TLS certificate is required. This is an intentionally unauthenticated console for an isolated, trusted network: any connected device can request updates, network changes or reboot. Do not expose port 8080 to the Internet, forward it through a router, or use it on untrusted networks.

Tabs: Overview, Performance, Network & power, Radio & system, Maintenance. Dark theme is persisted locally. The app icon and manifest are provided; browsers may permit adding a home-screen shortcut, but standard service-worker/PWA installation requires a secure context and is not supported on this plain HTTP LAN address. An optional licensed Signika webfont (console/signika.woff2) may be supplied separately. The web console uses only qFT8 branding while retaining the orange, charcoal and blue-grey palette. Battery runtime is a rough 1000 mAh nominal-capacity estimate from recent stable discharge and voltage-derived percentage; not a shutdown prediction. Radio names are heuristic USB identifiers. Hotspot station counts are driver-reported, without client identifiers. Diagnostic export excludes network addresses, SSID, hostname, raw USB identifiers and maintenance logs.

Maintenance actions use a dedicated root broker via a permission-restricted Unix socket. The web server runs as qft8-web. Same-origin JSON POST checks prevent ordinary cross-site browser requests; they are not authentication. The broker accepts only fixed actions, with no arbitrary shell or package input. The shared lock prevents overlap with the automatic qFT8 updater. Scan refreshes signed APT indexes and simulates ordinary upgrades. Update applies ordinary upgrades using configured repositories, keeping existing conffiles. No full-upgrade, release upgrade, package removal or automatic reboot. Some held-back packages may require manual attention. Jobs publish progress, package list and bounded output. Finish operating before maintenance. A reboot or Wi-Fi change disconnects the browser. The emergency SD marker remains the recovery path.

Existing installations: `git pull --ff-only`, then `sudo bash update-dashboard.sh`. The script upgrades the broker and dashboard, removes the legacy console token and certificate, and restarts the required services. Port 8443 is no longer used. Do not run the script during an update.

### Time & sync (no RTC required)

The Time & sync tab measures Pi time against the browser using ten timestamp exchanges and chooses the lowest-latency valid sample. It compensates for approximate transit time, requires at least three valid samples and rejects RTT above 250 ms and anchors older than 30 seconds. Clock steps require explicit confirmation with TX OFF; no automatic browser steps. The root broker validates numeric time data and changes CLOCK_REALTIME directly; OS NTP remains enabled and can supersede manual corrections. Internet NTP requests enable the configured time service and restart systemd-timesyncd if active. Live NTP status is separate from last manual correction. Manual records are boot-aware and do not claim absolute UTC accuracy.

qFT8's native Emergency Sync from Messages (Settings > Time and Location) runs in the operating app, not in the bridge. There is no documented upstream API to read its correction. Perform it on the same device running the browser and enter its verified signed correction to device UTC in milliseconds, positive to advance, negative to retard. Verify approximate absolute date/time independently and check the sign; FT8's 15-second repetition cannot resolve absolute UTC or slot ambiguity. The console transfers that correction after a fresh browser measurement and compares again to estimate residual. It does not decode RF itself, claim accuracy against UTC, or adjust qFT8's own settings. The accepted RF correction range is +/-7500 ms. Do not use a single station's delta-T as the correction. An optional RTC can still be fitted; detection is displayed, but this change does not write the hardware clock.

## Appliance release candidate 1.0.0-rc.1

See [build and commissioning guide](docs/BUILD.md), [changelog](CHANGELOG.md) and [adjustable enclosure](enclosure/qft8-case.scad). Existing installations: `git pull --ff-only && sudo bash update-dashboard.sh` while idle and on stable external power. This now installs the entire appliance helper set transactionally, retaining existing controller configuration, network profiles and radio executable. A local software backup is kept at /var/backups/qft8-appliance/previous; rollback can be requested in Maintenance or via `sudo python3 console/appliance.py rollback` from the checkout. OS and upstream qFT8 updates are not part of this rollback. The versioned appliance channel checks official stable tagged GitHub releases; only the exact release archive and API-provided SHA-256 digest are accepted, not main. No stable package exists until a validated stable VERSION is tagged and the release workflow succeeds. HTTPS authenticates GitHub; SHA-256 detects mismatched content but is not an independent code-signing key. A stable release requires completing the physical checklist first.

New Settings tab includes battery nominal capacity, warning/cutoff voltage, delay, low-voltage shutdown, preferred radio label, display timeout, automatic qFT8 update and opt-in hardware watchdog. Settings import/export/reset applies only non-secret appliance settings. The hardware monitor stores one sample per minute, at most 10,080 records; the portal shows a downsampled last 24h. No raw service logs or credentials in the event inventory. Audio support is detected from kernel descriptors, not opening the devices. CAT, PTT, SWR and exact firmware remain unverified unless an upstream API is documented. The network recovery marker is unchanged. Use local OS network configuration for credentials. No custom SD image is supplied.

### Appliance release checks

An empty published release channel is normal, not a failure. The portal reports no published release, current, available, or error (including the actual check message and timestamp). An installed release candidate (`-rc.N`) can discover release candidates and stable packages; stable installations see stable packages only. Candidate versions on main are published as prereleases after regression tests pass when VERSION changes; stable packages still require an explicit matching stable tag. No download from a moving branch. All packages must have an API-reported SHA-256 digest. An existing rc.1 installation requires one local upgrade to gain this release discovery logic.
