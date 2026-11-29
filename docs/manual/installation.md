# Installation and first start

Follow this chapter for a new appliance. If the bridge is already working, do not reinstall it to update its software; use [Updates and recovery](../UPDATES.md).

## 1. Prepare the hardware

Read [Hardware and assembly](hardware.md) before applying power. For the reference build, fit the TFT and UPS to a Pi Zero 2 W with the correct header, standoffs and insulation. Connect the Pi to a suitable stable power supply. Leave the radio disconnected until the operating system and bridge have been installed.

## 2. Prepare Raspberry Pi OS

On your computer, open [Raspberry Pi Imager](https://www.raspberrypi.com/software/). Select the correct Pi model and Raspberry Pi OS Lite (64-bit), Trixie. In the customisation options:

| Setting | Example or requirement |
|---|---|
| Hostname | `qFT8` (choose a unique name on your network) |
| User | A normal local account with sudo access |
| SSH | Enable it; prefer SSH public-key authentication if practical |
| Wireless LAN | Your existing home Wi-Fi and its correct password |
| Country | Your actual Wi-Fi regulatory country |
| Time zone | Your local time zone; the console uses UTC |

Write the card, insert it and boot the Pi. Allow first boot to complete. Connect via SSH from your computer, substituting your chosen user and hostname:

```bash
ssh youruser@qFT8.local
```

If mDNS hostname resolution fails, find the Pi's IPv4 address in your router's DHCP client list and connect to that address instead.

### Verify the installation prerequisites

```bash
dpkg --print-architecture
grep '^VERSION_CODENAME=' /etc/os-release
nmcli -g GENERAL.CONNECTION,IP4.ADDRESS device show wlan0
```

Expected: `arm64`, `VERSION_CODENAME=trixie` and the name of an active infrastructure Wi-Fi profile with an IPv4 address. The network profile name is not necessarily the Wi-Fi SSID.

!!! important "Preserve the working home profile"
    The installer reuses the existing NetworkManager infrastructure profile. It does not need a second copy of your home Wi-Fi password. Do not delete that profile or replace it with the portable hotspot.

## 3. Obtain the appliance software

Install Git if required, then clone the project:

```bash
sudo apt update
sudo apt install git
git clone https://github.com/jamesvcc/qFT8PiBridge.git
cd qFT8PiBridge
```

The default branch contains release-candidate development. Review the repository's [releases](https://github.com/jamesvcc/qFT8PiBridge/releases) and `VERSION` before installing. Use the corresponding tagged checkout when you need a reproducible version. For this edition, the intended appliance version is rc.3.

## 4. Create the private configuration

Run the configuration wizard as your normal user, not with sudo:

```bash
bash configure.sh
```

The wizard reads the active `wlan0` profile, asks for a hotspot SSID (default `qFT8`), a hotspot WPA password (8–63 characters) and a separate qFT8 bridge password (at least 7 characters). Password input is not echoed. The bridge name is initially the same as the hotspot SSID. The wizard creates `config.sh` with private permissions and refuses to overwrite an existing file.

If you use a headless profile or a different country, edit the file locally before proceeding:

```bash
nano config.sh
chmod 600 config.sh
```

For the reference hardware, the defaults are suitable starting points. For a headless Zero 2 W, add `DEVICE_PROFILE=zero2-headless`; for an experimental Pi 4 or Pi 5, use `pi4-headless` or `pi5-headless`. Set your actual `COUNTRY`. See [Configuration reference](configuration.md) for every supported setting.

!!! danger "Configuration is executable shell code"
    The installer sources the selected configuration as administrator. Use a locally created, trusted file only. Never paste passwords into an issue, commit the file, or execute a configuration downloaded from an untrusted source.

## 5. Install and reboot

Ensure home Wi-Fi has Internet access and the Pi has stable external power. The installer installs required Linux packages, obtains and verifies the official ARM64 qFT8 release, configures the bridge and audio access, creates the hotspot, installs systemd services and provisions the management console. It changes the local system and is not a dry run.

```bash
sudo bash install.sh ./config.sh
sudo reboot
```

Run the installer through sudo from a normal account, not a direct root login. If installation fails, read the diagnostic and investigate before retrying. A fresh installation is not the normal mechanism for updating a working appliance.

## 6. Verify the first boot

When the Pi returns, open `http://qFT8.local:8080/` in a browser on the same trusted network. The default portable address is `http://192.168.50.1:8080/` when connected to the appliance hotspot.

The **Overview** tab should load and show fresh telemetry. The upstream bridge and hardware controller should report running. For a reference display build, the TFT should show the bridge heading and WLAN information. A missing radio is expected at this stage.

From SSH, inspect the service states without changing them:

```bash
systemctl status qft8-bridge qft8-controller qft8-status qft8-admin qft8-health --no-pager
cat /usr/local/lib/qft8/APPLIANCE_VERSION
cat /opt/qft8/VERSION
```

The two version files describe different products: the appliance and the official qFT8 executable. The network selector is a boot-time service; the updater is normally idle between checks.

## 7. Connect the radio

Power the radio according to its own instructions. Connect a data-capable cable to the Pi's USB data/OTG port (not the Pi Zero's power-only port). Use the correct interface for the radio. Open **Radio & system** and check that the expected serial and USB audio candidates appear.

Set the preferred radio in **Settings** if helpful; the setting is a label and does not program the rig. Configure the qFT8 client using upstream instructions and the bridge name/password. Verify receive first, then CAT and controlled transmit according to [Radio integration](radio.md). Do not assume a detected USB device proves a working radio path.

Complete the [commissioning checklist](../BUILD.md) before relying on the appliance in the field.
