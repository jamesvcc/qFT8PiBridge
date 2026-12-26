<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/brand/qft8pibridge-dark.svg">
  <img src="assets/brand/qft8pibridge-light.svg" alt="qFT8PiBridge by James Currie-Cathey (G5JCC)" width="760">
</picture>

[![Repository checks](https://github.com/jamesvcc/qFT8PiBridge/actions/workflows/ci.yml/badge.svg?branch=beta)](https://github.com/jamesvcc/qFT8PiBridge/actions/workflows/ci.yml)
[![Beta manual checks](https://github.com/jamesvcc/qFT8PiBridge/actions/workflows/manual.yml/badge.svg?branch=beta)](https://github.com/jamesvcc/qFT8PiBridge/actions/workflows/manual.yml)

**Keep your radio beside the antenna and operate from your phone, tablet or computer.** qFT8PiBridge runs the [qFT8](https://github.com/lquesada/qFT8) bridge on a Raspberry Pi. Your qFT8 client decodes FT8 and controls transmission. A browser shows the station and lets you manage the Pi.

[Stable manual](https://jamesvcc.github.io/qFT8PiBridge/) · [Releases](https://github.com/jamesvcc/qFT8PiBridge/releases) · [Known issues](docs/KNOWN_ISSUES.md) · [Get help](SUPPORT.md)

![Overview with simulated receiver audio, FT8 timing, decodes and transmit state](docs/manual/view-02.png)

*Example readings from the console. A client that shares only the bridge connection supplies less detail.*

## Release-candidate preparation · 1.1.0-rc.1

**Autonomous UPS.** Select Geekworm X306 V1.3 on Zero 2 W in Settings → UPS hardware and battery; optionally record nominal capacity. No battery sensor, gauge, estimate or automatic power control is provided. Check the physical LEDs and independent Pi firmware readings. See the [installation, limitations and physical test plan](docs/power/X306-V1.3.md).

**Radio instrumentation.** Read-only RF power and SWR from verified shared qFT8 status when available, with explicitly labelled retained TX samples. Radio supply readings are not exposed by the reviewed API. See the [capability register and field tests](docs/architecture/RADIO_TELEMETRY.md).

**Bridge Configuration.** Dedicated 3.50/3.51 supports [radio filters, SDR receivers, network and status options](docs/architecture/BRIDGE_OPTIONS.md). Anyone on the HTTP console can reveal the bridge password and change encryption or access scope. Use only an isolated network. Reset extended options and apply before changing bridge version. Hardware qualification remains open.

**Beta maintenance.** An update can interrupt one client sharing safe receive or idle status. Disable automatic TX and physically inhibit RF before confirming. Check the bridge again before removing inhibition. See [maintenance and recovery](docs/UPDATES.md).

**Installation.** During long package operations the installer reports elapsed time every 20 seconds. Watch `sudo tail -f /var/log/qft8-install/details.log` in a second SSH session. The V4 driver waits five seconds on a fresh start before attempting a write. Radio Face stays visible with a radio, a qFT8 client or both. Standby means neither is detected. Edit numbered areas in Settings → Display · Radio Face. Find the panel test and support bundle in Station → Support.

**Connection checks.** The owner reports Bridge 3.51 fixes the Pi 5 client connectivity problem. A full hardware matrix remains unqualified.

**Field test only.** This Beta uses upstream qFT8 3.49 or later's dedicated bridge JAR and Debian OpenJDK 21 Headless. Extended options target dedicated 3.50 and 3.51; 3.51 is the reviewed current upstream. SDR serial selection requires 3.51. Use a spare card or a restorable image; physical Pi, radio, audio and migration checks remain outstanding. Main remains the Current Release. Upgrade qFT8PiBridge to this Beta before migrating qFT8: beta.2 could refuse an idle station when the information API temporarily throttled requests. If the console cannot upgrade, use the local Beta installation instructions below; never bypass the safety checks.

Existing Beta installations: update the appliance first, reload Update, then check qFT8 and confirm the Dedicated bridge offer. This can migrate a full installation at the same version number. A local Beta install migrates directly. The first migration may install the Java system package; keep power and Internet connected.

**Release candidate preparation — field test only.** The Beta.11 functionality is the frozen scope. The production acceptance gates, physical qualification and independent review are outstanding. No release or Main promotion is authorised. See the [release assessment](docs/standards/READINESS-1.1.md).

## What you need

- A Raspberry Pi Zero 2 W or a more capable target board, Raspberry Pi OS Lite (Trixie, 64-bit), a reliable supply and a spare microSD card. See [qualification requirements](docs/standards/FIELD-ACCEPTANCE.md).
- A private network, SSH access and Internet access for installation. A desktop, local display and UPS are optional.
- For operation, a compatible radio, its data and audio interface and a qFT8 client. You can install with the radio unplugged.

> [!WARNING]
> Anyone who can reach the HTTP console can use enabled controls, including changing passwords and shutting down the Pi. Terminal requires a Linux login but sends it over unencrypted HTTP. Use an isolated network. Never forward the ports. [Security guidance](SECURITY.md)

## Installation

These commands install the beta on a new card. Keep a working card. For the current release use the [main installation guide](https://github.com/jamesvcc/qFT8PiBridge/tree/main#installation).

For a new card, clone the repository using the commands below. For an installed station, follow [Update and recovery](docs/UPDATES.md).

Read the [headless installation checks](docs/INSTALLATION.md). Leave the radio disconnected. Sign in to the Pi over SSH as your normal user.

```sh
sudo apt update &&
sudo apt install -y git &&
git clone https://github.com/jamesvcc/qFT8PiBridge.git &&
cd qFT8PiBridge &&
git switch beta &&
./install.sh --check &&
./install.sh &&
./install.sh --verify &&
hostname -I
```

Choose different passwords for the bridge and hotspot. Wait for verification to pass. Open `http://<Pi-address>:8080` using the Pi’s LAN address. If verification fails, keep the radio disconnected and follow [recovery](docs/UPDATES.md#recovery).

On a Zero 2 W with a matching 240 × 240 Adafruit Mini PiTFT, choose **2**. Confirm SPI0 CE0, DC GPIO25 and backlight GPIO22. The installer enables SPI if needed and sets rotation to 180° and the start row to 80. Confirm the two buttons only for active-low GPIO23 and GPIO24. If SPI needs a reboot, reboot and rerun `./install.sh` from the checkout. Other panels need their own wiring profile.

## Switch between main and beta for testing

Use SSH on a backed-up test Pi with a clean full clone from the official HTTPS repository. Keep power connected, physically inhibit TX and disconnect all clients. The installer restarts services and can also update qFT8. Stop on any error or if the final Verified message is missing. Preserve local changes. Never merge unrelated RC histories.

### Main → beta

Version 1.0.0 shows Stable, Beta and Development. Its Beta checks published tags. Use this block to install the two-choice console.

```sh
cd ~/qFT8PiBridge &&
test "$(git remote get-url origin)" = https://github.com/jamesvcc/qFT8PiBridge.git &&
test -z "$(git status --porcelain)" &&
git fetch origin &&
git switch beta &&
git merge --ff-only origin/beta &&
test "$(git rev-parse HEAD)" = "$(git rev-parse origin/beta)" &&
./install.sh --check &&
./install.sh &&
./install.sh --verify &&
test "$(cat /opt/qft8-appliance/current/REVISION)" = "$(git rev-parse HEAD)" &&
echo "Verified beta"
```

Reload the console. In **Update**, select **Beta Release** and choose **Save channel** to keep checking beta. The installed build and saved update preference are independent.

### Beta → main

This deliberately returns to the current release. The commands change only your Pi and never push to GitHub. Main 1.0.0 cannot manage the dedicated package. **While still on Beta, restore the full qFT8 distribution first** with the following command, then verify. The installer preserves commissioned settings and does not remove Java. Do not use the qFT8 update button again before switching to Main.

```sh
cd ~/qFT8PiBridge &&
git status -sb &&
./install.sh --full-bridge &&
./install.sh --verify
```

Confirm that Update lists **Full distribution**. Stop on any failure. Before returning across a display or UPS preference schema boundary, use a matching pre-upgrade card or restore the matching original preference backup with the services stopped and the correct physical equipment fitted. Newer layouts and autonomous UPS records are not readable by earlier releases. Do not discard them; keep a separate copy for retry. See [recovery](docs/UPDATES.md#recovery). Then:

```sh
cd ~/qFT8PiBridge &&
test "$(git remote get-url origin)" = https://github.com/jamesvcc/qFT8PiBridge.git &&
test -z "$(git status --porcelain)" &&
git fetch origin &&
git switch main &&
git merge --ff-only origin/main &&
test "$(git rev-parse HEAD)" = "$(git rev-parse origin/main)" &&
./install.sh --check &&
./install.sh &&
./install.sh --verify &&
test "$(cat /opt/qft8-appliance/current/REVISION)" = "$(git rev-parse HEAD)" &&
echo "Verified main"
```

Reload the console. On 1.0.0 select **Stable** and save. The original three choices are expected. Check the display, buttons, network and receive audio before returning to service.

## First reception

1. Physically inhibit transmission. Connect the radio and inspect **Radio** for USB and audio detection.
2. Connect your qFT8 client to the Pi on the configured port (default **13498**). Select the radio in the client and leave TX disabled.
3. Compare **Overview** with the client. Check the frequency and receive audio when shared. Confirm reception in the client. USB detection alone cannot confirm reception.

## In the field

The Pi can fall back to its protected hotspot away from home. Save the [offline manual](https://jamesvcc.github.io/qFT8PiBridge/offline-manual.zip) before leaving. Join manually using your saved network password.

[Display setup](docs/display/SERVICE.md) · [Battery estimates](docs/power/COMMISSIONING.md) · [A4](docs/manual/qFT8PiBridge-manual-A4.pdf) · [US Letter](docs/manual/qFT8PiBridge-manual-Letter.pdf) · [EPUB](docs/manual/qFT8PiBridge-manual.epub)

## Help improve the appliance

Report a [hardware observation](https://github.com/jamesvcc/qFT8PiBridge/issues/new?template=hardware.yml) or [reproducible fault](SUPPORT.md). Keep support bundles private. Read the [contribution guide](CONTRIBUTING.md), [architecture](docs/architecture/README.md), [roadmap](ROADMAP.md) and [changelog](CHANGELOG.md).

## Licence

Copyright (C) 2026 James Currie-Cathey (G5JCC).

qFT8PiBridge is free software: you may redistribute it and/or modify it under the terms of the [GNU General Public License](LICENSE) as published by the Free Software Foundation, either version 3 of the License or (at your option) any later version. SPDX identifier: `GPL-3.0-or-later`.

This software is provided without warranty. Upstream software remains subject to its own licence; this project is independent of the qFT8 authors.

### Beta development · 20 December 2026

Join Wi-Fi manually using saved credentials. The [V4 display guide](docs/manual/index.html#screens) covers Radio Face, its six configurable areas and retained information. Test only on spare media. Physical qualification, outdoor legibility and measured battery savings remain outstanding.

![Radio Face example with simulated client, audio, dial and status readings](docs/manual/radio-face.png)

[Refresh behaviour, migration and bench checks](docs/display/RADIO_FACE.md)
