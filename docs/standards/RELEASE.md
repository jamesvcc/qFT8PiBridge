# Release control · §§11–15

Publishing requires an explicit owner decision on an exact candidate. A merge, successful Pages deployment or approved governance change is insufficient. Never rerun an old release workflow to publish a new revision.

## Owner amendment · 15 December 2026

This decision supersedes the requirement to complete field qualification before publishing Development or Beta builds. It applies to release timing only. Keep operational safeguards, resolve known blocking safety or security defects and disclose remaining limitations. Never claim physical qualification on the strength of an automated build.

| Channel | Tag suffix | Requirements |
|---|---|---|
| Development | `-dev.N`, `-alpha.N` | Owner-approved GitHub prerelease for field testing |
| Beta | `-beta.N`, `-rc.N` | Same field requirements |
| Stable | No suffix | Owner approval and all nine gates including independent review and both reference boards |

For field builds use steps 1, 5 and 6. Include the exact tag and **Field test only.** in the final release chapter. Record outstanding work. GitHub marks these releases as prereleases and excludes them from Latest. For Stable complete every step. In both cases require repository validation, both manual formats and EPUB, all three CodeQL jobs, a matching clean revision, integrity checks and unique tag. A normal merge updates main. A stable version requires a matching qualification record before the public handbook can be staged.

## Procedure

1. Update VERSION, installer compatibility, dated changelog, release chapter, README, edition and roadmap. Verify upgrade and rollback guidance. Review upstream terms and tool provenance. Preserve existing tags. In 1.0.0 the Beta channel recognises betas, release candidates and finals. Stable accepts finals only. The 1.0.0 Development channel follows main independently of the beta branch. Alpha and dev tags are excluded from the release feeds.
2. Run `python3 tests/governance.py` in a clean committed checkout. Record the candidate digest it prints. It binds the full Git tree except the one qualification file, so adding the record itself does not invalidate the observations.
3. Add `docs/qualification/VERSION.json`, substituting the actual version. Use a JSON object with keys `version`, `candidate`, `reviewer`, `gates`. The reviewer is a named independent reviewer. Each gate below is an object containing `status`, a specific `result` and `evidence`, the relative path of a tracked report under docs/qualification. Do not include secrets, identifying station logs or passwords. Reports must predate the final digest calculation and include method, dates, conditions, expected and actual results and sign-off.
4. Required gate keys are `rf_safety`, `security`, `dependencies`, `recovery`, `performance`, `accessibility`, `documentation`, `hardware` and `independent_review`. Each needs PASS. For hardware include the configurations, tests and results specified in TESTING.md. Do not report a pass with unresolved mandatory checks. Optional exclusions require a documented rationale and explicit owner acceptance in the reviewed report. No automated exception bypass is provided. Do not use placeholders to unlock publication.
5. For Stable run `python3 tests/governance.py --qualify` locally. Submit all changes through a pull request. The merged tree must match. Verify active protections, reviewed evidence, source and exact main check results. Only jamesvcc may dispatch Manual validation on main with the exact v-prefixed tag. The actor and re-run initiator must both be the owner. Leave the field blank for a rebuild. A non-empty dispatch uses `--publish-tag TAG --checks PATH` to validate channel requirements, matching revision, required software and CodeQL check results, documentation and artifacts before creating a release. If blocked, fix the cause in review and build a new candidate.
6. Compare the published tag with REVISION, download every asset, verify SHA256SUMS, inspect release notes, source, licence inventory, offline ZIP, print editions, EPUB, quality and qualification records and public links. Report publication only after verification. A failure after GitHub starts creating a release requires owner review. Do not overwrite assets or move a tag.

The source inventory describes repository files, not the installed OS or a separately downloaded qFT8 binary. Automation validates evidence structure and linkage. Humans verify the measurements, licences and reviewer identity. GitHub administrators retain platform rights outside this workflow. Repository rules do not establish organisational separation of duties.

### Evidence format and automation

In each referenced Markdown report include the exact gate key, test notes, findings and reviewer. The hardware gate also has a `systems` array. Each entry includes board (use `Zero 2 W` and `Pi 5` for the required references), os, radio, firmware, client, cable, power, display, network, date (YYYY-MM-DD), measurements and status. Record additional approved combinations in the same format. The automated minimum does not narrow the qualification obligations.

From the root run `python3 tests/governance.py --base BASE_SHA` to check impact against a full Git base SHA. The internal `--checks PATH` option validates a GitHub check-runs response for HEAD. These checks read tracked files and Git history as an ordinary user. Missing required records, missing checks, stale digests, incomplete review or invalid references stop the command with a non-zero result. Correct the source or obtain the missing evidence before repeating. A dry run must never create qualification data.

## Known issues and corrections

