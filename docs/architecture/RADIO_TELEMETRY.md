# Radio instrumentation · Bridge 3.51 capability register

Review date: 26 December 2026. These are read-only interface findings, not hardware qualification.

## Evidence inventory

* [Official qFT8 website and manual](https://qft8.com/) — dedicated bridge distribution, API v1 status reporting, client sharing and command help. The client pushes its status every five seconds; the bridge caches snapshots. The documented RF fields are last radio readings during transmission, available from the computer client only. There is no independent sample timestamp.
* [Official 3.51 release and assets](https://github.com/lquesada/qFT8/releases/tag/v3.51), [3.50](https://github.com/lquesada/qFT8/releases/tag/v3.50), [3.49](https://github.com/lquesada/qFT8/releases/tag/v3.49), [3.48](https://github.com/lquesada/qFT8/releases/tag/v3.48). Dedicated JARs begin at 3.49. Reviewed SHA-256: 3.51 `6e4d823a53203fb32975015a80d99cfdc7e064bf5df95dd3b2a6ae533d6da510`; 3.50 `fc9256d680edb709442c2480ecfd7f987fdf5f81cba1c9a91d4b842cc181dbf0`; 3.49 `36e29d4067846a238ccca21dcad593fed9b1cffe980b91f0b2d73afe40235884`. Downloaded 3.51 digest matched the published checksum. Appliance downloads the official upstream package, never bundles it. Retain upstream terms acceptance. The [3.51 licence](https://github.com/lquesada/qFT8/blob/v3.51/LICENSE) permits personal, club and educational use, grants no general source-code rights and disclaims warranty. Do not redistribute the proprietary JAR.
* Actual isolated 3.51 startup: Java 21 Linux amd64, empty temporary home, loopback, no discovery or radio/audio device, temporary credentials, separate ports. GET /health reported ready, ok and unkeyed; GET /status returned API v1, app_version 3.51, port closed, zero clients, null RF fields. No RF was transmitted. The 23 top-level options match 3.49 and 3.50. New nested SDR serial selection is documented in 3.51 ordinary help and accepted by its parser; 3.50 rejects it. No SDR was attached. See [option register](BRIDGE_OPTIONS.md).
* Owner reported successful physical 3.51 connectivity retest on the previously affected Pi 5. Independent client, radio and encryption regression tests have not been performed.
* [QRP Labs QMX/QMX+ documentation and firmware](https://qrp-labs.com/qmx.html), [QDX](https://qrp-labs.com/qdx.html). QMX 1_04_016 beta release notes add CAT VS supply voltage in centivolts; SW reports SWR in hundredths, subject to firmware and TX conditions; radio protection and firmware support vary. Do not transmit or open CAT independently. No verified Bridge 3.51 voltage, current, protection or PA temperature field.
* [Icom IC-7300MKII](https://www.icomjapan.com/lineup/products/IC-7300MK2/), [IC-7300](https://www.icomjapan.com/lineup/products/IC-7300/): radio meters do not prove bridge exposure. G90/DE-19 and PebbleHF front-panel or nominal specifications likewise do not establish qFT8 telemetry capability.

## API capability register

Version introduced is not established for pre-existing API v1 items; observed on 3.51. Data source is the bridge snapshot, not a new CAT session. Units and accepted bounds below refer to the appliance validation policy, not radio accuracy or manufacturer limits.

| Capability | Verified field/type and unit | Update/validity | Integration |
|---|---|---|---|
| Bridge identity and transport | app_version string, bridge.clients_connected integer, client_app_version string, encryption string, client_connected_since_utc integer ms | Bridge snapshot, shared client required for client reports | Existing, session identity added |
| Radio identity, dial, band, mode | radio.model string, frequency_hz integer Hz, band/radio_mode strings | One sharing client; existing status validation | Existing |
| CAT/audio/TX | radio.port_open bool, radio.cat.state string, radio.keyed bool, activity.state/mode string, audio.input.level_dbfs number dBFS, clipping bool | Snapshot; no extra polling | Existing; retained clipping policy |
| RF output | radio.power_w number W, nonnegative, finite | Prior radio reading during TX, computer client only; exact radio sample age unavailable | Observed TX sample or retained last TX; never configured power |
| SWR | radio.swr number ratio, finite >=1 | Same constraints as RF output | Independent sample validity; advertised as ratio |
| Supply voltage/current/input power | No verified API v1 fields | Not exposed; radio/firmware may have local capability | Explicit unavailable; no proxy or calculated value |
| ALC/forward/reflected power/temperature/protection | No verified dedicated fields | Not exposed through reviewed contract | Not implemented; existing reported faults retained |
| Time, decode and activity | activity.last_decode_utc, decodes_last_slot, decodes_last_10min, clock.offset_ms; integer counts/time, ms number | Shared client status | Existing |
| SDR selection | --sdr rtl-usb,serial=NUMBER (3.51) | Startup, parser accepted fixture without hardware | Version-gated managed option; actual receiver selection unqualified |

## Measurement model

The existing shared collector keeps at most two in-memory readings; no new services, polling, storage or direct radio access. Accept RF samples only with exactly one sharing client, positive session timestamp, model, dial, radio and digital mode, bridge/client version, open serial, healthy CAT and explicit keyed/transmitting state. A new observation of the upstream snapshot is not proof of a new radio measurement. The newest TX observation is labelled TX sample, not a continuously live meter. Repeated snapshots do not renew observation age. Between transmissions a last TX value is labelled separately and expires after 120 seconds; connection/session/model/dial/mode change, missing state or CAT loss clears it. Unavailable, unknown, invalid and expired values are not converted into zero. A true reported zero watts is allowed. No thresholds or efficiency are inferred. Radio supply is distinct from appliance UPS voltage/current.

## Radio compatibility

| Radio | Documented device capability | Appliance API integration | Physical qualification |
|---|---|---|---|
| QMX / QMX+ | Local RF/SWR and firmware-dependent CAT; new VS voltage command in firmware beta | RF/SWR conditional on shared valid client report; voltage/current not exposed | Pending per firmware, radio and client |
| QDX | CAT and nominal rated output; actual RF instruments not established | Same conditional RF/SWR model | Pending |
| IC-7300 MKII / IC-7300 | Local PO/SWR/ALC, model-specific electrical meters | Same conditional RF/SWR; no confirmed supply field | Owner reports 3.51 connection fix; measurements pending |
| G90 + DE-19 | Local voltage, power and TX SWR; no verified bridge equivalents | Same conditional RF/SWR | Pending |
| PebbleHF | Nominal output; no verified bridge measurement contract | No per-radio claim; conditional if valid report supplied | Pending |
| Other supported radios | Varies | Identical conditional model; unknown until observed | Pending |

## Bench qualification

On backed-up spare Trixie ARM64 media, record Pi, board, OS, firmware, client, bridge versions and the exact appliance revision. Disable automatic TX, physically inhibit RF and disconnect clients during install/configuration. On Office Pi 5 and Paper Zero 2 W first verify startup, client connect, encrypted receive-only operation, radio identity, loss/reconnect, software rollback and setting preservation. Observe RF-free UI (no fabricated values). For RF instrumentation, only under the licensed owner's separate controlled procedure using an appropriately rated dummy load and independently calibrated RF/SWR and DC instruments: compare indicated power and SWR during and after a controlled transmission; record computer versus mobile client behaviour, freshness, discrepancies and raw redacted status. Do not treat a retained sample as an antenna safety interlock. Test RX/TX transitions, frequency and radio changes, display refresh and expiry. Repeat for QMX/QMX+, QDX, G90, IC-7300 models and compatible PebbleHF. Measure Pi Zero 2 W and Pi 5 startup, CPU, RSS, power, FT8 timing, audio continuity and display refresh against Beta 9; no hardware performance claim is made.
