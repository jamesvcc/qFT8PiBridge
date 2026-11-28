# qFT8 Pi Bridge

**A portable, headless Wi-Fi radio interface for qFT8, with physical controls, local status display and optional battery telemetry.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Platform: Raspberry Pi OS](https://img.shields.io/badge/platform-Raspberry%20Pi%20OS%20Trixie-A22846)
![Architecture: ARM64](https://img.shields.io/badge/architecture-ARM64-informational)
![Status: Experimental](https://img.shields.io/badge/status-experimental-orange)

This project turns a Raspberry Pi Zero 2 W or Zero 2 WH into a dedicated network bridge between a USB-connected amateur radio transceiver and the qFT8 application. It is designed for portable stations, QRP operation and installations where the operating device need not be physically tethered to the radio.

The `digipi-support` development branch extends the original SH1106 OLED design with a second hardware profile for repurposing an existing DigiPi fitted with an Adafruit Mini PiTFT and, optionally, a Waveshare UPS HAT (C). A fresh microSD card is recommended; the existing DigiPi hardware and enclosure can be retained if the hardware matches the supported profile.

> [!IMPORTANT]
> **Development status:** experimental. Both the original refactored OLED installation and the DigiPi additions require physical acceptance testing. The repository includes offline tests, including new display and UPS tests; passing hardware or full-suite results have not been established for this branch. Do not rely on it for unattended transmission, battery protection or critical operation.

This is an independent installation project, not an official qFT8 distribution or an update to the DigiPi operating system. qFT8 is developed separately by the [qFT8 project](https://github.com/lquesada/qFT8); see [qft8.com](https://qft8.com/) for the application, documentation and client compatibility.

## Contents

- [Architecture](#architecture)
- [Features](#features)
- [Hardware profiles](#hardware-profiles)
- [Radio compatibility](#radio-compatibility)
- [Installation](#installation)
- [Configuration reference](#configuration-reference)
- [Operating the bridge](#operating-the-bridge)
- [Display and battery telemetry](#display-and-battery-telemetry)
- [Updates and maintenance](#updates-and-maintenance)
- [Troubleshooting](#troubleshooting)
- [Security and operational safety](#security-and-operational-safety)
- [Development and testing](#development-and-testing)
- [Roadmap](#roadmap)
- [Credits and licence](#credits-and-licence)

## Architecture

```mermaid
flowchart LR
    R["USB transceiver<br/>CAT and audio"] <-->|USB OTG| P["Raspberry Pi Zero 2 W<br/>Native qFT8 bridge"]
    P <-->|Wi-Fi hotspot or LAN| C["qFT8 client<br/>Phone, tablet or computer"]
    P --> D["OLED or colour TFT<br/>Status and update progress"]
    B["Physical buttons"] --> P
    U["Optional UPS HAT C"] -->|5 V power and I2C telemetry| P
    P <-->|Client WLAN / Internet| G["Official qFT8 releases"]
```

The Pi runs the native Linux ARM64 qFT8 bridge and provides the local audio and serial interfaces. The qFT8 client remains the operating application, responsible for the user interface and its digital-mode processing and logging. The display on the Pi is a status panel, not a standalone FT8 operating interface.

In portable operation, the Pi provides its own password-protected Wi-Fi hotspot; a separate router is not required for the local connection. Client WLAN mode permits access to an existing network and enables official qFT8 release checks when Internet access is available.

## Features

| Capability | Description |
| --- | --- |
| Native bridge | Official ARM64 qFT8 executable; no Java runtime or JAR launcher required |
| Two hardware profiles | Original SH1106 OLED or DigiPi 240 × 240 ST7789 colour TFT |
| Portable Wi-Fi | Hotspot preferred at boot; physical control for maintenance/client WLAN |
| Automatic updates | Stable release discovery, SHA-256 verification, progress and attempted rollback |
| Radio monitoring | Generic USB serial candidate detection with optional device-name filtering and reconnect handling |
| Power management | OLED dimming or TFT backlight timeout; deliberate five-second shutdown gesture |
| Battery telemetry | Optional Waveshare UPS HAT (C) voltage, estimated charge and signed current on the TFT |
| Timekeeping | Network time when connected; optional DS3231 RTC |
| Diagnostics | Three local display pages, read-only HTTP status page and bounded system logs |

## Hardware profiles

Both profiles use Raspberry Pi OS Lite **64-bit Trixie**, an ARM64-capable Pi, Wi-Fi and a USB radio connection. The intended hardware is the Pi Zero 2 W / WH. Other Pi models and display boards have not been validated.

| Component | Original OLED profile | DigiPi profile |
| --- | --- | --- |
| Profile identifier | `oled` (installer default) | `digipi` |
| Display | SH1106, 128 × 64 | Adafruit Mini PiTFT 1.3-inch, ST7789, 240 × 240 RGB |
| Display interface | I²C bus 1 | SPI0, CE0 |
| Page / WLAN button | BCM GPIO17 | BCM GPIO23 |
| Wake / shutdown button | BCM GPIO27 | BCM GPIO24 |
| Display idle behaviour | Reduced OLED contrast | Backlight switches off |
| RTC default | DS3231 enabled | Not enabled |
| UPS default in example | None | Waveshare UPS HAT (C) |
| Configuration template | [config.example.sh](config.example.sh) | [config.digipi.example.sh](config.digipi.example.sh) |
| Installer | [install.sh](install.sh) | [install-digipi.sh](install-digipi.sh) |

### Original OLED wiring

| Connection | BCM GPIO | Physical header pin |
| --- | --- | --- |
| OLED / DS3231 SDA | 2 | 3 |
| OLED / DS3231 SCL | 3 | 5 |
| Page / WLAN button | 17 | 11 |
| Wake / shutdown button | 27 | 13 |
| Ground | GND | e.g. 6 |

Use a compatible SH1106 module with I²C address `0x3C` or `0x3D`. The original display may have a physical yellow band in rows 0–15; that band is a property of the panel, not software colour. Check the actual module pin labels, supply requirements and 3.3 V logic compatibility before connecting it.

### DigiPi wiring

The supported configuration is the 1.3-inch Adafruit Mini PiTFT 240 × 240 panel, not every product sold as a Mini PiTFT or DigiPi. Verify the exact board before installation.

| Connection | BCM GPIO | Physical header pin |
| --- | --- | --- |
| SPI MOSI | 10 | 19 |
| SPI clock | 11 | 23 |
| SPI CE0 | 8 | 24 |
| TFT data / command | 25 | 22 |
| TFT backlight | 22 | 15 |
| Button A: page / WLAN | 23 | 16 |
| Button B: wake / shutdown | 24 | 18 |
| UPS / optional RTC SDA | 2 | 3 |
| UPS / optional RTC SCL | 3 | 5 |

The TFT uses software reset, so GPIO24 remains available for its physical button. Buttons are active-low, with internal pull-ups enabled by the controller. Do not enable a kernel TFT framebuffer overlay: the application drives the display through userspace SPI. Do not use GPIO3 as a wake button while I²C devices are connected.

See the [Adafruit Mini PiTFT pinouts](https://learn.adafruit.com/adafruit-mini-pitft-135x240-color-tft-add-on-for-raspberry-pi/pinouts) and the [DigiPi hardware guide](DigiPi.md).

### Waveshare UPS HAT (C)

The DigiPi example enables the battery profile for the [Waveshare UPS HAT (C)](https://www.waveshare.com/wiki/UPS_HAT_(C)), also sold by [The Pi Hut](https://thepihut.com/products/uninterruptible-power-supply-ups-hat-for-raspberry-pi-zero) as WAV-19739.

| Property | Value |
| --- | --- |
| Battery | Nominal 3.7 V, 1,000 mAh single-cell LiPo |
| Output | Regulated 5 V; manufacturer rating up to 1.8 A |
| Monitor | INA219 |
| I²C bus / address | 1 / `0x43` |
| Shunt | 0.1 Ω |
| Nominal battery energy | 3.7 Wh |

The SPI display and I²C UPS use different signals. No additional wiring or physical modifications are expected for a matching, already assembled DigiPi, subject to verification of the actual hardware, power and connector arrangement.

Use `UPS_PROFILE=none` if this UPS is not fitted. Do not connect an additional power supply or USB power source without following the board manufacturer's power-path instructions. The radio should have its own appropriate power supply.

## Radio compatibility

The original project targeted the IC-7300. This branch removes its vendor-specific detection restriction and looks for USB serial candidates, including `ttyACM*`, `ttyUSB*` and stable identities under `/dev/serial/by-id`.

The following radios are intended validation targets, **not a certified compatibility list**.

| Transceiver | Expected connection | Validation status |
| --- | --- | --- |
| QRP Labs QMX+ | Native USB audio and CAT | Pending |
| QRP Labs QMX | Native USB audio and CAT | Pending |
| QRP Labs QDX | Native USB audio and CAT | Pending |
| Icom IC-7300 / IC-7300 Mk II | USB audio and CAT | Pending for this revision |
| Xiegu G90 | DE-19 interface | Pending |
| PebbleHF | Suitable external or native interface, as applicable | Interface-dependent; pending |

Radio presence does not establish working CAT, audio, PTT, the correct audio device or an active client connection. Actual interoperability depends on qFT8's supported radio settings and the transceiver/interface. Use one intended radio during initial testing; `RADIO_MATCH` filters monitoring only and does not select the device used by qFT8.

The DigiPi configuration uses `TX_VOLUME=100` as a starting point for QRP Labs radios. The original OLED configuration uses 70. Neither value is a transmitter RF power setting or a universal audio recommendation. Verify the correct level for each radio, using a suitable dummy load before transmitting on air.

## Installation

### 1. Prepare the Pi

- Keep the original DigiPi SD card intact as a rollback option.
- Flash a separate card with Raspberry Pi OS Lite **64-bit Trixie** using Raspberry Pi Imager.
- Configure a normal user with sudo access and initial network access. Enable SSH if required.
- Use a local console or a management connection independent of the Pi's WLAN if possible: the installer changes network profiles and may interrupt SSH.

> [!CAUTION]
> Do not install over an existing DigiPi operating system. This installer changes networking, audio, boot configuration and services. It is not transactional and cannot automatically restore an existing installation.

### 2. Download the development branch

```bash
sudo apt update
sudo apt install -y git
git clone --branch digipi-support https://github.com/jamesvcc/qFT8PiBridge.git
cd qFT8PiBridge
```

### 3. Select a hardware profile and create a private configuration

**DigiPi with Mini PiTFT:**

```bash
cp config.digipi.example.sh config.sh
chmod 600 config.sh
nano config.sh
```

**Original OLED build:**

```bash
cp config.example.sh config.sh
chmod 600 config.sh
nano config.sh
```

Replace all `CHANGE_ME` values. Configure your hotspot and router credentials, bridge identity, country code, audio level and hardware options. Set `UPS_PROFILE=none` if the Waveshare board is not installed.

The configuration is trusted Bash code sourced by a privileged installer. Use only your own reviewed file, keep strings quoted and never commit credentials. The installer requires both hotspot and router credentials even if you plan to use the hotspot most of the time.

### 4. Install

Run the command matching the selected profile:

```bash
# DigiPi
sudo bash install-digipi.sh ./config.sh

# OR original OLED
sudo bash install.sh ./config.sh
```

The installer validates configuration and OS/architecture, installs dependencies, fetches and verifies the official qFT8 ARM64 executable, configures the audio session and NetworkManager, enables the relevant hardware interfaces, writes systemd services and starts the installed services.

### 5. Reboot

```bash
sudo reboot
```

The installer does not reboot automatically. A reboot applies the boot hardware configuration and allows the hotspot to take precedence.

### 6. Connect from qFT8

Join the configured hotspot from the operating device. With default addressing, the Pi is at `192.168.50.1`. In the qFT8 application select its bridge connection option, select or enter the configured bridge identity as supported by that client, and authenticate with `BRIDGE_PASSWORD`. Consult the official qFT8 documentation for client-specific configuration.

Start with receive-only operation. Confirm UTC timing, audio reception, CAT frequency and mode before enabling transmit. If the operating device warns that the hotspot has no Internet access, that is expected in standalone operation.

## Configuration reference

Use the examples supplied in the repository. Changes to the private configuration require rerunning the installer. The table distinguishes installer defaults from the values explicitly selected by the DigiPi template.

| Setting | Original/default | DigiPi example | Purpose |
| --- | --- | --- | --- |
| `HARDWARE_PROFILE` | `oled` | `digipi` | Hardware profile |
| `AP_SSID` | `qFT8-Bridge` | `qFT8-DigiPi` | Hotspot network name |
| `AP_PASSWORD` | Required | Required | Hotspot password, 8–63 characters |
| `CLIENT_SSID` | Required | Required | Existing router network name |
| `CLIENT_PASSWORD` | Required | Required | Router password, 8–63 characters |
| `BRIDGE_NAME` | `IC7300-Bridge` | `DigiPi-Bridge` | Name advertised by the bridge |
| `BRIDGE_PASSWORD` | Required | Required | Bridge password, at least 7 characters |
| `TX_VOLUME` | `70` | `100` | qFT8 transmit audio value |
| `COUNTRY` | `DE` | `GB` | Two-letter WLAN regulatory country |
| `AP_IP` | `192.168.50.1` | Same | Hotspot IPv4 address |
| `WIFI_IF` | `wlan0` | Same | Wireless interface |
| `RTC_ENABLED` | `1` | `0` | Add DS3231 overlay when enabled |
| `UPS_PROFILE` | `none` | `waveshare-c` | Optional UPS telemetry profile |
| `RADIO_MATCH` | Empty | Empty | Case-insensitive USB serial identity substring |
| `OLED_DIM_AFTER` | `60` | `60` | Idle timeout in seconds; 0 disables timeout |
| `OLED_I2C_BUS` | `1` | Not used by TFT | OLED bus |
| `OLED_I2C_ADDRESS` | `0x3C` | Not used by TFT | OLED address, also supports `0x3D` |
| `OLED_CONTRAST` | `96` | Forced to `255` | Normal display contrast/backlight |
| `OLED_DIM_CONTRAST` | `8` | Forced to `0` | Idle contrast/backlight |
| `TFT_ROTATION` | Not used by OLED | `180` | TFT rotation: 0, 90, 180 or 270 degrees |
| `TFT_Y_OFFSET` | Not used by OLED | `80` | ST7789 RAM row offset: 0 or 80 |

Set the country code to the country in which the device will operate. Disabling the RTC option prevents the installer adding a DS3231 overlay; it does not remove a pre-existing overlay.

## Operating the bridge

### Network modes

| Mode | Use |
| --- | --- |
| Hotspot / AP | Direct local operation in the field; default preferred mode at boot |
| Client WLAN | Connect to a saved router, operate on the LAN and check official releases |
| Offline | No active configured WLAN; inspect status and recover networking |

The controller attempts to restore the hotspot after a failed client connection or loss of a button-established client connection. On DigiPi, the WLAN button toggles between AP and client WLAN. On OLED, the long press requests client mode only; reboot or activate the hotspot from a console to return manually.

### Physical controls

| Action | Behaviour |
| --- | --- |
| A / WLAN: short press, more than 50 ms and up to 1 second | Wake a dimmed display; otherwise advance to the next page |
| A / WLAN: hold at least 3 seconds | Request client WLAN (OLED) or toggle AP/client (DigiPi) |
| B / shutdown: short press, more than 50 ms and up to 1 second | Wake display without changing page |
| B / shutdown: hold at least 5 seconds | Request orderly Linux shutdown |

Intermediate hold durations are ignored. Buttons are sampled approximately every 10 ms; timing boundaries are approximate. Network operations can delay handling queued actions. A five-second hold requests shutdown, but does not mean shutdown has completed. Wait until the Pi has halted before removing power or switching off the UPS. Halting Linux does not necessarily disconnect the battery or turn off the UPS output.

### Time synchronisation

FT8 depends on accurate time. Verify time synchronisation on the operating client and on the Pi, particularly after an offline boot. Client WLAN can provide network time when Internet access is available. If an actual DS3231 is fitted, enable `RTC_ENABLED=1` and initialise it only after establishing correct system UTC:

```bash
timedatectl status
sudo hwclock --systohc --utc
```

The `hwclock` command applies only to hardware with an RTC configured and working.

## Display and battery telemetry

### Status pages

The controller presents the installed qFT8 version in its heading and cycles through three pages:

| Page | Information |
| --- | --- |
| Bridge | Service state, USB radio detection, WLAN mode and IPv4 address |
| System | Per-core CPU utilisation, RAM, temperature, ARM clock and firmware limit flags |
| Storage/network | Root filesystem free/total space, cached WLAN signal, uptime and last update result |

Hardware statistics refresh approximately every five seconds. CPU utilisation uses a rolling five-minute average. The WLAN signal comes from cached NetworkManager information; it is not meaningful in AP mode. A low CPU clock alone is normal power saving. `PAST LIMIT` indicates a firmware limit recorded earlier since boot.

The OLED displays an early Linux boot message. The DigiPi TFT begins displaying when the controller starts. Update progress, recovery and shutdown messages temporarily replace the usual status pages.

The OLED reduces contrast after inactivity. The Mini PiTFT uses a binary backlight: it turns off after the timeout instead of applying PWM dimming. Radio operation continues with the display off.

### DigiPi battery panel

Illustrative layout (not a hardware screenshot):

```text
+----------------------------+
| qFT8 BRIDGE v<version>     |
+----------------------------+
| Bridge: running            |
| Radio: detected            |
| WLAN: AP                   |
| 192.168.50.1               |
|                            |
| Battery: ~75%  3.90V       |
| Discharging  -250mA        |
+----------------------------+
| A: Page/WLAN  B: Wake/Off  |
+----------------------------+
```

With `UPS_PROFILE=waveshare-c`, the controller reads the INA219 bus-voltage and shunt-voltage registers approximately every 15 seconds. No INA219 configuration or calibration registers are written. The implementation uses the documented 0.1 Ω shunt to calculate signed current.

| Reading | Interpretation |
| --- | --- |
| Voltage | INA219 bus-voltage measurement |
| Estimated charge | Linear voltage estimate from 3.0 to 4.2 V, clamped to 0–100%; marked with `~` |
| Current | Signed current in mA; positive for charging and negative for discharging, subject to hardware validation |
| State | Charging above +20 mA; discharging below −20 mA; otherwise idle |
| LOW | Provisional warning at or below 3.4 V while discharging |
| UPS unavailable | Sensor, bus, dependency or measurement unavailable/invalid |

The estimate is **not a fuel-gauge measurement**, and voltage varies with load, temperature and charging. Confirm the reported voltage and current direction on the actual board. Charge state does not prove that external power is connected. The warning is displayed when the screen is visible; it does not force the backlight on or trigger shutdown.

With `UPS_PROFILE=none`, the DigiPi display can report battery percentage and state from Linux's standard `/sys/class/power_supply` interface if available. The OLED profile does not display the TFT battery panel.

For a nominal 3.7 Wh battery and an illustrative 85% conversion efficiency, the theoretical runtime at a 1.25 W load is approximately 2.5 hours. This is not a measured result; real runtime depends on battery condition, load, converter efficiency and cutoff. The bridge does not currently calculate remaining runtime or initiate an automatic low-battery shutdown.

## Updates and maintenance

### Official qFT8 executable updates

The installer queries the official [latest release API](https://api.github.com/repos/lquesada/qFT8/releases/latest). It selects the numerically highest stable `linux-arm64` archive offered by that release, using its published asset URL. SHA-256 is obtained from the published asset digest or matching checksum file. Missing or mismatched checksums prevent installation.

On obtaining an IPv4 address through the `qft8-maintenance` profile, the controller requests one update check per connection. It does not periodically poll while continuously connected. The updater installs only a newer version, downloads while the bridge remains running, then briefly stops and restarts the bridge. If the updated service fails the startup check, the updater attempts to restore the previous binary and version.

The startup check verifies the service, not a successful FT8 contact. Avoid switching to maintenance mode during an active QSO or transmission because an update or reconnect may interrupt operation.

The following files record updates and rollback data:

| Path | Purpose |
| --- | --- |
| `/opt/qft8/qFT8` | Installed executable |
| `/opt/qft8/VERSION` | Installed version |
| `/opt/qft8/qFT8.previous` | Previous executable during automatic upgrade |
| `/opt/qft8/VERSION.previous` | Previous version |
| `/var/lib/qft8/last-update.json` | Persistent last-update result |
| `/run/qft8-update/` | Temporary progress and update lock |

### Updating this installer and its hardware support

Official qFT8 updates do not automatically update this repository's Python helpers, hardware profile or installer. To update those components, review the branch changes and rerun the appropriate installer.

```bash
git status
git pull --ff-only origin digipi-support
sudo bash install-digipi.sh ./config.sh
sudo reboot
```

For the OLED profile use `sudo bash install.sh ./config.sh` instead.

Rerunning the installer is a full reconfiguration. It downloads the current official release, rewrites managed configuration and services, updates existing WLAN profiles in place, disables autoconnect for other saved WLAN profiles and restarts services. Existing logs and persistent update results are retained. It removes the obsolete qFT8 JAR and old launcher but does not uninstall unrelated Java packages.

Do not run multiple installers concurrently or rerun during an automatic update. Full installation is not transactional; automatic executable rollback does not restore a partially completed reinstall. Back up the SD card and keep a secure copy of the private configuration before changing the system.

## Troubleshooting

### Services and status page

| Service | Purpose |
| --- | --- |
| `qft8-bridge.service` | Native qFT8 bridge under the installing sudo user's account |
| `qft8-controller.service` | Buttons, display, networking and radio monitoring |
| `qft8-oled-boot.service` | Early OLED boot message; skips TFT profile |
| `qft8-update.service` | On-demand official update and rollback |
| `qft8-status.service` | Read-only HTTP diagnostics |

The default hotspot status URL is [http://192.168.50.1:8080/](http://192.168.50.1:8080/). In client mode use the Pi's assigned IPv4 address and port 8080. The endpoint `/health` only confirms that the HTTP handler responds. The web page does not currently provide the Waveshare battery panel.

```bash
systemctl status qft8-bridge qft8-controller qft8-status
sudo journalctl -u qft8-bridge.service -b -n 50 --no-pager
sudo journalctl -u qft8-controller.service -b -n 50 --no-pager
sudo journalctl -u qft8-update.service -n 50 --no-pager
sudo journalctl -u qft8-oled-boot.service -b --no-pager
cat /opt/qft8/VERSION
nmcli connection show
```

### Common problems

| Symptom | Checks and recovery |
| --- | --- |
| TFT blank | Wake with a short press; verify hardware profile, SPI enabled after reboot, `/dev/spidev0.0`, controller logs and correct panel model. Remove conflicting framebuffer configuration on a fresh image. |
| TFT rotated or image cropped | Confirm panel variant; review `TFT_ROTATION` and `TFT_Y_OFFSET`, then rerun the installer. |
| OLED blank | Verify I²C wiring, address, boot settings, contrast and controller/boot logs. |
| UPS unavailable | Verify the UPS is connected, I²C bus 1 exists and `UPS_PROFILE=waveshare-c` is set. Inspect controller logs and test the read-only probe below. |
| Incorrect charge estimate | Compare sensor voltage with an independent reading; confirm current polarity against charging/discharging states. Do not use the estimate as a shutdown threshold. |
| Hotspot not visible | Check WLAN profile, Wi-Fi country, NetworkManager and interface; activate the hotspot from a local console if necessary. |
| Radio not detected | Check USB OTG/data cable, serial device nodes, permissions and `RADIO_MATCH`. |
| CAT or audio fails | Check the qFT8 radio configuration, USB audio device, PipeWire session, radio mode and levels. Presence detection is not a CAT or audio test. |
| FT8 decoding fails | Verify time, frequency, mode, received audio level and client configuration. |
| Update fails | Check Internet access, official asset availability, checksum and updater logs. Do not bypass checksum verification. |

Additional local diagnostics:

```bash
lsusb
ls -l /dev/ttyACM* /dev/ttyUSB* /dev/serial/by-id/
ls -l /dev/spidev0.0 /dev/i2c-1
sudo nmcli connection up qft8-hotspot
```

Missing device paths may simply indicate that the relevant hardware is not installed. Activating the hotspot can disconnect the current WLAN session.

For the Waveshare board only, the installed read-only measurement helper can be exercised directly:

```bash
sudo env PYTHONPATH=/usr/local/lib/qft8 python3 -c \
  'from qft8_hardware import waveshare_c_read; print(waveshare_c_read())'
```

Avoid indiscriminate I²C writes or configuration changes to the battery monitor. For hardware-specific recovery follow the manufacturer's documentation.

### Installed configuration and logs

Managed configuration lives in `/etc/qft8`, Python helpers in `/usr/local/lib/qft8`, service units in `/etc/systemd/system`, and the executable in `/opt/qft8`. Journald is configured with 64 MiB persistent and 16 MiB runtime storage limits, subject to other OS retention rules.

If recovery requires reverting the whole system, power down safely and reinstall the original DigiPi SD card. No automated uninstall or in-place restoration of the original DigiPi operating system is provided.

## Security and operational safety

- **Network exposure:** SSH is enabled. The HTTP status page listens on all IPv4 interfaces, is unencrypted and unauthenticated, and exposes device/network information. Use trusted networks; do not forward its port or the bridge directly to the public Internet.
- **Credentials:** use unique hotspot, router and bridge passwords. Protect `config.sh` and `/etc/qft8/bridge.env`. Avoid sharing shell history, logs or old installers containing secrets. Git ignore rules do not erase secrets from existing history.
- **Privilege:** the native bridge runs as the normal installing user, with its audio session, and retains `CAP_SYS_ADMIN` for the upstream serial workaround. This is a broad and powerful capability. `NoNewPrivileges` and a non-root account do not establish strong sandboxing. Installer, controller and updater perform privileged operations.
- **Supply chain:** SHA-256 verification protects against mismatches relative to the upstream published metadata. It does not constitute an independent cryptographic signature or protect against a compromised upstream release. The official qFT8 release source is trusted.
- **Radio safety:** verify CAT, audio, timing and transmit levels for each radio on a dummy load. Keep the station attended during experimental testing. Follow local amateur radio licence conditions.
- **Battery safety:** use only compatible battery and charging hardware. The current release provides telemetry and a visual warning, not an automatic low-voltage shutdown or independent battery protection system. Do not rely on the percentage estimate to prevent battery damage or filesystem corruption.

## Development and testing

### Repository layout

```text
.
├── Readme.md                 Project documentation
├── DigiPi.md                 DigiPi hardware and installation notes
├── install.sh                Main installer and embedded runtime helpers
├── install-digipi.sh         DigiPi profile entry point
├── config.example.sh         Original hardware configuration
├── config.digipi.example.sh  DigiPi / Waveshare configuration
├── tests/
│   ├── run.py                Extract, compile and run offline checks
│   ├── test_buttons_stats.py
│   ├── test_cpu.py
│   ├── test_display.py
│   ├── test_refactor.py
│   ├── test_release.py
│   ├── test_update.py
│   ├── test_digipi.py
│   └── test_ups.py
└── LICENSE
```

The main installer is the source of truth and embeds seven Python runtime helpers. The dedicated DigiPi installer validates the selected profile and delegates to the main installation sequence. Hardware-specific rendering and monitoring are implemented in `qft8_hardware.py`, extracted at installation.

### Offline checks

On Linux with Bash, Python 3.10 or newer, Pillow and DejaVu fonts installed:

```bash
# Debian / Raspberry Pi OS
sudo apt install -y python3 python3-pil fonts-dejavu-core

for script in install.sh install-digipi.sh config.example.sh config.digipi.example.sh; do
    bash -n "$script" || exit 1
done
python3 -B tests/run.py
```

The runner extracts and compiles the embedded Python modules without executing the installer. Tests cover release selection and checksum rejection, update and rollback logic, button gestures, CPU statistics, display wake logic, network transitions, USB identity filtering, colour conversion/layout and INA219 decoding with mocked I²C operations.

These tests do not exercise physical GPIO, SPI, I²C, real radio audio/CAT, NetworkManager or systemd. No current test-pass badge is claimed.

### Hardware acceptance checklist

Record the Pi model, display revision, UPS board revision, OS release, installed qFT8 version and repository commit for each test.

- [ ] Clean installation and successful reboot from a fresh SD card
- [ ] Correct display geometry, orientation and RGB colours
- [ ] Both physical buttons, wake behaviour and idle backlight/contrast
- [ ] AP connection, client WLAN switching, failure recovery and reboot preference
- [ ] Accurate time during online and standalone operation
- [ ] USB detection, receive audio, CAT and radio reconnection for each target transceiver
- [ ] Controlled transmit/PTT and audio levels on a dummy load
- [ ] INA219 voltage agreement and current polarity during charging/discharging
- [ ] Low-voltage warning under controlled conditions without over-discharging the cell
- [ ] Manual shutdown while on battery; confirm UPS power behaviour
- [ ] Stable-release update, failure handling and rollback
- [ ] Extended portable operation and measured battery runtime

Submit reproducible issues with the relevant hardware, versions, steps and redacted logs. Keep changes on a development branch and validate both profiles where shared code changes.

## Roadmap

| Item | Current position |
| --- | --- |
| DigiPi ST7789 and button support | Implemented; hardware validation pending |
| Waveshare UPS telemetry | Implemented; calibration/physical validation pending |
| Radio-specific acceptance testing | Pending |
| Automated low-battery shutdown | Deferred until thresholds and shutdown behaviour are validated |
| Remaining runtime estimate | Not implemented |
| Positive identification of external power | Not implemented |
| Automated CI and release packaging | Future development |
| Upstream contribution | To be evaluated after testing |

## Credits and licence

This branch is based on [OomJan/qFT8PiBridge](https://github.com/OomJan/qFT8PiBridge), which established the original OLED-based bridge installer. The DigiPi extension is maintained in [jamesvcc/qFT8PiBridge](https://github.com/jamesvcc/qFT8PiBridge/tree/digipi-support). The original project and this extension have used AI-assisted development (OpenAI ChatGPT/Codex), guided by the project owners' requirements. AI-assisted code may contain errors and requires independent review and validation.

Related projects and technical references:

- [Official qFT8 project and releases](https://github.com/lquesada/qFT8)
- [qFT8 website and documentation](https://qft8.com/)
- [DigiPi](https://digipi.org/)
- [Adafruit Mini PiTFT pinouts](https://learn.adafruit.com/adafruit-mini-pitft-135x240-color-tft-add-on-for-raspberry-pi/pinouts)
- [Waveshare UPS HAT (C)](https://www.waveshare.com/wiki/UPS_HAT_(C))
- [INA219 datasheet](https://www.ti.com/lit/ds/symlink/ina219.pdf)
- [NetworkManager nmcli reference](https://networkmanager.dev/docs/api/latest/nmcli.html)
- [systemd service command-line and argument rules](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html#Command%20lines)

The installation scripts and supporting files are licensed under the [MIT License](LICENSE). The qFT8 executable is downloaded separately and remains subject to its own upstream licensing and distribution terms. It is not bundled in this repository.
