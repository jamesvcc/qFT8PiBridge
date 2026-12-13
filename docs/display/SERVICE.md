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
