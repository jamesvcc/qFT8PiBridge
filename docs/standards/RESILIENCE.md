# Engineering register · 15 December 2026

Reviewed [main at 15e1123](https://github.com/jamesvcc/qFT8PiBridge/commit/15e1123799c7e8df0df2cb9bc0c30bc9fe2f0137), version 0.9.0-beta.1. This is development work. The original release and assets are unchanged. Each row inherits its section, requirement, affected component and original evidence from [the baseline](COMPLIANCE.md). This table tracks the remaining risk after reinspection. All changed rows refer to [implementation c2b36fd](https://github.com/jamesvcc/qFT8PiBridge/commit/c2b36fd00e362250787bf61103cf3cbcc6a9c604) and [PR 21](https://github.com/jamesvcc/qFT8PiBridge/pull/21). The final review revision includes this register. The late socket check and test originate in [PR 20](https://github.com/jamesvcc/qFT8PiBridge/pull/20).

## Evidence key

- R covers test_resilience, test_updates, test_boot_recovery, test_bridge and test_appliance under tests. Read [maintenance](../UPDATES.md) and [the decision record](../architecture/DECISIONS.md).
- V covers test_info, test_display, test_power, test_radio, test_network, browser_power and the [control and illustration inventory](../author/coverage.json).
- B covers handbook.py, browser_manual.py, distribution.py, EPUBCheck, edition.sha256 and [editorial acceptance](../author/ACCEPTANCE.md).
- Q covers governance.py, test_governance, workflows.py, test_repository and [release control](RELEASE.md). Consult the Actions checks for the exact PR head. An earlier green run never qualifies a later tree.
- A, B-bench, C, D and G refer to [physical sessions and the Golden Path](FIELD-ACCEPTANCE.md). All await evidence. W means Software verified — hardware qualification outstanding. I means In progress. O means Open. X means Blocked. C-verified means Closed — verified only for the stated scope. No waiver, deferral, release approval or risk acceptance is inferred.

| ID | Priority | Owner | Cause and consequence | Change or retained evidence | Acceptance and remaining risk | State |
|---|---|---|---|---|---|---|
| 1.1 | P0 | Maintainer | Missing source allowed policy drift | Q, PR 19 added exact owner source and policy check | Source hashes match and enforcement tests pass. Compare at every revision | C-verified |
| 2.1 | P1 | Reviewer | Single maintainer can miss faults | Q requires named release review | Independent reviewer must assess the final tree and record findings. Owner to designate | X |
| 3.1 | P2 | Design | Token drift would obscure states | test_brand and B figures retain palette | Token and attribution checks pass for this tree. Contrast remains under 7.2 | C-verified |
| 3.2 | P1 | Hardware | Detection lacks system evidence | V and HARDWARE.md distinguish targets | Pass A and B-bench per combination. Untested devices stay unqualified | X |
| 4.1 | P2 | Integration | Old or malformed data could look live | R and V reject stalled, duplicate and invalid samples | Repeat stale and disconnect cases on each upstream build in A. Client semantics may change | W |
| 4.2 | P1 | Integration | Competing access could interrupt receive | V retains separate passive services | A and B-bench must show sole serial ownership and uninterrupted audio | W |
| 5.1 | P0 | Station safety | A client could arrive during health checks | R adds qFT8 health, activity, ownership and second socket check | C must refuse conflicts and show no disruption. Final race remains. Physical inhibition required | W |
| 5.2 | P1 | Power | Age and load change useful capacity | V and R reject non-finite UPS data | A checks missing readings and estimate labels. No endurance claim | I |
| 6.1 | P0 | Security | Foreign hosts could retrieve telemetry | R restricts reads and rejects ambiguous framing | C must show network isolation. Private routed clients can still act without login | W |
| 6.2 | P1 | Security | Errors can include arguments or user data | R checks archive filtering. Maintenance logs exception class only | Inspect real redacted exports in C. Novel journal content remains a risk | I |
| 7.1 | P1 | UX | Retained live readings could mislead | V adds expiry and blocked reasons. B capture 38 | G and D must demonstrate recovery without a stale active display | W |
| 7.2 | P1 | Accessibility | Keyboard checks miss assistive and sunlight failures | B verifies skip navigation and responsive reading | D must pass with screen reader, zoom and both themes | I |
| 8.1 | P1 | Performance | Entire downloads and releases occupied RAM | R, streaming comparison below | A and B-bench need CPU, RSS, latency and audio budgets approved by owner | I |
| 8.2 | P1 | Networking | Delayed switch could interrupt a new client | R rechecks before activation. V covers recovery policy | C needs real DHCP, abandoned trial and reconnect results. Switching is not atomic | W |
| 9.1 | P0 | Installer | Separate records allowed mixed recovery | R validates targets, syncs renames and retries one paired record | C plus approved spare-media power-loss testing required. Package and helper changes are separate | W |
| 9.2 | P1 | Maintenance | Unsupported release labels could mislead | R keeps reviewed stable and beta policy, validates package and revision changes | Before another channel, require owner eligibility rules and end-to-end upgrade evidence. Cached bytes lack continuous attestation | I |
| 10.1 | P1 | Editor | Indexing can miss unclear steps | V and B map 84 controls, add refusal and repair guidance | G must finish without extra explanations. Independent copy review pending | I |
| 10.2 | P1 | Publishing | Renderer variation affects print and reading | B checks paper sizes, EPUB and both HTML paths | D needs actual print and Apple Books review | I |
| 11.1 | P2 | Maintainer | Administrative drift could bypass checks | Q and reviewed active main ruleset 29433657 | Both named checks required at inspection. Recheck before merging | C-verified |
| 11.2 | P1 | Security | Tool and licence chain incompletely assessed | Q checks action pins. THIRD_PARTY notices retained | Review every distribution input and transitive licence before release | O |
| 12.1 | P1 | QA | Happy paths missed interrupted operations | R adds retry, link escape, malformed input and Wi-Fi fault cases | A through D and G plus extended outage and storage fault coverage remain | I |
| 13.1 | P0 | Release | Historical dispatch lacked complete gate | PR 19 and Q bind review to tree digest | Independent review and witnessed negative dispatch controls on an isolated candidate required. No live dispatch | I |
| 13.2 | P2 | Release | Replacing an old asset breaks provenance | Q and changelog separate field edition and original tag | Existing tag and six assets retained. No historical revision made | C-verified |
| 14.1 | P1 | Architecture | Machine checks cannot judge reasons | Q, impact log and decision entry explain remaining race | Reviewer must confirm decisions and exclusions against diff | I |
| 15.1 | P1 | QA | One status hid untested milestones | Q and separate field sessions | Require matching revision, actual results and owner decision for each release gate | I |
| 15.2 | P2 | Owner | Accidental publication would imply qualification | Q, no release requested or dispatched | Development-only scope observed. Future publication needs explicit authority | C-verified |

## Measurement and limits

On the same Python 3.12 host and the same 2,196,032-byte original A4 file, one warm-up followed by five reads into a discard sink with tracemalloc gave 2,200,842–2,200,874 peak bytes for read_bytes and 136,262–136,422 for copyfileobj with 65,536-byte chunks. This isolates Python allocations. It excludes socket buffers, Pi RSS, CPU, latency and concurrent clients. Staging now compares per-file SHA-256 digests and checks links before reading. The browser skips hidden slot rendering.

The software exercise uses synthetic radio evidence, temporary directories and a loopback HTTP server. It does not touch the operator's radio, change network profiles, install packages on a Pi or validate electrical behaviour. No candidate is selected while the open gates remain.

Local verification on 15 December covered 117 isolated tests, workflow and governance checks, console automation and all 41 chapters in both direct and Pages-staged form at 375 and 1280 pixels. The two 64-page A4 and 68-page Letter editions passed text sampling and size checks. EPUBCheck 5.2.1 reported zero errors and warnings. All three downloads match the edition manifest. Re-run after changes and use the review checks for the exact remote revision.

| Priority | Closed | Software verified, physical pending | In progress | Blocked | Open |
|---|---:|---:|---:|---:|---:|
| P0 | 1 | 3 | 1 | 0 | 0 |
| P1 | 0 | 3 | 10 | 2 | 1 |
| P2 | 4 | 1 | 0 | 0 | 0 |

## RC1 development update · 15 December 2026

The table above is the 74dee6a checkpoint. For the RC1 changes, use [the RC1 assessment](RC1.md) alongside those dispositions. In particular the new release selector addresses the RC ordering gap under 9.2. The previous limitation applied to Beta 1. Qualification still requires evidence from the actual candidate.

For the [RC1 defect evidence](RC1.md#defect-evidence--15-december-2026), see the dated assessment. The historical counts above exclude later GitHub issues. The [operator guide to known issues](../KNOWN_ISSUES.md) separates those defects from outstanding field checks.
