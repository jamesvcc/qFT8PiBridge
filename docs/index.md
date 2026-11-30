# qFT8 Pi Bridge user manual

**Edition 1.0 · Applies to appliance software 1.0.0-beta.1**

A practical guide to building, commissioning, operating and maintaining the qFT8 Pi Bridge — a portable Raspberry Pi appliance for the official qFT8 radio bridge.

![A phone or computer communicates with the Pi over Wi-Fi, while the Pi connects to the radio by USB.](assets/system-overview.svg)

The bridge makes a radio available to a qFT8 client across a local network. The management console is a separate interface for the appliance itself: it reports system health, manages networking and time, and provides software maintenance. It is not an FT8 decoder, a logging application or a substitute for the qFT8 operating client.

!!! warning "Public testing beta — not stable"
    This edition describes the limited public testing beta. Use a recoverable test appliance. Energy efficiency changes are pending physical commissioning. Automated software and simulated browser tests have passed. The reference hardware, radio combinations, live migration, battery protection and power-loss recovery still require physical commissioning. Headless profiles are experimental. Do not treat the manual as evidence of hardware qualification.

## Download this edition

[Download PDF (A4)](https://github.com/jamesvcc/qFT8PiBridge/releases/download/v1.0.0-beta.1/qFT8-Pi-Bridge-manual.pdf) · [Download EPUB](https://github.com/jamesvcc/qFT8PiBridge/releases/download/v1.0.0-beta.1/qFT8-Pi-Bridge-manual.epub)

These public release downloads require no GitHub account. On the appliance, use the local download links at the top of the offline manual instead; they work without Internet access and match the installed release.

## Choose your starting point

<div class="grid cards" markdown>

- **Build a new appliance**

    Select the hardware, prepare Raspberry Pi OS and complete the guided installation.

    [Start with installation →](manual/installation.md)

- **Upgrade an existing appliance**

    Understand the explicit RC-to-beta migration, independent update channels and rollback.

    [Read the update guide →](UPDATES.md)

- **Operate at home or in the field**

    Connect to the network, verify UTC, check the radio and start operating.

    [Read the operating guide →](manual/operation.md)

- **Understand the management console**

    Learn what each dashboard tab and control actually tells you.

    [Explore the console →](manual/console.md)

- **Diagnose a fault**

    Follow symptom-led checks and recover networking without reinstalling.

    [Troubleshooting →](manual/troubleshooting.md)

- **Develop or contribute**

    Explore the software architecture, API, test harness and documentation process.

    [Architecture →](ARCHITECTURE.md)

</div>

## Before you begin

- Use Raspberry Pi OS Lite **64-bit, Trixie**, a reliable microSD card and a working saved infrastructure Wi-Fi profile.
- Keep the radio out of transmit during installation, clock changes, network changes and maintenance.
- The web management portal uses **HTTP port 8080, without authentication**. Use only a trusted private network. The qFT8 bridge has its own password; that does not protect the portal.
- Battery percentages and runtime estimates are not measurements of remaining usable capacity. Commission protection thresholds on the actual UPS.
- No custom SD image is required or supplied.

## How to use this manual

Commands shown in Bash blocks are intended for an SSH session on the Pi unless explicitly marked otherwise. Run commands using your normal account, adding `sudo` only where shown. Replace examples such as `qFT8.local` with the hostname or IP of your appliance. UI labels appear in **bold**; file names, services and settings appear in monospace.

Use the search box to find a feature, symptom or setting. The hosted site, downloadable static build and the built-in appliance manual are derived from the same Markdown sources. Open **User manual** in the local management console, or use `/manual/` at the same address, including when the hotspot has no Internet. The bundled edition matches the installed appliance release; the hosted edition may be newer. The built-in lightweight reader includes searchable text and technical diagrams but omits the hosted screenshot gallery. The site is documentation only; it never connects to or controls your appliance.

For FT8 operating techniques, radio-specific qFT8 configuration and application-level functions, consult the [upstream qFT8 project](https://github.com/lquesada/qFT8) and its [manual](https://qft8.com/manual/). This manual covers the appliance and its integration with that application.
