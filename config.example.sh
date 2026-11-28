# Copy to config.sh and edit locally. Never commit your passwords.
RTC_ENABLED=0
# Waveshare UPS HAT (C), Pi Hut WAV-19739; set none for other hardware.
UPS_PROFILE=waveshare-c
AP_SSID='qFT8-Bridge'
AP_PASSWORD='CHANGE_ME_hotspot_password'
CLIENT_SSID='CHANGE_ME_router_name'
CLIENT_PASSWORD='CHANGE_ME_router_password'
BRIDGE_NAME='qFT8-Bridge'
BRIDGE_PASSWORD='CHANGE_ME_bridge_password'
# 100 for QRP Labs USB radios; confirm for other radios before TX.
TX_VOLUME=100
COUNTRY='GB'
AP_IP='192.168.50.1'
WIFI_IF='wlan0'
# Home Wi-Fi is attempted once at boot; fall back to the hotspot.
WIFI_CONNECT_TIMEOUT=45
# Backlight off after 60 seconds; 0 disables idle timeout.
OLED_DIM_AFTER=60
TFT_ROTATION=180
TFT_Y_OFFSET=80
# Optional substring of /dev/serial/by-id name or tty device.
RADIO_MATCH=''
