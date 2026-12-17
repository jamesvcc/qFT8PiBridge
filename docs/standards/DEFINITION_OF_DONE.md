# Definition of Done

[Permanent standard §15](../../PROJECT_STANDARD.md#15-definition-of-done-and-mandatory-reporting) governs every change. For each gate record PASS, FAIL, BLOCKED/NOT RUN or NOT APPLICABLE with evidence or a reason. Name the revision, method, expected and actual result, reviewer and residual risk. Record exceptions separately. A mandatory failure blocks the affected claim.

| Milestone | Evidence required |
|---|---|
| Implementation complete | Reviewed change, compatibility, safety and rollback consequences addressed |
| Automated testing complete | Applicable tests and mandatory CI results inspected on the exact revision |
| Physical hardware qualification complete | Dated station records for every claimed combination, including failures and recovery |
| Documentation complete | Reviewed content and illustrations, offline and online reader checks, both paper editions and EPUB validated |
| Development or Beta publication | Explicit owner decision, field-test notice, unresolved checks disclosed and [channel gates](RELEASE.md) passed. Physical qualification remains open |
| Stable release-ready | All applicable gates satisfied, independent review recorded, any permitted limitations explicitly accepted and exact candidate approved |
| Published | Verified tag and target, downloads, checksums, archive, website and recovery guidance |

Apply on every change. Record evidence in the pull request.

- [ ] Implement the behaviour, update tests and pass repository validation.
- [ ] Review security, radio safety, network recovery and compatibility. Exercise user-facing paths with safe fixtures.
- [ ] Identify affected tasks and references using the [inventory](../author/coverage.json). For each unaffected area explain why. For software changes update the [impact record](../author/IMPACT.md).
- [ ] Update the source chapters, settings, states, controls, CLI and API descriptions, architecture paths, warnings, troubleshooting, release notes, README and roadmap as applicable.
- [ ] Regenerate affected illustrations. Verify every target, number, caption, colour, alternative description and cross-reference.
- [ ] Build and inspect the offline website, Pages package, both PDFs and EPUB. Review terminal examples, print margins and device reflow. Update the acceptance record, identify outstanding physical checks and assess their consequence.
- [ ] Require green **Validate repository** and **Build PDF and EPUB** checks for this head revision. Review any documentation exception and reject superficial changes.
- [ ] For an authorised release, verify the tag, revision, package downloads, checksums, archive, quality report and live links. Keep historic releases intact.

## Initial release exception · 17 December 2026

For the parentless 1.0.0 launch only, the product owner accepts the review in place of separate independent sign-off and hardware reports. Record only the role, never personal reviewer details. This supersedes conflicting evidence requirements for this release alone. Retain all automated checks, actual safety controls, verified recovery and exact-revision verification. Do not infer measured hardware qualification. All later releases follow the ordinary policy.
