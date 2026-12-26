# Instructions for development agents

These repository-wide instructions apply to automated contributors as well as human maintainers. Read the relevant source and documentation before making changes.

## Mandatory first step for every task

Before any work, however small, read [PROJECT_STANDARD.md](PROJECT_STANDARD.md) in full, the applicable [supporting standards](docs/standards/README.md), the [decision record](docs/architecture/DECISIONS.md) and current code. The permanent standard governs humans and all AI agents. Subordinate instructions can add constraints but cannot dilute it. Record and reconcile explicit new owner decisions through review. Stop the affected action if authority or a safety prerequisite is unresolved.

Apply the relevant professional disciplines in section 2. Preserve the approved architecture, G5JCC identity, access model, confidentiality, radio ownership and operational safeguards. Assess dependencies, compatibility, security, RF risk, resource cost, accessibility, recovery and documentation impact before implementation. Keep tests, screenshots, illustrations, technical references and supporting guidance in the same change.

Apply the [Definition of Done](docs/standards/DEFINITION_OF_DONE.md). Run and verify applicable checks on the exact revision. Report evidence for each milestone separately, along with failures, untested areas, residual risks and decisions made without owner direction. Never fabricate results, infer hardware qualification from fixtures, or claim publication from a queued job. Never publish without explicit owner authorisation and successful mandatory gates.

## Project conventions

- Use `beta` for all work including fixes, tests, CI and documentation. This owner decision of 17 December 2026 supersedes the single-branch rule in §11. Open feature pull requests against `beta`. Never open a pull request against or merge to `main` until the owner explicitly authorises that publication. Remove only short-lived working branches after merge. Preserve both long-lived branches. Do not rewrite history or publish releases without explicit authorisation.
- Follow [contribution guidance](CONTRIBUTING.md) and record substantial design decisions in [architecture](docs/architecture/README.md).
- Apply the complete [source file header standard](docs/development/SOURCE_HEADERS.md) to every applicable new or modified original source file. Use the matching template; fill in the actual purpose and correct copyright year. Original project-owner work uses James Currie-Cathey (G5JCC); never assign ownership of another contributor's work or remove upstream notices.
- GPL-3.0-or-later is mandatory for original project contributions. Check third-party licence compatibility and preserve attribution. Do not add a header to formats that cannot support comments.
- Keep implementation simple. Avoid speculative dependencies and hardware claims. Preserve headless management access, credentials and transmit safeguards.
- Run `python3 -m unittest discover -s tests -v` before submitting changes, and inspect the actual CI result on the proposed revision. Describe unperformed hardware or software checks honestly.
- Write clear British English for users. Keep commands, expected results and recovery steps aligned with implementation.

## Brand and interface standards

Use the [G5JCC brand standard](docs/brand/README.md), [local brand assets](assets/brand/README.md) and [design tokens](assets/brand/tokens.json) in new user interfaces, documentation and release materials. Do not introduce HADARS or other unrelated branding. Preserve the exact approved palette, use semantic accessible colours, keep typography local, and use the correct light/dark SVG variant. Do not invent logos or claim upstream affiliation. Prioritise operator legibility over decorative branding. Update the brand tokens and tests together when a maintainer approves a change.

## Documentation is part of the appliance

No feature, interface change, configuration change, status change, behavioural change, command-line change, architectural change or release is complete until its associated documentation has been reviewed, updated, validated and successfully produced.

This applies to people and development agents on every increment. Follow the [Definition of Done](docs/development/DONE.md) and [publication guide](docs/author/README.md). Record the documentation impact with the change. Review operator tasks, every console and local display, settings, statuses, symbols, instruments, API, commands, architecture, hardware support, security, safety, recovery, known limits, README, roadmap and release history. Regenerate affected examples, numbered annotations and diagrams. Inspect the offline and online reader, A4, US Letter and EPUB. A version edit or refreshed digest alone cannot document changed behaviour.

Record a specific reason for any unaffected area. Never waive a failed build or invent acceptance evidence. Use synthetic captures without live transmission, private data or real credentials. Require both protected checks. Publish only an explicitly approved matching revision. Preserve prior assets.

Apply the [owner amendment of 15 December 2026](docs/standards/RELEASE.md) with the permanent standard. Explicitly authorised Development and Beta prereleases, including RCs, may precede field qualification. Retain all automated checks. Require full qualification for Stable.

