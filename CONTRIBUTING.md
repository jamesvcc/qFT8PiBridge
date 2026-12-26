# Contributing

Thank you for helping develop qFT8PiBridge. Discuss substantial architecture or hardware changes in an issue before implementing them.

## Before every contribution

Read the [permanent standard](PROJECT_STANDARD.md), [discipline guides](docs/standards/README.md) and [current decisions](docs/architecture/DECISIONS.md). Apply the [Definition of Done](docs/standards/DEFINITION_OF_DONE.md). Document impact and verification with the change. Follow [release controls](docs/standards/RELEASE.md) before any publication. A version or digest update alone cannot close a quality finding.

Changes to the standard require an explicit owner decision. Preserve the complete authorised text, update its fingerprint, record scope and justification in the decision log, update the compliance matrix and test both permitted and rejected cases. Review the diff against the previous standard. A green check does not authorise a policy change.

## Make a change

Use [Beta](https://github.com/jamesvcc/qFT8PiBridge/tree/beta) for all changes. Wait for explicit owner approval before opening a publication pull request to `main`. Leave your installed station checkout alone. To start feature work in a separate directory, run

```sh
git clone https://github.com/jamesvcc/qFT8PiBridge.git qFT8PiBridge-dev &&
cd qFT8PiBridge-dev &&
git switch --track origin/beta &&
git switch -c feature/my-change
```

1. Use a fork or a short-lived working branch based on your intended target.
2. Keep the change focused and explain the intended operator outcome.
3. Add tests and update the relevant documentation. Run the available checks:

   ```bash
   python3 -m unittest discover -s tests -v
   ```

4. Open a pull request against `beta`, including for maintenance. Describe the change, the tests performed, the limitations and any compatibility or recovery implications.
5. Resolve review comments and wait for validation. Remove the working branch after merging.

Keep both long-lived branches. Bring stable fixes into development before release review. Do not rewrite public history or publish a release without maintainer approval.

## Engineering expectations

Prefer simple, maintainable, locally served software and explicit failure handling. Separate simulated evidence from physical hardware testing. Preserve access to a headless Pi and never trigger transmission through installation, routine diagnostics or automated tests. For hardware tests, disable TX unless an authorised operator is performing a deliberate, supervised transmit check.

Use British English in user documentation. Explain prerequisites, commands, expected results and recovery steps. Never commit passwords, tokens, private configuration, station logs or unsanitised diagnostics.

By contributing, you agree that your original contributions are provided under the project's [GNU General Public License, version 3 or later](LICENSE) (`GPL-3.0-or-later`). Follow the mandatory [source file header standard](docs/development/SOURCE_HEADERS.md) and use the supplied language templates. The project owner's original files carry James Currie-Cathey (G5JCC)'s copyright notice; other contributors retain their own copyright unless formally assigned. Preserve the notices and terms of any third-party material; discuss new dependencies and check licence compatibility before introducing them.

See the [community code of conduct](CODE_OF_CONDUCT.md) and [security policy](SECURITY.md).

## Visual identity

Follow the [G5JCC brand standard](docs/brand/README.md) for project visuals, interface design and documentation. Reuse the local assets and design tokens. Check normal-text contrast, keyboard focus, responsive layout and light/dark behaviour for interface changes. Do not reintroduce previous club branding.

## Repository administration

The reviewed [branch ruleset](.github/main.ruleset.json) targets main. It requires a pull request with all review threads resolved, an up-to-date branch and both GitHub Actions jobs passing. The project has a single maintainer, so the required approval count is zero. Merge by squashing. Keep the two job names stable when editing workflows. Coordinate any rename with the required checks in GitHub.

The ruleset file takes effect only when applied to GitHub. An administrator can import it under **Settings → Rules → Rulesets** or apply the full policy from a reviewed checkout on a development machine with Python 3 and GitHub CLI authenticated for this repository.

```bash
python3 scripts/configure_github.py
python3 scripts/configure_github.py --apply
```

The first command reports the current protection flag. The second checks the latest main jobs, installs and verifies the ruleset, configures squash merges and deletion of merged branches, adds repository metadata, requires pinned actions and defaults workflows to read access without PR approval. It requests private vulnerability reporting, Dependabot alerts and security updates, secret scanning, push protection and CodeQL default setup. It uses the current GitHub CLI session. Keep administrative credentials off the Pi and out of Actions.

Check **Settings → Rules → Rulesets** and **Security** after applying. Confirm the dependency graph is enabled and review the initial code scan. If an operation fails, inspect its message and rerun after resolving it. Successful operations persist. The script leaves existing rulesets intact. Review conflicting rules in GitHub before changing them. To recover from a renamed or unavailable required check, edit that check in **Protect main** and run a fresh pull request.

## Publish an approved release

1. Set VERSION, update CHANGELOG.md and append a dated release chapter at the end of docs/author/chapters.html. Keep earlier releases in chronological order and update the contents links. Cover highlights, migration, known limits and recovery.
2. Follow [the publication guide](docs/author/README.md) and run `python3 scripts/build_manual.py dist`. Inspect both PDFs, the EPUB and RELEASE.md. Copy the PDFs and EPUB into docs/manual, commit the offline editions and review the changes through a pull request.
3. Follow the [release evidence procedure](docs/standards/RELEASE.md). Once the applicable channel requirements and main checks pass, the owner can approve this exact revision and open Actions → Manual validation → Run workflow on main. Enter the exact tag, including the initial v. Leaving the field empty rebuilds only. Publication is restricted to matching dev, alpha, beta, rc and stable versions on the current main revision.
4. Confirm the release status, checksums, asset downloads and Pages links. Never replace a published tag. Correct mistakes in a subsequent release.

## Documentation impact on every contribution

Apply the [Definition of Done](docs/development/DONE.md). Read [how to publish the handbook](docs/author/README.md) before editing. Change the author source, regenerate the offline set and include evidence with the implementation. A behaviour change needs an explanation an operator can use. Give a specific reason where no illustration or text changes. The protected documentation job compares source, inventory, capture targets and edition hashes before building all formats.

## Defect tracking

Use the [bug template](https://github.com/jamesvcc/qFT8PiBridge/issues/new?template=bug.yml) for public faults. Never attach unreviewed station data or credentials. Report vulnerabilities privately under [SECURITY.md](SECURITY.md). Maintainers follow the [known issue procedure](docs/standards/RELEASE.md#known-issues-and-corrections) through publication and closure.

### Maintainer-directed merges

Under the [standing merge authority](AGENTS.md#standing-merge-authority--owner-decision-of-17-december-2026), Codex may complete a protected squash merge into beta only for owner-requested work after the required checks and review. Contributors cannot grant this permission through a pull request. Publishing any release still requires explicit owner approval.

## Confirmed interruptions · owner decision of 20 December 2026

For confirmed console updates, software restoration, bridge restart, reboot and shutdown, a connected client alone no longer vetoes maintenance. This supersedes blanket client disconnection in §§5 and 9 for these actions only. Require physical RF inhibition, disabled automatic transmission and fresh station evidence. Reject keyed, armed, contradictory and uncertain states. The worker owns shutdown, verification and recovery. Keep strict isolation for TX commissioning, credentials, local installation and network changes. Test both paths before promotion.

## Retained snapshots · owner decision of 20 December 2026

Remove every connection code and all display access to Wi-Fi secrets. Join manually. Legacy join and console page values map to Network. Preserve credentials, profiles and existing hardware. Use only reviewed snapshots. The V4 dashboard decision is superseded by Radio Face. Do not infer RF safety from a retained image. Hardware selection remains local pending qualification of remote commissioning.

## Radio Face · owner decision of 21 December 2026

Replace selectable V4 dashboards with one white, six-area Radio Face. Every area accepts Off. Use a shared one-bit renderer for previews and hardware. Default to 15-second opportunities and skip unchanged frames. Keep panel safeguards independent of the chosen interval. Preserve orientation and hidden dial settings. Verify migration and rollback using the original preferences. Require representative renders, browser tests and simulated bus tests for changes. Disconnect enters standby only on confirmed evidence. A retained image cannot prove that Linux has halted or that transmission is inhibited. Keep work on Beta and retain the physical qualification gate.
