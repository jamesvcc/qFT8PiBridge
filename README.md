# qFT8PiBridge

## RC8 · Console and HDMI field candidate

Settings groups network and identity, display, and power and radio. Select a question mark to explain a field before changing it. HDMI Automatic keeps the station dashboard in view. Choose Network for connection codes.

[Console audit](docs/RC8-CONSOLE-AUDIT.md) · [RC8 to RC9 test sheet](docs/RC8-FIELD-TESTS.md) · [HDMI example](docs/manual/panel-hdmi.png)

HDMI images use simulated readings. Physical wake, HDMI output, phone scans, offline recovery and rollback still require field checks. A screen photograph can reveal a Wi-Fi password.

## RC7 · Field development

Control the backlight, dim the image and set separate sleep delays for normal and battery use. Choose hotspot recovery delays. Review connection changes, recent power readings, bridge recovery guidance and update progress.

Use a backed-up card on a trusted network. Inhibit TX and disconnect clients. From RC6, choose Development for the merged main build or Beta once a candidate is published. Save the channel, check for updates and verify the offered revision before installing. Reload and check the running revision. For a failed switch use Recover appliance when offered. Keep independent access and a known working card.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/brand/qft8pibridge-dark.svg">
  <img src="assets/brand/qft8pibridge-light.svg" alt="qFT8PiBridge by James Currie-Cathey (G5JCC)" width="760">
</picture>

