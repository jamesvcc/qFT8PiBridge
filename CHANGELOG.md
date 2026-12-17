# Changelog

## 1.1.0-beta.1 · Unreleased · 17 December 2026

Show both receive meters in red when qFT8 reports clipping. The text warning remains visible.

Set up a matching Zero 2 W Mini PiTFT during installation. Choose Current Release or Beta Release and review the precise appliance revision before installing. Returning to 1.0.0 restores the previous console. OS and qFT8 updates are unchanged.

## 1.0.0 · First public release · 17 December 2026

### Station operation

- Connect a qFT8 client to the Raspberry Pi bridge and inspect radio, audio and session status in a browser.
- Manage saved networks and the recovery hotspot. Show connection codes on a private physical display.
- Monitor a configured UPS, inspect installation results and collect support information locally.

### Installation and maintenance

Use Raspberry Pi OS Lite Trixie ARM64. See [installation](README.md#installation) and [update and recovery](docs/UPDATES.md). Physically inhibit RF and close operating clients before maintenance. OS package changes need an independent backup.

### Security and documentation

The management console is available without login on a trusted network. Terminal requires a Linux account over plain HTTP. See [Security](SECURITY.md). The [operator manual](docs/manual/index.html) accompanies the appliance in HTML, A4, US Letter and EPUB.

### Known issues

- [#37 · The Pi name stops resolving](https://github.com/jamesvcc/qFT8PiBridge/issues/37). After returning from the hotspot, allow one network timer cycle. Open the current LAN address on port 8080. Check the router lease and client isolation before changing any saved network.
- [#48 · Clean installation on Pi 5](https://github.com/jamesvcc/qFT8PiBridge/issues/48). The installer now selects the executable before verifying the service and avoids duplicating the discovery prefix. A clean-card retest is outstanding. If verification fails, leave TX inhibited, retain the log and check the active links before retrying. Never bypass service verification.
