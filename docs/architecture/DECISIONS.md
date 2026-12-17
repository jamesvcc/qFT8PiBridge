# Approved design baseline

Approved 13 December 2026: the minimum board is Raspberry Pi Zero 2 W (512 MB), not just boards above it. Target Trixie ARM64 on Zero 2 W, Pi 3 B/B+/A+, Pi 4, Pi 400, Pi 5, Pi 500/500+, and applicable Compute Modules 3/3+/4/4S/5 with appropriate carriers; memory and Wi-Fi hardware qualification is required. Original Pi Zero/1/2 and Pico are excluded from the initial target. 32-bit OS and other OS releases require separate qualification. Pi 5 with IC-7300 MKII is the first reference; Zero 2 W is a mandatory resource and recovery gate. QMX+ and native HDMI are further mandatory reference tests.

The upstream program owns radio operation. The appliance supplies separate systemd services, passive inventory, one status contract, local web and display presentation, and independent network recovery. Preserve existing network profiles. Do not open competing CAT/audio handles. Unknown and stale data are not healthy. GPL-3.0-or-later applies to original code; qFT8 v3.46 is separately obtained from its author after accepting upstream terms. No upstream binary is distributed here. Information API planned for 3.47 is not verified; do not send its speculative flags.

First increment: stdlib Python read-only HTTP console (no external runtime web dependency, small memory footprint), separate bridge user with PipeWire, one installer, pinned upstream package, versioned appliance files. Trusted private LAN only. No administrative browser writes until a protected maintenance boundary is implemented. Upstream credentials are not returned by the console. Independent NetworkManager recovery provisions only an inactive WPA2 hotspot, preserves all existing profiles and uses bounded no-address fallback, with a physical force marker. Manual return uses a deliberate reboot in this first increment; checkpointed console network changes are pending. Subsequent increments: shared status display and replaceable panel/HDMI backends; verified information adapter; protected settings; single-source PDF/EPUB release pipeline; physical qualification. Do not claim unimplemented capability.

Use the existing brand tokens, source headers and CI. Main only permanent branch. Begin at 0.1.0 development; no publication without authorisation. No mandatory reboot for software-only changes.

The first display increment has a shared image renderer, image-file backend and native desktop HDMI backend; hardware-specific drivers and automatic kiosk startup are pending. The initial manual uses one HTML source, served offline and converted by CI into PDF and EPUB. Source and manual artifacts are dry-run outputs; publication and deployable release bundles remain pending.

Boot activation recovery uses a stable root helper independent of the application and networking. A pending upgrade selects the previous release before runtime services start; an interrupted first installation fails closed until rerun. Unit-definition changes are refused by this initial installer rather than applied without a migration transaction.

The first dedicated driver is an opt-in ST7789 backend with explicit GPIO chip, line offsets, SPI bus/chip-select and native geometry. No fixed pin profile is activated by default; exact panel commissioning and automatic startup remain pending.

The display controller uses shared snapshot data and rotates through four pages, prioritising unavailable telemetry, bridge faults and recovery. Host health readings are passive and explicitly unknown if unavailable. An opt-in systemd service runs as the unprivileged appliance account and starts the shared splash before live data, with no reverse dependency from the bridge. Default output is a virtual image; explicit hardware permission and driver qualification precede physical boot use. No firmware or network settings are changed by display configuration.

Optional physical input is separate from the display backend. A validated GPIO input profile maps debounced gestures to presentation actions only; no CAT, TX or system administration actions are exposed. The ST7789 backlight can be switched on/off; PWM brightness requires a separate qualified capability. Fault and recovery pages take precedence over sleep.

Power integration begins with explicit hardware selection and a standalone measurement-only backend. The Waveshare C probe derives signed current from shunt voltage without calibration writes; no estimated charge, runtime or shutdown policy is enabled until battery characteristics and measurements are physically validated.

The Waveshare C documentation gives conflicting shunt values (FAQ 0.1 ohm, schematic R9 0.01 ohm). Explicit hardware calibration is required for current and power; unknown calibration still allows voltage and conservative direction readings. The optional unprivileged UPS service publishes expiring snapshots; the shared collector never opens I2C directly. A configured UPS adds a display page and console cards. No shutdown or state-of-charge estimate is enabled.

Power and host health have dedicated read-only console views. The physical display header indicates voltage and charge direction (not state of charge). All views consume the existing shared snapshot; browser management writes remain deferred to a protected configuration boundary.

