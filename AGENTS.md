# Instructions for development agents

These repository-wide instructions apply to automated contributors as well as human maintainers. Read the relevant source and documentation before making changes.

## Project conventions

- Keep main as the only permanent branch. Use temporary review branches only when needed, and remove them after successful merge where permissions allow. Do not rewrite history or publish releases without explicit authorisation.
- Follow [contribution guidance](CONTRIBUTING.md) and record substantial design decisions in [architecture](docs/architecture/README.md).
- Apply the complete [source file header standard](docs/development/SOURCE_HEADERS.md) to every applicable new or modified original source file. Use the matching template; fill in the actual purpose and correct copyright year. Original project-owner work uses James Currie-Cathey (G5JCC); never assign ownership of another contributor's work or remove upstream notices.
- GPL-3.0-or-later is mandatory for original project contributions. Check third-party licence compatibility and preserve attribution. Do not add a header to formats that cannot support comments.
- Keep implementation simple. Avoid speculative dependencies and hardware claims. Preserve headless management access, credentials and transmit safeguards.
- Run `python3 -m unittest discover -s tests -v` before submitting changes, and inspect the actual CI result on the proposed revision. Describe unperformed hardware or software checks honestly.
- Write clear British English for users. Keep commands, expected results and recovery steps aligned with implementation.

## Brand and interface standards

Use the [G5JCC brand standard](docs/brand/README.md), [local brand assets](assets/brand/README.md) and [design tokens](assets/brand/tokens.json) in new user interfaces, documentation and release materials. Do not introduce HADARS or other unrelated branding. Preserve the exact approved palette, use semantic accessible colours, keep typography local, and use the correct light/dark SVG variant. Do not invent logos or claim upstream affiliation. Prioritise operator legibility over decorative branding. Update the brand tokens and tests together when a maintainer approves a change.

## Documentation is part of the appliance

No feature, interface change, configuration change, status change, behavioural change, command-line change, architectural change or release is complete until its associated documentation has been reviewed, updated, validated and successfully produced.

This applies to people and development agents on every increment. Follow the [Definition of Done](docs/development/DONE.md) and [publication guide](docs/author/README.md). Record the documentation impact with the change. Review operator tasks, every console and local display, settings, statuses, symbols, instruments, API, commands, architecture, hardware support, security, safety, recovery, known limits, README, roadmap and release history. Regenerate affected examples, numbered annotations and diagrams. Inspect the offline and online reader, A4, US Letter and EPUB. A version edit or refreshed digest alone cannot document changed behaviour.

Record a specific reason for any unaffected area. Never waive a failed build or invent acceptance evidence. Use synthetic captures without live transmission, private data or real credentials. Require both protected checks. Publish only an explicitly approved matching revision. Preserve prior assets.
