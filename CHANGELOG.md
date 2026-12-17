# Changelog

Record user-facing changes under Unreleased. Move them into a versioned section only when preparing an approved release.

## Unreleased

- Fix fresh installation order and duplicate name prefixes ([#48](https://github.com/jamesvcc/qFT8PiBridge/issues/48)). Collect answers before package work. Show progress and downloadable diagnostics.
- Apply bridge discovery name and TX audio level with idle checks and rollback. Apply display pages in one step. Add direct HDMI selection and retry on Lite.

## 1.0.0-rc.8 · 16 December 2026 · Beta

- Clarify battery flow when a charger is connected, split Station into four tasks, remove duplicate console addresses, align the three software cards and open help beside each label.

**Field test only.** Settings groups network and identity, display, and power and radio. Select a question mark to explain a field before changing it. HDMI Automatic keeps the station dashboard in view. Choose Network for connection codes.

Use a backup card. Inhibit TX, disconnect clients and keep independent access. On RC7 select Development only after the intended revision reaches main, or Beta after publication. Save the channel, check the revision and install. Reload and verify the running revision. Use Recover appliance if offered after interruption. Keep the original card for recovery.

HDMI images use simulated readings. Physical wake, HDMI output, phone scans, offline recovery and rollback still require field checks. A screen photograph can reveal a Wi-Fi password.

### Known issues

- [#31](https://github.com/jamesvcc/qFT8PiBridge/issues/31) RC3 hotspot joins can time out. Both Apple clients joined with PMF off on one Zero 2 W. Recheck offline bridge access before travel.
- [#37](https://github.com/jamesvcc/qFT8PiBridge/issues/37) If the local name fails after a switch, use the displayed IP on port 8080. Verify from another device after recovery.

## 1.0.0-rc.7 · 16 December 2026 · Beta

**Field test only.** Control the backlight, dim the image and set separate sleep delays for normal and battery use. Choose hotspot recovery delays. Review connection changes, recent power readings, bridge recovery guidance and update progress.

Use a backed-up card on a trusted network. Inhibit TX and disconnect clients. From RC6, choose Development for the merged main build or Beta once a candidate is published. Save the channel, check for updates and verify the offered revision before installing. Reload and check the running revision. For a failed switch use Recover appliance when offered. Keep independent access and a known working card.

Physical dimming of the backlight is unverified. Sleep uses the existing on/off line. No automatic shutdown or radio control is introduced. Phone scans, offline reconnects, physical wake, rollback and resource checks remain open.

### Known issues

- [#31](https://github.com/jamesvcc/qFT8PiBridge/issues/31) RC3 hotspot joins can time out. Both Apple clients joined with PMF off on one Zero 2 W. Recheck offline bridge access before travel.
- [#37](https://github.com/jamesvcc/qFT8PiBridge/issues/37) If the local name fails after a switch, use the displayed IP on port 8080. Verify from another device after recovery.

## 1.0.0-rc.6 · 16 December 2026 · Beta

The physical display shows the active network even with recovery paused. Scan Join Wi-Fi on home Wi-Fi or the hotspot and Open console on wired or wireless connections. A successful button switch keeps the new network. Web switches retain their two-minute trial. Update can wait for a busy installer and recover interrupted switches.

Back up the card, inhibit TX and close operating clients. RC5 and earlier need one local installation to replace the old worker. The installer recognises the original RC4 bridge unit and preserves unknown edits. With RC6 installed, use Update for compatible appliance releases including managed services. Keep the network and screen private. A photograph can reveal the home Wi-Fi password.

Physical scans, upgrades, recovery and endurance remain unqualified. See the revised manual for status symbols and recovery steps.

### Known issues

- [#27](https://github.com/jamesvcc/qFT8PiBridge/issues/27) Older RC1 instructions created an extra folder. Keep the existing checkout.
- [#31](https://github.com/jamesvcc/qFT8PiBridge/issues/31) RC3 hotspot joins can time out. Both Apple clients joined with PMF off on one Zero 2 W. Recheck offline bridge access before travel.
- [#32](https://github.com/jamesvcc/qFT8PiBridge/issues/32) If the panel clips an edge, use the alignment grid and adjust the memory window. All rotations need field checks.
- [#33](https://github.com/jamesvcc/qFT8PiBridge/issues/33) RC2 Terminal requires certificates. Install locally for the integrated Terminal or use SSH. Mobile and offline checks remain open.
- [#37](https://github.com/jamesvcc/qFT8PiBridge/issues/37) If the local name fails after a switch, use the displayed IP on port 8080. Verify from another device after recovery.
- [#38](https://github.com/jamesvcc/qFT8PiBridge/issues/38) If button presses do nothing, check the input profile and Buttons ready in Settings. Use Station while physical tests remain open.
- [#40](https://github.com/jamesvcc/qFT8PiBridge/issues/40) RC4 can give a generic TX warning after a lost link. Reconnect and disconnect normally. See offline repair if the fault persists.

## 1.0.0-rc.5 · 16 December 2026 · Beta

**Field test only.** Install locally in your existing checkout. Disable TX, disconnect operating clients, retain SSH by IP and back up the card first. The network helper, display inputs and maintenance worker require this local upgrade. The browser updater cannot replace them.

Join the protected hotspot with the phone camera and open the console using separate display codes. Diagnose lost client links without bypassing idle checks. Verify running revisions and compare equal-version updates safely. The bridge unit recognises intentional SIGINT exit 130. Unexpected exits retain restart handling. Shield the display. Field qualification remains open.

### Known issues

- [#25](https://github.com/jamesvcc/qFT8PiBridge/issues/25) Older Beta builds may hide tag differences. Compare revisions if lookup fails.
- [#26](https://github.com/jamesvcc/qFT8PiBridge/issues/26) Older verification misses revision differences. Compare the installed and running builds after upgrade.
- [#27](https://github.com/jamesvcc/qFT8PiBridge/issues/27) Older RC1 instructions created an extra folder. Keep the existing checkout.
- [#31](https://github.com/jamesvcc/qFT8PiBridge/issues/31) RC3 hotspot joins can time out. Both Apple clients joined with PMF off on one Zero 2 W. Recheck offline bridge access before travel.
- [#32](https://github.com/jamesvcc/qFT8PiBridge/issues/32) If the panel clips an edge, use the alignment grid and adjust the memory window. All rotations need field checks.
- [#33](https://github.com/jamesvcc/qFT8PiBridge/issues/33) RC2 Terminal requires certificates. Install locally for the integrated Terminal or use SSH. Mobile and offline checks remain open.
- [#37](https://github.com/jamesvcc/qFT8PiBridge/issues/37) If the local name fails after a switch, use the displayed IP on port 8080. Verify from another device after recovery.
- [#38](https://github.com/jamesvcc/qFT8PiBridge/issues/38) If button presses do nothing, check the input profile and Buttons ready in Settings. Use Station while physical tests remain open.
- [#40](https://github.com/jamesvcc/qFT8PiBridge/issues/40) RC4 can give a generic TX warning after a lost link. Reconnect and disconnect normally. See offline repair if the fault persists.

## 1.0.0-rc.4 · 16 December 2026 · Beta

**Field test only.** Install locally in your existing checkout. Disable TX, disconnect operating clients, retain SSH by IP and back up the card first. The network helper, display inputs and maintenance worker require this local upgrade. The browser updater cannot replace them.

- Refresh Avahi on return to the LAN and check the local IPv4 answer.
- Keep WPA2-CCMP with PMF disabled for the appliance hotspot. Nearby devices can force disconnection.
- Enable verified display wiring locally, show button readiness and support a held network shortcut with two-minute recovery.
- Include filtered discovery and hotspot events in support archives.

### Known issues

- [#25](https://github.com/jamesvcc/qFT8PiBridge/issues/25) An equal-version Beta can hide an older revision. Compare the installed revision with the tag.
- [#26](https://github.com/jamesvcc/qFT8PiBridge/issues/26) Installer verification checks service health. Check REVISION separately.
- [#27](https://github.com/jamesvcc/qFT8PiBridge/issues/27) Older RC1 instructions created an extra folder. Keep the existing checkout.
- [#31](https://github.com/jamesvcc/qFT8PiBridge/issues/31) RC3 hotspot joins can time out. Both Apple clients joined with PMF off on one Zero 2 W. Recheck offline bridge access before travel.
- [#32](https://github.com/jamesvcc/qFT8PiBridge/issues/32) If the panel clips an edge, use the alignment grid and adjust the memory window. All rotations need field checks.
- [#33](https://github.com/jamesvcc/qFT8PiBridge/issues/33) RC2 Terminal requires certificates. Install locally for the integrated Terminal or use SSH. Mobile and offline checks remain open.
- [#37](https://github.com/jamesvcc/qFT8PiBridge/issues/37) If the local name fails after a switch, use the displayed IP on port 8080. Verify from another device after recovery.
- [#38](https://github.com/jamesvcc/qFT8PiBridge/issues/38) If button presses do nothing, check the input profile and Buttons ready in Settings. Use Station while physical tests remain open.

## 1.0.0-rc.3 · 15 December 2026 · Development

- Check hotspot address ownership and show associated device counts where available.
- Select the TFT memory window independently of rotation and check alignment.
- Integrate a Linux terminal on the existing HTTP origin. Local installation required. Passwords and traffic are unencrypted.

### Known issues

- [#25](https://github.com/jamesvcc/qFT8PiBridge/issues/25) Compare tag and running revision for equal-version Beta builds.
- [#26](https://github.com/jamesvcc/qFT8PiBridge/issues/26) Verify the active revision independently after installation.
- [#27](https://github.com/jamesvcc/qFT8PiBridge/issues/27) Keep the existing checkout when following older RC1 guidance.
- [#31](https://github.com/jamesvcc/qFT8PiBridge/issues/31) Mac hotspot joins can time out. Retain wired access and confirm the client address before leaving home.
- [#32](https://github.com/jamesvcc/qFT8PiBridge/issues/32) Replacement TFTs can show stray rows. Use the alignment grid and restore the previous window if necessary.
- [#33](https://github.com/jamesvcc/qFT8PiBridge/issues/33) The RC2 Terminal requires certificates. Use SSH until the integrated login is installed and checked.

## 1.0.0-rc.2 · 15 December 2026 · In development

### Added

- Optional Terminal workspace with independent HTTPS login, an SSH-backed interactive terminal and local setup. Off by default.

### Changed

- Keep mode and activity visible across qFT8 modes. Time FT4 and FT8 from the synchronised station clock. Align disclosure rows in Radio, Station and Settings.

### Known issues

- [#25](https://github.com/jamesvcc/qFT8PiBridge/issues/25) Compare revisions when Beta reports the same version.
- [#26](https://github.com/jamesvcc/qFT8PiBridge/issues/26) Verify the active revision separately.
- [#27](https://github.com/jamesvcc/qFT8PiBridge/issues/27) Keep the existing checkout when following older RC1 instructions.


- Document the [RC1 update and verification workarounds](docs/KNOWN_ISSUES.md) in setup, maintenance and recovery. The original RC1 assets are unchanged. The updater and installer fixes remain open.

## 1.0.0-rc.1 · 15 December 2026 · Field release

### Known issues

- [#25](https://github.com/jamesvcc/qFT8PiBridge/issues/25) Beta can report an earlier build as current. Check the published revision `7c3bafa8` on Update.
- [#26](https://github.com/jamesvcc/qFT8PiBridge/issues/26) Installer verification checks availability only. Compare the checkout, active revision and console after upgrading.
- [#27](https://github.com/jamesvcc/qFT8PiBridge/issues/27) Archived RC1 manuals suggest a second checkout. Use [in-place recovery](https://jamesvcc.github.io/qFT8PiBridge/#recovery) in `~/qFT8PiBridge`.

### Changes


- Add a private hardware report in Station and a standalone sampling utility for new and existing installations.
- Recognise release candidates on Beta and keep Stable on final releases. Beta 1 needs a local upgrade.
- Verify extracted upstream files on reuse and bound staging space. Older caches require one verified reference download.
- Refresh the field handbook, privacy instructions, upgrade guidance and picker layouts. Allow owner-approved Development and Beta field releases before physical qualification. Stable still requires full sign-off.

- Block disruptive changes on conflicting bridge readings, expire stale console data and check again before a Wi-Fi switch.
- Recover the previous appliance and bridge together after an interrupted local upgrade. Reject redirected recovery targets.
- Restrict console reads to recognised local addresses, reject ambiguous requests and stream offline manual downloads.

- Adopt the permanent engineering standard, extend documentation and browser checks and require candidate evidence before publishing.

- Refresh the online handbook styling, navigation and illustrations automatically when their contents change.

- Add the searchable field edition with numbered console examples, connection diagrams and a portrait cover. Preserve the original Beta 1 downloads.

## 0.9.0-beta.1 · 14 December 2026

- Keep the radio and client summary visible on Overview. Show live receive level, FT8 slot timing, Wi-Fi strength, decodes and TX state when available.

- Collect a filtered, local support ZIP from Station. Add portable Wi-Fi, QR codes, clock correction and station controls.
- Discover the latest stable upstream ARM64 package, require user-selected credentials on setup and offer Stable, Beta and Development appliance channels.
- Estimate the Waveshare C battery automatically using the 1,000 mAh preset.
- Include the complete manual offline and on GitHub Pages with A4, Letter and EPUB editions.

## Earlier development

- Put live radio activity on Overview, combine equipment checks under Station and group software maintenance under Update.
- Move configuration to Settings. Add hotspot and qFT8 3.47 password changes. Run the installer locally once to refresh the maintenance helper.
- Smooth battery time over five minutes. Remove discharge recording, CSV downloads, trend buffers and session investigation panels. Restart the optional power service after installation.

- Show live qFT8 sessions on Overview, Bridge and the Radio display. [Enable local status on qFT8 3.47](docs/architecture/BRIDGE.md#local-status-on-qft8-347).

- Allow updates while Linux finishes closing released bridge sockets. Run the local installer once to update the maintenance worker.
- Identify connections blocking updates on Bridge, Settings and System. Refresh availability from the same TCP snapshot as the connection count.
- Add confirmed updates under System, Bridge and Settings. Offer the approved qFT8 3.47 ARM64 archive separately from appliance updates. See [update access and recovery](docs/UPDATES.md).
- Add a graphical station overview, system gauges, network recovery details and fault-first diagnostics. Show page position and resource bars on the Pi. Recheck the console after rollback and restart outage timing after failed network observations.
- Show battery level and charging on the console and local display. Save a discharge run as CSV from **Power**. See the [field tests](docs/power/QUALIFICATION.md).

- Keep **Start from full** visible on the Power page. Show the charging current or the reason a new estimate cannot start.

- Retain UPS discharge estimates through brief charging readings, short gaps and eligible same-boot monitor restarts. Add dated diagnostics, recent load confidence and a four-hour trend. Update the optional [power service unit](docs/power/COMMISSIONING.md) for restart recovery.

- Keep the new recovery hotspot password out of rotation command output. Use the existing private recovery file to retrieve it.

- Add a user-confirmed full-charge reference, estimated charge and runtime on the console and display, and 15 minutes of UPS trends. Restart the optional power and display services after upgrading.

- Establish a new open-source project foundation, documentation structure, contribution policies and repository validation.
- Adopt GNU GPL version 3 or later (GPL-3.0-or-later) for the project and future original contributions.
- Standardise source headers, copyright attribution and GPL notices; validate applicable files in CI.
- Establish the G5JCC personal brand, scalable identity graphics, accessible colour themes and typography standards.
- Begin 0.1.0 development: supervised bridge, pinned upstream download, passive console and a single installer; physical qualification outstanding.
- Add independent hotspot recovery, shared display renderer and manual build-only workflow.
- Fix upstream launcher permissions for the dedicated bridge account on fresh and repeated installs; reset failed services and report verification evidence before rollback.
- Generate shorter unambiguous recovery passwords, verify the loaded NetworkManager secret, and add explicit offline-profile password rotation.

- Add the canonical G5JCC display icon and four adaptive vector splash layouts, shared across the image, HDMI and experimental ST7789 backends. Automatic boot service wiring remains pending hardware qualification.

- Add rotating live display pages, passive host metrics, fault/recovery priority, model-based redraw suppression and an opt-in independent boot display service. Physical drivers remain unqualified.

- Add optional configurable GPIO button gestures, navigation, pause and backlight sleep/wake; handle SIGTERM and Ctrl+C cleanly. Hardware input qualification remains pending.

- Add an opt-in Waveshare UPS HAT (C) INA219 measurement probe and decoding tests; no automatic shutdown or estimated charge/runtime yet.

- Add opt-in live UPS service, explicit shunt calibration, expiry-aware power status, display page and console cards; no automatic shutdown.

- Add dedicated Power and System console views and a shared live UPS voltage/direction display indicator, without speculative battery percentages or runtime.

- Add protected local display preference transactions, browser settings preview, revision checks, private backup and failed-activation rollback; retain the read-only HTTP boundary.

- Honour the no-authentication appliance decision: optional direct browser display preferences, persistent atomic storage, previous-version restore, scoped LAN requests and live display updates; no privileged endpoint.

- Add persistent browser appliance identity and passive hardware inventory, without hostname, radio, wiring or network changes.

- Add browser display output catalogue, managed local/virtual/headless switching, ST7789 orientation, existing input mapping and runtime fallback reporting.

- Add browser UPS monitoring preferences with persisted calibration, nominal capacity, bounded polling, advisory-only low-voltage warnings and runtime acknowledgement.

- Add passive bridge TCP evidence, browser-staged bridge configuration and local revision-checked bridge maintenance with connection guard and rollback; no remote radio restart or TX activation.

- Add layered USB radio and ALSA inventory plus optional bridge-account audio endpoint observation, with explicit stale, null and monitor states; no device opening or radio commands.
