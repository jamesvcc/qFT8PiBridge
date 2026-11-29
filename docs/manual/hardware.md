# Hardware and assembly

The reference design combines a Raspberry Pi Zero 2 W, Adafruit Mini PiTFT 1.3-inch colour display and Waveshare UPS HAT (C). This is the intended hardware configuration, not a claim of completed qualification.

## Bill of materials

| Item | Reference specification | Function |
|---|---|---|
| Raspberry Pi | Zero 2 W or Zero 2 WH, 40-pin GPIO header | Runs Raspberry Pi OS and qFT8 bridge |
| TFT | Adafruit Mini PiTFT 1.3-inch, ST7789, 240 × 240 | Status display and two buttons |
| UPS | Waveshare UPS HAT (C), nominal 1,000 mAh cell | Portable Pi power and INA219 telemetry |
| microSD | Quality high-endurance card, 16 GB or larger recommended | OS, application and persistent state |
| Power supply | Suitable for the Pi and UPS, per manufacturers' ratings | Installation, charging and bench operation |
| Radio cable | Data-capable USB OTG adapter/cable; interface appropriate to radio | CAT and audio connection |
| Mechanical parts | Suitable M2.5 standoffs, screws and insulation | Support and safe clearance |
| Optional RTC | 3.3 V-compatible DS3231 at I²C address 0x68 | Retain clock across complete power loss |

The UPS powers the Pi stack, not the transceiver. Size and connect the radio power supply separately. Check manufacturer documentation for the exact product revision, battery connector polarity and permissible charging arrangements. Do not assume that all similarly named UPS boards are compatible.

## GPIO allocation

![Reference GPIO allocation for the TFT, buttons and I2C peripherals.](../assets/gpio.svg)

The following are **BCM GPIO numbers**, with corresponding physical pins on the standard 40-pin header:

| Function | BCM GPIO | Physical pin |
|---|---:|---:|
| SPI0 MOSI | 10 | 19 |
| SPI0 SCLK | 11 | 23 |
| SPI0 CE0 | 8 | 24 |
| TFT data/command | 25 | 22 |
| TFT backlight | 22 | 15 |
| Button A | 23 | 16 |
| Button B | 24 | 18 |
| I²C SDA | 2 | 3 |
| I²C SCL | 3 | 5 |

The reference ST7789 is software-reset; GPIO24 is a button, not a reset output. The UPS driver reads INA219 bus and shunt registers at address `0x43` on I²C bus 1. The optional DS3231 uses `0x68`. These are distinct addresses on the same bus. The diagram is a signal allocation, **not** an electrical wiring or mechanical stacking instruction. Consult each board's pinout for its supply and ground requirements.

## Assemble safely

1. Shut down and isolate external power and the battery before handling GPIO boards.
2. Inspect the Pi header and the mating connector orientation. Confirm clearance and the length of the pass-through pins before stacking.
3. Use suitable insulating spacers and fixings; ensure metal screws cannot contact battery terminals or conductive pads.
4. Check that the battery cannot be crushed, punctured, exposed to solder joints or trapped against hot components.
5. Connect the display and UPS in accordance with their respective manufacturer instructions. Check the USB data connector, charging port, power switch and button access.
6. Power up on the bench and verify the display, button actions and UPS telemetry before fitting an enclosure.

!!! danger "Lithium battery safety"
    Never short, puncture or compress a cell. Use the battery and charging arrangement specified by the UPS manufacturer. A software shutdown is not a hardware battery protection circuit; the UPS and battery must provide their own appropriate protection.

## Hardware profiles

| `DEVICE_PROFILE` | Display/buttons | UPS | Status |
|---|---|---|---|
| `zero2-tft-ups` | Reference TFT and A/B buttons | Waveshare C by default; `none` accepted | Reference configuration; commissioning required |
| `zero2-headless` | None | None | Experimental |
| `pi4-headless` | None | None | Experimental |
| `pi5-headless` | None | None | Experimental |

All profiles require ARM64 Trixie and a supported network interface. Headless builds use the management portal and SSH. The profile is chosen at installation; an ordinary software update preserves the installed configuration. An installed hardware change needs a controlled local migration.

## Optional real-time clock

A hardware RTC is optional. Browser synchronisation and Internet NTP operate without it. If fitting a DS3231, use a board compatible with 3.3 V logic and a suitable backup cell specified by its manufacturer. Check header clearance and shared-bus compatibility with the UPS. Configure `RTC_ENABLED=1` at installation to add the Linux `i2c-rtc,ds3231` device-tree overlay.

After reboot, check Linux has detected it:

```bash
ls /sys/class/rtc
cat /sys/class/rtc/rtc0/name
sudo hwclock --show --utc
```

Only after independently establishing correct system UTC may you initialise a detected RTC:

```bash
sudo hwclock --systohc --utc
```

The portal reports RTC detection and configuration; its manual clock-transfer action does not explicitly write the hardware clock. RTC operation and boot-time retention need commissioning.

## Enclosure

The repository contains an [adjustable OpenSCAD base and lid](https://github.com/jamesvcc/qFT8PiBridge/blob/main/hardware/enclosure/qft8-case.scad). It is a mechanical concept, not a validated print-ready fit. Measure the actual stack, connector heights, TFT window, buttons, mounting centres, cell clearance and USB strain relief. Adapt the parameters and openings, then print a small fit-test before a full enclosure. Do not block the UPS switch or ventilation.

See [Build and commissioning](../BUILD.md) for acceptance tests.
