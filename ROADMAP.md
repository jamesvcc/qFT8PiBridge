# qFT8PiBridge roadmap

## RC8 · Console and HDMI field candidate

Settings groups network and identity, display, and power and radio. Select a question mark to explain a field before changing it. HDMI Automatic keeps the station dashboard in view. Choose Network for connection codes.

[Console audit](docs/RC8-CONSOLE-AUDIT.md) · [RC8 to RC9 test sheet](docs/RC8-FIELD-TESTS.md) · [HDMI example](docs/manual/panel-hdmi.png)

HDMI images use simulated readings. Physical wake, HDMI output, phone scans, offline recovery and rollback still require field checks. A screen photograph can reveal a Wi-Fi password.

## RC7 · Field development

Control the backlight, dim the image and set separate sleep delays for normal and battery use. Choose hotspot recovery delays. Review connection changes, recent power readings, bridge recovery guidance and update progress.

Physical dimming of the backlight is unverified. Sleep uses the existing on/off line. No automatic shutdown or radio control is introduced. Phone scans, offline reconnects, physical wake, rollback and resource checks remain open. Confirm both open network issues on the intended clients before closure.

[RC1 release notes](https://jamesvcc.github.io/qFT8PiBridge/#release-100-rc1) · [Known issues](docs/KNOWN_ISSUES.md) · [Operator manual](https://jamesvcc.github.io/qFT8PiBridge/) · [Report a problem](https://github.com/jamesvcc/qFT8PiBridge/issues/new/choose)

RC4 focuses on local discovery, portable hotspot recovery and physical controls. Prove the return home after three switches.

### RC2 · Console and Terminal

- Keep qFT8 as the operating interface. Check mode and activity with FT4, FT8, SSB, unknown and limited clients. Review expanded panels, keyboard use, zoom and mobile layouts in both appearances.
- Exercise the integrated HTTP Terminal on isolated networks with a Zero 2 W and Pi 5. Check denied origins, SSH host-key changes, disconnects, idle expiry and memory under load. Confirm a default installation has no listener on 8443.

### RC3 · Upgrades, recovery and field evidence

- Rehearse in-place installation, interrupted maintenance, update history and rollback. Design an encrypted backup and restore with an operator-selected password and verify credentials, network and display preferences on spare media.
- Repeat offline hotspot, recovery, client and accessibility checks. Audit diagnostic ZIP privacy, documentation and release automation before Stable.

- [#25](https://github.com/jamesvcc/qFT8PiBridge/issues/25) Distinguish two builds of the same version without offering a downgrade. Test a missing tag and an unavailable comparison.
- [#26](https://github.com/jamesvcc/qFT8PiBridge/issues/26) Show intended, installed and running revisions after installation. Detect stale services and explain legitimate checkout differences after console updates.
- [#27](https://github.com/jamesvcc/qFT8PiBridge/issues/27) Confirm the corrected in-place procedure ships in every edition. Repeat the upgrade and check retained settings.

### Field and release evidence

| Milestone | Operator outcome | Evidence needed to move on |
| --- | --- | --- |
| 0.9 Beta 1 | Install a station, see live radio status, manage it locally and collect diagnostics. | Reproducible software checks, offline handbook and downloadable release assets. |
| RC1 portable checks | Arrive on site, power up, join the hotspot, operate and reconnect at home. | Clean Zero 2 W installation, offline boot, failed Wi-Fi trial and recovery, both sharing and bridge-only clients, offline ZIP and manual checks. |
| RC1 equipment checks | Know which combinations have been tried. | Published hardware matrix, USB reconnects, outdoor screen and button checks and interrupted updates on spare media. |
| 1.0 RC1 | Upgrade from Beta 1 without losing a working station. | Clean install and upgrade rehearsals, credential and profile retention, rollback, privacy review and handbook checks against shipped controls. |
| 1.0 | Choose a supported configuration with a documented recovery path. | Resolve release blockers and publish tested combinations, remaining restrictions and repeatable recovery results. |

## Documentation at each milestone

The [field edition](https://jamesvcc.github.io/qFT8PiBridge/) covers the first beta. Next, validate hotspot recovery on the portable station, check the book on Apple devices and compare the illustrated panels with field observations. Each later hardware addition needs a verified profile, connection diagram, recovery procedure and operator example. See the [acceptance record](docs/author/ACCEPTANCE.md).

## What to record in the field

Include the Pi model, OS, appliance and qFT8 versions, radio, USB arrangement, screen and power supply. Describe the expected result, what happened and whether you could reproduce it. Check the support ZIP before sending it privately. Keep passwords, locations and station records out of public reports.

## Scope

The operating client owns contacts and transmission. The appliance provides connectivity, status, configuration and recovery. New display drivers and other UPS profiles need verified hardware data before joining the supported list.

## Governance remediation · 14 December 2026

Use [the compliance register](docs/standards/COMPLIANCE.md) for findings, evidence and closure. The priorities below define work order, not promised release dates.

1. **P0 · Before qualifying a release.** Exercise RF inhibition, late connection races, private network isolation, sensitive operations and interrupted upgrades on recoverable media. Review owner and exact-revision publication guards independently. Keep unresolved mandatory checks blocking.
2. **P1 · Before capability claims.** Benchmark Zero 2 W and Pi 5. Qualify the hotspot round trip, USB reconnection and panels. Review accessibility, print, Apple Books, support redaction, upstream compatibility, dependencies and licences. Decide how non-beta prerelease tags should reach operators.
3. **P2 · Ongoing.** Recheck live protections, authorship, historical downloads, credentials and equipment evidence after relevant changes. Record retests against the actual candidate.

## Field qualification from RC1 to Stable

Follow the [current findings](docs/standards/RESILIENCE.md) and [Golden Path](docs/standards/FIELD-ACCEPTANCE.md). Priorities are physical maintenance interlocks, recovery on spare media, trusted-network isolation, reference radio and display coverage, and independent review. Candidate selection follows evidence on one frozen revision. No date or additional hardware support is promised.

## RC4 priority order · 16 December 2026

First establish offline Mac, iPhone and iPad reachability from association through address allocation to the console and bridge. Then check the replacement screen across all rotations and the embedded Terminal across keyboard and touch devices. Keep the earlier upgrade, recovery and privacy milestones open.

- [#25](https://github.com/jamesvcc/qFT8PiBridge/issues/25) Compare tag and running revision for equal-version Beta builds.
- [#26](https://github.com/jamesvcc/qFT8PiBridge/issues/26) Verify the active revision independently after installation.
- [#27](https://github.com/jamesvcc/qFT8PiBridge/issues/27) Keep the existing checkout when following older RC1 guidance.
- [#31](https://github.com/jamesvcc/qFT8PiBridge/issues/31) Mac hotspot joins can time out. Retain wired access and confirm the client address before leaving home.
- [#32](https://github.com/jamesvcc/qFT8PiBridge/issues/32) Replacement TFTs can show stray rows. Use the alignment grid and restore the previous window if necessary.
- [#33](https://github.com/jamesvcc/qFT8PiBridge/issues/33) The RC2 Terminal requires certificates. Use SSH until the integrated login is installed and checked.

- [#37](https://github.com/jamesvcc/qFT8PiBridge/issues/37) If the local name fails after a switch, use the displayed IP on port 8080. Verify from another device after recovery.
- [#38](https://github.com/jamesvcc/qFT8PiBridge/issues/38) If button presses do nothing, check the input profile and Buttons ready in Settings. Use Station while physical tests remain open.

## RC5 · 16 December 2026

Join the protected hotspot with the phone camera and open the console using separate display codes. Diagnose lost client links without bypassing idle checks. Verify running revisions and compare equal-version updates safely. The bridge unit recognises intentional SIGINT exit 130. Unexpected exits retain restart handling. Pending field checks include camera scans, actual display clear on network change, interrupted upgrade and idle recovery on both reference boards.

## RC6 · 16 December 2026

The physical display shows the active network even with recovery paused. Scan Join Wi-Fi on home Wi-Fi or the hotspot and Open console on wired or wireless connections. A successful button switch keeps the new network. Web switches retain their two-minute trial. Update can wait for a busy installer and recover interrupted switches.

Back up the card, inhibit TX and close operating clients. RC5 and earlier need one local installation to replace the old worker. The installer recognises the original RC4 bridge unit and preserves unknown edits. With RC6 installed, use Update for compatible appliance releases including managed services. Keep the network and screen private. A photograph can reveal the home Wi-Fi password.

Development only. Revised panel illustrations and Update views use fixtures. Verify phone scans, button persistence, lock contention, power loss, rollback and screen reader access on hardware before qualification.