1. Record confirmed public defects in GitHub Issues with the `bug` label. Include affected builds, reproduction, impact, workaround and acceptance tests. Follow SECURITY.md for private disclosures. Keep a report open until the fix has evidence, with the fixing PR and regression tests linked. A proposed milestone is not a promise.
2. For every open bug, link its full issue URL in the current version section of CHANGELOG.md and under a **Known issues** heading in the final manual chapter. Explain symptoms and a safe workaround or state that none exists. State affected versions if an issue only applies to earlier installations. Record resolved defects as fixes with issue links in the next release. Retain earlier history.
3. The read-only publication job lists all pages of open issues labelled `bug` and passes the JSON pages to `python3 tests/governance.py --open-bugs PATH`. Pull requests are excluded. Missing links or a failed query block publication. Review accuracy, scope, severity and workarounds manually. Listing a defect does not waive a safety or security requirement.
4. The last chapter generates RELEASE.md and ships in HTML, both PDFs and EPUB. Check each output. Add dated corrections to the live release description and current handbook after publication. Keep historical tags, files and checksums intact.

## First public release

For v1.0.0 only, the owner authorised a parentless launch after private restoration and migration tests, review of the exact tree and full qualification. Validate the staged root independently before changing the public branch. Stop if any remote reference has moved, protection prevents replacement, or evidence is incomplete. Keep all backup material private. Restore protections and verify the single root, CI, Pages and owner dispatch before declaring success. Use the annotated tag workflow. Verify the tag resolves to REVISION and check every download from a clean system. No future rewrite is authorised.

If a tag exists after a failed upload, stop. Inspect the annotated object, target, existing draft, uploaded assets, workflow logs and checksums. Do not rerun the creation job or move the tag. Require owner review before recovering the matching release.

## Initial release exception · 17 December 2026

For the parentless 1.0.0 launch only, the product owner accepts the review in place of separate independent sign-off and hardware reports. Record only the role, never personal reviewer details. This supersedes conflicting evidence requirements for this release alone. Retain all automated checks, actual safety controls, verified recovery and exact-revision verification. Do not infer measured hardware qualification. All later releases follow the ordinary policy.

## Branches and handbook corrections

The owner designates main for stable installations and beta for all changes. Obtain explicit owner authorisation before opening any pull request to main or promoting changes. Both receive repository and manual checks. Only main deploys Pages. When publishing documentation corrections to the 1.0.0 handbook, check the original qualified root and require that only the reviewed documentation, test and CI paths have changed. A correction never qualifies a new software release. Publication of a new release still requires exact-revision qualification and owner dispatch.

In 1.1 the console follows main and beta directly. Both branches supply installable code. Require review and checks before merging. Keep prerelease work on beta. Updating a branch does not publish a tag.


## Owner-approved Beta prereleases · 19 December 2026

The owner authorises the protected workflow to publish an exact Beta prerelease without moving Main. After both required checks and all three CodeQL jobs pass on the current beta head, the owner selects the beta branch in **Manual validation → Run workflow**, enters the exact matching v-prefixed beta or RC tag, and dispatches. Recheck the selected head and approved SHA immediately before pressing Run workflow. Only jamesvcc may dispatch or retry. The manual build retains Beta artifacts; Pages is skipped on Beta. Qualification checks the branch head, tag, known-issue inventory and exact-revision check results. Publication refuses existing tags, stale heads, and stable/development tags on Beta; the release is always a prerelease and never Latest. Main still requires successful Pages deployment and Stable qualification. Verify published assets and checksums before sharing. This supersedes only the earlier main-only dispatch rule for Beta prereleases.

Retain the additionally owner-approved classic branch protection for exactly `beta` (pull request, resolved conversations, linear history, enforced for administrators, no force pushes or deletion), alongside the active Beta ruleset and its required checks. It was added to address missing default CodeQL scans. Do not infer scan coverage from a protection flag: verify the three successful exact-head analysis results before both the protected merge and owner dispatch. If analyses are absent, hold the release and investigate configuration without weakening Main or the Beta ruleset.

## v1.1.0 owner attestation · 26 December 2026

The project owner reported completing the acceptance programme, directed formal publication, explicitly declined to supply detailed records and directed the release to proceed. This is a one-time owner-approved exception to the documentary qualification requirement for v1.1.0 only, superseding the ordinary steps 3–4 for this exact candidate. Use the version-specific decision `owner-attestation-v1.1.0`, dated 2026-12-26, with the exact candidate digest and tracked [owner record](../qualification/OWNER-1.1.0.md). No synthetic PASS, independent reviewer identity or hardware measurements are recorded. Report owner-attested completion and the absence of independent evidence. All other Stable requirements, five exact-head checks, protected PR, RF/operational safeguards, checksum verification and owner dispatch remain mandatory. No standing exception, general bypass or exception for later versions is authorised.
