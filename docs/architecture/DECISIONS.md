# Approved design baseline

## Appliance boundaries

Target Raspberry Pi OS Lite Trixie ARM64 from the 512 MB Zero 2 W upwards. Keep optional displays, power monitoring and physical controls independent of bridge operation. The upstream bridge owns radio access. Client software controls operating decisions. Use [the architecture guide](README.md) for component responsibilities.

The installer checks the published digest of the selected stable upstream ARM64 build. In 1.0.0, stable appliance updates follow final tags, Beta also accepts beta and release candidate tags, and Development tracks main. Treat cached downloads and extracted content separately. Compare a cache without a trusted fingerprint against a verified download.

## Confirmed console updates

On 14 December 2026 the owner selected direct confirmation from the trusted LAN console for updates to the current OS packages, qFT8 and qFT8PiBridge. This extends the earlier preference-only design. The [maintenance helper](../UPDATES.md) runs separately so a console restart cannot terminate its own update. Settings access remains separate. No login, general shell, reboot or additional TCP port is introduced.

## Read-only bridge status

The collector reads [local status](BRIDGE.md#local-status-on-qft8-347) from 127.0.0.1 port 13502 using GET requests to /status and /health. Responses are limited to 64 KiB and checked against the Pi clock within 15 seconds. Only API v1 bridge status for port 13498 is accepted. The console receives selected fields. Station identity, location, QSO details and raw errors stay out of this feed.

One connected client must report status sharing before operating data appears. A missing server leaves the existing Linux observations available. Update eligibility still uses independent TCP checks. The optional service override keeps older bridge installations working.

## Operator console and password changes

Six operator pages replace separate Linux inventory and diagnostic views. The support API remains available. The monitor retains a bounded five-minute load calculation and restart checkpoint without a discharge archive.

[Password changes](SETTINGS.md#passwords) use the existing privileged socket and installer lock. The worker restricts each request to one target. NetworkManager loads the hotspot key from a private profile. The bridge uses the QFT8_BRIDGE_PASSWORD environment option documented by the 3.47 bridge help. A separate drop-in preserves the local information server and TX configuration. Neither path returns the secret or puts it in process arguments or update history.

## Station maintenance · 15 December 2026

The privileged worker takes its own read-only sample from the device-only qFT8 endpoint and checks listener ownership. Browser state can explain a refusal but cannot authorise a change. An idle 3.47 bridge reports null client-only activity and arming fields when disconnected. Accept that combination only with explicit zero clients, a healthy listener, a false keyed flag and no contradictory activity. Unknown required facts block disruption. Only the interactive installer supports migration from a pre-3.47 bridge or a locally stopped service with an empty socket table. The operator must independently inhibit TX. qFT8 has no atomic reservation spanning the check and service transition.

A local upgrade records the previous pair before either link changes. The standalone boot helper validates both paths and can repeat the selection after interruption. Keep compatibility with a single-component worker record. This covers runtime selection only. Changes to packages, helpers, service configuration and passwords require separate recovery. Do not extend automated actions to power or radio control.

## Hardware reports

Reuse existing observations for a contributor report, separate from support journals. The unprivileged console and command share a fixed schema. The standalone path works from a checkout without a service. Limit repeated samples to the local command. Never include free text in the ZIP or automatically upload a report. A participant's report may inform manual review. It cannot populate a qualification gate, authorise maintenance, certify a device or trigger a hardware action.

## 15 December 2026 · Owner decision on field releases

The owner authorised Development and Beta publication on explicit instruction before physical qualification. The nine-gate dossier and independent qualification sign-off apply to Stable. Keep software, security, documentation, integrity and operational safeguards for every build. Preserve outstanding findings and the original permanent standard. See [release control](../standards/RELEASE.md).

## 15 December 2026 · Defect traceability

Track confirmed public defects as GitHub issues labelled `bug`. Require matching links and operator guidance in the current changelog and handbook release chapter before publication. Keep security disclosures private under SECURITY.md. Preserve the original release assets and record subsequent corrections as dated errata.

## Integrated Terminal

The owner explicitly accepts HTTP for the integrated interactive Terminal. This replaces the earlier HTTPS requirement for Terminal in sections 6 and 7. Use the same private port 8080 with no external tab, certificate, extra management account or Internet dependency. Keep the ordinary console login-free. Require an existing non-root Linux login through pinned loopback SSH, exact Host and Origin checks, resource limits and disconnection cleanup. HTTP exposes credentials, output and session integrity to network interception. Use an isolated network. Do not expose either interface publicly.

## 15 December 2026 · Merge authority

The owner delegated future protected merges of owner-requested changes to Codex without a second owner prompt. The scope and checks are recorded in AGENTS.md. The HTTP Terminal remains an approved design decision. A new security exception needs an owner decision. Retain the existing branch rules and owner-only release workflow.

## 15 December 2026 · Fixed portable hotspot security (#31)

The owner selected a single WPA2-PSK / RSN / CCMP profile with PMF disabled on all appliance hotspots. There is no installer, CLI or browser mode selector. Preserve this policy on migration, rename and password rotation. Never apply it to saved client Wi-Fi profiles. The trusted private field-use model accepts reduced protection against forged disconnects. This does not authorise an open hotspot or public console exposure.

## Local network controls

Use the existing local maintenance socket for a held display gesture, with a separate request unavailable to HTTP, installer locking, station idle checks and the same trial rollback as Station. No arbitrary profile or command comes from GPIO. Confirm reference wiring locally. On LAN return reannounce with Avahi, probe IPv4 via avahi-utils and limit repeated restarts. Never reset NetworkManager to repair discovery.

## Bridge shutdown

Treat deliberate SIGINT exit 130 separately from unexpected exits. Retain restart rate limits.

## Physical access and maintenance

The physical display shows the active network even with recovery paused. Join manually and type the address shown on Network. A successful button switch keeps the new network. Web switches retain their two-minute trial. Update can wait for a busy installer and recover interrupted switches.

Back up the card, inhibit TX and close operating clients. The installer preserves unrecognised service edits. Use Update for compatible appliance releases including managed services. Keep the network and screen private.

Owner amendment on physical access and updates. Never request network credentials for display. A reviewed channel revision can supply privileged helpers and units. Protect the repository and use Development only on a spare card. Preserve exclusive installation and station safety checks.

## Battery scope · 16 December 2026

The owner removed battery endurance testing, battery calibration work and improvements to remaining runtime estimates based on measured consumption from the roadmap and release criteria. Existing UPS monitoring, sensor settings, warnings and runtime estimates remain unchanged. Historical measurements remain evidence only. No battery life claim follows from this change.

## Display sleep

Preserve commissioned GPIO ownership. Use the existing binary line for sleep, with image dimming in the renderer only. Keep one-shot commands separate from saved preferences for rollback. Sample connection types and UPS power in bounded memory. Store ten installation outcomes without shell output. Only an explicit restart through the existing idle checks can interrupt a bridge session.

## 16 December 2026 · Fixed monitor and operator focus

The owner chose a fixed HDMI dashboard and removal of nonessential detail. Automatic on HDMI holds the dashboard while TFT navigation stays unchanged. Network selection, recovery, faults and stale samples take precedence. No credentials enter the dashboard or the capture fixtures. Remove redundant presentation rather than collecting extra telemetry. Local field help uses fixed text. No change to trusted LAN permissions, the update worker, terminal transport or radio control.

## Console layout · 16 December 2026

Clarify battery flow when a charger is connected, split Station into four tasks, remove duplicate console addresses, align the three software cards and open help beside each label. Treat battery direction and charger presence independently. Preserve worker permissions, checks and confirmation steps.

## Installation and applied settings

On 17 December 2026 the owner authorised confirmed bridge name and TX audio changes on the trusted LAN. Apply and restore use the worker lock, revision and idle checks, restart verification and rollback. Require physical RF inhibition and disconnect all clients. Never activate earlier saved drafts. Installers collect choices first and validate both switched paths under the pending record. Keep private package details separate from the downloadable log.

## Public launch decision · 17 December 2026

The owner authorised a single parentless v1.0.0 launch at the existing repository URL, subject to verified private recovery, migration, independent review and every Stable gate. This one-time exception to section 11 expires at launch. Preserve attribution, unresolved defects, project identity and protection settings. It confers no standing permission to rewrite history or replace releases. See [release controls](../standards/RELEASE.md).

The [owner acceptance record](../qualification/OWNER.md) confirms the decision to release 1.0.0. Keep the measurement records and exact-revision checks separate.

## Initial release exception · 17 December 2026

For the parentless 1.0.0 launch only, the product owner accepts the review in place of separate independent sign-off and hardware reports. Record only the role, never personal reviewer details. This supersedes conflicting evidence requirements for this release alone. Retain all automated checks, actual safety controls, verified recovery and exact-revision verification. Do not infer measured hardware qualification. All later releases follow the ordinary policy.

## Stable installations and beta work · 17 December 2026

The owner replaces the single-branch rule in section 11. Keep main as the stable default and beta as the public integration branch. The front page explains normal installations. Contributor and testing instructions belong in the guides. Both branches are visible. Keep private material out of both.

New installations follow the default branch. A release tag continues to identify an immutable build. The 1.0.0 update worker retains its original channel behaviour. The 1.1 beta console offers Current Release from main and Beta Release from beta. Leave upstream software and OS package selection independent. Require a separate review before promoting beta to main.

The two choices resolve only the official branch heads. Keep a saved beta preference and map legacy Development to main. Review the exact revision again before staging. Explicit switching allows a return to an earlier stable version.

## Beta integration and installer preset · 17 December 2026

The owner supersedes prior standing authority for main. All changes including maintenance and documentation go to beta. No pull request to main, even a draft, or merge to main without explicit owner authorisation for publication. Document both local switching directions on the beta front page. Keep the stable front page unchanged.

Use the documented Mini PiTFT wiring as an opt-in preset on Zero 2 W only. Dimensions cannot identify the wiring. Require confirmation before enabling SPI. Keep custom profiles and the existing display driver.


## 19 December 2026 · Dedicated upstream bridge

The default upstream component is the stable dedicated qFT8 JAR from 3.49 onwards. Keep the independent system-managed OpenJDK 21 Headless runtime. No upstream binary is redistributed. Verify the release digest, the staged tree and reported command-line version; check device-only API v1 identity and service ownership after activation. The generated compatibility launcher removes only the initial legacy --bridge flag and forwards all other arguments to the JAR. Keep root ownership, bridge-user permissions and current symlink; use separate version-bridge directories so a same-version full package remains available for rollback. Preserve bridge credentials, USB/audio ownership, information port and settings. No automatic migration to an older version or silent fallback. Java installation through APT may persist if activation fails; no package removals. Return to a legacy appliance requires an explicit local full-package restoration. Field qualification remains outstanding.


## 19 December 2026 · Owner-approved Beta release workflow

The owner approves protected prerelease publication from Beta with the same exact-revision, software, analysis, documentation, known-issue, unique-tag and owner-only checks. Pages deployment is skipped only on Beta. Beta must use a beta/RC prerelease tag and must not become Latest. Main and its release requirements are unchanged.

## 19 December 2026 · Beta branch security coverage

The owner separately authorises and GitHub confirms an additional classic protection rule matching exactly `beta`, to investigate the absence of CodeQL on recent Beta revisions. Require a pull request, resolved conversations, linear history and enforcement for administrators; forbid forced pushes and deletion. Keep the existing active Beta ruleset with required repository/manual checks, strict up-to-date status and squash-only merging, without bypass actors. No additional reviewer count is imposed by the classic rule. The Main ruleset, branch and publication policy are unchanged. A saved rule is not evidence that CodeQL ran: verify all three analysis jobs against the exact PR head and subsequently the merged Beta head before dispatch; stop if absent or unsuccessful.

## Maintenance information API throttling · 19 December 2026

The isolated upstream 3.49 information API rejects rapid reads with HTTP 429. Treat that specific response as transient only during maintenance: wait 1.1 seconds and retry a complete fresh status/health pair up to three attempts. Do not retry past a known unsafe or incomplete sample. Non-429 errors and exhausted retries remain fail-closed. Preserve ordinary UI polling, independent socket observations, service ownership, age validation and physical RF inhibition.

## Confirmed interruptions · owner decision of 20 December 2026

For confirmed console updates, software restoration, bridge restart, reboot and shutdown, a connected client alone no longer vetoes maintenance. This supersedes blanket client disconnection in §§5 and 9 for these actions only. Require physical RF inhibition, disabled automatic transmission and fresh station evidence. Reject keyed, armed, contradictory and uncertain states. The worker owns shutdown, verification and recovery. Keep strict isolation for TX commissioning, credentials, local installation and network changes. Test both paths before promotion.

Beta initially accepts one status-sharing client with explicit unkeyed, disarmed idle, receiving or decoding activity, healthy API and matching transport counts. Other clients need assisted disconnection. A final check cannot reserve the upstream listener. Maintain physical inhibition across the check-to-stop interval. No protocol changes or new management privileges. No settings migration is required for this policy. Reverting the worker and matching console restores strict isolation.

The operator console retains six primary areas. Terminal remains a separate utility. Treat the reported iPhone and Mac 3.50 connection failure as an open compatibility investigation. Verify successful client operation separately from process health.

## Retained snapshots · owner decision of 20 December 2026

Remove every connection code and all display access to Wi-Fi secrets. Join manually. Legacy join and console page values map to Network. Preserve credentials, profiles and existing hardware. Use only reviewed snapshots. The V4 dashboard decision is superseded by Radio Face. Do not infer RF safety from a retained image. Hardware selection remains local pending qualification of remote commissioning.

## Operator-ordered appliance update · 20 December 2026

The owner authorises Force update for a reviewed qFT8PiBridge offer despite a reconnecting client or missing client activity and arming information. This narrow exception supersedes the requirement for one stable, fully sharing client for this operation alone. The operator must disable automatic TX on every client, physically inhibit RF and confirm both. Keep inhibition in place through service verification. A confirmation is an operator assertion on the existing trusted LAN, never a physical interlock. The worker requires two fresh healthy observations with explicitly unkeyed radio, no positive arming or TX, valid activity structure, matching transport evidence and verified listeners. The peer can change between observations. Keep the exclusive lock, offer checks, verified shutdown and recovery. No extension to OS, upstream qFT8, network, credentials, commissioning, power or rollback.

## Radio Face · owner decision of 21 December 2026

Replace selectable V4 dashboards with one white, six-area Radio Face. Every area accepts Off. Use a shared one-bit renderer for previews and hardware. Default to 15-second opportunities and skip unchanged frames. Keep panel safeguards independent of the chosen interval. Preserve orientation and hidden dial settings. Verify migration and rollback using the original preferences. Require representative renders, browser tests and simulated bus tests for changes. Disconnect enters standby only on confirmed evidence. A retained image cannot prove that Linux has halted or that transmission is inhibited. Keep work on Beta and retain the physical qualification gate.

## V4 scheduling · 21 December 2026

The owner requested faster startup, predictable visible changes and an icon. The experimental V4 policy now separates the 180-second fault retry from the five-second post-write guard. Preserve the five-partial limit and require a new base after sleep. Keep priority dial detection within existing client sharing rules. The 45-second idle window allows a skipped default slot. Confirm timing, energy and ghosting on hardware before promotion.

## Radio Face editor · 21 December 2026

The owner promotes the monochrome V4 to a normal Zero 2 W display choice. This supersedes the experimental label while retaining the physical qualification gate. Settings uses fixed numeric positions and one illustrated layout. Preserve the A–F storage keys and preview API for compatibility. Station → Support owns display testing and the support bundle carries filtered observations. Settings retains confirmation, validation and conflict handling. Keep radio control and panel timing unchanged.

## Beta 8 · Radio presence

Owner decision on 21 December 2026 supersedes client-only activation. Radio Face stays visible with a radio, a qFT8 client or both. Standby means neither is detected. USB detected means a serial interface is present. An unrelated USB serial adaptor can also trigger it. Port open means qFT8 has opened a serial port. Neither confirms CAT. A sound card alone does not count. With no client, the display drops the previous dial, CAT and audio level readings.

## Beta 9 · Bridge configuration

On 21 December 2026 the owner requested all dedicated 3.50 arguments in the console and accepted the existing login-free HTTP channel for password reveal, off-LAN bridge access and encryption changes. This supersedes the fixed bridge and API ports and the blanket exclusion of those controls in §§4 and 6 for this profile. Retain local encrypted defaults, explicit risk confirmation, strict commissioning guards and a private management console. Never configure public forwarding. A confirmed bridge password reveal is a narrow exception to write-only access. Any LAN user can request it and HTTP traffic is observable. Keep keys, hotspot credentials and other secrets out of responses and logs. Preserve the current bridge.env transaction and credentials to avoid competing sources of truth. Represent aliases with one control and manage password operations against the effective override. See [option map](BRIDGE_OPTIONS.md).

## 26 December 2026 — bounded read-only radio instrumentation

Keep qFT8 sole CAT/audio owner, use existing collector and two in-memory TX observations, separate observation age from radio measurement age, and expose no inferred supply values. Preserve the managed profile and restrict the new SDR serial modifier to reviewed 3.51. No widening of LAN exposure or RF authority. See [evidence](RADIO_TELEMETRY.md).

## Beta 11 · Autonomous UPS identity and capabilities

Owner instruction 26 December 2026: permit the explicit autonomous X306 V1.3 and no-UPS software selection via existing bounded settings. This does not authorise remote sensor commissioning, arbitrary wiring or power control. The locally commissioned Waveshare profile remains prerequisite for enabling that monitor. Separate operator configuration from readings; publish capability metadata, null telemetry and Pi firmware observations. No additional service, dependency or persistent record. Keep former face selections, render inaccessible battery regions Off. See [evidence and qualification](../power/X306-V1.3.md).


## 26 December 2026 · Candidate preparation and accessory evidence

Freeze the Beta.11 feature scope; the proposed RC.1 remains on a temporary branch targeting beta. Maintain explicit independent and physical Stable gates and Main promotion authority. Console downgrade refuses known incompatible paper and power records before interrupting the station. Use local matching backups; the privileged worker never rewrites operator-owned preferences. Use a bounded no-follow read of the fixed advisory record and disclose the remaining concurrency/boot recovery limitation. Local installation distinguishes verified core and optional service/report state, preserving core selection after optional failure. No new service, management privilege, radio command, wiring or power control is introduced.

### 26 December 2026 · v1.1.0 owner acceptance

The owner reported completing the outstanding acceptance activities, explicitly approved Main publication and declined to provide detailed records; the owner directs release to proceed. Record the version-specific attestation rather than invented measurements or an independent review. This supersedes the detailed evidence requirement only for the exact v1.1.0 release candidate. Preserve all existing safety, security, protected branch, automated verification and owner dispatch controls. No future Stable release is exempt.
