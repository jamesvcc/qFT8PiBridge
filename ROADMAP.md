# Roadmap

**1.1.0 scope freeze:** the approved release retains Beta.11 functionality and corrective RC changes. See the [release assessment and owner decision](docs/standards/READINESS-1.1.md). Further qualification evidence and measured performance remain welcome.

Beta 11 candidate: [X306 V1.3 autonomous UPS](docs/power/X306-V1.3.md). Qualify physical mounting, charge and switchover, Zero 2 W power health, display coexistence, migration and resource cost as follow-up evidence.

Beta 10: [Bridge 3.51 and radio measurement register](docs/architecture/RADIO_TELEMETRY.md). Qualify RF readings, client combinations, SDR serial selection, clean upgrade, rollback and measured resource consumption on spare Pi media as follow-up evidence. Radio supply remains unavailable through the reviewed API.

Verify all four Radio Face connection combinations on the Zero 2 W with a QMX, including unplugging the radio after the last client disconnects.

| Status | Scope | Evidence or next decision |
|---|---|---|
| Implemented | V4 Radio Face, six numbered areas and support diagnostics | [Measure real V4 behaviour](docs/display/RADIO_FACE.md) |
| Implemented | Bridge supervision, trusted-LAN console, recovery hotspot, optional displays and UPS | [Architecture](docs/architecture/README.md) |
| Owner-attested; detailed qualification records not supplied | Installation, upgrade, interruption recovery and sustained operation | [Test both reference systems](docs/standards/FIELD-ACCEPTANCE.md) |
| Experimental | Direct HDMI on Lite and board-specific accessories | Verify wake, rotation, controls, resource use and failure isolation on each combination |
| Post-1.1 consideration | Additional verified radio data (including supply voltage/current), display and UPS hardware, measured performance and battery estimates | Upstream capability and independent qualification are prerequisites; no committed dates |
| Under consideration | Additional operating roles | Requires a separate design and RF safety review |

See the [1.1 release assessment](docs/standards/READINESS-1.1.md) for open decisions and tests.

- Dedicated qFT8 bridge: Beta field testing of clean install, migration and rollback, connected client telemetry and receive-only CAT/audio on Zero 2 W and Pi 5. Compare runtime memory and CPU before drawing conclusions.

- Beta.3: verify physical appliance upgrade and dedicated bridge migration after bounded maintenance information API throttle handling; repeat rollback and receive-only tests.

## In development · December 2026

Qualify confirmed maintenance interruptions, the revised Overview and bridge settings on the Zero 2 W and Pi 5. Qualify the captured dedicated 3.50 options on hardware and retest iPhone and Mac connections after upstream investigation.

### Beta development · 20 December 2026

Join Wi-Fi manually using saved credentials. The [V4 display guide](docs/manual/index.html#screens) covers Radio Face, its six configurable areas and retained information. Test only on spare media. Physical qualification, outdoor legibility and measured battery savings remain outstanding.
