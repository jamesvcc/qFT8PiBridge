# qFT8PiBridge

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/brand/qft8pibridge-dark.svg">
  <img src="assets/brand/qft8pibridge-light.svg" alt="qFT8PiBridge by James Currie-Cathey (G5JCC)" width="760">
</picture>

An open-source project to build a Raspberry Pi appliance for the official qFT8 Bridge, aimed at amateur radio operators using FT8.

## 0.9 Beta 1

[Operator manual](https://jamesvcc.github.io/qFT8PiBridge/) · [A4 PDF](docs/manual/qFT8PiBridge-manual-A4.pdf) · [US Letter PDF](docs/manual/qFT8PiBridge-manual-Letter.pdf) · [EPUB](docs/manual/qFT8PiBridge-manual.epub)

The same manual is available offline on the Pi at **Station → About qFT8PiBridge**. For help, choose **Station → Report a problem → Collect support bundle** and save the ZIP. Review it before sharing privately.


The installer sets up a supervised bridge and a management console on port 8080. The console shows host, network, USB and audio observations. Optional services support local displays, UPS monitoring and hotspot recovery. Radio operation stays in the [upstream qFT8 application](https://github.com/lquesada/qFT8).

Use a spare SD card and keep SSH available. The console uses a trusted private LAN with no login. Read the [configuration guide](docs/architecture/SETTINGS.md) before enabling browser changes. Hardware qualification is ongoing.
Use **Overview** for radio activity, **Radio** for connections, **Power** for battery life and **Station** for the hotspot and equipment checks. **Settings** groups preferences and [password changes](docs/architecture/SETTINGS.md#passwords). **Update** groups all three software checks.

Anyone on the trusted LAN can confirm [software updates](docs/UPDATES.md) from the console. The installer enables this feature. Keep the console off untrusted networks.


[Repository checks](https://github.com/jamesvcc/qFT8PiBridge/actions/workflows/ci.yml) · [Manual builds](https://github.com/jamesvcc/qFT8PiBridge/actions/workflows/manual.yml)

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

## Installation

On a recoverable Raspberry Pi OS Trixie ARM64 test installation, with the radio idle or disconnected:

```bash
sudo apt update
sudo apt install -y git
git clone https://github.com/jamesvcc/qFT8PiBridge.git
cd qFT8PiBridge
./install.sh
```

The installer preserves the current network and installs the latest stable qFT8 ARM64 build with its published SHA-256. Choose your bridge and hotspot passwords. The Waveshare C preset uses 1,000 mAh. Read the [operator manual](docs/manual/index.html) and [approved design baseline](docs/architecture/DECISIONS.md). Zero 2 W is the minimum target, not yet physically qualified. Open the console at port 8080 on a trusted LAN. Do not expose it to the Internet. Use the same command after pulling reviewed main changes.

For a dedicated SPI panel see the [experimental ST7789 guide](docs/display/ST7789.md). Do not use an unverified pin configuration.
