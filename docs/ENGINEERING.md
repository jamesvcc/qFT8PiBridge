# Engineering standards and quality gates

This guide defines the continuing baseline for every change. CONTRIBUTING.md describes the workflow; AGENTS.md applies the same requirements to automated contributors. Architecture decisions and SECURITY.md define accepted boundaries. No gate may be bypassed merely to ship a change.

## Design and implementation

Prefer small, cohesive modules, explicit contracts and standard library capabilities. Introduce dependencies only with a documented need, licensing and maintenance assessment. Keep configuration, executable code, persistent state and ephemeral state separate. Preserve supported migrations, recovery markers, systemd ordering and fixed archive contracts. Document material architectural decisions in an ADR with context, alternatives and consequences. Follow SOURCE_MAP.md and the compatibility builder.

Use descriptive identifiers, UTF-8/LF text, consistent indentation, useful annotations for new interfaces and comments explaining non-obvious constraints. Avoid broad cosmetic rewrites of legacy code. Format new Python files with Ruff; for existing files improve touched code without unrelated churn. The formatting ratchet rejects newly introduced formatting violations; existing unformatted files are tracked by comparison with the base revision, not by a blanket exemption.

## Security and operational reliability

Treat every external input as untrusted at its processing boundary, even on a trusted LAN. Keep privileged actions allowlisted, avoid shell interpolation, bound payloads and resource consumption, redact credentials, protect private files and validate archive paths/digests. Respect the accepted HTTP risk in ADR-003; it is not authentication. Preserve upstream radio ownership, maintenance interlocks, recovery and rollback; do not claim transmitter safety from TCP or USB state. New automatic disruptive behaviour must be opt-in until physically qualified. Review relevant NIST SSDF, OWASP secure coding, CWE and OpenSSF guidance proportionately; no compliance claim is implied.

## Documentation and presentation

Use clear UK English, consistent terminology, accurate paths and tested examples. Update the authoritative manual and API/developer guides in the same change as behaviour. Generate PDF, EPUB and offline editions using the existing release pipeline. Preserve original copyright and upstream notices. Use diagrams only where they clarify relationships. Do not invent results, contributors or endorsements.

## Required checks

Run from the repository root; use Python 3.13 on Trixie for runtime qualification and the existing CI environment for offline checks. Tool versions are pinned in workflows.

| Gate | Command or evidence |
|---|---|
| Python critical static analysis | `ruff check src scripts tests` |
| Formatting and text ratchet | `python3 scripts/check_quality.py --base <base-commit>` (Ruff 0.11.13 installed) |
| Offline regression suite | `/usr/bin/python3 tests/run.py` |
| Coverage evidence | `QFT8_COVERAGE=1 /usr/bin/python3 tests/run.py` with python3-coverage |
| Generated compatibility bundle | `python3 scripts/build_compat.py /tmp/qft8-bundle` |
| Shell and JavaScript | Bash syntax, ShellCheck error findings, Node syntax, generated UI |
| Browser behaviour | Existing Playwright Chromium, Firefox and WebKit jobs |
| Security | Gitleaks (redacted), actionlint, pip-audit, pinned actions |
| Documentation | Strict MkDocs and generated manual checks |
| Release | Reproducible archive, manifest, SHA-256, SBOM, provenance and publication checks |
| Physical acceptance | Applicable C01–C23 checks in BUILD.md; evidence required for stable release |

A passing test means it ran successfully on the stated revision. Coverage is evidence, not an arbitrary percentage target. Add regression tests for changed contracts, errors, boundary cases and recovery. CI must run on pull requests regardless of file type. A failure requires a fix or a documented, maintainer-approved exception with scope, risk and follow-up; do not silently suppress findings. Repository administrators should enforce the main branch and release tag rules below. Workflow files alone cannot enforce repository rulesets.

## Review and release

Each PR must describe rationale, risks, relevant tests/results, documentation impact, dependency/licence impact, compatibility and rollback. Use isolated branches and reviewed commits. No published history rewrite or artifact replacement. VERSION controls release publication; only change it for an authorised release. Stable release requires real commissioning evidence. Known risks and unperformed checks must be explicit. Preserve evidence in CI and the PR; maintain an enduring decision or assurance record only where it adds value.

Review this guide when architecture, tooling or operating constraints change. Apply improvements incrementally and never weaken the established baseline.

## Repository rulesets

Protect the default branch with an active ruleset, no routine bypass, pull requests required, zero mandatory approvals while there is only one maintainer, resolved conversations, deletion and force-push restrictions, and up-to-date required checks. Require the following exact job names from GitHub Actions:

- `test`
- `browser-matrix (firefox)`
- `browser-matrix (webkit)`
- `source`
- `dependencies`
- `documentation-build`
- `release-validation`

These jobs must run on every pull request, including documentation-only or governance-only changes. Do not path-filter required jobs, use duplicate job display names, or require conditional post-merge jobs (`publish`, `deploy`, historical backfill). When renaming required checks, validate the replacement before switching the repository ruleset. Merge commits remain supported.

Protect release tags matching `v*` against updates and deletion; allow creation by the release workflow. Enable secret scanning and push protection, Dependabot alerts and security updates, and immutable releases where available. Keep default Actions token permissions read-only; grant explicit job-level permissions only when needed. Automatically delete merged head branches if supported. Reassess independent review requirements when additional maintainers join.

## Code scanning

Maintain CodeQL analysis for Python, JavaScript/TypeScript and GitHub Actions. Every canonical JavaScript file must parse independently; the compatibility bundle remains generated and is tested separately. Investigate extraction diagnostics as coverage defects. Review new alerts before merge; fix genuine defects, document narrowly justified false positives or accepted risks, and never exclude source merely to obtain a clean scan. Require High/Critical security findings to block merges once the initial baseline is validated. Record permission exceptions against the actual service identity and least-privilege boundary.

## Beta and release acceptance

Follow [beta qualification](assurance/beta-qualification.md). Version changes authorise publication only after the applicable acceptance evidence is committed. Historical v1.0.0-rc.1–rc.5 tags are reserved. Never fabricate physical qualification results or use a test fixture as hardware evidence. Feature freeze permits fixes and assurance improvements, not scope expansion.

## Dependency maintenance

Dependabot groups minor and patch version updates by ecosystem on its weekly schedule. Major updates remain separate for explicit compatibility review; security updates are not disabled. Compatible major updates can be consolidated into a reviewed maintenance PR. Preserve full SHA pins for Actions and exact documentation package versions. Run every mandatory check and CodeQL before merge. For artifact changes, validate upload/download interoperability and Pages deployment as well as strict documentation builds; publication on main remains a separate verification step. Close superseded PRs only after their changes are integrated, preserving discussion and release tags.

Release validation includes a read-only artifact upload/download round trip with digest mismatch treated as an error, followed by SHA256SUMS validation. Publication depends on both the build and round-trip jobs. The attestation step remains isolated to the publication job with existing permissions; a PR never obtains signing or publication privileges.