The [protected configuration boundary](SETTINGS.md) starts with a read-only browser preview and local administrator transaction for display preferences. No remote privileged action is available. The installer lock, optimistic preference revision, private backup and failed-restart rollback protect the existing setup; full boot transaction and physical acceptance remain future work.

Owner decision: no authentication or login, no management token, one port. The optional browser-write increment permits only unprivileged display preference updates, with validated payload, same-origin/Host checks, private-LAN peer restriction, revision checks, one-version restore and atomic persistence. These controls do not authenticate LAN users. Hardware, radio, network and privileged operations remain outside scope.

Appliance identity is a presentation-only name and optional callsign, persisted separately from display preferences with the same LAN-only unauthenticated boundary. Hardware inventory reports configuration separately from detected device nodes; no GPIO, I2C or SPI probing occurs and no hardware configuration is changed.

Display hardware preferences select the already commissioned output, virtual image or headless output, with ST7789 rotation and existing button mappings. An opt-in managed display runtime releases the old output, opens the selected backend and reports actual selection or virtual fallback. The web console never edits GPIO wiring, enables interfaces or grants device permissions.

Power management preferences are bounded to the commissioned UPS, optional sampling pause, explicit calibration, nominal capacity, sampling interval and advisory voltage threshold. The monitor independently acknowledges configuration revisions. No physical battery control or automatic shutdown is implemented.

Bridge management separates passive TCP observations from upstream session state. The original local activation policy was superseded on 17 December 2026. A local, explicitly idle and physically RF-inhibited maintenance command validates the bridge environment, checks revision and service-owned listener/connection evidence, retains previous settings and attempts rollback. No browser radio-control or restart action is exposed.

Layered radio diagnostics associate USB serial and ALSA candidates by sysfs parent topology without opening devices. An optional audio observer uses the existing bridge account's PulseAudio-compatible server to read endpoint lists and defaults only. Snapshot expiry prevents stale evidence; null and monitor endpoints remain distinct from USB endpoints. No upstream CAT or audio selection contract is assumed.

