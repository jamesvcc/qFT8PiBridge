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

## Waveshare UPS HAT (C)

The DigiPi example enables UPS_PROFILE=waveshare-c for the Pi Hut WAV-19739 (Waveshare UPS HAT C, 1000 mAh single-cell LiPo). Other hardware can use UPS_PROFILE=none, which retains the standard Linux power-supply fallback. The installer enables I2C and installs python3-smbus when the Waveshare profile is selected. The INA219 is read at bus 1, address 0x43; its shunt is 0.1 ohm. No configuration or calibration registers are written. The SPI display and I2C UPS use different pins.

The display shows bus voltage, estimated charge (linear 3.0–4.2 V, clamped to 0–100%, marked ~), signed battery current and charging/discharging/idle. The estimate is not a fuel gauge and is particularly uncertain under charge/load. Negative current indicates discharge per [Waveshare documentation](https://www.waveshare.com/wiki/UPS_HAT_(C)). A LOW warning appears on discharge at or below 3.4 V; this is a provisional warning threshold, not a battery protection or shutdown threshold. If no valid reading is available, the screen reports UPS unavailable. The UPS may require a reboot after I2C is enabled.

Validate the voltage against a meter or the manufacturer's example, and check current sign with the charger connected/disconnected. Use the physical shutdown button before switching off. Automatic low-battery shutdown, runtime estimation and charger/power-source detection are deliberately not enabled before measurements on the actual hardware. The UPS does not guarantee removal of power after Linux halts. The TFT starts with the controller, not the early OLED boot splash.

## Verification
Run `bash -n install.sh install-digipi.sh` and `python3 tests/run.py` on a Linux system with Pillow and DejaVu fonts installed. Then test boot, screen orientation/colours, buttons, backlight, AP/client switching and recovery, time sync, audio/CAT, reconnect and battery shutdown on actual hardware. This is an experimental port, not hardware-validated. Keep the original SD card for rollback.

The upstream README remains applicable to bridge, update, and networking behaviour.
