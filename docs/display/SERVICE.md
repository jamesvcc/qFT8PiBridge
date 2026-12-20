# Optional boot display service

The default appliance remains headless. The display is an independent opt-in service, never a prerequisite for the bridge or network recovery. It reads the same status snapshot as the console; it does not open CAT or audio devices. Supported preview geometry starts at 128 x 128.

## First test: virtual display

Install the optional display packages and update the appliance with TX disabled, clients disconnected and SSH retained:

```bash
sudo apt install -y python3-pil fonts-dejavu-core librsvg2-bin
./install.sh
sudo install -m 0644 systemd/qft8-display.service /etc/systemd/system/qft8-display.service
sudo systemctl daemon-reload
sudo systemctl enable --now qft8-display.service
```

The default backend writes `/run/qft8-display/status.png`, visible to local users. It shows the branded splash when the service starts, followed by a live display rotating every eight seconds between overview, radio, network and system health. Missing or stale telemetry and a failed bridge hold overview; recovery hotspot and a known missing network address hold network. The status is descriptive, not a guarantee that the radio or hotspot works.

```bash
systemctl status qft8-display.service --no-pager
ls -l /run/qft8-display/status.png
./install.sh --verify
```

For individual preview pages from the checkout, use `--backend image --once --page system`, or substitute overview, radio or network. Fault and recovery priorities still apply.

## Configuration

Create a root-owned `/etc/qft8-display/display.env` if you want to override defaults. Supported variables: DISPLAY_BACKEND (image, hdmi or st7789), DISPLAY_WIDTH and DISPLAY_HEIGHT (image only), DISPLAY_PAGE (auto, overview, radio, network, system), DISPLAY_INTERVAL (3–60 seconds), DISPLAY_PROFILE (absolute path to an explicit ST7789 profile). Restart only the display service after editing. Use root-owned configuration files readable by the display account where needed; no passwords belong here.

For SPI, first qualify the panel manually using [the ST7789 guide](ST7789.md). Then configure its profile and grant only the required GPIO/SPI device groups via a service drop-in. Do not grant root or radio device access. Native HDMI on a desktop can be tested manually; unattended Lite KMSDRM permissions and VT handling require physical qualification. The default unit is qualified only after the virtual boot test; no physical driver or GPIO profile is automatically selected.

To disable the optional service:

```bash
sudo systemctl disable --now qft8-display.service
```

This does not affect the bridge. The splash starts when the backend is initialised by the service, not at firmware power-on. The service unit is explicitly installed for this development increment; update it deliberately if its definition changes.

## Optional physical buttons

The display controller accepts an independent JSON input profile; see [the example](buttons.example.json). The example is for the two active-low Mini PiTFT buttons on GPIO 23 and 24 on the Zero 2 W's gpiochip0; verify the actual hardware and GPIO chip first. On an ST7789 installation without a configured input profile, the installer offers the two active-low buttons on gpiochip0 lines 23 and 24. Confirm only if the wiring matches. It can enable an existing buttons.json instead. Other wiring requires a verified local profile. Existing input assignments are retained. Copy the profile to `/etc/qft8-display/buttons.json` and add `DISPLAY_INPUT_PROFILE=/etc/qft8-display/buttons.json` to the existing display.env. Restart only the display service. The existing GPIO group permission is sufficient on the reference board.

Short A/B: previous/next page. Hold A for one second: pause/resume rotation. Hold B: backlight sleep if the driver supports it. While asleep any recognised gesture wakes without performing another action. Hold both together: return to overview. Faults and hotspot status override manual page selection and sleep. Configured actions may be reassigned to previous, next, pause, sleep, overview or none.

In Settings → Screen and buttons, check for Buttons ready. This means the GPIO reader opened. Test A and B before leaving home. Enable Override configured button actions, choose Switch hotspot / home Wi-Fi for A hold, B hold or Both held, then apply. Short presses cannot switch networks. Wake a sleeping display first and turn off the alignment grid. Hold the assigned button or pair for one second.

