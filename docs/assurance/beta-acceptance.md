# Public testing beta acceptance decision

Accepted release: 1.0.0-beta.2

## Beta.2 continuation decision — 7 December 2026

Maintainer authorised public publication of the audio diagnostics fix in PR #25. Scope remains limited public testing, not stable acceptance. The new release is conditional on all mandatory CI and CodeQL gates and successful provenance, artifact and publication checks on the release revision. No hardware qualification is inferred. The preceding beta.1 acceptance evidence is retained below; all outstanding physical tests and risks continue to apply.

- [PR #25](https://github.com/jamesvcc/qFT8PiBridge/pull/25): layered USB/ALSA/PipeWire diagnostics, explicit recovery safeguards, sanitised support data and 13 mocked regression tests. The initial PR run passed security and release artifact validation but failed the test formatting gate; corrected formatting and the exact release revision require fresh CI.
- The Pi 5 / IC-7300 Mk II physical audio path and supervised RX/CAT/TX checks remain unverified. Do not treat audio enumeration or TCP state as TX safety evidence.

## Historical beta.1 decision

Accepted release: 1.0.0-beta.1

Date: 30 November 2026. Scope: limited public testing prerelease only. The maintainer requested publication and supplied the requested permission evidence. The public testing scope is intentionally narrower than stable or full hardware acceptance. Publication is conditional on the existing mandatory CI and CodeQL gates on the release PR and the release workflow; no result on the new revision is claimed in advance.

## Existing evidence

- [PR #16](https://github.com/jamesvcc/qFT8PiBridge/pull/16): CodeQL remediation and independently parseable JavaScript; merged through protected branch.
- [PR #17](https://github.com/jamesvcc/qFT8PiBridge/pull/17): beta versioning, release channels and publisher verification; all seven workflow runs passed before merge.
- Mandatory CodeQL High-or-higher and error thresholds were verified in the active branch ruleset during preparation.
- Maintainer reported dismissal of CodeQL #6 and provided the following deployed configuration on one appliance:

```text
750 root:qft8-web /run/qft8-admin
660 root:qft8-web /run/qft8-admin/broker.sock
qft8-web:x:985:
uid=999(qft8-web) gid=985(qft8-web) groups=985(qft8-web)
User=qft8-web
Group=qft8-web
```

This is maintainer-supplied output; it supports the expected mode, ownership, group and service identity, not a complete account audit or active socket access test. Default Actions permissions, release immutability and push protection are not independently verified in this record.

## Explicitly outstanding during beta

Physical migration/rollback, actual socket allow/deny tests, on-device publisher verification and failure cases, full reference-radio commissioning, other hardware combinations, endurance, recovery after power loss and external user acceptance. No hardware certification or stable readiness is claimed. Use a recoverable test appliance, local access, a trusted LAN and supervised RF operation. Stop TX before maintenance. Retain SD and private configuration backups. The remote updater fails closed without a trusted current GitHub CLI; local migration remains a distinct trust boundary.

See [beta qualification](beta-qualification.md) for exit gates. Stable acceptance is a separate decision requiring genuine evidence.