[![Repository checks](https://github.com/jamesvcc/qFT8PiBridge/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/jamesvcc/qFT8PiBridge/actions/workflows/ci.yml)
[![Manual and Pages](https://github.com/jamesvcc/qFT8PiBridge/actions/workflows/manual.yml/badge.svg?branch=main)](https://github.com/jamesvcc/qFT8PiBridge/actions/workflows/manual.yml)
[![Latest release including betas](https://img.shields.io/github/v/release/jamesvcc/qFT8PiBridge?include_prereleases&sort=semver&color=0F7C7B)](https://github.com/jamesvcc/qFT8PiBridge/releases)
[![Licence](https://img.shields.io/github/license/jamesvcc/qFT8PiBridge?color=185CC5)](LICENSE)
[![Open issues](https://img.shields.io/github/issues/jamesvcc/qFT8PiBridge?color=0B1E34)](https://github.com/jamesvcc/qFT8PiBridge/issues)

**Run qFT8 Bridge on a Raspberry Pi beside your radio.** Connect from your phone, tablet or laptop, watch the receiver in a browser and take the same setup into the field.

[Operator manual](https://jamesvcc.github.io/qFT8PiBridge/) · [Releases](https://github.com/jamesvcc/qFT8PiBridge/releases) · [Roadmap](ROADMAP.md) · [Report a problem](https://github.com/jamesvcc/qFT8PiBridge/issues/new/choose)

![Example receiver panel showing audio, FT8 slot timing, Wi-Fi, decodes and TX state](docs/manual/view-02.png)

## What you can see

Overview shows the radio and client together. A sharing client supplies the frequency, mode, receive audio and decode counts. Bridge-only connections retain port and audio status. Radio follows the USB and audio path. Power tracks a supported UPS. Station collects diagnostics and provides portable controls.

Use Settings for passwords, networks and the optional screen. Update checks the appliance, upstream qFT8 and OS packages separately. Operation stays in the [qFT8 client](https://github.com/lquesada/qFT8).

**Prerelease software for a trusted network.** The console uses HTTP without a login. Anyone who can reach it on the LAN can change passwords, install updates and shut down the Pi. Keep SSH access and a spare SD card. [Read the security guidance](SECURITY.md).

[Project standard](PROJECT_STANDARD.md) · [Quality gates](docs/standards/README.md) · [Compliance assessment](docs/standards/COMPLIANCE.md)

## Take the handbook with you

[Web edition](https://jamesvcc.github.io/qFT8PiBridge/) · [A4 PDF](https://jamesvcc.github.io/qFT8PiBridge/qFT8PiBridge-manual-A4.pdf) · [US Letter PDF](https://jamesvcc.github.io/qFT8PiBridge/qFT8PiBridge-manual-Letter.pdf) · [EPUB](https://jamesvcc.github.io/qFT8PiBridge/qFT8PiBridge-manual.epub)

[Download the complete offline handbook](https://jamesvcc.github.io/qFT8PiBridge/offline-manual.zip) · [Publication and QA](docs/author/README.md) · [Original Beta 1 assets](https://github.com/jamesvcc/qFT8PiBridge/releases/tag/v0.9.0-beta.1)

All editions are on the appliance under **Station → About qFT8PiBridge**. To report a fault, choose **Station → Report a problem → Collect support bundle**. Save and review the ZIP before sending it privately.

## Installation

Already running the appliance? Keep your existing folder and follow [Recover or upgrade locally](https://jamesvcc.github.io/qFT8PiBridge/#recovery). The commands below install the development branch on a new card.

On a recoverable Raspberry Pi OS Trixie ARM64 test installation, with the radio idle or disconnected:

```bash
sudo apt update
sudo apt install -y git
git clone https://github.com/jamesvcc/qFT8PiBridge.git
cd qFT8PiBridge
./install.sh
./install.sh --verify
```

The installer preserves the current network and installs the latest stable qFT8 ARM64 build with its published SHA-256. Choose your bridge and hotspot passwords. The Waveshare C preset uses 1,000 mAh. Read the [operator manual](https://jamesvcc.github.io/qFT8PiBridge/#install) and [approved design baseline](docs/architecture/DECISIONS.md). Zero 2 W is the minimum target, not yet physically qualified. Open the console at port 8080 on a trusted LAN. Do not expose it to the Internet. Use the same command after pulling reviewed main changes.

For a dedicated SPI panel see the [experimental ST7789 guide](docs/display/ST7789.md). Do not use an unverified pin configuration.

## Trying a new radio, screen or UPS?

Open **Station → Hardware check**, choose what you observed and download your private hardware ZIP. You can also run the utility before installing the appliance. From a recent checkout on the Pi use your normal account.

```sh
python3 src/qft8_appliance/qualification.py
```

Start with [Check a new radio or accessory](https://jamesvcc.github.io/qFT8PiBridge/#hardware-check). Review both files before sharing. Include model, firmware, connection details and the symptom separately. Use the [hardware compatibility form](https://github.com/jamesvcc/qFT8PiBridge/issues/new?template=hardware.yml) for a short public summary. Keep reports out of public issues. Nothing uploads automatically.

### Historical RC1 migration

[RC1 release notes](https://github.com/jamesvcc/qFT8PiBridge/releases/tag/v1.0.0-rc.1) · [Known issues and workarounds](docs/KNOWN_ISSUES.md)

The published RC1 appliance revision is `7c3bafa8`. If Update shows `0f8e9de5`, read the [upgrade checks](docs/UPDATES.md#check-the-active-revision) even if the card says **Up to date**.

Owner-approved Development and Beta builds, including RC1, may precede physical qualification. Keep a spare card. [Release requirements](docs/standards/RELEASE.md) reserve full qualification for Stable. The version on main identifies the candidate under assessment. See [Releases](https://github.com/jamesvcc/qFT8PiBridge/releases) for published versions. Beta 1 requires a one-time local migration because its worker cannot select RC tags.

The latest maintenance checks require a local installer update. Read [the upgrade notes](docs/UPDATES.md) first. See the [engineering register](docs/standards/RESILIENCE.md) and [field acceptance procedure](docs/standards/FIELD-ACCEPTANCE.md) for the evidence behind hardware claims.

## Get involved

- [Project documentation](docs/README.md)
- [Contributing](CONTRIBUTING.md)
- [Source file standard](docs/development/SOURCE_HEADERS.md)
- [Brand identity](docs/brand/README.md)
- [Report a problem](https://github.com/jamesvcc/qFT8PiBridge/issues/new/choose)
- [Security policy](SECURITY.md)
- [Changelog](CHANGELOG.md)

## Licence

Copyright (C) 2026 James Currie-Cathey (G5JCC).

qFT8PiBridge is free software: you may redistribute it and/or modify it under the terms of the [GNU General Public License](LICENSE) as published by the Free Software Foundation, either version 3 of the License or (at your option) any later version. SPDX identifier: `GPL-3.0-or-later`.

This software is provided without warranty. Upstream software remains subject to its own licence; this project is independent of the qFT8 authors.

## RC6 · 16 December 2026

The physical display shows the active network even with recovery paused. Scan Join Wi-Fi on home Wi-Fi or the hotspot and Open console on wired or wireless connections. A successful button switch keeps the new network. Web switches retain their two-minute trial. Update can wait for a busy installer and recover interrupted switches.

Back up the card, inhibit TX and close operating clients. RC5 and earlier need one local installation to replace the old worker. The installer recognises the original RC4 bridge unit and preserves unknown edits. With RC6 installed, use Update for compatible appliance releases including managed services. Keep the network and screen private. A photograph can reveal the home Wi-Fi password.

## RC5 field candidate

Join the protected hotspot with the phone camera and open the console using separate display codes. Diagnose lost client links without bypassing idle checks. Verify running revisions and compare equal-version updates safely. The bridge unit recognises intentional SIGINT exit 130. Unexpected exits retain restart handling. Keep the display private. A photograph of Join Wi-Fi contains the hotspot password. These screens require field testing.

Install locally in your existing checkout. Disable TX, disconnect operating clients, retain SSH by IP and back up the card first. The network helper, display inputs and maintenance worker require this local upgrade. The browser updater cannot replace them.

In Settings → Screen and buttons, check for Buttons ready. This means the GPIO reader opened. Test A and B before leaving home. Enable Override configured button actions, choose Switch hotspot / home Wi-Fi for A hold, B hold or Both held, then apply. Short presses cannot switch networks. Wake a sleeping display first and turn off the alignment grid. Hold the assigned button or pair for one second.

After a hotspot trial the Pi asks Avahi to announce its home address again. Allow one network timer cycle, usually about 30 seconds. If the name still fails, open the displayed IP address on port 8080. From another device on the same LAN, try the Pi hostname followed by .local. The console station name and hotspot name do not set the hostname. Guest Wi-Fi and client isolation can prevent discovery.

Use the existing checkout and run the installer over SSH. The network helper and terminal dependencies require local installation. Disable TX, disconnect clients and keep wired recovery available. The integrated HTTP terminal exposes your Linux login and commands to interception. Use only on an isolated network. See [security](SECURITY.md) and [field issues](docs/KNOWN_ISSUES.md).

## RC8 · Installation and applied settings

Choose hardware and passwords before package installation. Follow the stage indicator. Download the latest installation log from Station → Support. Settings → Bridge settings applies the name and TX audio level directly. Physically inhibit RF and disconnect all clients first. HDMI on Lite uses SDL KMSDRM and remains experimental.
