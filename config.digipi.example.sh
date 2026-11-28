# Copy to config.sh and edit locally. Never commit your passwords.
HARDWARE_PROFILE=digipi
RTC_ENABLED=0
# Waveshare UPS HAT (C), Pi Hut WAV-19739; set none for other hardware.
UPS_PROFILE=waveshare-c
AP_SSID='qFT8-DigiPi'
AP_PASSWORD='CHANGE_ME_hotspot_password'
CLIENT_SSID='CHANGE_ME_router_name'
CLIENT_PASSWORD='CHANGE_ME_router_password'
BRIDGE_NAME='DigiPi-Bridge'
BRIDGE_PASSWORD='CHANGE_ME_bridge_password'
# 100 for QRP Labs USB radios; confirm for other radios before TX.
TX_VOLUME=100
COUNTRY='GB'
AP_IP='192.168.50.1'
WIFI_IF='wlan0'
OLED_DIM_AFTER=60
TFT_ROTATION=180
TFT_Y_OFFSET=80
# Optional substring of /dev/serial/by-id name or tty device.
RADIO_MATCH=''
