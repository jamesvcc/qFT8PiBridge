#!/usr/bin/env bash
# qFT8 Pi Bridge — Raspberry Pi OS Trixie ARM64 installer.
# Created with AI assistance (OpenAI ChatGPT/Codex); see Readme.md.
# Copy config.example.sh to config.sh, edit it, then run:
#   sudo bash install.sh ./config.sh
# The configuration is trusted Bash code, executed as administrator.
# Read Readme.md before installing. Reruns rewrite settings/restart services.
# Comments explain the purpose of each installation step. Embedded PY/EOF
# blocks create helper programs and service files; keep end markers unindented.

set -Eeuo pipefail
# Raspberry Pi OS Trixie / Pi Zero 2 WH / qFT8 / IC-7300
# EDIT THESE VALUES

# =============================================================================
# STEP 1: YOUR SETTINGS
# Review these values before running the installer. They are reused when configuration files are written.
# =============================================================================
# Wi-Fi network name that the Pi broadcasts in hotspot mode.
AP_SSID='qFT8-Bridge'
# Password used by your phone/computer to join the Pi hotspot (8 to 63 characters).
AP_PASSWORD=''
# Existing NetworkManager home profile; empty selects the active infrastructure WLAN.
HOME_PROFILE=''
# Password for connecting a qFT8 client to this radio bridge (at least 7 characters).
BRIDGE_PASSWORD=''
# Name shown to qFT8 clients when they choose this bridge.
BRIDGE_NAME='qFT8-Bridge'
# Transmit audio-volume value passed to qFT8; this does not set the radio RF power.
TX_VOLUME=100
# Two-letter Wi-Fi country code used for local radio-channel rules.
COUNTRY='GB'
# Pi address on its own hotspot. The status page uses this address on port 8080.
AP_IP='192.168.50.1'
# Linux name of the wireless adapter; wlan0 is the expected adapter here.
WIFI_IF='wlan0'
OLED_I2C_BUS=1
OLED_I2C_ADDRESS=0x3C # Change to 0x3D if your module uses that address.
# Seconds without a recognized button action before dimming; 0 disables dimming.
OLED_DIM_AFTER=0
# SH1106 contrast values, from 0 to 255. These are not percentages.
OLED_CONTRAST=96
OLED_DIM_CONTRAST=8
# Resolve the latest stable ARM64 asset from the official release on every run.
QFT8_RELEASE_API='https://api.github.com/repos/lquesada/qFT8/releases/latest'
# Load the explicitly selected private configuration; never search the current
# directory automatically when running with administrator privileges.
[[ $# -eq 1 && -f "$1" ]] || { echo "Usage: sudo bash $0 ./config.sh" >&2; exit 1; }
source -- "$1"

# The standard appliance uses the colour TFT; the legacy OLED code remains internal.
HARDWARE_PROFILE=tft
BUTTON_WIFI=23
BUTTON_SHUT=24
RTC_ENABLED=${RTC_ENABLED:-0}
TFT_ROTATION=${TFT_ROTATION:-180}
TFT_Y_OFFSET=${TFT_Y_OFFSET:-80}
RADIO_MATCH=${RADIO_MATCH:-}
UPS_PROFILE=${UPS_PROFILE:-waveshare-c}
WIFI_CONNECT_TIMEOUT=${WIFI_CONNECT_TIMEOUT:-45}
[[ "$WIFI_CONNECT_TIMEOUT" =~ ^([5-9]|[1-5][0-9]|60)$ ]] || { echo 'WIFI_CONNECT_TIMEOUT must be 5–60 seconds' >&2; exit 1; }
[[ "$UPS_PROFILE" == none || "$UPS_PROFILE" == waveshare-c ]] || { echo 'Invalid UPS_PROFILE' >&2; exit 1; }
[[ "$RTC_ENABLED" =~ ^[01]$ ]] || { echo 'RTC_ENABLED must be 0 or 1' >&2; exit 1; }
[[ "$TFT_ROTATION" =~ ^(0|90|180|270)$ && "$TFT_Y_OFFSET" =~ ^(0|80)$ ]] || { echo 'Invalid TFT geometry' >&2; exit 1; }
[[ "$RADIO_MATCH" != *$'\n'* && "$RADIO_MATCH" != *$'\r'* ]] || { echo 'Invalid RADIO_MATCH' >&2; exit 1; }
# Mini PiTFT has a binary backlight.
if [[ "$HARDWARE_PROFILE" == tft ]]; then
  OLED_CONTRAST=255
  OLED_DIM_CONTRAST=0
fi

# Standard TFT: page/WLAN GPIO23, shutdown GPIO24, backlight GPIO22, DC GPIO25.
# SH1106 128x64: I2C-1 SDA=GPIO2 (pin 3), SCL=GPIO3 (pin 5).
# Physical yellow band: rows 0-15; status text uses rows 16-63.
# Use 3.3 V-compatible I2C levels; check the salvaged module pin labels.
# Hardware: DS3231 at I2C-1 (SDA2/SCL3) - do not use GPIO3 wake button.


# =============================================================================
# STEP 2: CHECK THE PI AND YOUR INPUT
# Refuse an unsuitable operating system, processor type, administrator login or invalid settings before installing software.
# =============================================================================
fail() { echo "ERROR: $*" >&2; exit 1; }
# Report the failed step without printing a command that might contain a password.
trap 'echo "Installation stopped at line $LINENO. Fix the error before rerunning." >&2' ERR
for name in AP_SSID AP_PASSWORD BRIDGE_PASSWORD; do
  [[ -n "${!name}" && "${!name}" != CHANGE_ME* ]] || fail "Set $name in your private configuration"
done
# These settings are inserted into single-line configuration files.
for value in "$AP_SSID" "$HOME_PROFILE" "$AP_PASSWORD" "$AP_IP" "$WIFI_IF"; do
  [[ "$value" != *$'\n'* && "$value" != *$'\r'* ]] || fail 'Settings must not contain line breaks'
done
[[ "$WIFI_IF" =~ ^[a-zA-Z0-9_.-]+$ ]] || fail 'Invalid wireless interface name'
[[ "$COUNTRY" =~ ^[A-Z]{2}$ ]] || fail 'COUNTRY must be two uppercase letters'
[[ "$TX_VOLUME" =~ ^[0-9]+$ ]] || fail 'TX_VOLUME must be a non-negative integer'

# Require administrator permission, supplied by sudo.
[[ $EUID -eq 0 ]] || fail 'Run with sudo'
# Remember the real user behind sudo; refuse a direct root login.
[[ -n "${SUDO_USER:-}" && "$SUDO_USER" != root ]] || fail 'Run sudo from normal account'
# Read the Linux distribution information supplied by the operating system.
source /etc/os-release
# Check that the operating-system release is Trixie.
[[ "${VERSION_CODENAME:-}" == trixie ]] || fail 'Raspberry Pi OS Trixie required'
# Check the hotspot password; home credentials remain in the OS profile.
[[ ${#AP_PASSWORD} -ge 8 && ${#AP_PASSWORD} -le 63 ]] || fail 'Hotspot WPA password length invalid'
# Check the minimum bridge-password length.
[[ ${#BRIDGE_PASSWORD} -ge 7 ]] || fail 'Bridge password too short'
# Require ARM64: a 32-bit operating system cannot run this downloaded program.
[[ "$(dpkg --print-architecture)" == arm64 ]] || fail '64-bit ARM Raspberry Pi OS required'
# Reject line breaks in settings that must occupy a single line in the saved file.
for value in "$BRIDGE_NAME" "$BRIDGE_PASSWORD" "$TX_VOLUME"; do
  [[ "$value" != *$'\n'* && "$value" != *$'\r'* ]] || fail 'Bridge settings must be single-line values'
done
# Require a numeric I2C bus number.
[[ "$OLED_I2C_BUS" =~ ^[0-9]+$ ]] || fail 'Invalid OLED I2C bus'
# Accept the two OLED addresses supported by this installer.
[[ "$OLED_I2C_ADDRESS" == 0x3C || "$OLED_I2C_ADDRESS" == 0x3D ]] || fail 'OLED address must be 0x3C or 0x3D'
# Find your user name, numeric user ID, and primary group for the bridge/audio services.
# Validate brightness settings before writing configuration files.
[[ "$OLED_DIM_AFTER" =~ ^[0-9]{1,5}$ ]] || fail 'OLED_DIM_AFTER must be 0 to 99999 seconds'
for level in "$OLED_CONTRAST" "$OLED_DIM_CONTRAST"; do
  [[ "$level" =~ ^[0-9]{1,3}$ ]] || fail 'OLED contrast must be an integer from 0 to 255'
  (( 10#$level <= 255 )) || fail 'OLED contrast must be 0 to 255'
done
(( 10#$OLED_DIM_CONTRAST <= 10#$OLED_CONTRAST )) || fail 'Dim contrast must not exceed normal contrast'
RUN_USER="$SUDO_USER"
RUN_UID="$(id -u "$RUN_USER")"
RUN_GROUP="$(id -gn "$RUN_USER")"
# Validate the existing home profile before performing installation changes.
[[ -n "$HOME_PROFILE" ]] || HOME_PROFILE="$(nmcli -g GENERAL.CONNECTION device show "$WIFI_IF")"
[[ -n "$HOME_PROFILE" && "$HOME_PROFILE" != -- && "$HOME_PROFILE" != qft8-hotspot && "$HOME_PROFILE" != qft8-maintenance ]] || fail "Connect to your home Wi-Fi first or set HOME_PROFILE to its existing profile name"
[[ "$HOME_PROFILE" != *$'\n'* && "$HOME_PROFILE" != *$'\r'* ]] || fail "Invalid home profile name"
[[ "$(nmcli -g connection.type connection show id "$HOME_PROFILE")" == 802-11-wireless ]] || fail "HOME_PROFILE is not an existing Wi-Fi profile"
HOME_MODE="$(nmcli -g 802-11-wireless.mode connection show id "$HOME_PROFILE")"
[[ "$HOME_MODE" == infrastructure || "$HOME_MODE" == -- || -z "$HOME_MODE" ]] || fail "HOME_PROFILE must be infrastructure Wi-Fi"
echo "Using existing home Wi-Fi profile: $HOME_PROFILE"

# =============================================================================
# STEP 3: INSTALL REQUIRED LINUX SOFTWARE
# Refresh the package list, then install the networking, audio, Python, OLED and GPIO tools this setup needs.
# =============================================================================
apt-get update
# Install packages without interactive questions. Existing listed packages may also be upgraded.
DEBIAN_FRONTEND=noninteractive apt-get install -y \
    network-manager dnsmasq-base openssh-server python3 python3-libgpiod python3-luma.oled \
    python3-pil fonts-dejavu-core raspi-utils gpiod i2c-tools \
    curl ca-certificates tar gzip alsa-utils \
    usbutils pipewire pipewire-pulse wireplumber dbus-user-session
if [[ "$HARDWARE_PROFILE" == tft ]]; then
  DEBIAN_FRONTEND=noninteractive apt-get install -y python3-spidev
fi
if [[ "$UPS_PROFILE" == waveshare-c ]]; then
  DEBIAN_FRONTEND=noninteractive apt-get install -y python3-smbus
fi
install -d -m 755 /opt/qft8 /etc/qft8 /usr/local/lib/qft8
# Shared release resolver used by the installer and WLAN updater.

# =============================================================================
# STEP 4: CREATE THE OFFICIAL RELEASE LOOKUP HELPER
# The Python program below selects the newest stable ARM64 download and its SHA-256 checksum.
# =============================================================================
cat > /usr/local/lib/qft8/qft8_release.py <<'PY'
import json
import re
import sys
import urllib.request

# Read the download link supplied by the official release; reject links outside its repository.
def asset_url(asset):
    url = asset.get('browser_download_url', '')
    if not url.startswith('https://github.com/lquesada/qFT8/releases/download/') or any((c.isspace() for c in url)):
        raise ValueError('Invalid official release asset URL')
    return url

# Choose the newest stable ARM64 archive and its published SHA-256 fingerprint.
def select_release(release):
    if release.get('draft') or release.get('prerelease'):
        raise ValueError('Refusing a draft or prerelease')
    assets = release.get('assets', [])
    candidates = []
    # The upstream rolling "main" release contains several versions at once.
    # Compare numeric components: 3.30 is newer than 3.9; ignore beta/RC assets.
    for asset in assets:
        match = re.fullmatch('qFT8-v([0-9]+(?:\\.[0-9]+)*)-linux-arm64\\.tar\\.gz', asset.get('name', ''))
        if match:
            version = match.group(1)
            candidates.append((tuple(map(int, version.split('.'))), version, asset))
    if not candidates:
        raise ValueError('No stable Linux ARM64 qFT8 archive in the latest release')
    _, version, asset = max(candidates, key=lambda item: item[0])
    url = asset_url(asset)
    digest = asset.get('digest') or ''
    if re.fullmatch('sha256:[0-9a-fA-F]{64}', digest):
        checksum = digest.split(':', 1)[1].lower()
    else:
        # Older GitHub assets may lack a digest: use the exact published checksum file.
        sums = [a for a in assets if a.get('name') == f'qFT8-v{version}-SHA256SUMS.txt']
        if len(sums) != 1:
            raise ValueError('No published SHA-256 for the newest ARM64 archive')
        request = urllib.request.Request(asset_url(sums[0]), headers={'User-Agent': 'qft8-pi-installer'})
        with urllib.request.urlopen(request, timeout=30) as response:
            if not response.geturl().startswith('https://'):
                raise ValueError('Checksum download redirected away from HTTPS')
            text = response.read(1024 * 1024).decode('utf-8-sig')
        matches = []
        for line in text.splitlines():
            entry = re.fullmatch('([0-9a-fA-F]{64})[ \\t]+\\*?(.+)', line)
            if entry and entry.group(2) == asset['name']:
                matches.append(entry.group(1).lower())
        if len(matches) != 1:
            raise ValueError('Missing or ambiguous SHA-256 entry for the ARM64 archive')
        checksum = matches[0]
    return (version, url, checksum)

# Read the downloaded release list and print the selected version, URL and checksum for Bash.
def main():
    try:
        with open(sys.argv[1], encoding='utf-8-sig') as stream:
            selection = select_release(json.load(stream))
        print('\n'.join(selection))
    except Exception as exc:
        sys.exit(f'ERROR: Cannot resolve latest verified qFT8 release: {exc}')
if __name__ == '__main__':
    main()
PY
chmod 644 /usr/local/lib/qft8/qft8_release.py
# Verify before installing; do not execute the downloaded program as root.

# =============================================================================
# STEP 5: DOWNLOAD, VERIFY AND INSTALL qFT8
# Use a temporary folder, check the download fingerprint, and only then replace the executable. The downloaded program is not run as administrator.
# =============================================================================
QFT8_TMP=$(mktemp -d)
# Always remove only this run's temporary download files when the installer exits.
trap 'rm -f -- "$QFT8_TMP/archive.tar.gz" "$QFT8_TMP/qFT8" "$QFT8_TMP/release.json" "$QFT8_TMP/selection.txt"; rmdir -- "$QFT8_TMP"' EXIT
# Never guess versioned download URLs or silently fall back to an older release.
# Download over HTTPS; fail on server errors and retry transient failures up to three times.
curl --proto '=https' --proto-redir '=https' -fL --retry 3 --connect-timeout 15 --max-time 120 \
  -H 'Accept: application/vnd.github+json' -H 'User-Agent: qft8-pi-installer' \
  "$QFT8_RELEASE_API" -o "$QFT8_TMP/release.json"
# Run the release selector and save its three output lines: version, link, and checksum.
python3 /usr/local/lib/qft8/qft8_release.py "$QFT8_TMP/release.json" > "$QFT8_TMP/selection.txt"
mapfile -t QFT8_SELECTION < "$QFT8_TMP/selection.txt"
# Require all three release-selection values before continuing.
[[ ${#QFT8_SELECTION[@]} -eq 3 ]] || fail 'Invalid release selection'
QFT8_VERSION=${QFT8_SELECTION[0]}
QFT8_URL=${QFT8_SELECTION[1]}
QFT8_SHA256=${QFT8_SELECTION[2]}
echo "Downloading official qFT8 v$QFT8_VERSION (Linux ARM64)"
# Download over HTTPS; fail on server errors and retry transient failures up to three times.
curl --proto '=https' --proto-redir '=https' -fL --retry 3 "$QFT8_URL" -o "$QFT8_TMP/archive.tar.gz"
# Compare the downloaded file against its published SHA-256; stop on any mismatch.
printf '%s  %s\n' "$QFT8_SHA256" "$QFT8_TMP/archive.tar.gz" | sha256sum --check --status || fail 'qFT8 checksum mismatch'
# Official archive: qFT8/qFT8 is a self-extracting ARM64 executable.
# Unpack only the qFT8 executable from the compressed download into the temporary folder.
tar -xOzf "$QFT8_TMP/archive.tar.gz" qFT8/qFT8 > "$QFT8_TMP/qFT8"
# Check that the extracted executable exists and is not empty.
[[ -s "$QFT8_TMP/qFT8" ]] || fail 'qFT8 executable missing from archive'
# If a bridge service already exists, stop it before replacing its executable.
if systemctl cat qft8-bridge.service >/dev/null 2>&1; then
  systemctl stop qft8-bridge.service
fi
chown root:root /opt/qft8
chmod 755 /opt/qft8
# Copy the verified program into its permanent location, owned by root and executable.
install -o root -g root -m 755 "$QFT8_TMP/qFT8" /opt/qft8/qFT8
# Record the installed version for both OLED services; no network needed at boot.
printf '%s\n' "$QFT8_VERSION" > /opt/qft8/VERSION
chown root:root /opt/qft8/VERSION
chmod 644 /opt/qft8/VERSION
# Remove only the obsolete Java archive and old Java launcher; user settings and logs are not deleted.
rm -f /opt/qft8/qFT8.jar /opt/qft8/qFT8.jar.tmp /usr/local/lib/qft8/bridge-launch
# No system Java installation needed; leave independently used Java packages alone.

# =============================================================================
# STEP 6: ALLOW RADIO AND AUDIO ACCESS
# Keep qFT8 running as your normal account while allowing access to the radio and the background audio session.
# =============================================================================
usermod -aG dialout,audio "$RUN_USER"
# Keep your user's background services available even when you are not logged in.
loginctl enable-linger "$RUN_USER"
# Enable Wi-Fi management and SSH remote access at boot, and start them now.
systemctl enable --now NetworkManager ssh
# Start the normal user's service manager, which owns the audio session.
systemctl start "user@${RUN_UID}.service"
# Start PipeWire audio services as the normal user, using that user's session addresses.
runuser -u "$RUN_USER" -- env XDG_RUNTIME_DIR="/run/user/$RUN_UID" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$RUN_UID/bus" systemctl --user enable --now pipewire.socket pipewire-pulse.socket wireplumber.service
# Save secrets root-only; runtime daemon reads non-secret system info only.
# Quote for systemd EnvironmentFile, preserving spaces and special characters.

# =============================================================================
# STEP 7: SAVE BRIDGE SETTINGS
# Quote names/passwords for systemd and restrict the settings file to the administrator.
# =============================================================================
env_line() {
  local value="$2"
  value=${value//\\/\\\\}
  value=${value//\"/\\\"}
  printf '%s="%s"\n' "$1" "$value"
}
# Create the bridge settings with private permissions from the beginning.
( umask 077
  # Write one quoted bridge setting into the private file being created.
  env_line BRIDGE_NAME "$BRIDGE_NAME"
  # Write one quoted bridge setting into the private file being created.
  env_line BRIDGE_PASSWORD "$BRIDGE_PASSWORD"
  # Write one quoted bridge setting into the private file being created.
  env_line TX_VOLUME "$TX_VOLUME"
) > /etc/qft8/bridge.env
# Allow only the owner to read or edit this secret settings file.
chmod 600 /etc/qft8/bridge.env
# systemd reads the root-only file and supplies the environment to the normal user.
# Braced variable expansion in ExecStart preserves each value as one argument.

# =============================================================================
# STEP 8: CREATE THE RADIO BRIDGE SERVICE
# Run native qFT8 as the normal user, with the existing audio environment and serial-port workaround.
# =============================================================================
cat > /etc/systemd/system/qft8-bridge.service <<EOF
[Unit]
Description=qFT8 headless bridge
After=NetworkManager.service qft8-network.service user@${RUN_UID}.service
Wants=NetworkManager.service qft8-network.service
Requires=user@${RUN_UID}.service
[Service]
User=$RUN_USER
Group=$RUN_GROUP
# Allow access to serial radio ports and sound devices.
SupplementaryGroups=dialout audio
# Read saved bridge settings; systemd can read this administrator-only file.
EnvironmentFile=/etc/qft8/bridge.env
# Supply a home folder or audio-session address to the program.
Environment=HOME=$(getent passwd "$RUN_USER" | cut -d: -f6)
# Supply a home folder or audio-session address to the program.
Environment=XDG_RUNTIME_DIR=/run/user/$RUN_UID
# Supply a home folder or audio-session address to the program.
Environment=PULSE_SERVER=unix:/run/user/$RUN_UID/pulse/native
ExecStart=/opt/qft8/qFT8 --bridge --name \${BRIDGE_NAME} --password \${BRIDGE_PASSWORD} --tx-volume \${TX_VOLUME}
# Powerful serial-port exclusivity workaround; not a tight security sandbox.
# Grant CAP_SYS_ADMIN for the serial-port workaround. This is a very powerful privilege.
AmbientCapabilities=CAP_SYS_ADMIN
# Limit the service capability set to the listed capability; CAP_SYS_ADMIN is still broad.
CapabilityBoundingSet=CAP_SYS_ADMIN
NoNewPrivileges=yes
Restart=on-failure
RestartSec=5
# Allow this much time for a stop request before systemd forcibly terminates the task.
TimeoutStopSec=15
[Install]
WantedBy=multi-user.target
EOF
# NetworkManager owns wlan0; the boot service selects home Wi-Fi before AP.

# =============================================================================
# STEP 9: CONFIGURE HOTSPOT AND ROUTER WI-FI
# Create or update the two saved Wi-Fi profiles. Use a local console in case Wi-Fi disconnects.
# =============================================================================
# Turn the wireless adapter on.
nmcli radio wifi on
# Apply the Wi-Fi country setting if the Raspberry Pi configuration tool is available.
command -v raspi-config >/dev/null && raspi-config nonint do_wifi_country "$COUNTRY" || true
# Keep existing profile UUIDs and active connections during a rerun. Changes
# take full effect the next time a profile is activated (normally after reboot).
ensure_wifi_profile() {
  local profile="$1" ssid="$2"
  if ! nmcli connection show "$profile" >/dev/null 2>&1; then
    nmcli connection add type wifi ifname "$WIFI_IF" con-name "$profile" ssid "$ssid"
  fi
  nmcli connection modify "$profile" connection.interface-name "$WIFI_IF" 802-11-wireless.ssid "$ssid"
}
ensure_wifi_profile qft8-hotspot "$AP_SSID"
# Disable autonomous activation: the boot service explicitly selects either profile.
nmcli connection modify qft8-hotspot \
    connection.autoconnect no \
    802-11-wireless.mode ap \
    802-11-wireless.band bg \
    802-11-wireless.channel 6 \
    802-11-wireless-security.key-mgmt wpa-psk \
    802-11-wireless-security.psk "$AP_PASSWORD" \
    ipv4.method shared \
    ipv4.addresses "$AP_IP/24" \
    ipv6.method disabled
# Keep the proven OS profile and credentials unchanged; restore autoconnect as a recovery route.
nmcli connection modify id "$HOME_PROFILE" connection.autoconnect yes
# The obsolete duplicate is retained but cannot autoconnect. Do not touch other profiles.
if nmcli connection show id qft8-maintenance >/dev/null 2>&1; then
    nmcli connection modify id qft8-maintenance connection.autoconnect no
fi
# RTC kernel overlay: preserves existing settings, under [all].

# =============================================================================
# STEP 10: CONFIGURE THE CLOCK AND OLED CONNECTION
# Add missing boot settings for the DS3231 and I2C. A reboot applies the hardware configuration.
# =============================================================================
BOOT_CFG=/boot/firmware/config.txt
# Check that the expected Raspberry Pi boot configuration file exists.
[[ -f "$BOOT_CFG" ]] || fail "Missing $BOOT_CFG"
# Check for an existing setting first, so ordinary reruns do not append the same setting again.
if [[ "$RTC_ENABLED" == 1 ]] && ! grep -Eq '^[[:space:]]*dtoverlay=i2c-rtc,ds3231([[:space:]]|$)' "$BOOT_CFG"; then
  # Append the hardware setting under [all], where it applies to every Pi model.
  printf '\n[all]\ndtoverlay=i2c-rtc,ds3231\n' >> "$BOOT_CFG"
fi
# Expose the shared RTC/OLED I2C bus to userspace; reboot applies boot settings.
# Check for an existing setting first, so ordinary reruns do not append the same setting again.
if ! grep -Eq '^[[:space:]]*dtparam=i2c_arm=on([[:space:]]|$)' "$BOOT_CFG"; then
  # Append the hardware setting under [all], where it applies to every Pi model.
  printf '\n[all]\ndtparam=i2c_arm=on\n' >> "$BOOT_CFG"
fi
install -d -m 755 /etc/modules-load.d
# Arrange for the userspace I2C driver to load at future boots.
printf 'i2c-dev\n' > /etc/modules-load.d/qft8-i2c.conf
# Load that I2C driver now; the hardware boot settings may still need a reboot.
modprobe i2c-dev
if [[ "$HARDWARE_PROFILE" == tft ]] && ! grep -Eq '^[[:space:]]*dtparam=spi=on([[:space:]]|$)' "$BOOT_CFG"; then
  printf '\n[all]\ndtparam=spi=on\n' >> "$BOOT_CFG"
fi
# Keep NTP when connected: it corrects both the system time and RTC.
# No GPIO3 wake button: GPIO3 is I2C SCL and the DS3231 needs it.

# =============================================================================
# STEP 11: SAVE SHARED HARDWARE SETTINGS
# The controller, boot display and updater read this non-secret configuration file.
# =============================================================================
cat > /etc/qft8/controller.conf <<EOF
# Pi address on its own hotspot. The status page uses this address on port 8080.
AP_IP=$AP_IP
# Linux name of the wireless adapter; wlan0 is the expected adapter here.
WIFI_IF=$WIFI_IF
WIFI_CONNECT_TIMEOUT=$WIFI_CONNECT_TIMEOUT
HOME_PROFILE=$HOME_PROFILE
# Linux device representing the GPIO pins read by the button controller.
GPIO_CHIP=/dev/gpiochip0
HARDWARE_PROFILE=$HARDWARE_PROFILE
BUTTON_WIFI=$BUTTON_WIFI
BUTTON_SHUT=$BUTTON_SHUT
RTC_ENABLED=$RTC_ENABLED
UPS_PROFILE=$UPS_PROFILE
TFT_ROTATION=$TFT_ROTATION
TFT_Y_OFFSET=$TFT_Y_OFFSET
RADIO_MATCH=$RADIO_MATCH
# I2C bus number. Bus 1 uses GPIO2/SDA and GPIO3/SCL on this Pi.
OLED_I2C_BUS=$OLED_I2C_BUS
# OLED address on the shared bus; usually 0x3C, sometimes 0x3D.
OLED_I2C_ADDRESS=$OLED_I2C_ADDRESS
# Used by the display controller; the boot screen uses normal contrast.
OLED_DIM_AFTER=$OLED_DIM_AFTER
OLED_CONTRAST=$OLED_CONTRAST
OLED_DIM_CONTRAST=$OLED_DIM_CONTRAST
EOF
chmod 644 /etc/qft8/controller.conf

cat > /usr/local/lib/qft8/qft8_network.py <<'PY'
"""Explicit boot network selection and bounded recovery, independent of GPIO."""
import logging
import subprocess
from pathlib import Path

CLIENT = 'qft8-maintenance'
AP = 'qft8-hotspot'
log = logging.getLogger('qft8-network')

def connected(profile, state):
    name, addresses = state
    return name == profile and any(addresses)

def recovery_enabled():
    """A marker on the Mac-readable boot partition disables custom Wi-Fi management."""
    return Path('/boot/firmware/qft8-recovery').exists()

def needs_hotspot(state):
    """Never replace a usable active profile, including OS recovery connections."""
    name, addresses = state
    return not (name and name != '--' and any(addresses))

def select_network(activate, status, timeout, prefer_client=True, client=CLIENT):
    """Try the saved router once, require IPv4, then activate the hotspot."""
    if prefer_client:
        try:
            if connected(client, status()) or (activate(client, timeout) and connected(client, status())):
                return client
        except (OSError, subprocess.SubprocessError, RuntimeError) as exc:
            log.warning('Client connection failed: %s', exc)
    try:
        if connected(AP, status()) or (activate(AP, 30) and connected(AP, status())):
            return AP
    except (OSError, subprocess.SubprocessError, RuntimeError) as exc:
        log.warning('Hotspot connection failed: %s', exc)
    return None

def main():
    logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
    config = dict(line.split('=', 1) for line in Path('/etc/qft8/controller.conf').read_text().splitlines()
                  if '=' in line and not line.lstrip().startswith('#'))
    interface = config.get('WIFI_IF', 'wlan0')
    client = config.get('HOME_PROFILE', CLIENT)
    if recovery_enabled():
        log.warning('Recovery marker present: leaving network management to Raspberry Pi OS')
        return 0
    timeout = int(config.get('WIFI_CONNECT_TIMEOUT', '45'))
    def status():
        result = subprocess.run(['nmcli', '-g', 'GENERAL.CONNECTION,IP4.ADDRESS', 'device', 'show', interface],
                                text=True, capture_output=True, timeout=5)
        lines = result.stdout.splitlines() if result.returncode == 0 else []
        return (lines[0], lines[1:]) if lines else ('', [])
    def activate(profile, seconds):
        log.info('Activating %s (timeout %ss)', profile, seconds)
        result = subprocess.run(['nmcli', '--wait', str(seconds), 'connection', 'up', 'id', profile,
                                 'ifname', interface], text=True, capture_output=True, timeout=seconds+5)
        if result.returncode:
            # nmcli is not passed credentials here; log its diagnostic, not the saved profile.
            log.warning('%s activation failed (exit %s): %s', profile, result.returncode,
                        (result.stderr or result.stdout).strip()[:600])
        return result.returncode == 0
    # Do not rescan or reactivate a working home connection.
    if connected(client, status()):
        log.info('Existing home connection already active: %s', client)
        return 0
    # NetworkManager can be running before Wi-Fi firmware/scan results are ready.
    try:
        scan = subprocess.run(['nmcli', '--wait', '10', 'device', 'wifi', 'rescan', 'ifname', interface],
                              capture_output=True, text=True, timeout=15)
        if scan.returncode:
            log.info('Initial Wi-Fi scan not ready: %s', scan.stderr.strip()[:300])
    except (OSError, subprocess.SubprocessError) as exc:
        log.info('Initial Wi-Fi scan unavailable: %s', exc)
    mode = select_network(activate, status, timeout, prefer_client=True, client=client)
    if mode is None:
        log.error('Neither network is available; controller will retry hotspot recovery')
        return 1
    log.info('Selected %s', mode)
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
PY
chmod 644 /usr/local/lib/qft8/qft8_network.py

cat > /etc/systemd/system/qft8-network.service <<'EOF'
[Unit]
Description=qFT8 preferred Wi-Fi selection with hotspot fallback
Wants=NetworkManager.service
After=NetworkManager.service
Before=qft8-bridge.service qft8-controller.service qft8-status.service
[Service]
Type=oneshot
ExecStart=/usr/bin/python3 /usr/local/lib/qft8/qft8_network.py
RemainAfterExit=yes
TimeoutStartSec=160
[Install]
WantedBy=multi-user.target
EOF

cat > /usr/local/lib/qft8/qft8_hardware.py <<'PY'
"""TFT ST7789 backend and hardware-independent USB/power probes."""
from pathlib import Path
import time
import struct
from dataclasses import dataclass

@dataclass(frozen=True)
class UpsReading:
    voltage: float
    current_ma: float

    @property
    def capacity(self):
        # Voltage-only estimate, not a calibrated fuel gauge.
        return round(max(0, min(100, (self.voltage - 3.0) / 1.2 * 100)))

    @property
    def state(self):
        if self.current_ma > 20:
            return 'Charging'
        if self.current_ma < -20:
            return 'Discharging'
        return 'Idle'

    def lines(self):
        warning = ' LOW' if self.voltage <= 3.4 and self.current_ma < -20 else ''
        return (f'Battery: ~{self.capacity}%  {self.voltage:.2f}V{warning}',
                f'{self.state}  {self.current_ma:+.0f}mA')

def decode_ina219(bus_register, shunt_register):
    # INA219 bus register: 4mV/bit, bits 15:3; bit 0 flags math overflow.
    # Shunt voltage: signed 16-bit, 10uV/bit, across a 0.1 ohm resistor.
    if bus_register & 1:
        raise ValueError('INA219 overflow')
    voltage = (bus_register >> 3) * 0.004
    signed = shunt_register - 65536 if shunt_register & 0x8000 else shunt_register
    current_ma = signed * 0.1
    if not 2.5 <= voltage <= 4.35 or abs(current_ma) > 3200:
        raise ValueError('Implausible battery reading')
    return UpsReading(voltage, current_ma)

def waveshare_c_read(bus_factory=None):
    """Read only measurement registers; no INA219 configuration writes."""
    if bus_factory is None:
        from smbus import SMBus
        bus_factory = SMBus
    bus = bus_factory(1)
    try:
        def register(number):
            data = bus.read_i2c_block_data(0x43, number, 2)
            return (data[0] << 8) | data[1]
        return decode_ina219(register(0x02), register(0x01))
    finally:
        bus.close()

def ups_lines(config, reader=waveshare_c_read):
    if config.get('UPS_PROFILE') != 'waveshare-c':
        return (battery_status(), '')
    try:
        return reader().lines()
    except (OSError, ValueError, ImportError, IndexError):
        return ('UPS: unavailable', 'Check I2C / battery')

def radio_ports(dev=Path('/dev'), match=''):
    """USB serial candidates, not proof of CAT or audio capability."""
    stable = {}
    for link in sorted((dev / 'serial/by-id').glob('*')):
        try:
            stable[link.resolve(strict=True).name] = link.name
        except OSError:
            continue
    ports = []
    for pattern in ('ttyACM*', 'ttyUSB*'):
        for port in sorted(dev.glob(pattern)):
            name = stable.get(port.name, port.name)
            if not match or match.casefold() in name.casefold() or match.casefold() in port.name.casefold():
                ports.append((name, port.name))
    return tuple(sorted(ports))

def battery_status(root=Path('/sys/class/power_supply')):
    """Only report battery data exposed by Linux; never guess a percentage."""
    for supply in sorted(root.glob('*')):
        try:
            if (supply / 'type').read_text().strip() != 'Battery':
                continue
            capacity = int((supply / 'capacity').read_text().strip())
            if not 0 <= capacity <= 100:
                continue
            try:
                status = (supply / 'status').read_text().strip()
            except OSError:
                status = ''
            return f'Battery: {capacity}% {status}'.strip()
        except (OSError, ValueError):
            continue
    return 'Battery: unavailable'

def rgb565(image):
    data = bytearray()
    for r, g, b in image.convert('RGB').getdata():
        value = ((r & 248) << 8) | ((g & 252) << 3) | (b >> 3)
        data.extend((value >> 8, value & 255))
    return data

class TftDisplay:
    """Mini PiTFT 240x240: SPI0 CE0, DC25, backlight22, no GPIO reset."""
    def __init__(self, config):
        import spidev
        import gpiod
        from gpiod.line import Direction, Value
        self.Value = Value
        self.rotation = int(config.get('TFT_ROTATION', '180'))
        self.offset = int(config.get('TFT_Y_OFFSET', '80'))
        self.dc, self.bl = 25, 22
        self.spi = spidev.SpiDev()
        self.io = None
        try:
            self.spi.open(0, 0)
            self.spi.mode = 0
            self.spi.max_speed_hz = 16000000  # conservative margin during commissioning
            self.io = gpiod.request_lines(config.get('GPIO_CHIP', '/dev/gpiochip0'),
                consumer='qft8-tft',
                config={p: gpiod.LineSettings(direction=Direction.OUTPUT,
                    output_value=Value.INACTIVE) for p in (self.dc, self.bl)})
            self.command(0x01)  # software reset; GPIO24 is a button
            time.sleep(0.15)
            self.command(0x11)
            time.sleep(0.12)
            self.command(0x3A, b'\x55')  # 16-bit colour
            # Match the Mini PiTFT reference driver: MX+MY with RGB order.
            # Its 240-row viewport begins at RAM row 80 in this mode.
            self.command(0x36, b'\xc0')
            self.command(0x21)  # IPS inversion
            self.command(0x13)
            self.command(0x29)
            time.sleep(0.1)
        except Exception:
            self.cleanup()
            raise

    def command(self, cmd, data=b''):
        self.io.set_value(self.dc, self.Value.INACTIVE)
        self.spi.writebytes([cmd])
        if data:
            self.io.set_value(self.dc, self.Value.ACTIVE)
            self.spi.writebytes2(data)

    def contrast(self, level):
        # Mini PiTFT backlight is binary; dim means off, not software PWM.
        self.io.set_value(self.bl, self.Value.ACTIVE if level else self.Value.INACTIVE)

    def display(self, image):
        image = image.rotate(self.rotation)
        self.command(0x2A, struct.pack('>HH', 0, 239))
        self.command(0x2B, struct.pack('>HH', self.offset, self.offset + 239))
        self.command(0x2C, rgb565(image))

    def cleanup(self):
        try:
            if self.io is not None:
                self.io.release()
                self.io = None
        finally:
            self.spi.close()

# HADARS brand colours; dark text on orange and light blue-grey maximises contrast.
HADARS_ORANGE = '#E67202'
HADARS_BLUE_GREY = '#D5E0EB'
HADARS_CHARCOAL = '#1F1F1F'
HADARS_BLUE = '#005BB8'
STATUS_OK = '#126333'
STATUS_WARN = '#A32B13'

def colour_frame(heading, lines, battery=('Battery: unavailable', '')):
    from PIL import Image, ImageDraw, ImageFont
    image = Image.new('RGB', (240, 240), HADARS_BLUE_GREY)
    draw = ImageDraw.Draw(image)
    path = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    bold = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
    def label(x, y, value, size, colour, fontpath=path):
        value = str(value)
        font = ImageFont.truetype(fontpath, size)
        while size > 10 and draw.textlength(value, font=font) > 220:
            size -= 1
            font = ImageFont.truetype(fontpath, size)
        while value and draw.textlength(value, font=font) > 220:
            value = value[:-1]
        draw.text((x, y), value, font=font, fill=colour)
    draw.rectangle((0, 0, 239, 38), fill=HADARS_ORANGE)
    label(10, 10, heading, 17, HADARS_CHARCOAL, bold)
    # Optional QR library: encode the portal URL only, never credentials.
    if heading == 'CONNECT TO STATION' and len(lines)>1:
        try:
            import ipaddress, qrcode
            address=str(ipaddress.IPv4Address(lines[1]))
            qr=qrcode.QRCode(box_size=4,border=4)
            qr.add_data('http://'+address+':8080/');qr.make(fit=True)
            code=qr.make_image(fill_color='black',back_color='white').convert('RGB')
            if code.width<=200 and code.height<=164:
                image.paste(code,((240-code.width)//2,40))
                label(10,217,address+':8080',13,HADARS_CHARCOAL,bold)
                return image
        except (ImportError,ValueError):pass
    for i, line in enumerate(lines[:4]):
        y = 46 + 33 * i
        value = str(line)
        colour = HADARS_CHARCOAL
        fontpath = path
        if any(term in value for term in ('STOPPED', 'not detected', 'OFFLINE', 'RECOVERY MODE', 'failed')):
            colour, fontpath = STATUS_WARN, bold
        elif value.startswith(('Bridge: running', 'Radio: detected')):
            colour, fontpath = STATUS_OK, bold
        elif 'HOME NETWORK' in value or 'PORTABLE HOTSPOT' in value:
            colour, fontpath = HADARS_BLUE, bold
        label(10, y, value, 17, colour, fontpath)
        draw.line((10, y+26, 230, y+26), fill='#AAB9C7')
    if isinstance(battery, str):
        battery = (battery, '')
    draw.rectangle((0, 174, 239, 210), fill=HADARS_CHARCOAL)
    label(10, 176, battery[0], 14, '#FFBC72' if ' LOW' in battery[0] else '#FFFFFF', bold)
    label(10, 193, battery[1], 12, '#D5E0EB')
    draw.rectangle((0, 211, 239, 239), fill=HADARS_ORANGE)
    label(10, 217, 'A: Page/WLAN  B: Off', 13, HADARS_CHARCOAL, bold)
    return image
PY
chmod 644 /usr/local/lib/qft8/qft8_hardware.py

# =============================================================================
# STEP 12: CREATE THE AUTOMATIC UPDATER
# On client Wi-Fi, check for a newer version, display progress, verify the download and restart the bridge. Keep a previous executable for rollback.
# =============================================================================
cat > /usr/local/lib/qft8/qft8_update.py <<'PY'
#!/usr/bin/python3
"""On-demand client-WLAN update. Only the controller writes to the OLED."""
import fcntl
import hashlib
import json
import logging
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import tarfile
import tempfile
import time
import urllib.request
from qft8_release import select_release
ROOT = Path('/opt/qft8')
STATE = Path('/run/qft8-update')
API = 'https://api.github.com/repos/lquesada/qFT8/releases/latest'
log = logging.getLogger('qft8-update')

# A named error for an interrupted update.
class Cancelled(Exception):
    pass

# A named error recording which old version was restored.
class RolledBack(Exception):

    # Prepare the data needed by this object before it is used.
    def __init__(self, version):
        self.version = version
        super().__init__('Previous executable restored: v' + version)

# Turn a stop request into an error the updater can handle and, if necessary, roll back.
def cancel(signum, frame):
    raise Cancelled('Update cancelled')

# Publish up to four OLED message lines. Replace the whole file so readers never see half a message.
def progress(*lines, done=False):
    STATE.mkdir(mode=0o755, parents=True, exist_ok=True)
    data = dict(lines=list(lines[:4]), time=time.monotonic(), done=done)
    temporary = STATE / 'status.tmp'
    temporary.write_text(json.dumps(data), encoding='utf-8')
    temporary.chmod(0o644)
    os.replace(temporary, STATE / 'status.json')
    if done:
        try:
            history = Path('/var/lib/qft8')
            history.mkdir(mode=0o755, parents=True, exist_ok=True)
            saved = history / 'last-update.tmp'
            with saved.open('w', encoding='utf-8') as stream:
                json.dump(dict(lines=list(lines[:4]), recorded_at=time.time()), stream)
                stream.flush()
                os.fsync(stream.fileno())
            saved.chmod(0o644)
            os.replace(saved, history / 'last-update.json')
        except OSError:
            log.exception('Could not save last update result; update outcome is unchanged')

# Run a Linux command, collect its reply, and stop waiting when its time limit is reached.
def command(*args, timeout=30, check=True):
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=check)

# Check that the Pi is still connected to its saved router Wi-Fi before continuing an update.
def require_client():
    with open('/etc/qft8/controller.conf', encoding='utf-8') as stream:
        config = dict((line.strip().split('=',
            1) for line in stream if line.strip() and (not line.lstrip().startswith('#'))))
    interface = config.get('WIFI_IF', 'wlan0')
    mode = command('nmcli', '-g', 'GENERAL.CONNECTION', 'device', 'show', interface, timeout=5).stdout.strip()
    if mode != config.get('HOME_PROFILE', 'qft8-maintenance'):
        raise RuntimeError('Client WLAN is not connected')

# Convert version text to numbers so 3.30 sorts after 3.9; treat 3.30.0 as 3.30.
def version_key(version):
    if not re.fullmatch('[0-9]+(?:\\.[0-9]+)*', version):
        raise ValueError('Installed version missing or invalid; rerun the installer')
    parts = list(map(int, version.split('.')))
    while len(parts) > 1 and parts[-1] == 0:
        parts.pop()
    return tuple(parts)

# Reject unencrypted download redirects.
class HTTPSOnly(urllib.request.HTTPRedirectHandler):

    # Allow a download to move to another address only if it stays encrypted with HTTPS.
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith('https://'):
            raise ValueError('Refusing non-HTTPS redirect')
        return super().redirect_request(req, fp, code, msg, headers, newurl)

# Open an internet download with a 30-second network timeout.
def response(url):
    request = urllib.request.Request(url,
        headers={'User-Agent': 'qft8-pi-updater',
        'Accept': 'application/vnd.github+json'})
    return urllib.request.build_opener(HTTPSOnly()).open(request, timeout=30)

# Ask the official release server for an update; retry briefly while internet/DNS becomes ready.
def latest():
    # DHCP may precede DNS/internet readiness. Three bounded attempts, no endless loop.
    for attempt in range(3):
        require_client()
        progress('Checking for updates', f'Attempt {attempt + 1}/3', 'Bridge keeps running')
        try:
            with response(API) as stream:
                return select_release(json.load(stream))
        except (OSError, ValueError) as exc:
            if attempt == 2:
                raise
            log.warning('Release lookup failed: %s', exc)
            time.sleep(3)

# Download in small pieces, report progress, and verify the complete file fingerprint.
def download(url, target, expected, version):
    digest = hashlib.sha256()
    received = 0
    last_update = 0
    progress(f'New version: v{version}', 'Downloading: 0%', 'Bridge keeps running')
    with response(url) as stream, target.open('wb') as output:
        total = int(stream.headers.get('Content-Length', '0'))
        while True:
            block = stream.read(128 * 1024)
            if not block:
                break
            output.write(block)
            digest.update(block)
            received += len(block)
            # Limit progress-file writes to roughly twice a second.
            if time.monotonic() - last_update >= 0.5:
                percent = f'{min(100, received * 100 // total)}%' if total else f'{received // 1024} KiB'
                progress(f'New version: v{version}', f'Downloading: {percent}', 'Bridge keeps running')
                last_update = time.monotonic()
        output.flush()
        os.fsync(output.fileno())
    progress(f'New version: v{version}', 'Verifying SHA-256')
    if digest.hexdigest().lower() != expected.lower():
        raise ValueError('Downloaded archive SHA-256 mismatch')

# Read only the expected program from the compressed archive; reject links and unexpected contents.
def extract(archive, target):
    with tarfile.open(archive, 'r:gz') as bundle:
        matches = [m for m in bundle.getmembers() if m.name == 'qFT8/qFT8']
        if len(matches) != 1 or not matches[0].isfile() or matches[0].size <= 0:
            raise ValueError('Archive does not contain the expected qFT8 executable')
        # Copy this single regular file; never extract archive paths or links.
        with bundle.extractfile(matches[0]) as source, target.open('wb') as output:
            shutil.copyfileobj(source, output)
            output.flush()
            os.fsync(output.fileno())
    target.chmod(0o755)

# Save a readable version-number file and ask Linux to flush its contents to storage.
def save_version(path, version):
    with path.open('w', encoding='ascii') as stream:
        stream.write(version + '\n')
        stream.flush()
        os.fsync(stream.fileno())
    path.chmod(0o644)

# Back up the current executable, install the verified candidate, and restore the backup if startup fails.
def install(candidate, version, staging):
    # Controller USB-recovery restarts use this lock too.
    with (STATE / 'install.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        require_client()
        binary = ROOT / 'qFT8'
        metadata = ROOT / 'VERSION'
        backup = ROOT / 'qFT8.previous'
        old_version = metadata.read_text(encoding='ascii').strip()
        backup_link = staging / 'previous'
        # Same filesystem: keep the old executable intact.
        os.link(binary, backup_link)
        os.replace(backup_link, backup)
        save_version(staging / 'VERSION.previous', old_version)
        os.replace(staging / 'VERSION.previous', ROOT / 'VERSION.previous')
        new_metadata = staging / 'VERSION'
        save_version(new_metadata, version)
        stopping = replaced = False
        try:
            progress(f'Installing v{version}', 'Restarting bridge...', 'Please wait')
            stopping = True
            command('systemctl', 'stop', 'qft8-bridge.service', timeout=30)
            os.replace(candidate, binary)
            replaced = True
            os.replace(new_metadata, metadata)
            command('systemctl', 'start', 'qft8-bridge.service', timeout=30)
            # This is a service/process check, not proof of CAT/audio operation.
            invocation = command('systemctl',
                'show',
                '-p',
                'InvocationID',
                '--value',
                'qft8-bridge.service').stdout.strip()
            for _ in range(5):
                time.sleep(1)
                command('systemctl', 'is-active', '--quiet', 'qft8-bridge.service', timeout=5)
                if command('systemctl',
                    'show',
                    '-p',
                    'InvocationID',
                    '--value',
                    'qft8-bridge.service').stdout.strip() != invocation:
                    raise RuntimeError('New bridge restarted unexpectedly')
        except Exception as exc:
            # Allow rollback to finish even when systemd sends another termination signal.
            signal.signal(signal.SIGTERM, signal.SIG_IGN)
            progress('Update failed', 'Restoring old version')
            if stopping:
                command('systemctl', 'stop', 'qft8-bridge.service', timeout=25, check=False)
            if replaced:
                os.link(backup, staging / 'restore')
                os.replace(staging / 'restore', binary)
                save_version(new_metadata, old_version)
                os.replace(new_metadata, metadata)
            if stopping:
                command('systemctl', 'start', 'qft8-bridge.service', timeout=25)
            raise RolledBack(old_version) from exc
        progress(f'Installed v{version}', 'Bridge is running', done=True)

# Check for a newer version, download and verify it, then install it or report the failure.
def main():
    signal.signal(signal.SIGTERM, cancel)
    signal.signal(signal.SIGINT, cancel)
    try:
        STATE.mkdir(mode=0o755, parents=True, exist_ok=True)
        current = (ROOT / 'VERSION').read_text(encoding='ascii').strip()
        version_key(current)
        version, url, checksum = latest()
        # Do nothing if the installed version is already as new or newer.
        if version_key(version) <= version_key(current):
            progress(f'Installed v{current}', 'Already up to date', done=True)
            return 0
        with tempfile.TemporaryDirectory(prefix='.update-', dir=ROOT) as directory:
            staging = Path(directory)
            archive = staging / 'archive.tar.gz'
            candidate = staging / 'qFT8'
            download(url, archive, checksum, version)
            require_client()
            progress(f'New version: v{version}', 'Preparing installation')
            extract(archive, candidate)
            install(candidate, version, staging)
        return 0
    except RolledBack as exc:
        log.exception('Update failed; previous executable restored')
        progress('Update failed', f'Restored v{exc.version}', 'Bridge restarted', done=True)
        return 1
    except Exception:
        log.exception('Automatic update did not complete')
        progress('Update failed/skipped', 'See updater journal', done=True)
        return 1
if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    raise SystemExit(main())
PY
chmod 755 /usr/local/lib/qft8/qft8_update.py
# On demand only: the controller starts this after entering client WLAN mode.

cat > /etc/systemd/system/qft8-update.service <<'EOF'
[Unit]
Description=qFT8 automatic update on client WLAN
After=NetworkManager.service
[Service]
Type=oneshot
ExecStart=/usr/bin/python3 /usr/local/lib/qft8/qft8_update.py
# Create this temporary folder under /run for progress messages and the update lock.
RuntimeDirectory=qft8-update
# Allow everyone to read/traverse the folder but only its owner to change it.
RuntimeDirectoryMode=0755
# Keep the progress folder after this task exits so the OLED can show its final message.
RuntimeDirectoryPreserve=yes
# Set a maximum startup/update duration so the job cannot wait forever.
TimeoutStartSec=15min
# Allow this much time for a stop request before systemd forcibly terminates the task.
TimeoutStopSec=90
# Send the initial stop signal to the main updater so it can try to restore the old executable.
KillMode=mixed
# Give this task lower CPU priority than ordinary programs.
Nice=10
# Default file permissions: other accounts can read ordinary files but cannot edit them.
UMask=0022
NoNewPrivileges=yes
# Give the service its own view of temporary folders.
PrivateTmp=yes
EOF
# Early boot splash: runs after local filesystems/modules, before normal services.
# It leaves the pixels visible, closes I2C, and exits before the controller starts.

# =============================================================================
# STEP 13: CREATE THE EARLY BOOT DISPLAY
# Show a short message once Linux can use I2C. This cannot display the Pi firmware's earliest boot stage.
# =============================================================================
cat > /usr/local/lib/qft8/oled-boot.py <<'PY'
#!/usr/bin/python3
"""Best-effort SH1106 boot message; never require a display to boot the Pi."""
import logging
import time
from pathlib import Path
logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
log = logging.getLogger('qft8-oled-boot')

# Read the installed version for the yellow OLED heading; show ? if the file cannot be read.
def bridge_heading():
    try:
        with open('/opt/qft8/VERSION', encoding='ascii') as stream:
            version = stream.read(64).strip()
        if not version or not all((part.isdecimal() for part in version.split('.'))):
            raise ValueError('Invalid installed version')
    except (OSError, UnicodeError, ValueError):
        # Keep the display usable if version metadata is missing.
        version = '?'
    return 'qFT8 BRIDGE v' + version

# Wait briefly for I2C, draw the boot message, and leave the pixels visible for the controller.
def main():
    try:
        with open('/etc/qft8/controller.conf', encoding='utf-8') as stream:
            config = dict((line.strip().split('=',
                1) for line in stream if line.strip() and (not line.lstrip().startswith('#'))))
        if config.get('HARDWARE_PROFILE') == 'tft':
            # The controller owns the TFT for the entire running session.
            return
        bus = int(config.get('OLED_I2C_BUS', '1'))
        address = int(config.get('OLED_I2C_ADDRESS', '0x3C'), 0)
        # Device nodes can appear shortly after the modules-load service completes.
        deadline = time.monotonic() + 3.0
        while not Path(f'/dev/i2c-{bus}').exists():
            if time.monotonic() >= deadline:
                log.warning('I2C bus unavailable; skipping boot splash')
                return
            time.sleep(0.1)
        from luma.core.interface.serial import i2c
        from luma.oled.device import sh1106
        from PIL import Image, ImageDraw, ImageFont
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf', 9)
        serial = i2c(port=bus, address=address)
        try:
            device = sh1106(serial, width=128, height=64, rotate=0)
            # Luma normally blanks the display at process exit. Keep this frame
            # until the status controller initializes the screen and replaces it.
            device.persist = True
            device.contrast(int(config.get('OLED_CONTRAST', '96')))
            image = Image.new('1', (128, 64))
            for y, height, text in ((0,
                16,
                bridge_heading()),
                (16,
                12,
                'Booting Raspberry Pi'),
                (28,
                12,
                'Please wait...')):
                band = Image.new('1', (128, height))
                ImageDraw.Draw(band).text((0, 0), text, font=font, fill=1)
                image.paste(band, (0, y))
            device.display(image)
            log.info('Boot splash displayed; handing OLED to status controller')
        finally:
            serial.cleanup()
    except Exception as exc:
        log.warning('Boot splash skipped: %s', exc)
if __name__ == '__main__':
    main()
PY
chmod 755 /usr/local/lib/qft8/oled-boot.py

cat > /etc/systemd/system/qft8-oled-boot.service <<'EOF'
[Unit]
Description=qFT8 early OLED boot message
# Disable normal startup ordering for this early-boot helper; explicit ordering is provided above.
DefaultDependencies=no
After=local-fs.target systemd-modules-load.service
Wants=systemd-modules-load.service
# Finish this startup job before the listed tasks are started.
Before=sysinit.target qft8-controller.service shutdown.target
# Stop this task when the named target is started (here, shutdown).
Conflicts=shutdown.target
[Service]
Type=oneshot
ExecStart=/usr/bin/python3 /usr/local/lib/qft8/oled-boot.py
RemainAfterExit=yes
# Set a maximum startup/update duration so the job cannot wait forever.
TimeoutStartSec=5
# Allow this much time for a stop request before systemd forcibly terminates the task.
TimeoutStopSec=1
NoNewPrivileges=yes
[Install]
WantedBy=sysinit.target
EOF
# Button timing and hardware data for all three display pages.

cat > /usr/local/lib/qft8/qft8_pages.py <<'PY'
"""Button timing and five-second hardware statistics for the three OLED pages."""
from collections import deque
import json
import logging
from pathlib import Path
import queue
import re
import shutil
import subprocess
import threading
import time

# Compact time since the Pi booted, not time since the controller was restarted.
def format_uptime(seconds):
    minutes = max(0, int(float(seconds))) // 60
    days, remaining = divmod(minutes, 1440)
    hours, minutes = divmod(remaining, 60)
    return f'{days}d{hours:02}h' if days else f'{hours:02}h{minutes:02}m'

class IdleBrightness:
    """Track user inactivity; ordinary status refreshes must not reset this timer."""
    def __init__(self, delay, normal, dim, now):
        self.delay, self.normal, self.dim = delay, normal, dim
        self.last_action = now

    def level(self, now):
        return self.dim if self.delay > 0 and now - self.last_action >= self.delay else self.normal

    def touch(self, now):
        was_dimmed = self.delay > 0 and now - self.last_action >= self.delay
        self.last_action = now
        return was_dimmed

class PressGesture:
    """Require an initial release; emit one action per deliberate press."""

    # Prepare the data needed by this object before it is used.
    def __init__(self, long_seconds, short=False):
        self.long_seconds = long_seconds
        self.short = short
        self.armed = False
        self.since = None
        self.fired = False

    # Measure each press and emit either a short-release action or one long-hold action.
    def update(self, pressed, now):
        if not pressed:
            duration = None if self.since is None else round((now - self.since) * 1000, 3)
            result = None
            if not self.fired and duration is not None:
                if duration >= self.long_seconds * 1000:
                    result = 'long'
                elif self.short and 50 < duration <= 1000:
                    result = 'short'
            self.armed = True
            self.since = None
            self.fired = False
            return result
        if not self.armed:
            return None
        if self.since is None:
            self.since = now
        if not self.fired and now - self.since >= self.long_seconds:
            self.fired = True
            return 'long'
        return None

class ButtonMonitor:
    """Sample buttons every 10 ms independently of slow network/display commands."""

    # Prepare the data needed by this object before it is used.
    def __init__(self, wifi, shutdown):
        self.read_wifi, self.read_shutdown = (wifi, shutdown)
        self.events = queue.Queue()
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self.worker, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *args):
        self.stop.set()
        self.thread.join()

    # Read both GPIO inputs every 10 ms and queue the requested actions.
    def worker(self):
        wifi = PressGesture(3.0, short=True)
        shutdown = PressGesture(5.0, short=True)
        while not self.stop.is_set():
            now = time.monotonic()
            try:
                w = wifi.update(self.read_wifi(), now)
                s = shutdown.update(self.read_shutdown(), now)
                if w:
                    self.events.put('page' if w == 'short' else 'wifi')
                if s:
                    self.events.put('wake' if s == 'short' else 'shutdown')
            except Exception:
                logging.exception('Button input failed')
                self.events.put('input-error')
                return
            self.stop.wait(0.01)

    # Return button actions captured since the controller last checked.
    def pending(self):
        result = []
        while True:
            try:
                result.append(self.events.get_nowait())
            except queue.Empty:
                return result

def cpu_counters(text):
    result = {}
    for line in text.splitlines():
        parts = line.split()
        if parts and re.fullmatch('cpu\\d+', parts[0]):
            # Guest time is already part of user/nice; do not count it twice.
            fields = list(map(int, parts[1:9]))
            if len(fields) >= 5:
                result[int(parts[0][3:])] = (sum(fields), fields[3] + fields[4])
    if not result:
        raise ValueError('No CPU counters')
    return result

class CpuAverage:
    """Use counter differences over a rolling 300-second window, per core."""

    # Prepare the data needed by this object before it is used.
    def __init__(self):
        self.samples = deque()

    # Add CPU counters and calculate the per-core rolling utilization percentages.
    def add(self, now, counters):
        self.samples.append((now, counters))
        cutoff = now - 300
        while len(self.samples) > 2 and self.samples[1][0] <= cutoff:
            self.samples.popleft()
        if len(self.samples) < 2:
            return 'CPU%: collecting...'
        first_time, first = self.samples[0]
        # Interpolate the window boundary if it falls between five-second samples.
        if first_time < cutoff:
            next_time, following = self.samples[1]
            fraction = (cutoff - first_time) / (next_time - first_time)
            first = {core: tuple((a + (b - a) * fraction for a,
                b in zip(value,
                following[core]))) for core,
                value in first.items() if core in following}
        values = []
        for core in sorted(counters):
            if core not in first:
                values.append('?')
                continue
            total = counters[core][0] - first[core][0]
            idle = counters[core][1] - first[core][1]
            if total <= 0 or idle < 0:
                values.append('?')
                continue
            percent = min(100, max(0, 100 * (total - idle) / total))
            values.append(f'{percent:.1f}' if percent < 10 else f'{percent:.0f}')
        return 'CPU%: ' + ' '.join(values)

def memory_line(text):
    values = {line.split(':')[0]: int(line.split()[1]) for line in text.splitlines() if ':' in line}
    total, available = (values['MemTotal'], values['MemAvailable'])
    return f'RAM: {max(0, total - available) // 1024}/{total // 1024}MiB'

# Show the measured ARM clock alongside actual firmware limit flags.
# A low frequency on its own is normal power saving, not evidence of throttling.
def cpu_frequency_line(mhz, flags):
    frequency = '?' if mhz is None else f'{mhz:.0f}'
    if flags is None:
        state = 'STATUS?'
    elif flags & 4:
        state = 'THROTTLED!'
    elif flags & 8:
        state = 'TEMP LIMIT!'
    elif flags & 2:
        state = 'CAPPED!'
    elif flags & 0xE0000:
        state = 'PAST LIMIT'
    else:
        state = 'OK'
    return f'CPU: {frequency}MHz {state}'


def system_output(*args):
    return subprocess.run(args, capture_output=True, text=True, check=True, timeout=2).stdout.strip()

class SystemPages:
    """Collect data in a worker, so slow hardware queries do not block buttons."""

    # Prepare the data needed by this object before it is used.
    def __init__(self, interface, home_profile='qft8-maintenance'):
        self.interface = interface
        self.home_profile = home_profile
        self.cpu = CpuAverage()
        self.lock = threading.Lock()
        self.pages = {1: ('CPU%: collecting...',
            'RAM: reading...',
            'Temp: reading...',
            'CPU clock: reading...'),
            2: ('SD: reading...',
            'WLAN: reading...',
            'Last update:',
            'No result recorded')}
        threading.Thread(target=self.worker, daemon=True).start()

    # Return the four cached lines for the selected hardware page.
    def lines(self, page):
        with self.lock:
            return self.pages[page]

    # Read CPU usage, RAM, temperature, CPU clock/throttling, storage, Wi-Fi and update history.
    def collect(self):
        # Each reading fails independently: a missing utility does not hide other data.
        try:
            cpu = self.cpu.add(time.monotonic(), cpu_counters(Path('/proc/stat').read_text()))
        except Exception:
            cpu = 'CPU%: unavailable'
        try:
            memory = memory_line(Path('/proc/meminfo').read_text())
        except Exception:
            memory = 'RAM: unavailable'
        try:
            temp = float(Path('/sys/class/thermal/thermal_zone0/temp').read_text()) / 1000
            temperature = f'Temp: {temp:.1f}°C'
        except Exception:
            temperature = 'Temp: unavailable'
        # Measure the actual ARM clock in Hz, then convert to MHz for the display.
        # Read clock and throttle flags independently so one missing reading does
        # not hide the other. These readings share the five-second refresh cycle.
        try:
            reply = system_output('vcgencmd', 'measure_clock', 'arm')
            match = re.fullmatch(r'frequency\([^)]+\)=(\d+)', reply)
            if match is None or int(match.group(1)) <= 0:
                raise ValueError('Invalid ARM clock reading')
            mhz = int(match.group(1)) / 1000000
        except Exception:
            mhz = None
        try:
            reply = system_output('vcgencmd', 'get_throttled')
            match = re.fullmatch(r'throttled=(0x[0-9a-fA-F]+)', reply)
            if match is None:
                raise ValueError('Invalid throttle status')
            flags = int(match.group(1), 16)
        except Exception:
            flags = None
        clock_status = cpu_frequency_line(mhz, flags)
        try:
            disk = shutil.disk_usage('/')
            # Root filesystem, normally on the SD card; show actual free space.
            storage = f'SD free:{disk.free / 2 ** 30:.1f}/{disk.total / 2 ** 30:.1f}GiB'
        except Exception:
            storage = 'SD: unavailable'
        try:
            mode = system_output('nmcli', '-g', 'GENERAL.CONNECTION', 'device', 'show', self.interface)
            if mode == 'qft8-hotspot':
                wlan = 'WiFi:AP'
            elif mode == self.home_profile:
                # Use NetworkManager's last known signal; do not force a disruptive scan.
                listing = system_output('nmcli',
                    '-t',
                    '-f',
                    'IN-USE,SIGNAL',
                    'device',
                    'wifi',
                    'list',
                    'ifname',
                    self.interface,
                    '--rescan',
                    'no')
                signals = [line.split(':')[1] for line in listing.splitlines() if line.startswith('*:')]
                wlan = f'WiFi:{int(signals[0])}%' if signals else 'WiFi:?'
            else:
                wlan = 'WiFi:off'
        except Exception:
            wlan = 'WiFi:?'
        try:
            uptime = format_uptime(Path('/proc/uptime').read_text().split()[0])
        except Exception:
            uptime = '?'
        # Share one row so both lines of the saved update result remain visible.
        wlan = wlan + ' Up:' + uptime
        try:
            result = json.loads(Path('/var/lib/qft8/last-update.json').read_text())['lines']
            update = tuple(['Last: ' + str(result[0]), str(result[1]) if len(result) > 1 else ''])
        except Exception:
            update = ('Last update:', 'No result recorded')
        with self.lock:
            self.pages = {1: (cpu, memory, temperature, clock_status), 2: (storage, wlan, *update)}

    # Refresh the two hardware-information pages every five seconds.
    def worker(self):
        while True:
            started = time.monotonic()
            self.collect()
            time.sleep(max(0.1, 5 - (time.monotonic() - started)))
PY
chmod 644 /usr/local/lib/qft8/qft8_pages.py

# =============================================================================
# STEP 14: CREATE THE BUTTON AND OLED CONTROLLER
# Watch the buttons, manage Wi-Fi recovery, monitor radio reconnection, and show either normal status or update progress.
# =============================================================================
cat > /usr/local/lib/qft8/controller.py <<'PY'
#!/usr/bin/python3
"""GPIO buttons, NM mode switching, SH1106 status, and radio USB recovery."""
import fcntl, json, logging, os, subprocess, threading, time
import gpiod
from qft8_pages import ButtonMonitor, SystemPages, IdleBrightness
from qft8_hardware import TftDisplay, colour_frame, radio_ports, ups_lines
from qft8_network import needs_hotspot, recovery_enabled
from gpiod.line import Direction, Bias, Value
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
log = logging.getLogger('qft8-controller')

# Read the installed version for the yellow OLED heading; show ? if the file cannot be read.
def bridge_heading():
    try:
        with open('/opt/qft8/VERSION', encoding='ascii') as stream:
            version = stream.read(64).strip()
        if not version or not all((part.isdecimal() for part in version.split('.'))):
            raise ValueError('Invalid installed version')
    except (OSError, UnicodeError, ValueError):
        # Keep the display usable if version metadata is missing.
        version = '?'
    return 'qFT8 BRIDGE v' + version

# Read non-secret hardware and Wi-Fi settings from the file created by this installer.
def read_config():
    with open('/etc/qft8/controller.conf', encoding='utf-8') as stream:
        return dict((line.strip().split('=',
            1) for line in stream if line.strip() and (not line.lstrip().startswith('#'))))
CONFIG = read_config()
CHIP = CONFIG.get('GPIO_CHIP', '/dev/gpiochip0')
AP = 'qft8-hotspot'
CLIENT = CONFIG.get('HOME_PROFILE', 'qft8-maintenance')
IF = CONFIG.get('WIFI_IF', 'wlan0')
BUTTON_WIFI = int(CONFIG.get('BUTTON_WIFI', '17'))
BUTTON_SHUT = int(CONFIG.get('BUTTON_SHUT', '27'))
TFT = CONFIG.get('HARDWARE_PROFILE', 'tft') == 'tft'
WIFI_CONNECT_TIMEOUT = int(CONFIG.get('WIFI_CONNECT_TIMEOUT', '45'))

# Run a system command and return its result to this helper program.
def run(*cmd, timeout=30):
    return subprocess.run(cmd, text=True, capture_output=True, timeout=timeout)

# Ask NetworkManager to change Wi-Fi mode; report an error if it cannot finish.
def nm(*args, timeout=40):
    r = run('nmcli', '--wait', str(timeout), *args, timeout=timeout + 10)
    if r.returncode:
        raise RuntimeError(r.stderr.strip() or r.stdout.strip())
    return r.stdout.strip()

# Find the name of the Wi-Fi profile currently in use.
def active():
    return run('nmcli', '-g', 'GENERAL.CONNECTION', 'device', 'show', IF).stdout.strip()

# Read the IPv4 address assigned to the Wi-Fi interface.
def address():
    return run('nmcli', '-g', 'IP4.ADDRESS', 'device', 'show', IF).stdout.strip()

def network_status():
    """Read connection name and IPv4 addresses in one NetworkManager call."""
    result = run('nmcli', '-g', 'GENERAL.CONNECTION,IP4.ADDRESS', 'device', 'show', IF)
    lines = result.stdout.splitlines() if result.returncode == 0 else []
    return (lines[0], lines[1:]) if lines else ('', [])

# Look for a matching USB device and a serial-port device; this is not an audio or CAT test.
def usb_radio():
    return radio_ports(match=CONFIG.get('RADIO_MATCH', ''))

# Read recent update messages; hide finished messages after 12 seconds and stale ones after 180.
def update_progress():
    try:
        with open('/run/qft8-update/status.json', encoding='utf-8') as stream:
            state = json.load(stream)
        age = time.monotonic() - state['time']
        if 0 <= age < (12 if state.get('done') else 180):
            return state['lines']
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None

# Ask systemd to start an update in the background so the buttons do not wait for the download.
def request_update():
    try:
        result = run('systemctl', '--no-block', 'start', 'qft8-update.service', timeout=5)
        if result.returncode:
            log.warning('Cannot start update check: %s', result.stderr.strip())
        else:
            log.info('Client WLAN connected; automatic update check requested')
    except Exception:
        log.exception('Cannot request update check')

# Restart after a radio reconnect, unless the updater currently holds the installation lock.
def restart_radio_bridge():
    # Do not let USB recovery interrupt executable replacement or rollback.
    os.makedirs('/run/qft8-update', mode=0o755, exist_ok=True)
    with open('/run/qft8-update/install.lock', 'a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return False
        return run('systemctl', 'restart', 'qft8-bridge.service', timeout=20).returncode == 0

# One owner for display writes; other code only queues messages.
class OledStatus:
    """One I2C worker: display failures never block GPIO/network handling."""

    # Prepare the data needed by this object before it is used.
    def __init__(self):
        self.lock = threading.Lock()
        self.wake = threading.Event()
        self.brightness = IdleBrightness(
            int(CONFIG.get('OLED_DIM_AFTER', '0')),
            int(CONFIG.get('OLED_CONTRAST', '96')),
            int(CONFIG.get('OLED_DIM_CONTRAST', '8')), time.monotonic())
        self.frame = (bridge_heading(), ('Starting...', '', '', ''), threading.Event())
        threading.Thread(target=self.worker, name='qft8-oled', daemon=True).start()

    # Restore brightness and tell the caller whether this action woke a dimmed screen.
    def touch(self):
        with self.lock:
            was_dimmed = self.brightness.touch(time.monotonic())
        self.wake.set()
        return was_dimmed

    # Queue the next OLED frame; shutdown messages may wait at most one second for it to appear.
    def show(self, heading, *lines, wait=False):
        painted = threading.Event()
        with self.lock:
            self.frame = (heading, tuple(lines[:4]), painted)
        self.wake.set()
        if wait:
            # A missing screen must not prevent shutdown.
            painted.wait(1.0)

    # Write OLED frames in a separate thread; retry a missing display without stopping button handling.
    def worker(self):
        device = serial = None
        last_frame = None
        last_contrast = None
        retry_at = 0
        battery = ('Battery: unavailable', '')
        next_battery = 0
        while True:
            self.wake.wait(1.0)
            self.wake.clear()
            # Keep UPS telemetry available even if the TFT is disconnected.
            if TFT:
                if time.monotonic() >= next_battery:
                    battery = ups_lines(CONFIG)
                    next_battery = time.monotonic() + 15
                    # Share existing measurements, not I2C access, with the unprivileged web service.
                    try:
                        from pathlib import Path
                        directory = Path('/run/qft8-telemetry')
                        directory.mkdir(mode=0o755, exist_ok=True)
                        temporary = directory / 'battery.tmp'
                        temporary.write_text(json.dumps({'lines': battery, 'monotonic': time.monotonic()}))
                        temporary.chmod(0o644)
                        os.replace(temporary, directory / 'battery.json')
                    except OSError:
                        log.warning('Could not publish battery telemetry', exc_info=True)
            if time.monotonic() < retry_at:
                continue
            with self.lock:
                heading, lines, painted = self.frame
                contrast = self.brightness.level(time.monotonic())
            try:
                if TFT:
                    if device is None:
                        device = serial = TftDisplay(CONFIG)
                        last_frame = last_contrast = None
                    if contrast != last_contrast:
                        device.contrast(contrast)
                        last_contrast = contrast
                    frame = (heading, lines, battery)
                    if contrast and frame != last_frame:
                        device.display(colour_frame(heading, lines, battery))
                        last_frame = frame
                    painted.set()
                    continue
                if device is None:
                    from luma.core.interface.serial import i2c
                    from luma.oled.device import sh1106
                    from PIL import Image, ImageDraw, ImageFont
                    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf', 9)
                    small_font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf', 8)
                    serial = i2c(port=int(CONFIG.get('OLED_I2C_BUS',
                        '1')),
                        address=int(CONFIG.get('OLED_I2C_ADDRESS',
                        '0x3C'),
                        0))
                    device = sh1106(serial, width=128, height=64, rotate=0)
                    last_contrast = None
                    last_frame = None
                    log.info('SH1106 display connected')
                # Adjust only when needed, even if no displayed text has changed.
                if contrast != last_contrast:
                    device.contrast(contrast)
                    last_contrast = contrast
                if (heading, lines) != last_frame:
                    image = Image.new('1', (128, 64))
                    draw = ImageDraw.Draw(image)
                    # Each text band is clipped so no pixels cross the color boundary.
                    for y, height, text in [(0,
                        16,
                        heading)] + [(16 + i * 12,
                        12,
                        line) for i,
                        line in enumerate(lines)]:
                        band = Image.new('1', (128, height))
                        painter = ImageDraw.Draw(band)
                        label = str(text)
                        line_font = font if painter.textlength(label, font=font) <= 128 else small_font
                        while label and painter.textlength(label, font=line_font) > 128:
                            label = label[:-1]
                        painter.text((0, 0), label, font=line_font, fill=1)
                        image.paste(band, (0, y))
                    device.display(image)
                    last_frame = (heading, lines)
                painted.set()
            except Exception as exc:
                log.warning('Display unavailable; retrying in 30s: %s', exc)
                if serial is not None:
                    try:
                        serial.cleanup()
                    except Exception:
                        pass
                device = serial = None
                retry_at = time.monotonic() + 30

# Watch the two buttons, recover Wi-Fi/radio connections, request updates, and refresh OLED status.
def main():
    display = OledStatus()
    pages = SystemPages(IF, CLIENT)
    # Page 1 at startup; brief presses cycle through all three.
    current_page = 0
    with gpiod.request_lines(CHIP,
        consumer='qft8-controller',
        config={BUTTON_WIFI: gpiod.LineSettings(direction=Direction.INPUT,
        bias=Bias.PULL_UP,
        active_low=True),
        BUTTON_SHUT: gpiod.LineSettings(direction=Direction.INPUT,
        bias=Bias.PULL_UP,
        active_low=True)}) as io, ButtonMonitor(lambda: io.get_value(BUTTON_WIFI) == Value.ACTIVE,
        lambda: io.get_value(BUTTON_SHUT) == Value.ACTIVE) as buttons:
        last_update_mode = None
        radio_restart_pending = False
        switching = False
        last_radio = None
        last_poll = 0
        last_status = 0
        last_bridge_check = float("-inf")
        bridge_ok = False
        wifi_mode = ''
        while True:
            now = time.monotonic()
            actions = buttons.pending()
            if 'input-error' in actions:
                raise RuntimeError('Button reader stopped; restarting controller')
            # A shutdown request takes priority over pending page/WLAN actions.
            if 'shutdown' in actions:
                display.touch()
                display.show('SHUTTING DOWN', 'Shutdown requested', 'Wait for Pi to halt', wait=True)
                log.warning('Safe shutdown requested after five-second hold')
                run('systemctl', 'poweroff', timeout=10)
                return
            for action in actions:
                if action == 'wake':
                    display.touch()
                if action == 'page':
                    if display.touch():
                        continue  # First short press restores brightness without changing pages.
                    current_page = (current_page + 1) % 6
                    # Refresh the newly selected page promptly.
                    last_status = 0
            # More than 50 ms through 1000 ms changes a page on release. A three-second
            # hold requests WLAN once. Presses in between have no action.
            if 'wifi' in actions and (not switching) and not recovery_enabled():
                display.touch()
                switching = True
                display.show('WLAN SWITCH', 'Changing network...', 'Please wait')
                try:
                    log.info('Maintenance WLAN requested')
                    if TFT and active() == CLIENT:
                        nm('connection', 'up', 'id', AP, 'ifname', IF, timeout=40)
                        continue
                    nm('connection', 'up', 'id', CLIENT, 'ifname', IF, timeout=WIFI_CONNECT_TIMEOUT)
                    if not address():
                        raise RuntimeError('No IPv4 address from DHCP')
                    log.info('Maintenance connected at %s', address())
                except Exception as e:
                    log.warning('Maintenance failed: %s; restoring AP', e)
                    display.show('WLAN RECOVERY', 'Client failed', 'Restoring access point')
                    try:
                        nm('connection', 'up', 'id', AP, 'ifname', IF, timeout=40)
                    except Exception:
                        log.exception('AP restore failed')
                finally:
                    switching = False
            # Every eight seconds, check radio presence and recover a lost client connection.
            if now - last_poll > 8:
                last_poll = now
                present = usb_radio()
                if last_radio is not None and present != last_radio:
                    log.warning('USB serial candidates changed: %s', present)
                    if present:
                        radio_restart_pending = True
                last_radio = present
                if radio_restart_pending and present:
                    if restart_radio_bridge():
                        radio_restart_pending = False
                if not recovery_enabled() and needs_hotspot(network_status()):
                    # Both a boot-selected client and a manually selected client can fail.
                    # Stay in AP mode after fallback; no background switching to home Wi-Fi.
                    log.warning('No usable WLAN; recovering hotspot')
                    display.show('WLAN RECOVERY', 'Network unavailable', 'Restoring access point')
                    try:
                        nm('connection', 'up', 'id', AP, 'ifname', IF, timeout=40)
                    except Exception:
                        log.exception('AP recovery failed')
            # About once per second, refresh service/network status and the OLED.
            if now - last_status > 1:
                last_status = now
                # Service state needs less frequent polling than OLED update progress.
                if now - last_bridge_check >= 5:
                    last_bridge_check = now
                    bridge_ok = run('systemctl', 'is-active', 'qft8-bridge.service').returncode == 0
                wifi_mode, ip = network_status()
                mode = ('RECOVERY MODE' if recovery_enabled() else 'HOME NETWORK' if wifi_mode == CLIENT and ip
                        else 'PORTABLE HOTSPOT' if wifi_mode == AP and ip else 'LAN' if ip else 'OFFLINE')
                # Remember Wi-Fi transitions; check for updates once per client connection with an IP address.
                if wifi_mode != CLIENT:
                    last_update_mode = wifi_mode
                elif ip and last_update_mode != CLIENT:
                    # One check per connection, including a client connection made outside the button.
                    if not recovery_enabled():
                        try:
                            from pathlib import Path
                            auto=json.loads(Path('/etc/qft8/appliance.json').read_text()).get('auto_update',True)
                        except (OSError,ValueError):auto=True
                        if auto:request_update()
                        last_update_mode = CLIENT
                ip = ip[0].split('/')[0] if ip else 'No IPv4 address'
                radio = 'detected' if last_radio else 'checking' if last_radio is None else 'not detected'
                progress_lines = update_progress()
                # Show update progress in place of ordinary status until the message expires.
                if progress_lines:
                    display.show('qFT8 UPDATE', *progress_lines)
                elif current_page in (1,2):
                    display.show(bridge_heading(), *pages.lines(current_page))
                elif current_page in (3,4,5):
                    from pathlib import Path
                    def load_json(path):
                        try:return json.loads(Path(path).read_text())
                        except (OSError,ValueError):return {}
                    if current_page == 3:
                        h=load_json('/run/qft8-health/status.json')
                        display.show('PORTABLE POWER','Used: '+str(h.get('mah','?'))+' mAh this boot','Warning: '+('LOW BATTERY' if h.get('battery_warning') else 'not indicated'),'Auto shutdown: '+('pending' if h.get('shutdown_pending') else 'not pending'),'See battery below')
                    elif current_page == 4:
                        import datetime
                        clock=load_json('/var/lib/qft8/clock-sync.json')
                        display.show('UTC CLOCK',datetime.datetime.now(datetime.timezone.utc).strftime('%H:%M:%S UTC'),datetime.datetime.now(datetime.timezone.utc).strftime('%d %b %Y'),'Last manual: '+str(clock.get('source','none')),'Verify time in console')
                    else:
                        display.show('CONNECT TO STATION','Mode: '+mode,ip,'Portal: port 8080','Use phone or tablet')
                else:
                    display.show(bridge_heading(),
                        'Bridge: ' + ('running' if bridge_ok else 'STOPPED'),
                        'Radio: ' + radio,
                        'WLAN: ' + mode,
                        ip)
            time.sleep(0.01)
if __name__ == '__main__':
    main()
PY
chmod 755 /usr/local/lib/qft8/controller.py

cat > /etc/systemd/system/qft8-controller.service <<'EOF'
[Unit]
Description=qFT8 display, buttons and network controller
Wants=qft8-network.service
After=NetworkManager.service qft8-network.service
Requires=NetworkManager.service
[Service]
Type=simple
ExecStart=/usr/bin/python3 /usr/local/lib/qft8/controller.py
Restart=always
RestartSec=3
[Install]
WantedBy=multi-user.target
EOF

# =============================================================================
# STEP 15: CREATE THE LOCAL STATUS WEB PAGE
# Serve read-only information on port 8080. The health reply only says the web handler responds, not that every device works.
# =============================================================================
cat > /usr/local/lib/qft8/status.py <<'PY'
#!/usr/bin/python3
"""Local qFT8 dashboard; cache hardware queries independently of HTTP."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from collections import deque
from datetime import datetime, timezone
import json
import logging
import os
import re
import shutil
import socket
import subprocess
import threading
import time
from urllib.parse import urlsplit
from qft8_hardware import radio_ports
from qft8_pages import cpu_counters

log = logging.getLogger('qft8-status')
CONFIG_PATH = Path('/etc/qft8/controller.conf')
BATTERY_PATH = Path('/run/qft8-telemetry/battery.json')
UPDATE_PATH = Path('/var/lib/qft8/last-update.json')
PROGRESS_PATH = Path('/run/qft8-update/status.json')
RECOVERY_PATH = Path('/boot/firmware/qft8-recovery')
SERVICES = {'bridge':'qft8-bridge','controller':'qft8-controller','network':'qft8-network','dashboard':'qft8-status','updater':'qft8-update','health':'qft8-health','maintenance':'qft8-admin'}
INTERVAL = 5
CONSOLE = Path('/usr/local/lib/qft8/console')
MAINTENANCE = Path('/var/lib/qft8/maintenance.json')
BROKER = '/run/qft8-admin/broker.sock'

def read(path, fallback=''):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return fallback

def config():
    return dict(line.split('=', 1) for line in read(CONFIG_PATH).splitlines()
                if '=' in line and not line.lstrip().startswith('#'))

def command(*args):
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=3)
        return result.stdout.strip() if result.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None

def integer(path):
    try:
        return int(read(path))
    except ValueError:
        return None

def cpu_percent(previous, current):
    if previous is None:
        return {}
    values = {}
    for core, (total, idle) in current.items():
        if core not in previous:
            continue
        dt, di = total - previous[core][0], idle - previous[core][1]
        if dt > 0 and 0 <= di <= dt:
            values[str(core)] = round(100 * (dt-di) / dt, 1)
    return values

def memory(text):
    try:
        values = {line.split(':', 1)[0]: int(line.split()[1]) * 1024
                  for line in text.splitlines() if ':' in line}
        total = values['MemTotal']
        return {'total': total, 'used': max(0, total-values['MemAvailable'])}
    except (KeyError, ValueError, IndexError):
        return {}

def json_file(path):
    try:
        value = json.loads(read(path))
        return value if isinstance(value, dict) else {}
    except (ValueError, TypeError):
        return {}

def battery(now):
    value = json_file(BATTERY_PATH)
    timestamp = value.get('monotonic')
    lines = value.get('lines')
    if not isinstance(timestamp, (int,float)) or not 0 <= now-timestamp <= 45 or not isinstance(lines,list) or not lines or not all(isinstance(x,str) for x in lines):
        return {'available':False, 'state':'Telemetry unavailable or stale'}
    match = re.search(r'~(\d+)%\s+([\d.]+)V', lines[0])
    current = re.search(r'(Charging|Discharging|Idle)\s+([+-]?\d+)mA', lines[1] if len(lines)>1 else '')
    if not match or not current:
        return {'available':False, 'state':lines[0][:100]}
    return {'available':True, 'percent':int(match[1]), 'voltage':float(match[2]), 'state':current[1],
            'current_ma':int(current[2]), 'low':' LOW' in lines[0], 'age':round(now-timestamp)}

def service_states():
    output = command('systemctl','show','--property=Id,ActiveState',*[v+'.service' for v in SERVICES.values()])
    states = {}
    for block in (output or '').split('\n\n'):
        fields = dict(x.split('=',1) for x in block.splitlines() if '=' in x)
        states[fields.get('Id')] = fields.get('ActiveState')
    return {k:states.get(v+'.service') or 'unknown' for k,v in SERVICES.items()}

def network(cfg):
    interface = cfg.get('WIFI_IF','wlan0')
    profile = command('nmcli','--escape','no','-g','GENERAL.CONNECTION','device','show',interface)
    addresses = command('nmcli','--escape','no','-g','IP4.ADDRESS','device','show',interface)
    gateway = command('nmcli','--escape','no','-g','IP4.GATEWAY','device','show',interface)
    mode = 'Recovery' if RECOVERY_PATH.exists() else 'Portable hotspot' if profile == 'qft8-hotspot' else 'Home network' if profile == cfg.get('HOME_PROFILE','qft8-maintenance') and addresses else 'Other network' if addresses else 'Offline'
    signal = channel = rate = ssid = None
    if profile and profile != '--':
        ssid = command('nmcli','--escape','no','-g','802-11-wireless.ssid','connection','show','id',profile)
    if mode not in ('Portable hotspot','Offline'):
        listing = command('nmcli','-t','-f','IN-USE,SIGNAL,CHAN,RATE','device','wifi','list','ifname',interface,'--rescan','no')
        for line in (listing or '').splitlines():
            if line.startswith('*:'):
                fields = line.split(':',3)
                if len(fields)==4:
                    try:
                        signal,channel,rate = int(fields[1]),int(fields[2]),fields[3]
                    except ValueError:
                        pass
                break
    return {'mode':mode,'profile':profile if profile!='--' else None,'ssid':ssid,'interface':interface,
            'ipv4':addresses.splitlines() if addresses else [],'gateway':gateway,'signal':signal,'channel':channel,'link_rate':rate,
            'rx_bytes':integer('/sys/class/net/'+interface+'/statistics/rx_bytes'),
            'tx_bytes':integer('/sys/class/net/'+interface+'/statistics/tx_bytes')}

def timestamp(value):
    try:
        return datetime.fromtimestamp(value, timezone.utc).isoformat(timespec='seconds')
    except (TypeError, ValueError, OverflowError, OSError):
        return None

def clock_status(now):
    record=json_file(Path('/var/lib/qft8/clock-sync.json'))
    boot=read('/proc/sys/kernel/random/boot_id')
    stamp=record.get('monotonic')
    same_boot=bool(boot and record.get('boot_id')==boot)
    age=round(now-stamp) if same_boot and isinstance(stamp,(int,float)) and 0<=now-stamp else None
    rtc=Path('/sys/class/rtc/rtc0').exists()
    return {'last':record,'same_boot':same_boot,'age_seconds':age,'rtc_detected':rtc,
            'rtc_name':read('/sys/class/rtc/rtc0/name') if rtc else None}

def health_status(now):
    d=json_file(Path('/run/qft8-health/status.json'))
    stamp=d.get('monotonic')
    return d if isinstance(stamp,(int,float)) and 0<=now-stamp<=45 else {}

def collect(previous, history):
    cfg = config()
    now = time.monotonic()
    try:
        counters = cpu_counters(read('/proc/stat'))
    except (ValueError, IndexError):
        counters = {}
    cores = cpu_percent(previous, counters)
    cpu = round(sum(cores.values())/len(cores),1) if cores else None
    temp = integer('/sys/class/thermal/thermal_zone0/temp')
    temp = round(temp/1000,1) if temp is not None else None
    mem = memory(read('/proc/meminfo'))
    disk = shutil.disk_usage('/')
    services = service_states()
    net = network(cfg)
    b = battery(now)
    rx,tx = net['rx_bytes'],net['tx_bytes']
    traffic = rx+tx if isinstance(rx,int) and isinstance(tx,int) else None
    prev = history[-1] if history else {}
    elapsed = now-prev.get('monotonic',now)
    throughput = round((traffic-prev['traffic'])/elapsed/1024,1) if traffic is not None and isinstance(prev.get('traffic'),int) and traffic>=prev['traffic'] and elapsed>0 else None
    history.append({'time':int(time.time()),'monotonic':now,'cpu':cpu,'temp':temp,
                    'ram':round(100*mem['used']/mem['total'],1) if mem.get('total') else None,
                    'voltage':b.get('voltage'),'current':b.get('current_ma'),'traffic':traffic,'throughput':throughput})
    # Runtime estimate requires at least two minutes of reasonably stable discharge.
    currents=[x['current'] for x in history if isinstance(x.get('current'),int) and now-x['monotonic']<=120]
    if b.get('available') and b.get('state')=='Discharging' and len(currents)>=18 and all(x < -20 for x in currents):
        average=-sum(currents)/len(currents)
        if max(currents)-min(currents) <= average*.5:
            capacity=json_file(Path('/etc/qft8/appliance.json')).get('battery_mah',1000)
            if isinstance(capacity,(int,float)) and 100<=capacity<=20000:
                b['runtime_hours']=round(b['percent']*capacity/100/average,1)
    stations=json_file(Path('/run/qft8-admin/stations.json'))
    stamp=stations.get('time')
    net['stations']=stations.get('count') if isinstance(stamp,(int,float)) and 0<=now-stamp<45 else None
    update = json_file(UPDATE_PATH)
    progress = json_file(PROGRESS_PATH)
    stamp = progress.get('time')
    current_update = progress.get('lines') if isinstance(stamp,(int,float)) and 0<=now-stamp<180 and not progress.get('done') else None
    try:
        uptime = int(float(read('/proc/uptime').split()[0]))
    except (ValueError, IndexError):
        uptime = None
    ports = radio_ports(match=cfg.get('RADIO_MATCH',''))
    identity=' '.join(x[0] for x in ports).casefold()
    model=next((name for pattern,name in [('qmx+','QRP Labs QMX+'),('qmx','QRP Labs QMX family'),('qdx','QRP Labs QDX'),('ic-7300','Icom IC-7300 family'),('de-19','Xiegu DE-19 interface'),('pebble','PebbleHF interface')] if pattern in identity),None)
    os_release = next((x.split('=',1)[1].strip('"') for x in read('/etc/os-release').splitlines() if x.startswith('PRETTY_NAME=')),None)
    freq = integer('/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq')
    data = {'sampled_at':datetime.now(timezone.utc).isoformat(timespec='seconds'),'interval':INTERVAL,
            'hostname':socket.gethostname(),'version':read('/opt/qft8/VERSION') or None,'previous_version':read('/opt/qft8/VERSION.previous') or None,
            'services':services,'network':net,'battery':b,'maintenance':json_file(MAINTENANCE),
            'clock_sync':clock_status(now),'health':health_status(now),'settings':json_file(Path('/etc/qft8/appliance.json')),'appliance_version':read('/usr/local/lib/qft8/APPLIANCE_VERSION') or None,'appliance_job':json_file(Path('/var/lib/qft8/appliance-job.json')),
            'radio':{'detected':bool(ports),'model':model,'ports':[{'name':name,'device':'/dev/'+port} for name,port in ports],
                     'usb':(command('lsusb') or '').splitlines()},
            'system':{'model':read('/proc/device-tree/model').rstrip('\x00') or None,'os':os_release,'kernel':os.uname().release,
                      'uptime':uptime,'cpu':cpu,'cores':cores,'temperature':temp,'frequency_mhz':round(freq/1000) if freq else None,
                      'memory':mem,'disk':{'total':disk.total,'used':disk.used,'free':disk.free},
                      'clock_sync':command('timedatectl','show','-p','NTPSynchronized','--value'),
                      'rtc':cfg.get('RTC_ENABLED','0')=='1','display_timeout':cfg.get('OLED_DIM_AFTER','0')},
            'update':{'last_result':update.get('lines',[]),'last_at':timestamp(update.get('recorded_at')),'progress':current_update},
            'history':list(history)}
    return data,counters

class Sampler:
    def __init__(self):
        self.lock = threading.Lock()
        self.latest = None
        self.history = deque(maxlen=120)
    def loop(self):
        previous = None
        while True:
            start = time.monotonic()
            try:
                data,previous = collect(previous,self.history)
                with self.lock:
                    self.latest = (time.monotonic(), data)
            except Exception:
                log.exception('Telemetry sample failed')
            time.sleep(max(1,INTERVAL-(time.monotonic()-start)))
    def snapshot(self):
        with self.lock:
            if self.latest is None:
                return None
            stamp,data = self.latest
            return dict(data, age_seconds=round(time.monotonic()-stamp,1))

HTML = """<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="light"><title>qFT8 Station Console</title><link rel="stylesheet" href="/style.css"><link rel="stylesheet" href="/theme.css"><link rel="manifest" href="/manifest.json"><link rel="icon" href="/icon.svg"><meta name="theme-color" content="#E67202"><script src="/app.js" defer></script><script src="/ui.js" defer></script></head>
<body><header><div class="wrap mast"><div><h1>qFT8 <span>Pi Bridge</span></h1><p>Portable station dashboard</p></div><div class="headright"><span id="live" class="tag neutral">Connecting</span><span id="stamp">Waiting for telemetry</span></div></div></header>
<main class="wrap"><section class="intro"><div><div class="eyebrow">STATION OVERVIEW</div><h2 id="hostname">qFT8</h2><p id="identity">Raspberry Pi appliance</p></div><div class="clock"><strong id="clock">--:--:--</strong><small>UTC · <span id="sync">Checking time</span></small></div></section>
<div id="notice" role="status" hidden></div>
<section class="cards" aria-label="Station overview">
<article class="card"><div class="label">Bridge service</div><div class="value" id="bridge">—</div><p id="version">qFT8 version —</p></article>
<article class="card"><div class="label">Radio interface</div><div class="value" id="radio">—</div><p id="radio-sub">USB serial candidates</p></article>
<article class="card"><div class="label">Network</div><div class="value small" id="mode">—</div><p id="ip">IPv4 —</p></article>
<article class="card"><div class="label">UPS battery · estimate</div><div class="value" id="battery">—</div><progress id="battery-bar" max="100" value="0" aria-label="Estimated battery charge"></progress><p id="battery-state">Waiting for measurement</p></article>
</section>
<section class="section"><div class="sectionhead"><h2>System performance</h2><span>Rolling 10-minute history · no cloud services</span></div><div class="split">
<article class="card"><div class="label">CPU utilisation</div><div class="metric"><strong id="cpu">—</strong><span id="frequency">—</span></div><canvas id="cpu-chart" width="640" height="160" role="img" aria-label="CPU utilisation history"></canvas><div id="cores" class="cores"></div></article>
<article class="card"><div class="label">CPU temperature</div><div class="metric"><strong id="temp">—</strong><span>Processor sensor</span></div><canvas id="temp-chart" width="640" height="160" role="img" aria-label="CPU temperature history"></canvas><p>Temperature history in degrees Celsius</p></article></div>
<div class="split storage"><article class="card"><div class="label">Memory</div><div class="metric"><strong id="ram">—</strong><span id="ram-detail">—</span></div><progress id="ram-bar" max="100" value="0" aria-label="Memory used"></progress></article><article class="card"><div class="label">SD card / root filesystem</div><div class="metric"><strong id="disk">—</strong><span id="disk-detail">—</span></div><progress id="disk-bar" max="100" value="0" aria-label="Storage used"></progress></article></div></section>
<section class="section"><div class="sectionhead"><h2>Connectivity &amp; power</h2><span>Live station diagnostics</span></div><div class="split"><article class="card"><h3>Wireless network</h3><dl id="network-details"></dl><progress id="signal-bar" max="100" value="0" aria-label="Wi-Fi signal strength"></progress><p>Signal is NetworkManager's cached reading, not a background scan.</p></article><article class="card"><h3>Waveshare UPS HAT (C)</h3><dl id="power-details"></dl><p class="note">Charge percentage is an estimate from battery voltage, not a calibrated fuel gauge. Current sign and state are as reported by the UPS driver.</p></article></div></section>
<section class="section"><div class="sectionhead"><h2>Appliance &amp; software</h2><span>Service health and maintenance</span></div><div class="split"><article class="card"><h3>Service health</h3><div id="services"></div><h3 class="spaced">Last qFT8 update</h3><p id="update-result">—</p><small id="update-at">—</small></article><article class="card"><h3>System information</h3><dl id="system-details"></dl><h3 class="spaced">Radio interfaces</h3><div id="ports"></div><details><summary>USB device inventory</summary><pre id="usb">—</pre></details><p class="note">USB detection is not proof of CAT, PTT or audio operation.</p></article></div></section>
</main><footer><div class="wrap foot"><strong>qFT8 Pi Bridge</strong><span>Local station console · <a href="/api/status">JSON API</a> · <a href="/health">Health</a></span></div></footer></body></html>"""
CSS = """
:root{--orange:#E67202;--blue:#005BB8;--ink:#1f1f1f;--muted:#536373;--bg:#edf2f7;--line:#d5e0eb;--ok:#126333;--warn:#a32b13}*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}header{background:#1f1f1f;color:white;border-bottom:7px solid var(--orange)}.wrap{max-width:1220px;margin:auto;padding:0 26px}.mast{display:flex;justify-content:space-between;align-items:center;gap:18px;padding-top:24px;padding-bottom:24px}.eyebrow{font-size:11px;font-weight:800;letter-spacing:1.5px;text-transform:uppercase;color:var(--muted)}header .eyebrow{color:#ffb46d}h1,h2,h3,p{margin:0}h1{font-size:34px;line-height:1.2;letter-spacing:-1px}h1 span{font-weight:400}header p{color:#d5e0eb;margin-top:5px}.headright,.clock{display:flex;flex-direction:column;align-items:flex-end;gap:5px}.headright #stamp{font-size:12px;color:#d5e0eb}.tag{font-size:12px;font-weight:750;padding:5px 10px;border-radius:20px;background:#e3eaf1;color:#334155;white-space:nowrap}.tag.ok{background:#dbf2e3;color:var(--ok)}.tag.warn{background:#fbe4da;color:var(--warn)}main{padding-top:24px!important;padding-bottom:36px!important}.intro{display:flex;justify-content:space-between;gap:15px;align-items:center;margin:0 0 22px}.intro h2{font-size:30px;letter-spacing:-.7px}.intro p,.sectionhead span{color:var(--muted);font-size:13px}.clock strong{font-size:24px;font-variant-numeric:tabular-nums}.clock small,small{color:var(--muted)}.cards{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}.card{background:white;border:1px solid var(--line);border-radius:12px;padding:19px;min-width:0;box-shadow:0 2px 5px #1f1f1f08}.cards .card{border-top:4px solid var(--orange)}.label{font-size:12px;color:var(--muted);font-weight:750;text-transform:uppercase;letter-spacing:.6px}.value{font-size:27px;font-weight:760;margin:8px 0;line-height:1.15;overflow-wrap:anywhere}.value.small{font-size:23px}.good{color:var(--ok)}.bad{color:var(--warn)}.blue{color:var(--blue)}.card p{font-size:13px;color:var(--muted);margin-top:8px;overflow-wrap:anywhere}.section{margin-top:26px}.sectionhead{display:flex;justify-content:space-between;align-items:baseline;gap:12px;margin-bottom:12px}.sectionhead h2{font-size:21px;letter-spacing:-.35px}.split{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}.storage{margin-top:14px}.metric{display:flex;align-items:baseline;justify-content:space-between;flex-wrap:wrap;gap:6px;margin:8px 0 12px}.metric strong{font-size:29px;font-variant-numeric:tabular-nums;line-height:1.2}.metric span{font-size:12px;color:var(--muted)}canvas{display:block;width:100%;height:120px}.cores{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-top:10px}.core{font-size:11px;color:var(--muted);min-width:0}.core strong{display:block;font-size:14px;color:var(--ink)}progress{width:100%;height:9px;border:0;border-radius:10px;overflow:hidden;background:var(--line);accent-color:var(--orange)}progress::-webkit-progress-bar{background:var(--line)}progress::-webkit-progress-value{background:var(--orange);border-radius:10px}progress::-moz-progress-bar{background:var(--orange)}h3{font-size:16px}.spaced{margin-top:19px}dl{display:grid;grid-template-columns:minmax(110px,1fr) minmax(0,1.5fr);gap:0;margin:12px 0}dt,dd{padding:8px 0;border-bottom:1px solid #edf2f7;margin:0;overflow-wrap:anywhere}dt{color:var(--muted);font-size:13px}dd{text-align:right;font-weight:550;font-size:13px}.service{display:flex;justify-content:space-between;align-items:center;gap:10px;border-bottom:1px solid #edf2f7;padding:7px 0;font-size:14px}.port{padding:8px 0;font-size:13px;overflow-wrap:anywhere}.note{background:#edf2f7;padding:10px;border-radius:6px}details{margin-top:10px;font-size:13px}summary{cursor:pointer;color:var(--blue)}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:12px/1.4 ui-monospace,monospace;background:var(--bg);padding:10px}#notice{margin-bottom:14px;background:#fff1dc;color:#743700;padding:12px;border-left:4px solid var(--orange);border-radius:6px}footer{background:#d5e0eb;border-top:1px solid #c0cdd9;color:#344251;font-size:12px}.foot{display:flex;justify-content:space-between;gap:10px;padding-top:18px;padding-bottom:18px}a{color:var(--blue)}@media(max-width:850px){.cards{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:570px){.wrap{padding-left:14px;padding-right:14px}.mast{align-items:flex-start}.headright #stamp{display:none}h1{font-size:25px}.intro h2{font-size:25px}.clock strong{font-size:19px}.split{grid-template-columns:1fr}.sectionhead{align-items:flex-start;flex-direction:column;gap:0}.card{padding:14px}.value{font-size:21px}.value.small{font-size:18px}.foot{flex-direction:column}.cards{gap:9px}.metric strong{font-size:25px}}
"""
JS = """
'use strict';
const $ = id => document.getElementById(id);
const set = (id,v) => { $(id).textContent = v === null || v === undefined || v === '' ? '—' : String(v); };
const numeric = v => typeof v === 'number' && Number.isFinite(v);
const pct = v => numeric(v) ? v.toFixed(0)+'%' : '—';
const unit = (v,u) => numeric(v) ? v.toFixed(1)+u : '—';
const size = v => numeric(v) ? (v>=1073741824 ? (v/1073741824).toFixed(1)+' GiB' : (v/1048576).toFixed(0)+' MiB') : '—';
const title = s => String(s||'Unknown').replace(/^./,x=>x.toUpperCase());
function color(id,state){ $(id).classList.remove('good','bad','blue'); if(state) $(id).classList.add(state); }
function bar(id,v){ $(id).value=numeric(v)?Math.min(100,Math.max(0,v)):0; }
function rows(id,items){const parent=$(id);parent.replaceChildren();for(const [k,v] of items){const dt=document.createElement('dt'),dd=document.createElement('dd');dt.textContent=k;dd.textContent=v??'—';parent.append(dt,dd);}}
function duration(s){if(!numeric(s))return '—';return Math.floor(s/86400)+'d '+Math.floor(s%86400/3600)+'h '+Math.floor(s%3600/60)+'m';}
function plot(id,history,key,max,stroke,suffix){const c=$(id),ctx=c.getContext('2d'),w=c.width,h=c.height;ctx.clearRect(0,0,w,h);ctx.font='14px system-ui';ctx.fillStyle='#536373';ctx.strokeStyle='#d5e0eb';for(const f of [0,.5,1]){const y=12+(1-f)*(h-34);ctx.beginPath();ctx.moveTo(43,y);ctx.lineTo(w-7,y);ctx.stroke();ctx.fillText(Math.round(f*max)+suffix,1,y+4);}ctx.strokeStyle=stroke;ctx.lineWidth=3;ctx.beginPath();let open=false;const values=history.slice(-120);values.forEach((sample,i)=>{if(!numeric(sample[key])){open=false;return;}const x=43+(w-50)*(120-values.length+i)/119,y=12+(1-Math.min(1,Math.max(0,sample[key]/max)))*(h-34);if(open)ctx.lineTo(x,y);else{ctx.moveTo(x,y);open=true;}});ctx.stroke();ctx.fillStyle='#536373';ctx.fillText('10 min ago',43,h-3);ctx.fillText('Now',w-38,h-3);}
function render(d){
const n=d.network,b=d.battery,s=d.system,services=d.services,r=d.radio,u=d.update;
set('hostname',d.hostname);set('identity',(s.model||'Raspberry Pi')+' · '+(s.os||'Linux'));
set('clock',new Date(d.sampled_at).toISOString().slice(11,19));set('sync',s.clock_sync==='yes'?'NTP synchronised':s.clock_sync==='no'?'NTP not synchronised':'NTP status unknown');
set('bridge',services.bridge==='active'?'Running':title(services.bridge));color('bridge',services.bridge==='active'?'good':'bad');set('version','qFT8 '+(d.version?'v'+d.version:'version unavailable'));
set('radio',r.detected?'Detected':'Not detected');color('radio',r.detected?'good':'bad');set('radio-sub',r.ports.length+' USB serial candidate'+(r.ports.length===1?'':'s'));
set('mode',n.mode);color('mode',n.mode==='Offline'?'bad':'blue');set('ip',n.ipv4.join(', ')||'No IPv4 address');
set('battery',b.available?'~'+pct(b.percent):'Unavailable');color('battery',b.low?'bad':'');bar('battery-bar',b.percent);set('battery-state',b.available?b.state+' · '+b.voltage.toFixed(2)+' V · '+b.current_ma+' mA':b.state);
set('cpu',pct(s.cpu));set('frequency',numeric(s.frequency_mhz)?s.frequency_mhz+' MHz':'Frequency unavailable');set('temp',unit(s.temperature,' °C'));
const tempmax=Math.max(100,...d.history.filter(x=>numeric(x.temp)).map(x=>Math.ceil(x.temp/20)*20));
plot('cpu-chart',d.history,'cpu',100,'#E67202','%');plot('temp-chart',d.history,'temp',tempmax,'#005BB8','°');
const cores=$('cores');cores.replaceChildren();for(const [core,v] of Object.entries(s.cores)){const el=document.createElement('div');el.className='core';const strong=document.createElement('strong');strong.textContent=pct(v);el.append('Core '+core,strong);cores.append(el);}
const ram=s.memory.total?s.memory.used/s.memory.total*100:null,disk=s.disk.total?s.disk.used/s.disk.total*100:null;set('ram',pct(ram));set('ram-detail',size(s.memory.used)+' / '+size(s.memory.total));bar('ram-bar',ram);set('disk',pct(disk));set('disk-detail',size(s.disk.free)+' free of '+size(s.disk.total));bar('disk-bar',disk);
rows('network-details',[['Mode',n.mode],['SSID',n.ssid],['Interface',n.interface],['IPv4',n.ipv4.join(', ')||null],['Gateway',n.gateway],['Signal',numeric(n.signal)?pct(n.signal):null],['Channel',n.channel],['Advertised link rate',n.link_rate],['Received / sent',size(n.rx_bytes)+' / '+size(n.tx_bytes)]]);bar('signal-bar',n.signal);
rows('power-details',[['State',b.state],['Estimated charge',b.available?'~'+pct(b.percent):null],['Battery voltage',b.available?b.voltage.toFixed(2)+' V':null],['Signed current',b.available?b.current_ma+' mA':null],['Low voltage warning',b.available?(b.low?'LOW':'Not indicated'):null],['Sample age',b.available?b.age+' s':null],['Display backlight',s.display_timeout==='0'?'Always on':s.display_timeout+' s timeout']]);
const list=$('services');list.replaceChildren();for(const [key,label] of Object.entries({bridge:'Radio bridge',controller:'Hardware controller',network:'Network boot selector',dashboard:'Web dashboard',updater:'Automatic updater'})){const row=document.createElement('div'),tag=document.createElement('span');row.className='service';const state=services[key];tag.className='tag '+(state==='active'?'ok':state==='inactive'&&key==='updater'?'neutral':'warn');tag.textContent=key==='updater'&&state==='inactive'?'Idle':title(state);row.append(label,tag);list.append(row);}
set('update-result',(u.progress||u.last_result||[]).join(' · ')||'No update recorded');set('update-at',u.last_at?new Date(u.last_at).toLocaleString():'—');
rows('system-details',[['Model',s.model],['Operating system',s.os],['Kernel',s.kernel],['Uptime',duration(s.uptime)],['Clock synchronised',s.clock_sync],['RTC configured',s.rtc?'Yes':'No']]);
const ports=$('ports');ports.replaceChildren();for(const p of r.ports){const el=document.createElement('div');el.className='port';el.textContent=p.name+' · '+p.device;ports.append(el);}if(!r.ports.length)ports.textContent='No matching USB serial device';set('usb',r.usb.join('\\n')||'USB inventory unavailable');
const stale=d.age_seconds>20;const status=$('live');status.textContent=stale?'Stale data':'Live';status.className='tag '+(stale?'warn':'ok');set('stamp','Sample '+new Date(d.sampled_at).toLocaleTimeString()+' · '+d.age_seconds+' s ago');const warnings=[];if(stale)warnings.push('Telemetry is stale.');if(services.bridge!=='active')warnings.push('Bridge service is not running.');if(b.low)warnings.push('Low battery voltage reported.');if(s.clock_sync==='no')warnings.push('NTP is not synchronised; verify UTC before operating.');$('notice').hidden=!warnings.length;set('notice',warnings.join(' '));
}
async function poll(){try{const r=await fetch('/api/status',{cache:'no-store',signal:AbortSignal.timeout(8000)});if(!r.ok)throw Error('Telemetry unavailable');const data=await r.json();render(data);if(window.qft8Extras)window.qft8Extras(data);}catch(e){$('live').textContent='Connection lost';$('live').className='tag warn';$('notice').hidden=false;set('notice','Telemetry unavailable; retrying. Values shown may be out of date.');}finally{setTimeout(poll,5000);}}poll();
"""

class Handler(BaseHTTPRequestHandler):
    def send_data(self, status, mime, data):
        self.send_response(status)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; font-src 'self'; manifest-src 'self'; worker-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError,ConnectionResetError):
            pass
    def do_GET(self):
        path = urlsplit(self.path).path
        if path == '/api/time':
            # Pair wall and monotonic clocks near response creation; no sampler delay.
            mono=time.monotonic_ns()/1e6
            epoch=time.time_ns()/1e6
            self.send_data(200,'application/json',json.dumps({'epoch_ms':epoch,'mono_ms':mono}).encode())
        elif path == '/health':
            self.send_data(200,'text/plain; charset=utf-8',b'OK\n')
        elif path == '/api/status':
            data = self.server.sampler.snapshot()
            self.send_data(200 if data else 503,'application/json; charset=utf-8',json.dumps(data or {'error':'Sampling'}).encode())
        elif path in ('/','/style.css','/app.js'):
            mime,body = {'/':('text/html',HTML),'/style.css':('text/css',CSS),'/app.js':('text/javascript',JS)}[path]
            self.send_data(200,mime+'; charset=utf-8',body.encode())
        elif path in ('/theme.css','/ui.js','/manifest.json','/icon.svg','/sw.js','/signika.woff2'):
            types={'/theme.css':'text/css','/ui.js':'text/javascript','/manifest.json':'application/manifest+json','/icon.svg':'image/svg+xml','/sw.js':'text/javascript','/signika.woff2':'font/woff2'}
            try:
                data=(CONSOLE/path[1:]).read_bytes()
                self.send_data(200,types[path],data)
            except OSError:
                self.send_data(404,'text/plain',b'Not found')
        else:
            self.send_data(404,'text/plain; charset=utf-8',b'Not found\n')
    def do_POST(self):
        if self.path!='/api/action':
            self.send_data(404,'application/json',b'{"error":"Unknown endpoint"}'); return
        origin=self.headers.get('Origin','')
        if origin.lower()!='http://'+self.headers.get('Host','').lower() or self.headers.get('Content-Type')!='application/json':
            self.send_data(403,'application/json',b'{"error":"Invalid request origin"}'); return
        try:
            length=int(self.headers.get('Content-Length','0'))
            if not 0<length<=2048: raise ValueError()
            self.connection.settimeout(5)
            data=json.loads(self.rfile.read(length))
            action=data.get('action')
            if not isinstance(action,str) or len(action)>32: raise ValueError()
            request=json.dumps({'action':action,'timing':data.get('timing') if action=='sync-clock' else None,'settings':data.get('settings') if action=='save-settings' else None}).encode()+b'\n'
            with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as sock:
                sock.settimeout(5); sock.connect(BROKER); sock.sendall(request)
                with sock.makefile('rb') as stream: result=stream.readline(8192)
            self.send_data(200,'application/json',result)
        except (ValueError,AttributeError,OSError):
            self.send_data(400,'application/json',b'{"error":"Invalid request or maintenance broker unavailable"}')
    def log_message(self, format, *args):
        pass

def main():
    logging.basicConfig(level=logging.INFO)
    sampler=Sampler()
    threading.Thread(target=sampler.loop,daemon=True).start()
    server=ThreadingHTTPServer(('0.0.0.0',8080),Handler)
    server.sampler=sampler
    server.serve_forever()

if __name__ == '__main__':
    main()
PY

cat > /etc/systemd/system/qft8-status.service <<'EOF'
[Unit]
Description=qFT8 read-only local status dashboard
After=NetworkManager.service qft8-network.service
[Service]
User=nobody
Group=nogroup
ExecStart=/usr/bin/python3 /usr/local/lib/qft8/status.py
Restart=on-failure
RestartSec=3
NoNewPrivileges=true
# Make system folders read-only for this status-page service.
ProtectSystem=strict
# Prevent this service from accessing users' home folders.
ProtectHome=true
# Give the service its own view of temporary folders.
PrivateTmp=true
[Install]
WantedBy=multi-user.target
EOF
# Limit journal disk usage, no read-only root.
install -d /etc/systemd/journald.conf.d

# =============================================================================
# STEP 16: LIMIT LOG STORAGE
# Bound journal disk and memory usage so logs do not consume unlimited space.
# =============================================================================
cat > /etc/systemd/journald.conf.d/qft8.conf <<'EOF'
# Settings for the system activity/error log.
[Journal]
# Limit persistent journal storage to this size.
SystemMaxUse=64M
# Limit temporary journal storage to this size.
RuntimeMaxUse=16M
EOF

# =============================================================================
# STEP 17: LOAD AND START THE SERVICES
# Apply the log limit, reload service definitions, and start the bridge, buttons/OLED and status page.
# =============================================================================
# Restart the log manager to apply the storage limits.
systemctl restart systemd-journald
# Stop the old display writer before the new boot service can be pulled in.
# Tell systemd to reread the service files this installer just wrote.
systemctl daemon-reload
# Stop the previous OLED writer before starting the configured display services.
systemctl stop qft8-controller.service 2>/dev/null || true
# Enable the early boot message for future boots.
systemctl disable qft8-oled-boot.service 2>/dev/null || true
# Enable services for the next boot. Do not change the active installation network mid-install.
systemctl enable qft8-network.service qft8-bridge.service qft8-controller.service qft8-status.service
bash "$(dirname -- "$0")/console/setup.sh" --defer
# The messages below do not switch Wi-Fi. Profile changes above may already have interrupted a wireless connection.

# =============================================================================
# STEP 18: FINISH AND REBOOT WHEN READY
# These final messages explain how to use the completed installation. This script does not reboot the Pi itself.
# =============================================================================
echo 'Installation complete. Reboot to select home Wi-Fi first, then hotspot if unavailable.'
echo "Status URL after AP start: http://$AP_IP:8080"
if [[ "$RTC_ENABLED" == 1 ]]; then
  echo 'After RTC is initialized and system clock is correct: sudo hwclock --systohc --utc'
fi
if [[ "$HARDWARE_PROFILE" == tft ]]; then
  echo 'TFT ST7789 on SPI; reboot to apply SPI boot configuration.'
else
  echo 'OLED: SH1106 128x64 on I2C; reboot to apply I2C boot configuration.'
fi
echo 'Automatic qFT8 updates: checked on each home WLAN connection; progress shown on the display.'
echo 'Button A: short press = wake/next page; hold 3 seconds = switch network.'
echo 'Shutdown button: hold 5 seconds. Hardware statistics refresh every 5 seconds.'
