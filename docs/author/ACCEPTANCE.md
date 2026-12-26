# Publication checks · 1.0.0

## Scope

The operator manual covers the Raspberry Pi appliance. The separately supplied qFT8 application has its own documentation. The local reader, print editions and EPUB share the same chapters. Reproduce the checks in the [publication guide](README.md). Use [coverage.json](coverage.json) to trace controls, selected status labels, illustrations, services and command options.

The browser checks exercise chapter navigation, search, illustration loading and responsive layout using local files. They do not qualify the Pi web server, assistive technologies or live network operation. The console illustrations use simulated inputs. Numbers match the adjacent explanation. Platform prompts, secrets and real joining codes are deliberately excluded. Automated mappings cannot establish editorial completeness.

## Outstanding evidence

A successful build does not authorise publication. Require the matching CI results and independent review before release. Record physical checks against the exact revision with board, software, firmware, equipment, procedure and outcome. Keep personal credentials and live station data private.

## Device acceptance still required

- [ ] On an actual Pi, disconnect the Internet and open /manual. Check all downloads, the screen and hardware buttons. Compare receive-only views with the actual clients. Confirm recovery on a spare installation.
- [ ] Import the new EPUB into Apple Books on Mac and iPhone or iPad. Verify the portrait thumbnail, author, title and distinct edition. Open the cover and title page.
- [ ] Jump through parts and chapters. Follow cross-references and return. Search for Bridge only. Check reading order and VoiceOver descriptions.
- [ ] Increase type size, rotate the phone and switch to dark appearance. Verify numbered keys, diagrams, code wrapping, zoom and release history. Reopen offline and confirm the saved position.
- [ ] Print representative pages on both paper sizes at actual size. Check line legibility, greyscale contrast, margins and binding clearance. Record device, system version, edition, finding and corrective action.

## Local build · 17 December 2026

The 1.0.0 build mapped 111 controls, 52 console views and 13 path diagrams across 43 chapters. Chromium opened each chapter in both the offline reader and a local Pages staging directory at 1280 pixels in light appearance and 375 pixels in dark appearance. Search, history, skip focus, command selection without clipboard access and image loading passed. These are local tests.

WeasyPrint 70.0 produced 82 A4 and 85 US Letter pages. Both PDF outlines contain 145 entries. Sampled the cover, contents, opening, installation and release pages in both formats. EPUBCheck 5.4.0 reported zero errors and warnings. The build verified cover and navigation metadata. The edition checksums cover the checked-in reader and books. Repeat all checks for the final source revision.

## 1.1.0-beta.1 · 17 December 2026

Review both release choices, the updated console capture and the warning about returning to an older build. Confirm the offer expires when the selected branch changes. Check the three choices after returning to 1.0.0. Physical testing remains outstanding.

Mini PiTFT field check pending. On a clean Zero 2 W test with SPI off and on, verify rotation, colours, all four corners, buttons, reboot and return to main. Preserve the working card. Confirm separate HDMI, custom and headless flows.


## 1.1.0-beta.2 · 19 December 2026

The upstream 3.49 bridge JAR was downloaded from the stable release and matched the published SHA-256 (36e29d4067846a238ccca21dcad593fed9b1cffe980b91f0b2d73afe40235884). Java 21 reported the expected bridge version; help confirms that the dedicated distribution rejects the legacy --bridge flag. Isolated loopback smoke test with no connected radio or client reported API v1, listening, healthy, encrypted, zero clients, and maintenance idle through the appliance parser. Physical Pi, CAT/audio, connected client, clean install, migration and rollback, Apple Books and print checks remain outstanding. This is field-test evidence only; do not infer physical qualification.

Local evidence for this edition: 183 unit tests passed without skips; the workflow, repository governance, source syntax and handbook mappings passed. Chromium exercised all 44 chapters at 1280px light and 375px dark; the console browser checks passed with the same-version distribution migration fixture. The regenerated editions have 84 A4 pages and 86 US Letter pages; EPUBCheck 5.4.0 reported zero errors, warnings or notices. Edition checksums passed. GitHub exact-revision checks and independent review remain separate release gates; these local checks do not replace them.

## 1.1.0-beta.3 · 19 December 2026

