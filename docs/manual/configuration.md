# Configuration reference

Configuration has two layers: installation-time network/hardware/bridge settings and everyday non-secret appliance settings.

## Installation-time configuration

The wizard writes the private Bash file `config.sh` in the repository checkout. Review it before running the installer. The installer parses documented literal assignments without evaluating shell expressions. Keep mode 600 and do not commit or share it. The normal update process preserves installed network profiles and configuration.

| Variable | Default or accepted value | Purpose |
|---|---|---|
| `PI_HOSTNAME` | Existing OS hostname unless specified | Actual hostname, single DNS label |
| `PREFERRED_RADIO` | Auto | Initial radio label |
| `BATTERY_MAH` | 1000 | Initial nominal capacity, 100–20,000 |
| `AUTO_UPDATE` | 1 or 0 | Initial upstream qFT8 automatic-update preference |
| `DEVICE_PROFILE` | `zero2-tft-ups`; headless alternatives | Select hardware profile |
| `AP_SSID` | Installer `qFT8-Bridge`; wizard default `qFT8` | Portable hotspot name |
| `AP_PASSWORD` | Required, 8–63 characters | WPA password |
| `HOME_PROFILE` | Existing active infrastructure profile if empty | Saved home network |
| `BRIDGE_NAME` | Installer `qFT8-Bridge`; wizard uses SSID | qFT8 bridge name |
| `BRIDGE_PASSWORD` | Required, at least 7 characters | qFT8 connection password |
| `TX_VOLUME` | 100; integer 0–100 | Upstream TX audio volume, not RF power |
| `COUNTRY` | GB; uppercase two letters | Actual wireless regulatory country |
| `AP_IP` | 192.168.50.1 | Portable portal IP, /24 network |
| `WIFI_IF` | wlan0 | Wireless interface |
| `WIFI_CONNECT_TIMEOUT` | 45 seconds; 5–60 | Home profile attempt |
| `UPS_PROFILE` | waveshare-c or none; headless forces none | Supported sensor backend |
| `RTC_ENABLED` | 0 or 1 | DS3231 Linux overlay configuration |
| `TFT_ROTATION` | 180; 0/90/180/270 | Display orientation |
| `TFT_Y_OFFSET` | 80; 0 or 80 | ST7789 RAM viewport offset |
| `OLED_DIM_AFTER` | 0; 0–99,999 seconds | Reference backlight timeout; legacy setting name |
| `RADIO_MATCH` | Empty | Optional substring matching serial candidates |

The reference TFT pins and profile are defined by the installer; do not change internal GPIO assumptions without checking the hardware. Legacy OLED settings are retained internally and are not a supported alternative display profile.

Installed files include `/etc/qft8/controller.conf` (non-secret controller settings), `/etc/qft8/bridge.env` (private bridge credentials and upstream parameters), and saved NetworkManager profiles. Do not expose the environment file or saved Wi-Fi secrets.

## Everyday portal settings

The server provides an authoritative schema at `/api/settings-schema`. The following values describe 0.9 RC:

| Setting | Default | Allowed range or meaning |
|---|---|---|
| Display name | qFT8 | 1–40 characters; no control characters. UI label, not OS hostname |
| Preferred radio | Auto | Auto, QMX, QMX+, QDX, IC-7300 Mk II, G90 / DE-19, PebbleHF, Other |
| Nominal battery capacity | 1,000 mAh | 100–20,000 mAh, whole number |
| Warning voltage | 3.4 V | 3.3–3.8 V |
| Shutdown voltage | 3.25 V | 3.0–3.5 V; strictly below warning voltage |
| Sustained low-voltage period | 90 seconds | 60–600 seconds, whole number |
| Automatic low-battery shutdown | Off | Boolean; commission first |
| Hardware watchdog | Off | Boolean; device must be detected; reboot required |
| Backlight timeout | 0 | 0–99,999 seconds, whole number; 0 always on |
| Automatic qFT8 updates | Off | Request update on home Wi-Fi connection |

## Change settings safely

1. Open **Settings** and wait for the form to load.
2. Change only the necessary fields.
3. Select **Save settings**, read the confirmation and then inspect **Maintenance** for job success.
4. Reboot while idle if changing backlight timeout or watchdog.

Battery settings and automatic-update preferences are consumed by the running logic. Backlight and watchdog changes take effect after reboot. Configuration lives under `/etc/qft8/appliance.json`; a software rollback does not automatically revert it.

## Import, export and reset

Use **Export configuration** to save a JSON copy of the current form values. Review changes before exporting; the export may reflect unsaved edits. **Import configuration** loads values into the form; review them and Save to apply. The server validates the submitted values. Unknown fields are rejected.

**Reset settings** applies non-secret defaults, not a factory wipe. It does not remove Wi-Fi credentials, qFT8 bridge credentials, OS users, telemetry history or upstream software. Keep separate secure backups of any required private files and SD contents.

Network credential changes remain local OS administration. See [Networking](network.md).

## Advanced installation settings (rc.3)

Open Settings in the normal trusted-LAN HTTP console. The advanced panel reads installed non-secret values from the fixed-action broker, not stale installer defaults. It supports hostname, saved home Wi-Fi profile, hotspot SSID and private IPv4, bridge name and TX audio level, Wi-Fi timeout, serial filter, TFT geometry and opt-in device/GPIO notifications. Existing home Wi-Fi profiles are listed; no password is returned. TX audio level is not RF watts.

Save while idle; hostname changes immediately, hotspot changes take effect at the next activation, and bridge/controller changes require a restart or reboot. The broker validates values, rejects overlap with the active home subnet and retains a root-only previous non-secret configuration for restore. Keep a local recovery route: a saved profile can fail and changing hotspot addressing changes the portal address. The restore action cannot recover an unreachable portal; use the boot recovery marker.

Bridge and hotspot passwords can be replaced using write-only fields; leave blank to keep existing. Passwords are not returned or included in previous-settings restore. New WPA personal home profiles can be created without switching the current connection. Reload Settings, select the saved profile and use the existing network switch with hotspot fallback to test it. Regulatory country/interface and hardware overlay/profile changes still require local commissioning. The console has no login and HTTP is not encrypted; every device on the trusted LAN can administer it. Never forward port 8080 to the Internet. No additional authentication or TLS is required by the project design.

Automatic bridge restart on USB return is experimental and defaults to off. Enable only after supervised commissioning. A TCP connection check cannot establish transmitter state. Existing automatic restart behaviour changes to opt-in when upgrading to rc.4; the explicit recovery action remains available.
