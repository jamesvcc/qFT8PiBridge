# Tests

Run the repository, installer and appliance tests from a clean commit. The installer test checks the tracked tree against HEAD.

```bash
python3 -m unittest discover -s tests -v
```

The splash rendering test needs Pillow, rsvg-convert and DejaVu Sans. CI installs them on Ubuntu. Hardware and radio acceptance must be recorded separately from software fixtures. No test should transmit automatically.

Source header validation checks the actual start of applicable Git-tracked and non-ignored new source files against the [header standard](../docs/development/SOURCE_HEADERS.md). Run only these checks with `python3 -m unittest discover -s tests -p 'test_source_headers.py' -v`.

## Power page browser check

On a development machine with Python Playwright and its Chromium browser installed, run `python3 tests/browser_power.py`. Set `CHROMIUM_PATH` to use a local Chromium executable. The test serves the checkout and simulated measurements from browser fixtures. It checks the visible control, explanations, confirmation and duplicate submission protection without writing to an appliance. It also checks console navigation from 320 to 1080 pixels, device detection, audio faults, gauges and stale data. It is separate from the standard unit suite.
