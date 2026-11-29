# First-install defaults (optional hostname keeps the existing OS name).
# PI_HOSTNAME=qFT8
PREFERRED_RADIO=Auto
BATTERY_MAH=1000
AUTO_UPDATE=0
# Copy to config.sh and edit locally. Never commit your passwords.
RTC_ENABLED=0
# Reference: zero2-tft-ups. Experimental: zero2-headless, pi4-headless, pi5-headless.
DEVICE_PROFILE=zero2-tft-ups
# Waveshare UPS HAT (C), Pi Hut WAV-19739; set none for other hardware.
UPS_PROFILE=waveshare-c
AP_SSID='qFT8-Bridge'
AP_PASSWORD='CHANGE_ME_hotspot_password'
# Reuse the Raspberry Pi Imager Wi-Fi profile; leave blank to select the active one.
HOME_PROFILE=''
BRIDGE_NAME='qFT8-Bridge'
BRIDGE_PASSWORD='CHANGE_ME_bridge_password'
# 100 for QRP Labs USB radios; confirm for other radios before TX.
TX_VOLUME=100
COUNTRY='GB'
AP_IP='192.168.50.1'
WIFI_IF='wlan0'
# Home Wi-Fi is attempted once at boot; fall back to the hotspot.
WIFI_CONNECT_TIMEOUT=45
# Always-on display by default; set a positive number of seconds to enable timeout.
OLED_DIM_AFTER=0
TFT_ROTATION=180
TFT_Y_OFFSET=80
# Optional substring of /dev/serial/by-id name or tty device.
RADIO_MATCH=''
