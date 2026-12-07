# qFT8 Pi Bridge

A lightweight, portable digital radio appliance for Raspberry Pi OS Trixie (64-bit). It runs the official qFT8 bridge and provides local network management, a web console, hardware telemetry and software maintenance.

**Version: 1.0.0-beta.2 (public testing prerelease — not stable).** The Pi Zero 2 W, Adafruit Mini PiTFT and Waveshare UPS HAT (C) are the reference hardware. Headless Zero 2 W, Pi 4 and Pi 5 profiles are experimental. Do not assume that a passing software test proves radio or UPS compatibility.

## Origins and licence

This project is an independently maintained derivative of [OomJan/qFT8PiBridge](https://github.com/OomJan/qFT8PiBridge), originally by Kevin Gardthausen (2026). The original MIT copyright and permission notice are preserved in LICENSE. The appliance adds network management, TFT/UPS support, recovery, maintenance and documentation. The separately downloaded [qFT8 application](https://github.com/lquesada/qFT8/blob/main/LICENSE) has its own terms; the appliance MIT licence does not grant rights to that executable.

## What it does

- Home Wi-Fi first, portable hotspot fallback, local operation without Internet.
- qFT8 USB radio bridge, passive serial/audio detection, six TFT pages on the reference stack.
- Browser/NTP clock synchronisation and manual transfer of qFT8 received-signal timing correction.
- UPS telemetry, estimated battery endurance, opt-in orderly low-voltage shutdown and watchdog.
- Local console on port 8080 with no login, three software update channels and versioned appliance rollback.

No cloud dashboard, Node runtime, Docker or custom SD image is required.

## User manual

[Download PDF (A4)](https://github.com/jamesvcc/qFT8PiBridge/releases/download/v1.0.0-beta.2/qFT8-Pi-Bridge-manual.pdf) · [Download EPUB](https://github.com/jamesvcc/qFT8PiBridge/releases/download/v1.0.0-beta.2/qFT8-Pi-Bridge-manual.epub)

The PDF and EPUB are permanent release assets. The matching versions are also available from the appliance's offline manual, without an Internet connection.

Use **User manual** in the appliance console, or open `/manual/` on the same local address, even when offline. Each appliance release includes the matching documentation. Read the [online manual](https://jamesvcc.github.io/qFT8PiBridge/), or browse the [manual source](docs/index.md) directly in this repository. It covers installation, everyday operation, time, power, networking, radio integration, maintenance and recovery, with searchable navigation and screenshots generated from the actual portal using simulated data. The [documentation workflow](https://github.com/jamesvcc/qFT8PiBridge/actions/workflows/documentation.yml) also produces a downloadable static-site ZIP for offline reading.

## Quick start

Use Raspberry Pi Imager to install **Raspberry Pi OS Lite (64-bit), Trixie**. Configure SSH, a user and home Wi-Fi. On the Pi:

```bash
sudo apt-get update && sudo apt-get install -y git
git clone --branch v1.0.0-beta.2 https://github.com/jamesvcc/qFT8PiBridge.git
cd qFT8PiBridge
bash install.sh
sudo reboot
```

The guided installer asks for hostname, saved home Wi-Fi profile, hotspot and bridge settings, hardware and operating preferences, then creates private config.sh and installs through sudo. If you prefer to review the file first, run bash configure.sh followed by sudo bash install.sh ./config.sh. Do not commit config.sh. Open http://qFT8.local:8080/ using your chosen hostname, or http://192.168.50.1:8080/ when connected to the appliance hotspot.

## Existing installations

For existing 0.96 RC installations, opt into beta using the local migration below. Earlier development installations must first follow their documented intermediate migration. The package format has changed; older portal updaters cannot install it directly. The local migration provisions the independent boot recovery service and preserves installed configuration.

While idle and on external power:

```bash
git clone --branch v1.0.0-beta.2 https://github.com/jamesvcc/qFT8PiBridge.git ~/qFT8PiBridge-beta2
cd ~/qFT8PiBridge-beta2
sudo bash migrate.sh
```

The local migration can atomically exchange the old software directory with a symlink. Existing development checkouts and their private config.sh should be retained locally until migration is verified. The compatibility package preserves existing Wi-Fi, configuration, qFT8 executable and systemd paths. The ordinary software updater does not migrate changed systemd units. If a unit migration is required, it stops and reports the reason. If an older installation lacks the required static units, use its documented intermediate migration or a clean installation after backing up configuration. Read [updates and recovery](docs/UPDATES.md) before upgrading.

## Documentation

| Guide | Content |
|---|---|
| [Build and operation](docs/BUILD.md) | BOM, installation, operation and commissioning |
| [Architecture](docs/ARCHITECTURE.md) | Service boundaries, state, source layout |
| [Updates and recovery](docs/UPDATES.md) | Release channels, atomic switching, rollback |
| [API](docs/API.md) | Local HTTP and job states |
| [Hardware](hardware/README.md) | Reference stack, headless profiles and enclosure |
| [Contributing](CONTRIBUTING.md) | Testing and release workflow |
| [Engineering standards](docs/ENGINEERING.md) | Continuous quality gates and design requirements |
| [Changelog](CHANGELOG.md) | Version history |

## Project support

[Compatibility](hardware/COMPATIBILITY.md) · [Support](SUPPORT.md) · [Roadmap](ROADMAP.md) · [Security](SECURITY.md) · [Third-party software](THIRD_PARTY.md) · [Source map](SOURCE_MAP.md)

## Important operating limits

The portal is intentionally unauthenticated. Use only a trusted local network; never forward port 8080 to the Internet. It does not verify CAT, PTT or SWR. Disable TX before clock changes, maintenance and network operations. Battery protection and the watchdog are disabled by default pending commissioning. Battery percentages and endurance are estimates.

This project is separate from the upstream qFT8 application. See [licence](LICENSE) and [upstream qFT8](https://github.com/lquesada/qFT8).

Created with AI assistance. Test results and physical acceptance criteria are documented; no stable hardware qualification is claimed.

## Assurance development

See [the remediation record](docs/assurance/remediation.md) for implemented changes, residual risks and outstanding acceptance evidence. The HTTP portal remains intentionally unauthenticated; this is a deployment constraint, not a security claim.

Advanced installation settings and explicit audio recovery are available through the existing trusted-LAN HTTP console; see the configuration manual. Clean Trixie installs include PulseAudio-compatible utilities.

## Beta development

This is a public testing beta. Physical qualification, live migration and on-device attestation testing remain outstanding. Use a recoverable test appliance, not a station that must remain available. See [beta participation](BETA.md) and [qualification gates](docs/assurance/beta-qualification.md).
