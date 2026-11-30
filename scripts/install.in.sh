#!/usr/bin/env bash
# qFT8 Pi Bridge — Raspberry Pi OS Trixie ARM64 installer.
# Created with AI assistance (OpenAI ChatGPT/Codex); see Readme.md.
# Copy config.example.sh to config.sh, edit it, then run:
#   sudo bash install.sh ./config.sh
# The configuration is parsed as literal assignments; no shell evaluation.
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
config_text="$(python3 - "$1" <<'PY'
import os, shlex, stat, sys
from pathlib import Path
p=Path(sys.argv[1])
allowed=set('PI_HOSTNAME PREFERRED_RADIO BATTERY_MAH AUTO_UPDATE DEVICE_PROFILE AP_SSID AP_PASSWORD HOME_PROFILE BRIDGE_NAME BRIDGE_PASSWORD TX_VOLUME COUNTRY AP_IP WIFI_IF WIFI_CONNECT_TIMEOUT UPS_PROFILE RTC_ENABLED TFT_ROTATION TFT_Y_OFFSET OLED_DIM_AFTER RADIO_MATCH OLED_I2C_BUS OLED_I2C_ADDRESS OLED_CONTRAST OLED_DIM_CONTRAST'.split())
try:
    if p.is_symlink() or not p.is_file() or stat.S_IMODE(p.stat().st_mode)&0o077:
        raise ValueError('Private config must be a regular file with mode 0600')
    if p.stat().st_size>32768:
        raise ValueError('Configuration too large')
    seen=set()
    for raw in p.read_text().splitlines():
        row=raw.strip()
        if not row or row.startswith('#'):continue
        key,sep,value=row.partition('=')
        if not sep or key not in allowed or key in seen:
            raise ValueError('Unknown or duplicate configuration key')
        parts=shlex.split(value,comments=True,posix=True)
        if len(parts)>1 or any(ord(c)<32 or ord(c)==127 for c in (parts[0] if parts else '')):
            raise ValueError('Use one literal value per configuration line')
        seen.add(key)
        print(key+'='+(parts[0] if parts else ''))
except (OSError,ValueError,UnicodeError):
    sys.exit('Invalid private configuration: use literal assignments, mode 0600, and documented keys')
PY
)"
while IFS='=' read -r key value; do
    [[ -n "$key" ]] && printf -v "$key" '%s' "$value"
done <<< "$config_text"
unset config_text key value
PI_HOSTNAME=${PI_HOSTNAME:-$(hostname -s)}
PREFERRED_RADIO=${PREFERRED_RADIO:-Auto}
BATTERY_MAH=${BATTERY_MAH:-1000}
AUTO_UPDATE=${AUTO_UPDATE:-0}

#+ Named profiles; the reference stack is the default.
DEVICE_PROFILE=${DEVICE_PROFILE:-zero2-tft-ups}
case "$DEVICE_PROFILE" in
  zero2-tft-ups) HARDWARE_PROFILE=tft; UPS_PROFILE=${UPS_PROFILE:-waveshare-c} ;;
  zero2-headless|pi4-headless|pi5-headless) HARDWARE_PROFILE=headless; UPS_PROFILE=none ;;
  *) echo 'Unknown DEVICE_PROFILE' >&2; exit 1 ;;
