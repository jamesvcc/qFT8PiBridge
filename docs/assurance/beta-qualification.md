# Beta qualification and release acceptance

This is a plan and evidence register, not completed hardware acceptance. Feature freeze starts with the beta-preparation work package.

## Public testing beta entry gates for 1.0.0-beta.1

| Gate | Evidence required | Status |
|---|---|---|
| Engineering | Seven mandatory checks on exact release revision; CodeQL results and extraction diagnostics reviewed | Pending release revision |
| Repository security | Active required CodeQL rule, secret push protection, private reporting, read-only default token, immutable releases where available | Maintainer verification pending |
| Broker | Deployed root:qft8-web directory 0750/socket 0660, service identity and group configuration | Maintainer supplied matching output; connection/denial testing remains open |
| Release materials | Version-matched PDF, EPUB, online docs, checksums, SBOM and known limitations | Pending |
| Decision | Maintainer records actual evidence and explicit release approval | Pending |

The limited public testing beta may be distributed to obtain missing physical evidence, provided the maintainer authorises publication, software gates pass and risks are disclosed. Commit docs/assurance/beta-acceptance.md with exact accepted release, evidence links, date, maintainer and residual risks. Include a line Accepted release: followed by the exact version (without v). The release workflow checks the presence and matching version; it does not prove the evidence is valid.

## Physical qualification during beta

Record actual ARM64 migration from rc.4, rollback and recovery, configuration retention, successful on-device provenance verification and rejection of missing verifier or invalid artifacts. Complete C01–C23 as applicable, including supervised radio TX and independent RF/SWR evidence. None of these tests is asserted to have passed by publication.

## Qualification matrix

| Platform | Radio/interface | Planned evidence |
|---|---|---|
| Zero 2 W reference TFT/UPS | QMX, QMX+, QDX | C01–C23 as applicable |
| Pi 4 headless | G90 / DE-19 | Clean install, receive/CAT/TX, reconnect, update and rollback |
| Pi 5 headless | IC-7300 Mk II | Same plus audio recovery |
| Any suitable qualified host | PebbleHF | Establish upstream support first; do not assume compatibility |
| All supported profiles | Android, iOS, macOS qFT8 clients | Discovery, stable session, actual RX/CAT and supervised TX |

These pairings are initial test targets, not exclusive or supported combinations. Record firmware, supply, interface, OS and exact versions for each result; expand the matrix rather than extrapolating compatibility.

## Beta exit and stable gates

Require reproducible physical test records, external tester feedback, multi-day endurance, interrupted update/rollback and upstream recovery tests, clean ARM64 installation and configuration restore, measured power, reviewed accessibility, no unacceptable open defects and a final assurance assessment. Reserve historical 1.0 RC tags; genuine RC qualification begins at rc.6 or later. Stable publication requires the separate stable acceptance record.

## Known limitations and residual risk

- The management portal is unauthenticated HTTP; trusted LAN only. Anyone reachable can invoke administrative actions.
- Hardware capability detection is not proof of CAT, audio, PTT or RF performance.
- Battery estimates and protection features require actual supervised calibration.
- Physical power-loss, interrupted APT, extended endurance and complete removal are not qualified.
- Independent publisher verification requires an administrator-provisioned current trusted GitHub CLI; no automatic bootstrap. Local migration has a distinct trust boundary.
- Existing legacy RC updaters cannot discover beta; explicit local migration is required.
- CodeQL alert #6 was dismissed by the maintainer after checking the deployed directory/socket modes and service identity. Positive/negative socket access tests remain open.

Record actual pass/fail/not applicable results in the commissioning template; do not mark planned tests passed.
