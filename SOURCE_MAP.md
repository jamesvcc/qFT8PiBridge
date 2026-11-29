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
