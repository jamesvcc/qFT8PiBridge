# Baseline compliance and remediation register

Baseline 10a64c5, 14 December 2026. Primary status assesses that revision before integration. The control column identifies retained and newly added safeguards. The last column identifies work still needed or the corrective change in this increment. IDs relate to sections of [the standard](../../PROJECT_STANDARD.md). Priorities are P0 for a blocking safety, integrity or publication issue, P1 before the corresponding claim or milestone and P2 for maintained review. Closure needs new evidence, never just a status edit.

| ID | Requirement | Component | Status | Evidence | Control | Deficiency | Required action | Priority |
|---|---|---|---|---|---|---|---|---|
| 1.1 | Authoritative source and precedence | Repository | Non-compliant | AGENTS.md | Source digest and nested policy test | Standard absent from baseline | Integrated complete source and owner change record | P0 |
| 2.1 | Independent discipline review | Pull requests | Partially compliant | .github/CODEOWNERS | Evidence gate and review template | No enforced second reviewer | Obtain named independent review before release | P1 |
| 3.1 | Brand and attribution | Assets | Compliant | tests/test_brand.py | SVG and token tests | No observed mismatch in checked assets | Review new assets and notices | P2 |
| 3.2 | Supported equipment matrix | Hardware | Not verified | docs/power/QUALIFICATION.md | Hardware evidence gate | No complete combination sign-off | Maintain HARDWARE.md and commission each combination | P1 |
| 4.1 | Typed fresh local API | Collector | Compliant | tests/test_info.py | API fixtures and bounded fetch | Fixtures cover protocol only | Repeat on each supported upstream build | P2 |
| 4.2 | Separate processes and passive observation | Units | Partially compliant | systemd/qft8-appliance.service | Unit and passive evidence tests | Physical contention not measured | Observe audio and serial ownership under load | P1 |
| 5.1 | Refuse unsafe maintenance | Worker | Partially compliant | tests/test_updates.py | Idle guard, confirmation and negative tests | Connection race and human RF inhibition remain | Commission physical inhibit and state changes between checks | P0 |
| 5.2 | Calibrated battery reporting | Waveshare C | Partially compliant | docs/power/QUALIFICATION.md | Power replay and restart tests | Endurance and ageing unmeasured | Validate with a complete controlled run | P1 |
| 6.1 | Private scoped operations | Console | Partially compliant | tests/test_appliance.py | HTTP boundary and privilege tests | Anyone on LAN can act, site isolation unverified | Review isolation and malformed input before deployment | P0 |
| 6.2 | Secret handling | Support and passwords | Partially compliant | tests/test_updates.py | Private ZIP and write-only tests | Fixtures cannot cover all journal formats | Review representative private bundles with canaries | P1 |
| 7.1 | Six views and live states | Browser | Partially compliant | tests/browser_power.py | Required browser regression now includes state precedence | Previously local-only suite | Keep required and test additional client versions | P1 |
| 7.2 | Accessible interaction | Reader and console | Partially compliant | tests/browser_manual.py | Layout, labels, keyboard and disclosure checks | Assistive technology and contrast review incomplete | Run VoiceOver and real-device checks | P1 |
| 8.1 | Resource floor and timing | Pi services | Not verified | docs/architecture/DECISIONS.md | Transfer report and hardware record | No comparable 512 MB and Pi 5 baseline | Record CPU, memory, I/O, audio and thermal deltas | P1 |
| 8.2 | Offline field recovery | Network | Partially compliant | tests/test_network.py | Recovery fixtures and offline navigation | Real hotspot and reconnection deferred | Exercise away and return with SSH fallback | P1 |
| 9.1 | Interrupted upgrade recovery | Installer | Partially compliant | tests/test_boot_recovery.py | Staging, recovery and rollback fixtures | Spare-media power-loss test absent | Qualify interruption at each activation boundary | P0 |
| 9.2 | Verified upstream and channels | Updates | Partially compliant | scripts/maintenance.py | Digest and channel tests | Parser handles stable and beta only | Resolve dev, alpha and rc distribution before using those tags | P1 |
| 10.1 | Complete coverage by task | Handbook | Partially compliant | docs/author/coverage.json | Control, option, state, warning, instrument and figure checks | Mapping does not establish editorial completeness | Independently review every conditional path and prompt | P1 |
| 10.2 | Matched editions | Publishing | Partially compliant | docs/author/ACCEPTANCE.md | Offline and staged reader, PDF and EPUB validation | Print and Apple Books sign-off outstanding | Record device and print review | P1 |
| 11.1 | Protect main | GitHub rules | Compliant | .github/main.ruleset.json | Active ruleset 29433657 and policy tests | Admin changes remain possible | Compare live rules with policy after changes | P2 |
| 11.2 | Dependency integrity and licences | Distribution | Partially compliant | THIRD_PARTY.md | Action pins, source inventory and release review | Build tools and transitive licences need review | Complete provenance review and lock build environment | P1 |
| 12.1 | Negative and regression cases | Validation | Partially compliant | tests/test_updates.py | Unit, browser, policy and release rejection tests | Hardware and exhaustive failure trials absent | Extend recovery and concurrent operation suite | P1 |
| 13.1 | Exact revision and owner-only publication | Release | Non-compliant | .github/workflows/manual.yml | Owner dispatch, check results, digest, evidence and tag controls added | Baseline did not require software gate on dispatch | Verify next authorised release end to end | P0 |
| 13.2 | Historical release preservation | Releases | Compliant | CHANGELOG.md | Tag creation guard and checksums | Historical assets retain historical coverage | Keep original downloads immutable | P2 |
| 14.1 | Traceable task decisions | Contributions | Partially compliant | docs/author/IMPACT.md | Scope-aware impact check and review | Exclusion reasoning needs human judgement | Review rationale and update decisions for exceptions | P1 |
| 15.1 | Separate milestones | Completion | Partially compliant | docs/development/DONE.md | Formal milestone checklist and release gate | Earlier checklist lacked evidence stages | Record each outcome independently from this increment | P1 |
| 15.2 | Publish software during this integration | Release | Not applicable | docs/architecture/DECISIONS.md | No dispatch requested | Governance scope excludes a new release | Keep publication disabled for this task | P2 |

## Integration disposition

The 26 baseline entries include four compliant controls, 17 partial, two non-compliant, two unverified and one inapplicable publication action. Source adoption closes the missing repository instruction once merged. Owner and evidence checks address the dispatch defect. No release has been attempted to demonstrate a positive publication. Reassess these controls at the next authorised candidate. A passing synthetic test alone cannot convert unverified field evidence to compliant.

The live ruleset at baseline required both named GitHub Actions results on an up-to-date pull request, resolved review conversations, linear history and protection against deletion and force push. It required zero approving reviews. Preserve that existing owner workflow pending a decision on independent reviewers and branch administration. Review applications with direct publication rights and repository write permissions separately. Platform-level manual releases remain an administrative risk.

## Remediation increment · 15 December 2026

Baseline `15e1123799c7e8df0df2cb9bc0c30bc9fe2f0137`: both push validation workflows reported success. Finding 5.1 remains open. The proposed worker recheck after service health probes narrows the socket observation race; acceptance requires late-client, listener-loss and probe-failure regression tests, protected CI and physical qualification. The remaining race after the final observation requires operator RF inhibition and disconnection. No other finding is closed by this change.
