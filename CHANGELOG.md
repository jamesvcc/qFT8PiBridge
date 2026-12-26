# Changelog

## 1.1.0 · 26 December 2026 · Current Release

- Refuse known incompatible Radio Face and UPS preference formats before a console downgrade; retain the records and running station. Recover older software locally from matching backups and hardware. Interrupted activation across schema boundaries still requires qualification.
- Local installation reports optional service state separately from the verified core; distinguish a fresh display report, a pending report, a driver fault and fallback. Check the physical output yourself.
- Reconcile physical maintenance procedures with the operator-confirmed interruption and appliance-only Force update policy.
- Integrate dedicated Bridge 3.51, conditional RF power/SWR, centralised bridge configuration, Radio Face and X306 V1.3 autonomous UPS selection. Retain all automated release checks and operational safeguards. Previous issues [#37](https://github.com/jamesvcc/qFT8PiBridge/issues/37), [#48](https://github.com/jamesvcc/qFT8PiBridge/issues/48) and [#57](https://github.com/jamesvcc/qFT8PiBridge/issues/57) are closed on GitHub; detailed field retest evidence was not supplied. The owner reported completion and expressly authorised release without supplying the detailed qualification records; see [the one-time owner decision](docs/qualification/OWNER-1.1.0.md). No independently verified hardware or performance claims.

## 1.1.0-beta.11 · 26 December 2026 · Field test candidate

- Geekworm X306 V1.3 autonomous UPS selection and optional nameplate capacity (Zero 2 W only). No invented measurements, shutdown or control.
- Capability-aware Power and Overview, compatible Radio Face regions and separately labelled Pi firmware flags.
- Preserve commissioned Waveshare settings; [installation and physical test procedure](docs/power/X306-V1.3.md). Physical qualification and independent review remain outstanding.
- Existing issues [#37](https://github.com/jamesvcc/qFT8PiBridge/issues/37) and [#57](https://github.com/jamesvcc/qFT8PiBridge/issues/57): use the current LAN address; wait for fresh station evidence before retrying maintenance.

## 1.1.0-beta.10 · 26 December 2026 · Field test only

Review dedicated Bridge 3.51, preserve existing settings, and gate its SDR serial-number option. Add read-only, session-scoped RF output and SWR samples, distinctly labelled last TX history, radio identity and configurable Radio Face RF complications. Supply voltage/current are not exposed in the verified API. The owner reports the 3.51 connectivity correction; physical telemetry, display, upgrade and resource qualification are outstanding. See the [capability register](docs/architecture/RADIO_TELEMETRY.md). Owner authorised this field-test publication on 26 December 2026 with physical and independent qualification and the separate field preset still outstanding. Known issues: [#57](https://github.com/jamesvcc/qFT8PiBridge/issues/57) status throttling during maintenance; [#37](https://github.com/jamesvcc/qFT8PiBridge/issues/37) local name resolution after hotspot return.

## 1.1.0-beta.9 · 21 December 2026 · Field test only

Configure dedicated 3.50 radio, SDR, network and information service options. All HTTP console users can reveal the bridge password or change access scope. Use an isolated network. Check hardware on a spare card. Disable automatic TX, physically inhibit RF and disconnect clients before installation. See [#37](https://github.com/jamesvcc/qFT8PiBridge/issues/37), [#48](https://github.com/jamesvcc/qFT8PiBridge/issues/48) and [#57](https://github.com/jamesvcc/qFT8PiBridge/issues/57). A rollback across the Radio Face format boundary also needs matching preferences.

## 1.1.0-beta.8 · 21 December 2026 · Field test only

Radio Face stays visible with a radio, a qFT8 client or both. Standby means neither is detected. USB detected means a serial interface is present. An unrelated USB serial adaptor can also trigger it. Port open means qFT8 has opened a serial port. Neither confirms CAT. A sound card alone does not count. With no client, the display drops the previous dial, CAT and audio level readings. Test on a spare card. Disable automatic TX, physically inhibit RF and disconnect clients before installation. See [#37](https://github.com/jamesvcc/qFT8PiBridge/issues/37), [#48](https://github.com/jamesvcc/qFT8PiBridge/issues/48) and [#57](https://github.com/jamesvcc/qFT8PiBridge/issues/57). A rollback across the Radio Face format boundary also needs matching preferences.

## 1.1.0-beta.7 · 21 December 2026 · Field test only

Settings uses fixed numbers 1–6 and a single sample layout. Existing assignments and timings carry over. Station → Support now offers the V4 test and includes controller observations in the support bundle. Review archives before sharing. The Zero 2 W monochrome V4 is a normal display option. Hardware qualification remains open. Before installation back up the card, disable automatic TX, inhibit RF and disconnect clients. See [#37](https://github.com/jamesvcc/qFT8PiBridge/issues/37), [#48](https://github.com/jamesvcc/qFT8PiBridge/issues/48) and [#57](https://github.com/jamesvcc/qFT8PiBridge/issues/57). A rollback across the Radio Face format boundary also needs matching preferences.

## 1.1.0-beta.6 · 21 December 2026 · Field test only

Radio Face gains a Settings icon, timing and fault details. Shared dial and mode changes take priority. After five partial writes the next changed image refreshes fully without the former three-minute delay. Startup uses a five-second guard. Fault retry remains three minutes. Test power draw and ghosting on spare media. Back up the card, physically inhibit RF and disconnect clients before installing. Known issues [#37](https://github.com/jamesvcc/qFT8PiBridge/issues/37) and [#57](https://github.com/jamesvcc/qFT8PiBridge/issues/57) remain under review.

## 1.1.0-beta.5 · 21 December 2026 · Field test only

Use a spare card. Disable automatic TX and physically inhibit RF before updating. Verify service recovery before enabling RF. Standby does not confirm shutdown. Known issues [#57](https://github.com/jamesvcc/qFT8PiBridge/issues/57) and [#37](https://github.com/jamesvcc/qFT8PiBridge/issues/37) remain under review. The Pi 5 dedicated bridge connection remains unverified.

Radio Face replaces the V4 dashboard selector. Preview six independent areas, choose the update interval and inspect retained status. Existing orientations carry over. Back up the card before saving the new format. Panel timing, ghosting, shutdown and UPS behaviour await physical checks. See [bench notes](docs/display/RADIO_FACE.md).

## 1.1.0-beta.4 · 20 December 2026 · Field test only

- Known issues [#57](https://github.com/jamesvcc/qFT8PiBridge/issues/57) temporary status throttling and [#37](https://github.com/jamesvcc/qFT8PiBridge/issues/37) local name resolution after hotspot recovery.
- Show elapsed time during package work and explain the first V4 refresh. Reuse the successful package refresh for Java. Skip Pygame for the standard V4 configuration.
- Includes the V4 dashboards, manual network joining and confirmed Force update for reconnecting clients.
- A client connected on a Zero 2 W with V4. The Pi 5 failure remains unresolved. Compare identical clients and installed bridge versions before migration.

## 1.1.0-beta.3 · Branch build · 19 December 2026 · Field test only

- Refine Overview, navigation and bridge settings. Allow a confirmed service interruption for one receiving or idle client with fresh TX evidence. Retain physical RF inhibition and separate commissioning checks.
- Known limitation — dedicated 3.50 connections on iPhone and Mac await upstream investigation and physical retest.
- [#57](https://github.com/jamesvcc/qFT8PiBridge/issues/57) Handle HTTP 429 from the local qFT8 information API during maintenance. Wait briefly and re-read the complete status and health pair, up to three attempts; persistent throttling refuses maintenance. Never accept cached, missing or unsafe evidence.
- Upgrade the appliance before migrating qFT8. If the earlier Beta refuses the appliance update, follow the local installer instructions with RF inhibited and all clients disconnected. Keep the working bridge, card backup and SSH access.
- Isolated upstream 3.49 API and regression tests passed; physical migration and recovery qualification remain outstanding. Existing known issues [#37](https://github.com/jamesvcc/qFT8PiBridge/issues/37) and [#48](https://github.com/jamesvcc/qFT8PiBridge/issues/48) remain open.

## 1.1.0-beta.2 · 19 December 2026 · Field test only

- Use the upstream dedicated bridge JAR (qFT8 3.49 or later), downloaded from a stable versioned release and checked against its published SHA-256. Install Debian OpenJDK 21 Headless when required.
- Distinguish packages with the same version; verify bridge API identity after activation and preserve the older full package for recovery. Update shows the installed distribution.
- Restore the full package locally before returning to Main 1.0.0. Incompatible appliance rollback is refused while the dedicated bridge is active.
- RF-inhibited physical checks on Pi 5 and Zero 2 W, including USB CAT, audio, connected-client telemetry, upgrade and return to Main, remain outstanding. Use a spare card.
- Known issues remain: [#37](https://github.com/jamesvcc/qFT8PiBridge/issues/37) local name resolution after hotspot transition; [#48](https://github.com/jamesvcc/qFT8PiBridge/issues/48) clean Pi 5 installation retest. See [known issues](docs/KNOWN_ISSUES.md).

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

### Beta development · 20 December 2026

Join Wi-Fi manually using saved credentials. The experimental [V4 display guide](docs/manual/index.html#screens) covers five selectable dashboards and retained information. Test only on spare media. Physical qualification, outdoor legibility and measured battery savings remain outstanding.

### Beta development · Operator-ordered appliance updates

Force update can interrupt a reconnecting client with limited activity telemetry after confirmation of physical RF inhibition and disabled automatic TX. The appliance worker retains keying, health, offer, transport, shutdown and recovery checks. Use a normal update with the client closed once to acquire this behaviour.