esac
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
[[ "$TX_VOLUME" =~ ^([0-9]|[1-9][0-9]|100)$ ]] || fail 'TX_VOLUME must be 0–100'
[[ "$PI_HOSTNAME" =~ ^[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?$ ]] || fail 'Invalid hostname (one DNS label)'
[[ "$AUTO_UPDATE" =~ ^[01]$ && "$BATTERY_MAH" =~ ^[0-9]{1,5}$ ]] || fail 'Invalid appliance preference'
python3 - "$AP_IP" "$AP_SSID" <<'PY'
import ipaddress, sys
ip=ipaddress.IPv4Address(sys.argv[1])
assert any(ip in ipaddress.IPv4Network(n) for n in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')) and int(str(ip).split('.')[-1]) not in (0,255), 'Invalid private hotspot address'
assert 1 <= len(sys.argv[2].encode()) <= 32, 'Invalid SSID length'
PY
PYTHONPATH="$(dirname -- "$0")/console" python3 - "$PREFERRED_RADIO" "$BATTERY_MAH" "$OLED_DIM_AFTER" "$AUTO_UPDATE" <<'PY'
import sys
from settings import validate
validate({'radio':sys.argv[1], 'battery_mah':int(sys.argv[2]), 'display_timeout':int(sys.argv[3]), 'auto_update':sys.argv[4]=='1'})
PY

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
[[ -f /boot/firmware/config.txt && -r /proc/device-tree/model ]] || fail 'Raspberry Pi firmware configuration required'
[[ "$(tr -d '\000' < /proc/device-tree/model)" == Raspberry\ Pi* ]] || fail 'Raspberry Pi hardware required'
command -v nmcli >/dev/null || fail 'NetworkManager is required before installation'
[[ -d /sys/class/net/$WIFI_IF ]] || fail 'Wireless interface not present'
[[ -n "$(nmcli -g IP4.ADDRESS device show "$WIFI_IF")" ]] || fail 'Working IPv4 required'
[[ $(df -Pk / | awk 'NR==2 {print $4}') -ge 1048576 ]] || fail 'At least 1 GiB free storage required'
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
[[ -n "$HOME_PROFILE" ]] || HOME_PROFILE="$(nmcli --escape no -g GENERAL.CONNECTION device show "$WIFI_IF")"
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
apt-get -o APT::Update::Error-Mode=any update
# Install packages without interactive questions. Existing listed packages may also be upgraded.
DEBIAN_FRONTEND=noninteractive apt-get install -y \
    network-manager dnsmasq-base openssh-server avahi-daemon systemd-timesyncd python3 python3-libgpiod python3-luma.oled \
    python3-pil fonts-dejavu-core raspi-utils gpiod i2c-tools \
    curl ca-certificates tar gzip alsa-utils \
    usbutils pipewire pipewire-pulse wireplumber pulseaudio-utils dbus-user-session
if [[ "$HARDWARE_PROFILE" == tft ]]; then
  DEBIAN_FRONTEND=noninteractive apt-get install -y python3-spidev
fi
if [[ "$UPS_PROFILE" == waveshare-c ]]; then
  DEBIAN_FRONTEND=noninteractive apt-get install -y python3-smbus
fi
install -d -m 755 /opt/qft8 /etc/qft8 /usr/local/lib/qft8 /var/lib/qft8
# Shared release resolver used by the installer and WLAN updater.

# =============================================================================
# STEP 4: CREATE THE OFFICIAL RELEASE LOOKUP HELPER
# The Python program below selects the newest stable ARM64 download and its SHA-256 checksum.
# =============================================================================
# @helper qft8_release.py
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
curl --proto '=https' --proto-redir '=https' -fL --retry 3 --connect-timeout 15 --max-time 600 --max-filesize 268435456 "$QFT8_URL" -o "$QFT8_TMP/archive.tar.gz"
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
systemctl enable --now NetworkManager ssh avahi-daemon systemd-timesyncd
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
DEVICE_PROFILE=$DEVICE_PROFILE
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

# @helper qft8_network.py
chmod 644 /usr/local/lib/qft8/qft8_network.py

# @unit qft8-network.service

# @helper qft8_hardware.py
chmod 644 /usr/local/lib/qft8/qft8_hardware.py

# =============================================================================
# STEP 12: CREATE THE AUTOMATIC UPDATER
# On client Wi-Fi, check for a newer version, display progress, verify the download and restart the bridge. Keep a previous executable for rollback.
# =============================================================================
# @helper qft8_update.py
chmod 755 /usr/local/lib/qft8/qft8_update.py
# On demand only: the controller starts this after entering client WLAN mode.

# @unit qft8-update.service
# Early boot splash: runs after local filesystems/modules, before normal services.
# It leaves the pixels visible, closes I2C, and exits before the controller starts.

# =============================================================================
# STEP 13: CREATE THE EARLY BOOT DISPLAY
# Show a short message once Linux can use I2C. This cannot display the Pi firmware's earliest boot stage.
# =============================================================================
# @helper oled-boot.py
chmod 755 /usr/local/lib/qft8/oled-boot.py

# @unit qft8-oled-boot.service
# Button timing and hardware data for all three display pages.

# @helper qft8_pages.py
chmod 644 /usr/local/lib/qft8/qft8_pages.py

# =============================================================================
# STEP 14: CREATE THE BUTTON AND OLED CONTROLLER
# Watch the buttons, manage Wi-Fi recovery, monitor radio reconnection, and show either normal status or update progress.
# =============================================================================
# @helper controller.py
chmod 755 /usr/local/lib/qft8/controller.py

# @unit qft8-controller.service

# =============================================================================
# STEP 15: CREATE THE LOCAL STATUS WEB PAGE
# Serve read-only information on port 8080. The health reply only says the web handler responds, not that every device works.
# =============================================================================
# @helper status.py

# @unit qft8-status.service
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
# Initial non-secret preferences. Never enable protective controls before commissioning.
if [[ ! -e /etc/qft8/appliance.json ]]; then
  PYTHONPATH=/usr/local/lib/qft8/console python3 - "$PREFERRED_RADIO" "$BATTERY_MAH" "$OLED_DIM_AFTER" "$AUTO_UPDATE" <<'PY'
import sys
from settings import save
save({'radio':sys.argv[1], 'battery_mah':int(sys.argv[2]), 'display_timeout':int(sys.argv[3]), 'auto_update':sys.argv[4]=='1'})
PY
fi
# Apply hostname only after provisioning; existing NetworkManager credentials are untouched.
if [[ "$(hostname -s)" != "$PI_HOSTNAME" ]]; then
  old_hostname="$(hostname -s)"
  hostnamectl set-hostname "$PI_HOSTNAME"
  python3 - "$old_hostname" "$PI_HOSTNAME" <<'PY'
from pathlib import Path
import os, sys, tempfile
p=Path('/etc/hosts')
lines=p.read_text().splitlines(keepends=True)
for index,line in enumerate(lines):
    body,sep,comment=line.partition('#')
    fields=body.split()
    if fields and fields[0]=='127.0.1.1' and sys.argv[1] in fields[1:]:
        fields=[sys.argv[2] if x==sys.argv[1] else x for x in fields]
        lines[index]='\t'.join(fields)+(' #'+comment.rstrip('\n') if sep else '')+'\n'
with tempfile.NamedTemporaryFile(mode='w',dir=p.parent,delete=False) as f:
    f.writelines(lines); tmp=Path(f.name)
tmp.chmod(p.stat().st_mode & 0o777); os.replace(tmp,p)
PY
fi
# The messages below do not switch Wi-Fi. Profile changes above may already have interrupted a wireless connection.

# =============================================================================
# STEP 18: FINISH AND REBOOT WHEN READY
# These final messages explain how to use the completed installation. This script does not reboot the Pi itself.
# =============================================================================
echo 'Installation complete. Reboot to select home Wi-Fi first, then hotspot if unavailable.'
echo "Home portal: http://$PI_HOSTNAME.local:8080/"
echo "Offline manual: http://$PI_HOSTNAME.local:8080/manual/"
echo "Status URL after AP start: http://$AP_IP:8080"
if [[ "$RTC_ENABLED" == 1 ]]; then
  echo 'After RTC is initialized and system clock is correct: sudo hwclock --systohc --utc'
fi
if [[ "$HARDWARE_PROFILE" == tft ]]; then
  echo 'TFT ST7789 on SPI; reboot to apply SPI boot configuration.'
else
  echo 'Headless profile: use the web portal; no physical display or buttons.'
fi
echo "Automatic upstream qFT8 updates on home WLAN: $AUTO_UPDATE"
echo 'Button A: short press = wake/next page; hold 3 seconds = switch network.'
echo 'Shutdown button: hold 5 seconds. Hardware statistics refresh every 5 seconds.'
