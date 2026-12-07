# Changelog

## 1.0.0-beta.2 — audio diagnostics reliability fix

- Diagnose explicit audio recovery by USB enumeration, ALSA PCM and bridge-user audio endpoints; preserve counts-only before/after evidence in the sanitised report.
- Refuse disruptive recovery when lower audio layers are missing or TCP session state is unsafe or unknown; retain upstream device and TX verification as operator checks.

## 1.0.0-beta.1 — public testing beta

- Add explicit prerelease ordering and channel separation, including beta recovery identifiers and manual validation.
- Require successful publisher attestation before remote appliance activation; missing verifier blocks installation.
- Preserve historical RC tags and require recorded beta entry acceptance before publication.
- Establish feature freeze, qualification criteria and known limitations; physical qualification remains open.
- Include merged CodeQL credential, header and source coverage improvements.

## 0.96.0-rc.4 — assurance remediation

- Make automatic bridge recovery opt-in; retain manual recovery and document the limits of TCP session checks.
- Display saved commissioning provenance and avoid preselecting checks for a changed software version or radio label.

- Exclude write-only credentials from configuration reads even when misplaced in controller configuration.
- Suppress credential-bearing command exceptions; reject malformed Unicode input.
- Preserve prior restore point on failed configuration writes and attempt independent rollback operations.
- Tolerate missing upstream version and corrupt commissioning records.
- Align API and security documentation with installed behaviour.

## 0.96.0-rc.3 — consolidated commissioning candidate

- Save versioned operator commissioning records and create saved WPA personal Wi-Fi profiles without activating them.

- Add write-only bridge and hotspot password replacement on the trusted LAN.
- Repair settings form initialization and test advanced settings in the simulated browser.
- Consolidate reliability and configuration work from the unpublished rc.2 candidate.

## 0.96.0-rc.2 — reliability candidate

- Install and verify PulseAudio compatibility utilities; additive upgrade remediation.
- Trusted-LAN advanced installation settings, non-secret rollback and explicit audio recovery.
- Document clean Trixie audio, USB inventory and commissioning limits; update manual version links.
- Debounce and rate-limit existing USB reconnect recovery, defer when TCP clients are visible, expose bounded session counters and provide operator commissioning checks. Full hardware profile migration, transport-independent idle detection and physical safety qualification remain outstanding.

## 0.96.0-rc.1 — energy efficiency candidate

- Blocking controller waits, demand-driven telemetry and display statistics, visibility-aware browser polling and retry backoff.
- Batched historical telemetry and streamed offline manuals; preserve archive compatibility.
- Experimental opt-in GPIO and kernel device notifications; retain periodic recovery.
- Read-only benchmark utilities and commissioning criteria. Physical power and radio reliability remain unverified.

## 0.95.0-rc.2 — portable manual editions

- Publish permanent version-matched A4 PDF and EPUB assets with every appliance release; include in SHA-256 and build provenance.
- Serve the same files locally from the appliance manual, with no Internet or new runtime dependencies.
- Preserve the 0.95 RC archive format and rollback behaviour. Local installation verifies the matching published downloads.
- Link both manuals from the README and hosted manual.

## 0.95.0-rc.1 — assurance candidate (0.95 RC)

- Preserve original MIT licence and third-party notices in generated and installed packages; explain upstream relationships.
- Add deterministic manifest-verified archive, pinned CI actions and isolated publication privileges.
- Improve installation preflight, literal configuration parsing, resumable provisioning and selected host-file restoration.
- Journal explicit rollback and strengthen recovery ordering, maintenance state, version checks and failure handling.
- Correct undervoltage flags, clock validation, diagnostic export and new-install automatic-update defaults.
- Add package, broker integration, rollback and host-configuration regressions, source and dependency checks, local inventory and privacy documentation.
- Keep the management portal intentionally unauthenticated on HTTP 8080; see ADR-003.

Local migration is required from the previous archive format. Hardware commissioning, device-side publisher trust, comprehensive lifecycle recovery and integration remain outstanding. This candidate is not a stable release.

## 0.9.0-rc.1 — consolidated release candidate

This is the pre-1.0 product baseline. It supersedes the earlier internal 1.0.0-rc.x development versions, which require a one-time local migration. It preserves upstream licence notices.

- Guided installer with private configuration, prerequisite checks and post-install verification.
- Home-first Wi-Fi and portable hotspot, optional TFT and UPS telemetry, clock synchronisation, radio inventory and management console.
- Canonical source structure, offline and hosted manuals, contextual help and printable/e-reader build pipeline.
- Versioned appliance releases, persistent activation and upstream binary journals, recovery helper and safe mode.
- Local backup/restore planning, retirement, expanded administration and portable presets.
- Multi-engine browser tests, release archive inventory, provenance workflow and community support files.

Physical hardware commissioning, complete uninstall, full credential-management UI, multi-day endurance and complete fault/privilege qualification remain outstanding. No SD card image is supplied.
