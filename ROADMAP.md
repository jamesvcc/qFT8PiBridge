# qFT8PiBridge roadmap

[Beta 1 release notes](https://jamesvcc.github.io/qFT8PiBridge/#release-090-beta1) · [Operator manual](https://jamesvcc.github.io/qFT8PiBridge/) · [Report a problem](https://github.com/jamesvcc/qFT8PiBridge/issues/new/choose)

The first release is for a portable operator with a Pi beside the radio. Our next milestone is a full day away from home with no Internet connection. The next intended release is 1.0 RC1. The intermediate beta goals are now internal checks. Dates follow field results.

| Milestone | Operator outcome | Evidence needed to move on |
| --- | --- | --- |
| 0.9 Beta 1 | Install a station, see live radio status, manage it locally and collect diagnostics. | Reproducible software checks, offline handbook and downloadable release assets. |
| RC1 portable checks | Arrive on site, power up, join the hotspot, operate and reconnect at home. | Clean Zero 2 W installation, offline boot, failed Wi-Fi trial and recovery, both sharing and bridge-only clients, offline ZIP and manual checks. |
| RC1 equipment checks | Know which combinations have been tried and how long the station will run. | Published hardware matrix, measured UPS endurance, USB reconnects, outdoor screen and button checks and interrupted updates on spare media. |
| 1.0 RC1 | Upgrade from Beta 1 without losing a working station. | Clean install and upgrade rehearsals, credential and profile retention, rollback, privacy review and handbook checks against shipped controls. |
| 1.0 | Choose a supported configuration with a documented recovery path. | Resolve release blockers and publish tested combinations, remaining restrictions and repeatable recovery results. |

## Documentation at each milestone

The [field edition](https://jamesvcc.github.io/qFT8PiBridge/) covers the first beta. Next, validate hotspot recovery and battery estimates on the portable station, check the book on Apple devices and compare the illustrated panels with field observations. Each later hardware addition needs a verified profile, connection diagram, recovery procedure and operator example. See the [acceptance record](docs/author/ACCEPTANCE.md).

## What to record in the field

Include the Pi model, OS, appliance and qFT8 versions, radio, USB arrangement, screen and power supply. Describe the expected result, what happened and whether you could reproduce it. Check the support ZIP before sending it privately. Keep passwords, locations and station records out of public reports.

## Scope

The operating client owns contacts and transmission. The appliance provides connectivity, status, configuration and recovery. New display drivers and other UPS profiles need verified hardware data before joining the supported list.

## Governance remediation · 14 December 2026

Use [the compliance register](docs/standards/COMPLIANCE.md) for findings, evidence and closure. The priorities below define work order, not promised release dates.

1. **P0 · Before qualifying a release.** Exercise RF inhibition, late connection races, private network isolation, sensitive operations and interrupted upgrades on recoverable media. Review owner and exact-revision publication guards independently. Keep unresolved mandatory checks blocking.
2. **P1 · Before capability claims.** Benchmark Zero 2 W and Pi 5. Qualify the hotspot round trip, USB reconnection, panels and battery endurance. Review accessibility, print, Apple Books, support redaction, upstream compatibility, dependencies and licences. Decide how non-beta prerelease tags should reach operators.
3. **P2 · Ongoing.** Recheck live protections, authorship, historical downloads, credentials and equipment evidence after relevant changes. Record retests against the actual candidate.

## Field qualification from RC1 to Stable

Follow the [current findings](docs/standards/RESILIENCE.md) and [Golden Path](docs/standards/FIELD-ACCEPTANCE.md). Priorities are physical maintenance interlocks, recovery on spare media, trusted-network isolation, reference radio and display coverage, and independent review. Candidate selection follows evidence on one frozen revision. No date or additional hardware support is promised.