The [discharge tracker](README.md#battery-estimates) adds explicit full-charge confirmation, a time-weighted load estimate and bounded voltage and power trends. Confirmation uses the existing UPS endpoint, a fresh monitor reference, a matching configuration revision and a 12-second request lifetime. Older settings and snapshots remain readable. See [commissioning](../power/COMMISSIONING.md#estimate-charge-and-runtime) for reference conditions and reset behaviour.

## Confirmed console updates

On 14 December 2026 the owner selected direct confirmation from the trusted LAN console for updates to the current OS packages, qFT8 and qFT8PiBridge. This extends the earlier preference-only design. The [maintenance helper](../UPDATES.md) runs separately so a console restart cannot terminate its own update. Settings access remains separate. No login, general shell, reboot or additional TCP port is introduced.

## Read-only bridge status

The collector reads [local status](BRIDGE.md#local-status-on-qft8-347) from 127.0.0.1 port 13502 using GET requests to /status and /health. Responses are limited to 64 KiB and checked against the Pi clock within 15 seconds. Only API v1 bridge status for port 13498 is accepted. The console receives selected fields. Station identity, location, QSO details and raw errors stay out of this feed.

One connected client must report status sharing before operating data appears. A missing server leaves the existing Linux observations available. Update eligibility still uses independent TCP checks. The optional service override keeps older bridge installations working.

## Operator console and password changes

Six operator pages replace separate Linux inventory and diagnostic views. The support API remains available. The monitor retains a bounded five-minute load calculation and restart checkpoint without a discharge archive.

[Password changes](SETTINGS.md#passwords) use the existing privileged socket and installer lock. The worker restricts each request to one target. NetworkManager loads the hotspot key from a private profile. The bridge uses the QFT8_BRIDGE_PASSWORD environment option documented by the 3.47 bridge help. A separate drop-in preserves the local information server and TX configuration. Neither path returns the secret or puts it in process arguments or update history.

## Current precedence and governance · 14 December 2026

The owner directed integration of the [permanent standard](../../PROJECT_STANDARD.md) before other changes. The historical entries above describe increments. For current operation the following takes precedence.

- The installer discovers the latest eligible stable ARM64 upstream build and checks its digest. The v3.46 pin and planned API statements are historical. The v1 adapter is GET-only on device port 13502. Client telemetry is optional.
- The trusted private console on 8080 allows the scoped confirmed operations described in UPDATES.md. It has no login. Bridge and hotspot secrets are separate. Preserve private network checks and independent worker validation.
- The Waveshare C R010 profile uses 1,000 mAh and advisory estimates. No automatic shutdown. Estimates and partial field observations do not certify endurance.
- The first beta is published. The later field edition lives on main. Historical downloads remain immutable. The updater recognises stable and beta versions. Publication syntax also permits dev, alpha and rc tags. Their update-channel behaviour needs a separate owner decision before use.
- Retain both existing protected checks. Put additional validation inside them. The source fingerprint and recorded decision guard accidental drift. They cannot authenticate a reviewer. Owner dispatch remains distinct from merge. No application behaviour or new release is authorised by this governance change.

## Station maintenance · 15 December 2026

The privileged worker takes its own read-only sample from the device-only qFT8 endpoint and checks listener ownership. Browser state can explain a refusal but cannot authorise a change. An idle 3.47 bridge reports null client-only activity and arming fields when disconnected. Accept that combination only with explicit zero clients, a healthy listener, a false keyed flag and no contradictory activity. Unknown required facts block disruption. Only the interactive installer supports migration from a pre-3.47 bridge or a locally stopped service with an empty socket table. The operator must independently inhibit TX. qFT8 has no atomic reservation spanning the check and service transition.

A local upgrade records the previous pair before either link changes. The standalone boot helper validates both paths and can repeat the selection after interruption. Keep compatibility with a single-component worker record. This covers runtime selection only. Changes to packages, helpers, service configuration and passwords require separate recovery. Do not extend automated actions to power or radio control.

## RC1 scope and hardware observations · 15 December 2026

The owner pre-authorised 1.0 RC1 publication once the required evidence passes. Target v1.0.0-rc.1 directly. Consolidate intermediate beta milestones into internal qualification. This decision provides release permission without waiving mandatory tests, independent review or the owner-only dispatch policy. The Beta feed now accepts RC tags and finals in semantic order. Stable remains final-only. The earlier worker requires one local migration. Cache validation uses an archive SHA-256 and a separate fingerprint of the extracted tree. An older cache must first be compared with a trusted download.

Reuse existing observations for a contributor report, separate from support journals. The unprivileged console and command share a fixed schema. The standalone path works from a checkout without a service. Limit repeated samples to the local command. Never include free text in the ZIP or automatically upload a report. A participant's report may inform manual review. It cannot populate a qualification gate, authorise maintenance, certify a device or trigger a hardware action.

## 15 December 2026 · Owner decision on field releases

The owner authorised Development and Beta publication on explicit instruction before physical qualification. This includes RC1 on Beta. The nine-gate dossier and independent qualification sign-off apply to Stable. Keep software, security, documentation, integrity and operational safeguards for every build. Preserve outstanding findings and the original permanent standard. See [release control](../standards/RELEASE.md).

## 15 December 2026 · Defect traceability

Track confirmed public defects as GitHub issues labelled `bug`. Require matching links and operator guidance in the current changelog and handbook release chapter before publication. Keep security disclosures private under SECURITY.md. Preserve the original release assets and record subsequent corrections as dated errata.

## 15 December 2026 · Reading RC1 defect evidence

Use GitHub Issues for live defect status, the RC1 assessment for evidence and the [known issues guide](../KNOWN_ISSUES.md) for operator decisions. Distinguish an earlier checkout, an active deployment and the console report. Historical engineering findings keep their original dates and dispositions.

## Owner amendment · 15 December 2026 · §§6–7

The owner authorises Terminal as a seventh workspace with a full interactive Linux shell only in a separately authenticated, encrypted service. This supersedes the shell prohibition solely for that service. The archived standard remains verbatim. The trusted LAN HTTP console must never accept shell input, issue login tokens, embed a credential form or proxy terminal traffic. Keep the authenticated page top-level and independent of console updates. Preserve all other safety and release gates.

## Superseding owner decision · 15 December 2026 · RC3

The owner explicitly accepts HTTP for the integrated interactive Terminal. This replaces the earlier HTTPS requirement for Terminal in sections 6 and 7. Use the same private port 8080 with no external tab, certificate, extra management account or Internet dependency. Keep the ordinary console login-free. Require an existing non-root Linux login through pinned loopback SSH, exact Host and Origin checks, resource limits and disconnection cleanup. HTTP exposes credentials, output and session integrity to network interception. Use an isolated network. Do not expose either interface publicly.

## 15 December 2026 · Merge authority

The owner explicitly approved PR #34 and delegated future protected merges of owner-requested changes to Codex without a second owner prompt. The scope and checks are recorded in AGENTS.md. The RC3 HTTP Terminal remains an approved design decision. A new security exception needs an owner decision. Retain the existing branch rules and owner-only release workflow.

## 15 December 2026 · Fixed portable hotspot security (#31)

The owner selected a single WPA2-PSK / RSN / CCMP profile with PMF disabled on all appliance hotspots. There is no installer, CLI or browser mode selector. Preserve this policy on migration, rename and password rotation. Never apply it to saved client Wi-Fi profiles. The trusted private field-use model accepts reduced protection against forged disconnects. This does not authorise an open hotspot or public console exposure.

On RC3, a Zero 2 W on Trixie issued two leases and served the console after password rotation with PMF disabled. Restoring optional PMF with the same credentials produced no leases. This is evidence for this unit only. Track further physical qualification in #31.

## RC4 · 16 December 2026

Use the existing local maintenance socket for a held display gesture, with a separate request unavailable to HTTP, installer locking, station idle checks and the same trial rollback as Station. No arbitrary profile or command comes from GPIO. Confirm reference wiring locally. On LAN return reannounce with Avahi, probe IPv4 via avahi-utils and limit repeated restarts. Never reset NetworkManager to repair discovery.

## RC5 · 16 December 2026

The owner requested native phone Wi-Fi joining. Only the physical display receives the active recovery profile through a local request checked against its systemd main PID. No home key, virtual image, HTTP credential route or stored code. Treat physical access as permission to join. Trust the installed display process. Keep bridge login separate. Preserve maintenance refusals and rely on upstream recovery. Exit 130 was observed after a deliberate SIGINT. Force restart on unexpected 130 under the existing rate limit.

## RC6 · 16 December 2026

The physical display shows the active network even with recovery paused. Scan Join Wi-Fi on home Wi-Fi or the hotspot and Open console on wired or wireless connections. A successful button switch keeps the new network. Web switches retain their two-minute trial. Update can wait for a busy installer and recover interrupted switches.

Back up the card, inhibit TX and close operating clients. RC5 and earlier need one local installation to replace the old worker. The installer recognises the original RC4 bridge unit and preserves unknown edits. With RC6 installed, use Update for compatible appliance releases including managed services. Keep the network and screen private. A photograph can reveal the home Wi-Fi password.

Owner decision superseding hotspot-only codes and runtime-only updates. Keep keys on the physical display path and out of HTTP, logs and image previews. A reviewed channel revision can supply privileged helpers and units. Protect the repository and use Development only on a spare card. Preserve exclusive installation and station safety checks.

## Battery scope · 16 December 2026

The owner removed battery endurance testing, battery calibration work and improvements to remaining runtime estimates based on measured consumption from the roadmap and release criteria. Existing UPS monitoring, sensor settings, warnings and runtime estimates remain unchanged. Historical measurements remain evidence only. No battery life claim follows from this change.

## RC7 · Field development

Preserve commissioned GPIO ownership. Use the existing binary line for sleep, with image dimming in the renderer only. Keep one-shot commands separate from saved preferences for RC6 rollback. Sample connection types and UPS power in bounded memory. Store ten installation outcomes without shell output. Only an explicit restart through the existing idle checks can interrupt a bridge session.

## 16 December 2026 · Fixed monitor and operator focus

The owner chose a fixed HDMI dashboard and removal of nonessential detail. Automatic on HDMI holds the dashboard while TFT navigation stays unchanged. Network selection, recovery, faults and stale samples take precedence. No credentials enter the dashboard or the capture fixtures. Remove redundant presentation rather than collecting extra telemetry. Local field help uses fixed text. No change to trusted LAN permissions, the update worker, terminal transport or radio control.

## RC8 console feedback · 16 December 2026

Clarify battery flow when a charger is connected, split Station into four tasks, remove duplicate console addresses, align the three software cards and open help beside each label. Treat battery direction and charger presence independently. Keep the console QR for other devices. Preserve worker permissions, checks and confirmation steps.

## RC8 · Installation and applied settings

On 17 December 2026 the owner authorised confirmed bridge name and TX audio changes on the trusted LAN. Apply and restore use the worker lock, revision and idle checks, restart verification and rollback. Require physical RF inhibition and disconnect all clients. Never activate earlier saved drafts. Installers collect choices first and validate both switched paths under the pending record. Keep private package details separate from the downloadable log.
