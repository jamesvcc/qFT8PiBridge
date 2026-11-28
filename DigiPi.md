# DigiPi support (experimental)

This branch adds an opt-in profile for the Pi Zero 2 W and Adafruit Mini PiTFT 1.3-inch 240×240 ST7789 (SPI0 CE0, DC GPIO25, backlight GPIO22, active-low buttons GPIO23/24). The original OLED profile remains the default. Do not use this profile on another display without confirming its wiring. No GPIO reset is asserted: GPIO24 is a button. See [Adafruit pinouts](https://learn.adafruit.com/adafruit-mini-pitft-135x240-color-tft-add-on-for-raspberry-pi/pinouts).

## Install on a separate SD card
Use Raspberry Pi OS Lite **64-bit Trixie**, not an existing DigiPi OS installation. Enable SSH or use a local console. Upstream changes NetworkManager Wi-Fi profiles, enables SSH and downloads the official stable qFT8 ARM64 bridge; use trusted Wi-Fi and unique passwords. Wi-Fi may disconnect during setup. Do not enable a kernel TFT framebuffer overlay; the profile uses userspace SPI.

```sh
git clone -b digipi-support https://github.com/jamesvcc/qFT8PiBridge.git
cd qFT8PiBridge
cp config.digipi.example.sh config.sh
chmod 600 config.sh
nano config.sh
sudo bash install-digipi.sh ./config.sh
sudo reboot
```

Configure the router and hotspot credentials and the bridge password. Defaults are GB regulatory region, 100 TX volume (intended for QRP Labs radios), 60 seconds backlight timeout and no DS3231 overlay. Check transmit audio for each radio; 100 is not appropriate for all radios. Confirm RF output with a dummy load before operating. An RTC may be enabled with RTC_ENABLED=1 if the DS3231 is fitted. Without RTC, verify time sync before FT8, especially offline. An already configured RTC overlay is not removed by this installer.

## Operation
A short press wakes the backlight or cycles the three status pages. A 3-second hold toggles client WLAN/hotspot on the DigiPi profile. B short press wakes the display; hold 5 seconds for safe shutdown. The backlight switches fully off when idle because the board exposes a digital backlight control. If orientation is wrong, change TFT_ROTATION (0/90/180/270) in the private config and rerun.

USB serial candidate detection supports ttyACM and ttyUSB, including stable by-id names. RADIO_MATCH optionally limits detection to a case-insensitive substring of a device name or by-id name. It is **not** verification of audio, CAT, or the actual radio selected in qFT8. A connected USB serial candidate change requests a bridge restart under the existing update lock. Test QMX+, QMX, QDX, IC-7300 Mk II and G90/DE-19 separately; PebbleHF depends on its interface. Official stable qFT8 automatic updates on client WLAN remain upstream behaviour.

Battery percentage/status is shown only when Linux exposes valid capacity via /sys/class/power_supply. Many Pi UPS boards need a vendor-specific driver; no I2C probing, battery writes, or automatic low-voltage shutdown is enabled. Keep the existing battery hardware and verify the UPS shutdown behaviour separately. The TFT starts with the controller, not the early OLED boot splash.

## Verification
Run `bash -n install.sh install-digipi.sh` and `python3 tests/run.py` on a Linux system with Pillow and DejaVu fonts installed. Then test boot, screen orientation/colours, buttons, backlight, AP/client switching and recovery, time sync, audio/CAT, reconnect and battery shutdown on actual hardware. This is an experimental port, not hardware-validated. Keep the original SD card for rollback.

The upstream README remains applicable to bridge, update, and networking behaviour.
