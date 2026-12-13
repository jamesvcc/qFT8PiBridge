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
