# Engineering · §§1–4, 11 and 14

Base short-lived branches on `beta` for every change. Target main only after explicit owner approval for publication. Preserve both branches and unrelated edits. A change record identifies the operator outcome, contract, alternatives considered, failure behaviour and reversal. Review independently for correctness, accessibility, safety and resource impact. Name the actual reviewer when claiming independent review.

Prefer small standard-library components. Follow the [header convention](../development/SOURCE_HEADERS.md) and [dependency register](../../THIRD_PARTY.md). Record supplier, exact version, source, integrity evidence, licence, notices and distribution scope for every dependency change. Review transitive licences and origin before accepting a digest. Keep upstream qFT8 outside the distribution. Extended CI validates the source tree and existing test suite. It cannot establish third-party rights.

For policy changes record the owner instruction, date, reason, affected clauses and migration in the decision record. Compare the protected baseline in review, update consumer instructions and negative tests, then review the matrix and remediation plan. No local instruction can lower an owner requirement.
