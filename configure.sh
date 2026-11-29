#!/usr/bin/env bash
# First installation only. Run as normal user, not root.
set -euo pipefail
cd "$(dirname -- "$0")"
[[ $EUID != 0 ]] || { echo 'Run this wizard as your regular SSH user'; exit 1; }
[[ ! -e config.sh ]] || { echo 'config.sh already exists; edit it rather than overwriting credentials'; exit 1; }
profile="$(nmcli --escape no -g GENERAL.CONNECTION device show wlan0)"
[[ -n "$profile" && "$profile" != -- && "$profile" != qft8-hotspot ]] || { echo 'First connect Raspberry Pi OS to your home Wi-Fi'; exit 1; }
read -rp "Hotspot SSID [qFT8]: " ap; ap="${ap:-qFT8}"
read -rsp "Hotspot password (8–63 characters): " pass; echo
read -rsp "qFT8 bridge password (7+ characters): " bridge; echo
[[ ${#pass} -ge 8 && ${#pass} -le 63 && ${#bridge} -ge 7 ]] || { echo 'Password length invalid'; exit 1; }
umask 077
{
printf 'AP_SSID=%q\nAP_PASSWORD=%q\nBRIDGE_NAME=%q\nBRIDGE_PASSWORD=%q\nHOME_PROFILE=%q\n' "$ap" "$pass" "$ap" "$bridge" "$profile"
printf '%s\n' 'AP_IP=192.168.50.1' 'COUNTRY=GB' 'TFT_ROTATION=180' 'TFT_Y_OFFSET=80' 'UPS_PROFILE=waveshare-c' 'RTC_ENABLED=0' 'OLED_DIM_AFTER=0' 'WIFI_CONNECT_TIMEOUT=45'
} > config.sh
unset pass bridge
echo 'Private config.sh created. Review non-secret settings, then run sudo bash install.sh ./config.sh'