Disable TX and disconnect operating clients first. From home the shortcut starts the hotspot. From the hotspot it tries the previous Wi-Fi profile, otherwise the first suitable saved automatic profile. It does not search every saved network. Switching drops the current Wi-Fi session. Reconnect using the displayed address on port 8080 and choose Keep connection within two minutes. Without confirmation the Pi tries the previous profile, then the recovery hotspot if necessary. If the screen says Check Station, check the bridge, clients, saved networks and pending trials.

 The current ST7789 driver provides on/off backlight control, not variable brightness or PWM. Input failures are logged without requiring the bridge to restart. No input action controls the radio.

The [protected configuration tool](../architecture/SETTINGS.md) can change page selection and rotation interval with a validated local administrator transaction. The Settings console can directly save presentation preferences after the optional service drop-in is installed. No login is required; see the configuration guide for the trust boundary and precedence rules.

## Managed output selection

Install the optional management drop-in after updating: `sudo install -D -m 0644 systemd/qft8-display.service.d/management.conf /etc/systemd/system/qft8-display.service.d/management.conf`, then `sudo systemctl daemon-reload` and `sudo systemctl restart qft8-display.service`. The Settings → Screen and buttons section can select the existing local profile, virtual image or headless output, override ST7789 rotation and existing button actions. No new wiring is selected. A virtual fallback is reported if opening the configured output fails. A saved configuration is not proof of visible output. Native HDMI Lite qualification remains outstanding.

When managed output is enabled, a persisted headless selection is honoured at startup before opening the physical display. The managed runtime reads the persisted hardware preferences directly on boot; removing the management drop-in returns to local configuration. Existing commissioned buttons may remain available in headless mode; no new GPIO lines are selected.

## HDMI dashboard

With the HDMI backend configured, use Automatic or Overview in Display pages. The display service opens the current full-screen pygame output. It needs a working graphics session. The dashboard uses the current status snapshot and redraws on visible changes. Radio sharing controls access to dial and decode data. Network shows the connection details. The monitor controls its own backlight.

![Simulated HDMI output](../manual/panel-hdmi.png)

This is the production renderer with a synthetic station at 1280 × 720. Verify the actual display using the [field sheet](../standards/FIELD-ACCEPTANCE.md).

## Zero 2 W installer preset

On a Zero 2 W with a matching 240 × 240 Adafruit Mini PiTFT, choose **2**. Confirm SPI0 CE0, DC GPIO25 and backlight GPIO22. The installer enables SPI if needed and sets rotation to 180° and the start row to 80. Confirm the two buttons only for active-low GPIO23 and GPIO24. If SPI needs a reboot, reboot and rerun `./install.sh` from the checkout. Other panels need their own wiring profile.

The [profile](mini-pitft-240.json) uses a 4 MHz clock and no GPIO reset. Verify the [pinout](https://learn.adafruit.com/adafruit-mini-pitft-135x240-color-tft-add-on-for-raspberry-pi/pinouts) and [panel geometry](https://learn.adafruit.com/adafruit-mini-pitft-135x240-color-tft-add-on-for-raspberry-pi/python-usage) before confirming. An existing panel.json is preserved. Use option 4 after checking it. Check all four corners with the alignment grid, then test the buttons. The preset has not been physically qualified.

## Experimental V4

See the [screen chapter](../manual/index.html#screens) for installation, settings, pin assignments and rollback. Review the [manufacturer guide](https://www.waveshare.com/wiki/2.13inch_e-Paper_HAT) and [command reference](https://github.com/waveshareteam/e-Paper/blob/master/RaspberryPi_JetsonNano/python/lib/waveshare_epd/epd2in13_V4.py) before bench work. The driver uses the existing SPI and GPIO libraries. No vendor Python package is bundled. Only the 250 × 122 landscape canvas is supported, with an optional half turn. Full updates only. The three-minute minimum and daily maintenance interval apply in normal service. Do not power cycle to force an update.
