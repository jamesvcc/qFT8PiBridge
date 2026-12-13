# qFT8PiBridge

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/brand/qft8pibridge-dark.svg">
  <img src="assets/brand/qft8pibridge-light.svg" alt="qFT8PiBridge by James Currie-Cathey (G5JCC)" width="760">
</picture>

An open-source project to build a Raspberry Pi appliance for the official qFT8 Bridge, aimed at amateur radio operators using FT8.

**Project status:** new development. The first development increment (0.1.0) provides a guided installer, supervised upstream bridge and console with optional display preferences. It is not physically qualified. Use a spare SD card and maintain SSH access. Independent hotspot recovery is implemented for NetworkManager and AP-capable Wi-Fi, but unverified on hardware. An optional local status renderer supports image preview and native desktop HDMI; an experimental ST7789 backend accepts explicit wiring/geometry. Automatic display startup has been provisionally qualified on Zero 2 W with ST7789; browser display preferences are an optional development feature.

## Project scope

The intended appliance will manage the Raspberry Pi and its local interfaces, whilst radio operation remains in the upstream [qFT8 application](https://github.com/lquesada/qFT8). Compatibility and supported workflows will be established through testing, not assumed.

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

## Development installation

On a recoverable Raspberry Pi OS Trixie ARM64 test installation, with the radio idle or disconnected:

```bash
sudo apt update
sudo apt install -y git
git clone https://github.com/jamesvcc/qFT8PiBridge.git
cd qFT8PiBridge
./install.sh
```

The installer preserves the current network. Read the [development manual](docs/manual/index.html) and [approved design baseline](docs/architecture/DECISIONS.md). Zero 2 W is the minimum target, not yet physically qualified. Open the console at port 8080 on a trusted LAN. Do not expose it to the Internet. Use the same command after pulling reviewed main changes.

For a dedicated SPI panel see the [experimental ST7789 guide](docs/display/ST7789.md). Do not use an unverified pin configuration.