Track confirmed public defects in [GitHub Issues](https://github.com/jamesvcc/qFT8PiBridge/issues) and follow [known issues and corrections](docs/standards/RELEASE.md#known-issues-and-corrections). Link bugs in both the changelog and the manual release chapter. Preserve private security reporting.

## Integrated Terminal

The owner explicitly accepts HTTP for the integrated interactive Terminal. This replaces the earlier HTTPS requirement for Terminal in sections 6 and 7. Use the same private port 8080 with no external tab, certificate, extra management account or Internet dependency. Keep the ordinary console login-free. Require an existing non-root Linux login through pinned loopback SSH, exact Host and Origin checks, resource limits and disconnection cleanup. HTTP exposes credentials, output and session integrity to network interception. Use an isolated network. Do not expose either interface publicly.

## Standing merge authority · owner decision of 17 December 2026

The repository owner authorises Codex to squash-merge pull requests implementing the owner's requested development work into jamesvcc/qFT8PiBridge beta only without asking for a separate merge confirmation. This includes maintenance of the approved HTTP Terminal within the security boundary above. This permission continues until the owner changes it.

Before merging, verify scope against the request, review the final diff, resolve review threads and verify required checks and applicable security analysis on the exact current head. Use the protected pull request path with the expected head SHA. Recheck after changes. Verify the merged tree and report outstanding field checks.

This authority excludes unrelated work, new security exceptions, protection bypasses, releases, tags and deployment to devices. A request for review only or a direction to hold takes precedence. Separate platform controls still apply.

## Physical access and maintenance

The physical display shows the active network even with recovery paused. Join manually and type the address shown on Network. A successful button switch keeps the new network. Web switches retain their two-minute trial. Update can wait for a busy installer and recover interrupted switches.

Back up the card, inhibit TX and close operating clients. The installer preserves unrecognised service edits. Use Update for compatible appliance releases including managed services. Keep the network and screen private.

Owner amendment on physical access and updates. Never request network credentials for display. A reviewed channel revision can supply privileged helpers and units. Protect the repository and use Beta Release only on a spare card. Preserve exclusive installation and station safety checks.

## Installation and applied settings

On 17 December 2026 the owner authorised confirmed bridge name and TX audio changes on the trusted LAN. Apply and restore use the worker lock, revision and idle checks, restart verification and rollback. Require physical RF inhibition and disconnect all clients. Never activate earlier saved drafts.

## Public launch decision · 17 December 2026

The owner authorised a single parentless v1.0.0 launch at the existing repository URL, subject to verified private recovery, migration, independent review and every Stable gate. This one-time exception to section 11 expires at launch. Preserve attribution, unresolved defects, project identity and protection settings. It confers no standing permission to rewrite history or replace releases. See [release controls](docs/standards/RELEASE.md).

## Initial release exception · 17 December 2026

For the parentless 1.0.0 launch only, the product owner accepts the review in place of separate independent sign-off and hardware reports. Record only the role, never personal reviewer details. This supersedes conflicting evidence requirements for this release alone. Retain all automated checks, actual safety controls, verified recovery and exact-revision verification. Do not infer measured hardware qualification. All later releases follow the ordinary policy.


## Beta publication · owner decision of 19 December 2026

The owner explicitly authorises a protected, owner-dispatched GitHub prerelease from Beta. Only beta/RC tags matching VERSION and the exact tested current beta revision may be published from that branch. Require successful manual and software checks, all required CodeQL jobs, read-only qualification, issue inventory and unique tag; retain the verified source and publications. The skipped Pages job is allowed only for Beta; Main publication still requires successful deployment and all existing stable gates. The owner alone dispatches and retries publication. Never publish Beta as Latest, deploy Beta to Pages, open a publication PR to Main or advance Main without separate authorisation.

## Confirmed interruptions · owner decision of 20 December 2026

For confirmed console updates, software restoration, bridge restart, reboot and shutdown, a connected client alone no longer vetoes maintenance. This supersedes blanket client disconnection in §§5 and 9 for these actions only. Require physical RF inhibition, disabled automatic transmission and fresh station evidence. Reject keyed, armed, contradictory and uncertain states. The worker owns shutdown, verification and recovery. Keep strict isolation for TX commissioning, credentials, local installation and network changes. Test both paths before promotion.

## Retained snapshots · owner decision of 20 December 2026

Remove every connection code and all display access to Wi-Fi secrets. Join manually. Legacy join and console page values map to Network. Preserve credentials, profiles and existing hardware. Use only reviewed snapshots. The V4 dashboard decision is superseded by Radio Face. Do not infer RF safety from a retained image. Hardware selection remains local pending qualification of remote commissioning.

## Operator-ordered appliance update · 20 December 2026

The owner authorises Force update for a reviewed qFT8PiBridge offer despite a reconnecting client or missing client activity and arming information. This narrow exception supersedes the requirement for one stable, fully sharing client for this operation alone. The operator must disable automatic TX on every client, physically inhibit RF and confirm both. Keep inhibition in place through service verification. A confirmation is an operator assertion on the existing trusted LAN, never a physical interlock. The worker requires two fresh healthy observations with explicitly unkeyed radio, no positive arming or TX, valid activity structure, matching transport evidence and verified listeners. The peer can change between observations. Keep the exclusive lock, offer checks, verified shutdown and recovery. No extension to OS, upstream qFT8, network, credentials, commissioning, power or rollback.

## Radio Face · owner decision of 21 December 2026

Replace selectable V4 dashboards with one white, six-area Radio Face. Every area accepts Off. Use a shared one-bit renderer for previews and hardware. Default to 15-second opportunities and skip unchanged frames. Keep panel safeguards independent of the chosen interval. Preserve orientation and hidden dial settings. Verify migration and rollback using the original preferences. Require representative renders, browser tests and simulated bus tests for changes. Radio Face stays visible with a radio, a qFT8 client or both. Standby means neither is detected. Require positive evidence of absence. Preserve fault and uncertainty indications. A retained image cannot prove that Linux has halted or that transmission is inhibited. Keep work on Beta and retain the physical qualification gate.

## Radio Face controls · owner decision of 21 December 2026

Use fixed region numbers 1–6 over the existing A–F storage keys. Present one editable sample layout and keep diagnostics in the support bundle. Keep the confirmed physical display test in Station → Support. List the V4 as a normal Zero 2 W option. The label change does not qualify any hardware or waive Stable evidence requirements.

## Beta 9 · Bridge configuration

On 21 December 2026 the owner requested all dedicated 3.50 arguments in the console and accepted the existing login-free HTTP channel for password reveal, off-LAN bridge access and encryption changes. This supersedes the fixed bridge and API ports and the blanket exclusion of those controls in §§4 and 6 for this profile. Retain local encrypted defaults, explicit risk confirmation, strict commissioning guards and a private management console. Never configure public forwarding. A confirmed bridge password reveal is a narrow exception to write-only access. Any LAN user can request it and HTTP traffic is observable. Keep keys, hotspot credentials and other secrets out of responses and logs.

### Radio instrumentation and bridge compatibility

Treat the [radio capability register](docs/architecture/RADIO_TELEMETRY.md) and [bridge option register](docs/architecture/BRIDGE_OPTIONS.md) as reviewed contracts. Keep CAT and audio under qFT8 ownership. New fields require authoritative sources and non-transmitting runtime evidence. Distinguish radio readings from Pi UPS readings and observation age from actual measurement age. SDR serial selection is gated to dedicated 3.51; clear it before older software. Require exact-head CI, independent applicable review and separate field qualification before promotion.

## Beta 11 · Autonomous UPS

The owner authorises selection of X306 V1.3 or external power via the existing settings; no remote sensor commissioning, sensor probing, inferred measurements, automatic shutdown or power control. Keep Waveshare locally commissioned and preserve its settings. Retain the separate physical qualification gate. See [X306 guide](docs/power/X306-V1.3.md).

## v1.1.0 owner attestation · 26 December 2026

The owner reports completing the acceptance programme, explicitly authorises formal v1.1.0 on Main and declines to provide detailed qualification records. For this one release only, accept the tracked owner attestation and matching candidate digest instead of documentary gate reports and named independent evidence. This is not a measured or independently verified PASS. Do not invent results. All mandatory automated checks, release integrity, safety controls, protected merge and owner-dispatched publication remain unchanged. All subsequent Stable releases require the ordinary nine-gate evidence. See [owner record](docs/qualification/OWNER-1.1.0.md) and [release control](docs/standards/RELEASE.md).