Corrective change for [#57](https://github.com/jamesvcc/qFT8PiBridge/issues/57); field verification remains open. Isolated upstream 3.49 dedicated JAR: rapid reads returned HTTP 429 after five successful requests. Eight consecutive corrected maintenance snapshots each returned healthy and idle, with bounded retry delays. Ten information tests and 31 update tests passed, including complete fresh samples, sustained throttling, non-429 errors, and unsafe status. No radio or client was attached during loopback testing. Physical installation, upgrade, recovery and RF-inhibited CAT/audio/client checks remain outstanding.

## 1.1.0-beta.4 · 20 December 2026

On 437f264 the owner observed the V4 picture after the initial wait and a successful client connection on a Zero 2 W with dedicated 3.50. Pi 5 connection failure and the earlier interrupted installation remain unexplained. Repeat fresh installation, first refresh, recovery and matched client tests on this revision before promotion. No RF or battery qualification inferred.

## Radio Face · unreleased Beta · 21 December 2026

The first implementation commit 7c4212a passed GitHub repository validation (224 tests) and the PDF and EPUB workflow. Local Chromium exercises covered synthetic operator data and the offline reader. The rebuilt A4 and Letter editions contain 89 and 90 pages respectively. EPUBCheck 5.3.0 returned no warnings or errors. Selected rendered pages were inspected. The subsequent cleanup removes the five obsolete dashboard images and adds a [pixel reference sheet](../display/radio-face-reference.png). Recheck both workflows on the final revision.

An independent AI review identified a known client-closure health reason, activity-only TX precedence and retention of the legacy record after repeated writes. These were corrected before the first implementation commit. No human sign-off, Apple Books, physical print, real SPI waveform, Pi performance, UPS endurance or physical shutdown confirmation is claimed. See the [bench procedure](../display/RADIO_FACE.md).

## 1.1.0-beta.5 · 21 December 2026 · Field test candidate

Radio Face edition. Local testing used simulated data, Chromium and a librsvg adapter. The initial software run after staging the version passed 225 tests. Rebuilt the bundled books and reader cover after detecting the old edition. Require exact-head GitHub validation, publication checks and owner dispatch. Hardware, real RF, Apple Books and physical print checks remain outstanding. See the Radio Face bench procedure above.

## 1.1.0-beta.6 · 21 December 2026

Field test candidate. Simulated slots exercise two cleaning cycles, standby, early dial changes and failed writes. Synthetic Chromium checks cover the Radio Face icon and timing text. Require exact revision CI. Glass, SPI waveforms, battery use, ghosting, physical print and Apple Books remain unverified.

## 1.1.0-beta.7 · 21 December 2026

The operator reported a working V4 on the earlier Beta. This is partial field evidence. Recheck the candidate on both reference boards and inspect an actual support archive. Automated tests use synthetic preview, controls and station data. Physical print, Apple Books, panel measurements and recovery sign-off remain open.

## Beta 8 · Radio presence

Exercise both devices independently and together, then disconnect both. Verify stale evidence, priority warnings and two distinct samples before leaving an active layout for Standby. Simulated renders and bus tests cannot qualify QMX detection or panel timing. Physical checks remain open.

## Beta 9 · Bridge configuration

On spare media validate migration from Beta 8, alternate ports, encrypted and private network operation, API key and certificate renewal, profile rollback, credential handling, display indications and each available receiver on Zero 2 W and Pi 5. Verify the settings survive power cycling. No equipment qualification is claimed.

## 1.1.0-beta.10 · 26 December 2026 · Candidate

The three upstream dedicated JARs were reviewed; 3.51 matched the published SHA-256 and started with Java 21 on an isolated Linux amd64 host. API v1 health and status were observed without radio or client. The owner reports the Pi 5 connectivity fix. RF, CAT/audio with clients, ARM64 install, physical recovery and display qualification remain open. See [capability and qualification register](../architecture/RADIO_TELEMETRY.md).

A local synthetic instrumentation run averaged 6.4 microseconds per update (100,000 in-process calls on the development host; not a before/after appliance benchmark). The 245-test local regression run had no failures and one optional terminal dependency skip. Actual Chromium captures exercised 61 views, the control browser checks passed, and the offline reader exercised 46 chapters at 1280px light and 375px dark. These do not establish Pi performance or independent hardware qualification. Require complete generated edition verification, exact-head GitHub CI and applicable review before publication.

The rebuilt A4 and US Letter manuals contain 96 and 99 pages, respectively. EPUBCheck 5.4.0 found zero errors, warnings or notices; edition checksums verified. Selected PDF pages and the two RF captures were visually inspected. Full print, Apple Books and independent publication review remain outstanding. Beta Pages deployment remains prohibited by the approved branch policy.

26 December 2026, Beta 10 publication preflight: the current open-bug inventory (#37 and #57) passes the release checker after adding both references and workarounds. Owner field-test authorisation and outstanding qualifications are in the final release chapter. A4 (96 pages), US Letter (99 pages) and EPUB rebuilt; EPUBCheck zero errors/warnings and edition digests pass. The revised A4 release page was visually inspected and the Letter last-page text inspected. No screenshots, implementation or physical qualification changed.

## 1.1.0-beta.11 · 26 December 2026 · Candidate

X306 physical revision, mounting, charge, power transition, independent review, resource floor and display combination evidence are NOT RUN. See the [qualification procedure](../power/X306-V1.3.md#owner-physical-qualification). Automated fixtures cannot establish physical operation. No publication authorised.

Local synthetic Chromium browser and offline reader checks passed; 48 chapters, 159 controls and 63 actual console captures were generated. A4 and Letter editions built; EPUBCheck 5.3.0 returned zero errors/warnings. The new Power and Settings examples were inspected. Physical print and Apple Books remain unverified; exact-head CI and independent review remain required.

Local clean-tree regression: 251 tests passed without skips; workflow boundaries, shell/JavaScript syntax, Python compilation, documentation impact, handbook and edition digest checks passed. The local SVG command used a librsvg/Cairo adapter, not the distribution's native rsvg-convert executable. A4 101 pages and Letter 105 pages; selected affected pages reviewed visually. Distribution parity, packaged offline-reader navigation, complete Git source inventory and SHA-256 release manifest verified locally. These checks are not exact-head hosted CI, independent review or a physical qualification.


## 1.1.0-rc.1 preparation · 26 December 2026

Rebuild the matching editions and retain the earlier Beta editions. Local regression and browser fixtures must exercise the two corrective changes without transmitting. An active process or rendered fixture does not qualify the panel, sensor, radio or stable software. Exact-head review, physical tests, Apple Books, print and public Pages release remain separate gates.

Local manual evidence: 49 chapters, 159 controls, 63 fixture-based actual console captures and 14 diagrams. Offline reader passed every chapter at 1280px light and 375px dark; browser power checks passed. A4 (102 pages) and Letter (107 pages) produced; EPUBCheck 5.3.0 zero errors or warnings, edition checksums passed. Selected A4 front and release pages inspected; full visual and independent review, physical print and Apple Books remain unrun. Workflow boundary, shell/JavaScript syntax and Python compilation checks passed. The local PDF/SVG tooling is a development-host substitute, not hosted CI.

Committed candidate regression: 253 tests, zero failures, one optional asyncssh dependency skip. The documentation-impact/governance check against the published Beta.11 baseline passed. Hosted exact-revision checks must repeat the applicable tests including the unavailable dependency. No stable gate is marked PASS by this local run.

## 1.1.0 formal release preparation · 26 December 2026

Owner reports acceptance completed and explicitly directs formal publication without supplying the nine detailed qualification reports or named independent reviewer record. See the version-specific owner acceptance decision in docs/qualification/OWNER-1.1.0.md. No independently verified physical, performance, reviewer or assistive technology claim is made. Runtime code remains identical to the prepared RC. Regenerate the release edition and require all five exact-head hosted checks and protected owner-dispatched publication.

Local final-edition checks: recaptured 63 fixture console views; 49 chapters, 159 controls and 14 diagrams mapped. Reader checks passed at 1280px light and 375px dark; power browser tests passed. A4 102 pages, Letter 107 pages; EPUBCheck 5.3.0 zero errors/warnings and edition digests passed. The rebuilt A4 cover, title, contents, installation and final release pages were inspected. Full visual review, physical print and Apple Books evidence are not independently verified. Local SVG conversion used the development-host librsvg adapter.

Committed candidate regression: 254 tests, zero failures, one dependency-related skip (asyncssh absent on local development host); the full suite and governance/impact check against Main passed after moving generated release staging files outside the source checkout. Hosted validation must repeat the exact-revision checks. The one-time acceptance regression rejects stale digests, other versions, malformed records and missing evidence.
