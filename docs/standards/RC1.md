# 1.0 RC1 assessment

[1.0.0-rc.1](https://github.com/jamesvcc/qFT8PiBridge/releases/tag/v1.0.0-rc.1) was published on 15 December 2026 at `7c3bafa8` under the [field release policy](RELEASE.md). This assessment is not a qualification report.

### Defect evidence · 15 December 2026

The operator reported a Zero 2 W with an earlier RC1 build active while the original checkout was at the tag. The Beta job returned current. A local installation from that checkout then selected the full published revision, verification passed and all five reported units were active. The operator subsequently removed the redundant checkout and its temporary backup, leaving the original source folder. This confirms one recovery path. It does not demonstrate automatic detection, retention of every setting or radio operation.

| Issue | Register | Status and evidence needed |
|---|---|---|
| [#25](https://github.com/jamesvcc/qFT8PiBridge/issues/25) | 9.2, 12.1 | Observed on Beta. The equal-version return in `appliance_candidate()` precedes tag lookup. Test the earlier and published pair in both directions plus unavailable and divergent histories. |
| [#26](https://github.com/jamesvcc/qFT8PiBridge/issues/26) | 9.1, 15.1 | Confirmed by inspection of `verify()`. Test target disagreement, a stale process, missing metadata and recovery after a failed activation. No failed activation was established in the operator report. |
| [#27](https://github.com/jamesvcc/qFT8PiBridge/issues/27) | 10.1, 10.2 | Guidance corrected on main. Check a repeated upgrade with retained settings and all next-release downloads before closure. |

[Operator workarounds](../KNOWN_ISSUES.md) · [Next candidate priorities](../../ROADMAP.md#rc2-priorities)

### Qualification still required

| Register IDs | Implementation and evidence | Remaining acceptance |
|---|---|---|
| 3.2, 4.2, 5.2, 8.1, 8.2 | Standalone and console hardware check, repeated observations and [grouped sessions](FIELD-ACCEPTANCE.md). See tests/test_qualification.py | Hardware and performance remain unqualified. Record independent board, radio, power and network measurements |
| 5.1, 6.1, 9.1 | Retain maintenance guard, local isolation checks and paired recovery. Tests in test_resilience, test_updates and test_boot_recovery | Physical inhibition, guest isolation, failure recovery and spare-media interruption remain open |
| 6.2, 11.2 | Strictly selected hardware fields, no raw journals in this report, protected ZIP creation, verified extracted file fingerprint and bounded archive. See test_qualification | Review actual bundles privately. Audit transitive licence and build provenance. A compromised privileged account can alter local receipts |
| 7.1, 7.2, 10.1, 10.2 | Station picker, new screenshot and [manual](../manual/index.html#hardware-check). See browser_power, browser_manual, distribution and edition.sha256 | Assistive technology, physical print, Apple Books and independent editorial review pending |
| 9.2, 12.1 | Version selection and draft filtering in test_updates. Cache verification tests cover legacy migration and tampering | Repeat Beta 1 upgrade and rollback on both reference boards. No remote helper replacement |
| 2.1, 13.1, 14.1, 15.1 | Policy and control tests, [decision record](../architecture/DECISIONS.md) and pull request checks | Independent reviewer and nine documented passing gates bound to one candidate digest required for Stable. RC1 is a Beta field release |

The original [register](RESILIENCE.md) remains the basis for other findings. No closure is inferred from the new collector. Site access is still trusted HTTP. A reported working configuration is an operator observation. Build success cannot stand in for RF safety, interoperability or field endurance. The owner-only GitHub job remains the release path.
