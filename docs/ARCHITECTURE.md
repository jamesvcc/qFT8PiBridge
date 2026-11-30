# Architecture

The appliance is a collection of small systemd services. The official qFT8 executable owns the radio, CAT and audio. The console never opens these devices. The network selector chooses home WLAN or hotspot; the controller owns GPIO and TFT; the health service consumes UPS telemetry and records bounded history; the web service is unprivileged; the privileged broker accepts only fixed, validated actions over a restricted Unix socket.

```mermaid
flowchart LR
    Client[Phone or computer] --> Web[HTTP portal :8080]
    Client --> Bridge[Official qFT8 bridge]
    Bridge --> Radio[USB radio]
    Web --> Broker[Fixed action broker]
    Broker --> Updates[Update services]
    Broker --> NM[NetworkManager]
    Controller[TFT and buttons] --> UPS[UPS and GPIO]
    Controller --> Telemetry[Numeric UPS JSON]
    Telemetry --> Health[Health monitor]
    Telemetry --> Web
    Health --> Web
```

## Source layout

- src/qft8bridge/hardware: device interfaces, buttons and rendering.
- src/qft8bridge/services: controller, network, health, administration.
- src/qft8bridge/updates: official qFT8 release and appliance release installation.
- src/qft8bridge/core: settings schema and clock validation.
- src/qft8bridge/web: telemetry collector and HTTP endpoints.
- web: HTML, CSS, browser JavaScript sections, icon and manifest.
- systemd: static service definitions.
- scripts: provisioning templates, compatibility builder.
- hardware: enclosure and reference hardware notes.
- tests: offline assertions, browser fixture and integration tests.

The distribution currently retains the legacy flat module names and embedded assets in a **generated** installer, to support a controlled migration from earlier installations. Canonical sources are not embedded in Bash. The compatibility builder is the sole transformation. A later distribution-format transition can remove the generator after supported legacy clients have migrated.

## Persistent state and locks

/etc/qft8 holds configuration; /var/lib/qft8 holds SQLite history and jobs; /run holds ephemeral telemetry, sockets and locks. The numeric UPS record contains a monotonic timestamp, validity, voltage, signed mA and estimated capacity. One shared parser accepts the old display-string schema during migration. Device access remains single-owner.

The maintenance lock /run/lock/qft8-maintenance.lock coordinates web operations, automatic updates, USB reconnect, physical WLAN switch, poweroff and battery shutdown. The existing upstream executable-install lock is retained as a nested compatibility lock. Automatic background job admission still has small handoff windows between systemd jobs; do not start overlapping jobs deliberately.

The web server runs as qft8-web; the broker and hardware controller require root for their fixed OS/hardware operations. No arbitrary shell command is accepted. The HTTP listener is intentionally unauthenticated and must remain on trusted networks.

## Assurance design decisions

See [trusted-network administration](architecture/decisions/0003-trusted-network.md), [release format and recovery](architecture/decisions/0007-release-recovery.md) and [privacy](assurance/privacy.md). The current distribution preserves the generated compatibility shape but now includes a strict manifest and original licensing notices. Local migration is required before accepting this format. Recovery and service ordering have been hardened in source; physical systemd/power-loss validation is still required.

## Continuing engineering baseline

Changes to these boundaries require an ADR where material, regression tests and review under [engineering standards](ENGINEERING.md). Generated compatibility output must remain derived from canonical source.

The generated console UI uses complete section factories with explicit shared DOM, telemetry and section interfaces. The builder invokes them in dependency order inside a private scope; no new runtime dependency or distribution member is required. Canonical files and the generated bundle are syntax-checked separately.
