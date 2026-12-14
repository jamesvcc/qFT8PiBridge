# Tests

Run the repository, installer and appliance tests from a clean commit. The installer test checks the tracked tree against HEAD.

```bash
python3 -m unittest discover -s tests -v
```

The splash rendering test needs Pillow, rsvg-convert and DejaVu Sans. CI installs them on Ubuntu. Hardware and radio acceptance must be recorded separately from software fixtures. No test should transmit automatically.

Source header validation checks the actual start of applicable Git-tracked and non-ignored new source files against the [header standard](../docs/development/SOURCE_HEADERS.md). Run only these checks with `python3 -m unittest discover -s tests -p 'test_source_headers.py' -v`.

## Power page browser check

On a development machine with Python Playwright and its Chromium browser installed, run `python3 tests/browser_power.py`. Set `CHROMIUM_PATH` to use a local Chromium executable. The test serves the checkout and simulated measurements from browser fixtures. It checks the visible control, explanations, confirmation and duplicate submission protection without writing to an appliance. It also checks console navigation from 320 to 1080 pixels, device detection, audio faults, gauges and stale data. It is separate from the standard unit suite.

## Governance regression

Run `python3 tests/governance.py` and `python3 tests/workflows.py` from the root on a development machine. The latter uses PyYAML to inspect job dependencies, permissions and action pins. Run the unit tests with `python3 -m unittest discover -s tests -v`. The release evidence tests use synthetic in-memory records and never write sign-off. [Release options](../docs/standards/RELEASE.md) describe the additional checks.

After a clean commit, build the publications into dist and create the matching archive with `git archive --format=tar.gz --output=dist/qft8pibridge-source.tar.gz HEAD`. Run `python3 tests/distribution.py dist` with Beautiful Soup and Poppler. It checks the committed and rebuilt books and compares every archived file to the checkout before writing source.spdx.json. A non-zero exit requires investigation. No root access, network or live hardware is required by these scripts.
