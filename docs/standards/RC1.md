# 1.0 RC1 assessment

Development version 1.0.0-rc.1, prepared 15 December 2026 from 74dee6a. The owner has authorised this release subject to the [standing gates](RELEASE.md). No additional publication permission is requested. Do not use this status page as a qualification report.

| Register IDs | Implementation and evidence | Remaining acceptance |
|---|---|---|
| 3.2, 4.2, 5.2, 8.1, 8.2 | Standalone and console hardware check, repeated observations and [grouped sessions](FIELD-ACCEPTANCE.md). See tests/test_qualification.py | Hardware and performance remain unqualified. Record independent board, radio, power and network measurements |
| 5.1, 6.1, 9.1 | Retain maintenance guard, local isolation checks and paired recovery. Tests in test_resilience, test_updates and test_boot_recovery | Physical inhibition, guest isolation, failure recovery and spare-media interruption remain open |
| 6.2, 11.2 | Strictly selected hardware fields, no raw journals in this report, protected ZIP creation, verified extracted file fingerprint and bounded archive. See test_qualification | Review actual bundles privately. Audit transitive licence and build provenance. A compromised privileged account can alter local receipts |
| 7.1, 7.2, 10.1, 10.2 | Station picker, new screenshot and [manual](../manual/index.html#hardware-check). See browser_power, browser_manual, distribution and edition.sha256 | Assistive technology, physical print, Apple Books and independent editorial review pending |
| 9.2, 12.1 | Version selection and draft filtering in test_updates. Cache verification tests cover legacy migration and tampering | Repeat Beta 1 upgrade and rollback on both reference boards. No remote helper replacement |
| 2.1, 13.1, 14.1, 15.1 | Policy and control tests, [decision record](../architecture/DECISIONS.md) and pull request checks | Independent reviewer and nine documented passing gates bound to one candidate digest required for Stable. RC1 is a Beta field release |

The original [register](RESILIENCE.md) remains the basis for other findings. No closure is inferred from the new collector. Site access is still trusted HTTP. A reported working configuration is an operator observation. Build success cannot stand in for RF safety, interoperability or field endurance. The owner-only GitHub job remains the release path.
