# Source and maintenance map

Canonical sources are maintained in the repository; generated compatibility packages are not edited directly. Preserve the existing MIT copyright and licence. Files with machine-readable formats (JSON, VERSION) intentionally do not contain comments. Static service units use their Description and ordering directives; preserve their exact bytes for compatible upgrades.

## Python services

| File | Responsibility |
|---|---|
| `src/qft8bridge/core/clock_sync.py` | Validate timing payloads before privileged clock changes. |
| `src/qft8bridge/core/settings.py` | Authoritative non-secret schema shared by browser and broker. |
| `src/qft8bridge/hardware/qft8_hardware.py` | Hardware interfaces, passive radio discovery and shared UPS measurement validation. |
| `src/qft8bridge/hardware/qft8_pages.py` | Display page content and button timing independent of the console. |
| `src/qft8bridge/services/admin.py` | Root broker for fixed validated maintenance actions; no arbitrary commands. |
| `src/qft8bridge/services/controller.py` | Own GPIO, display, WLAN and USB recovery; respect maintenance locks. |
| `src/qft8bridge/services/health.py` | Bounded health history and optional low-voltage shutdown. |
| `src/qft8bridge/services/qft8_network.py` | Select saved home WLAN or portable hotspot. |
| `src/qft8bridge/updates/appliance.py` | Verify, stage, activate and recover versioned appliance releases. |
| `src/qft8bridge/updates/qft8_release.py` | Validate official upstream release metadata and ARM64 asset. |
| `src/qft8bridge/updates/qft8_update.py` | Checksum-verified binary replacement and interruption recovery. |
| `src/qft8bridge/web/status.py` | Unprivileged HTTP interface, telemetry and fixed broker forwarding. |

## Other source areas

| Area | Responsibility |
|---|---|
| `scripts/` | Provisioning, guided configuration, package/manual generation, private local administration and verification |
| `web/` | Dashboard HTML, CSS, ordered JavaScript sections, local manual reader and assets |
| `systemd/` | Fixed process execution, ordering and restart policy |
| `tests/` | Isolated helper regressions and real-browser validation against simulated hardware |
| `docs/` | Canonical operator procedures and technical reference |
| `hardware/` | Reference configuration, acceptance records and parametric enclosure |
| `.github/` | Validation, documentation, release provenance, dependency monitoring and issue templates |
| Root shell scripts | Supported provisioning, commissioning and upgrade entry points |

See [architecture](docs/ARCHITECTURE.md), [contributing](CONTRIBUTING.md) and [security](SECURITY.md). Comments should explain invariants and operational boundaries rather than repeat syntax.

## 0.95 RC release and migration

`migrate.sh` creates private configuration and host metadata backups, invokes the local package migration and verifies the installed appliance. `scripts/package_release.py` constructs deterministic archives from the manifest; `scripts/verify-release.sh` verifies provenance on a workstation; `scripts/host_state.py` records and conditionally restores selected host files; `scripts/installed_inventory.py` reports installed OS and qFT8 components. The original upstream baseline is commit `d80c650541c8a1776f1c569b6292bce2d20aa01e` in [OomJan/qFT8PiBridge](https://github.com/OomJan/qFT8PiBridge). Retain this reference in documentation even if local historical branches are removed.

The continuing engineering baseline is defined in [Engineering standards](docs/ENGINEERING.md), [CONTRIBUTING.md](CONTRIBUTING.md) and [AGENTS.md](AGENTS.md).
