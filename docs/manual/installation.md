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
git clone --branch v0.96.0-rc.2 https://github.com/jamesvcc/qFT8PiBridge.git
cd qFT8PiBridge
```

The default branch contains release-candidate development. Review the repository's [releases](https://github.com/jamesvcc/qFT8PiBridge/releases) and `VERSION` before installing. Use the corresponding tagged checkout when you need a reproducible version. For this edition, the intended appliance version is 0.96.0-rc.2.

## 4. Guided installation

Before installing, run a read-only prerequisite check (substitute the intended wireless interface if needed):

```bash
bash install.sh --check --interface wlan0
```

The check verifies architecture, OS, disk space, NetworkManager, interface, IPv4 and basic GitHub TCP reachability. The `--dry-run` alias is the same read-only check, not a simulation of every provisioning command. Run the installer as your normal user:

```bash
bash install.sh
```

The wizard guides you through the following settings and shows a non-secret review before it writes a private configuration and starts the privileged installation:

| Question | Purpose |
|---|---|
| Hostname | The Pi's actual OS hostname; no .local suffix |
| Wi-Fi country and interface | Regulatory country and wireless device |
| Home Wi-Fi | Select an existing infrastructure profile; the wizard displays each saved profile's actual SSID |
| Portable hotspot | SSID and WPA password (8–63 characters, entered twice) |
| qFT8 bridge | Independent bridge name and password (at least seven characters, entered twice) |
| Hardware | Reference TFT profile or experimental headless profile; UPS and optional DS3231 |
| Radio | Preferred radio label and upstream TX audio volume, not RF watts |
| Power/display | Nominal battery capacity and backlight timeout where relevant |
| Automatic updates | Whether to request upstream qFT8 updates on home Wi-Fi |
| Advanced settings | Private hotspot IP, connection timeout, TFT geometry and optional serial-device filter |

The wizard leaves existing home Wi-Fi passwords in NetworkManager. On a local terminal you can choose to connect to a new home SSID using NetworkManager's interactive password prompt; this can switch the current network. Over SSH the wizard only selects a saved profile, avoiding an unexpected connection loss. First ensure the Pi has a working infrastructure WLAN with IPv4 and Internet. A selected inactive profile is tried after reboot, not immediately.

Automatic low-battery shutdown and the hardware watchdog remain disabled until commissioned. Passwords are not echoed or included in the review. The wizard refuses to overwrite an existing configuration.

### Review before installing (optional)

If you prefer to separate configuration from installation, run:

```bash
bash configure.sh
nano config.sh
chmod 600 config.sh
sudo bash install.sh ./config.sh
```

See [Configuration reference](configuration.md) for all supported values. The fresh installer is not the normal mechanism for updating an installed appliance.

!!! important "Private configuration"
    Use documented literal assignments and mode 600. Shell expressions are not executed. Never commit or share the file.

## 5. Complete installation and reboot

Ensure home Wi-Fi has Internet access and the Pi has stable external power. Installation obtains the official verified ARM64 qFT8 release, installs Linux packages, configures the bridge and hotspot, provisions services and bundles the local manual. It applies the chosen hostname near the end; reconnect using the new name or current IPv4 address if needed.

When installation completes successfully:

```bash
sudo reboot
```

If installation fails, inspect the diagnostic before retrying. The installer refuses an already provisioned appliance to prevent overwriting an existing installation; use the documented recovery or update path instead. 

## 6. Verify the first boot

When the Pi returns, open `http://qFT8.local:8080/` in a browser on the same trusted network. The default portable address is `http://192.168.50.1:8080/` when connected to the appliance hotspot.

Select **User manual** in the header to verify the built-in manual opens at `/manual/` without Internet. The **Overview** tab should load and show fresh telemetry. The upstream bridge and hardware controller should report running. For a reference display build, the TFT should show the bridge heading and WLAN information. A missing radio is expected at this stage.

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

## Post-install validation and stage log

After reboot, from the checkout run `python3 scripts/verify-install.py`. It checks the relevant services, fresh telemetry and the offline manual for up to 60 seconds. It does not test CAT, audio, TX or clock accuracy. The installer records stage and exit status in a private `/var/log/qft8/install-*.log`; it deliberately avoids collecting raw command output that might contain credentials. An interrupted fresh installation can be retried with `sudo bash install.sh --resume ./config.sh` from the same version checkout, after reviewing the private stage log and correcting the cause. This reruns provisioning; it is not a full transaction or host rollback. Never use resume to upgrade a working appliance.

## Clean Trixie audio and recovery

The installer requires `pulseaudio-utils` alongside PipeWire, PipeWire-Pulse and WirePlumber. Existing appliances can install it with `sudo apt install pulseaudio-utils` while idle; the rc.2 updater also attempts additive dependency remediation on supported upgrades. Do not install a competing PulseAudio daemon.

With TX disabled, disconnect clients and check `lsusb`, `cat /proc/asound/cards`, `pactl list short sources`, `pactl list short sinks` and `/opt/qft8/qFT8 --list-devices`. Run the last three as the bridge user. Dummy output and monitor sources are not physical radio capture. A running service does not establish CAT, audio or session health. USB card numbers can change. Prefer the physical USB source rather than its monitor; reselect playback when the index changes.

If hardware appears in Linux but the bridge cannot open audio, stop the bridge and controller, restart user audio services (`systemctl --user restart pipewire pipewire-pulse wireplumber`), verify devices, then start bridge and controller. The advanced console offers an explicit audio recovery action. Never restart an active QSO or bypass the upstream fail-safe. If lsusb shows no radio, investigate USB power, cable, radio and host enumeration independently.
