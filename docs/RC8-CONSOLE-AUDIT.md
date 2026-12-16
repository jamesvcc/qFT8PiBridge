# RC8 · Console layout and HDMI review

The first question on each page is what the operator needs to decide. Remove duplicate readings from the view. Keep warnings, recovery actions and settings with operational consequences. The console remains read-only for radio operation.

| Workspace | Finding and change | Evidence |
|---|---|---|
| Overview | Temperature competed with timing and reception. It now lives in Station. Signal bars require a reading. Shared rows align values below labels. | [Instruments](manual/view-02.png), [phone](manual/view-25.png) |
| Radio | A fixed audio sample rate added little to the session. Removed that line. Explain CAT, levels, client state and the difference between an open stream and transmission. | [Session](manual/view-05.png) |
| Power | A slash-separated load history was hard to compare. Use a row per sample and omit empty history. Retain the voltage warning and direction. [Battery steady](manual/view-51.png) describes net flow without guessing charger presence. | [Power](manual/view-06.png) |
| Station | Portable actions, recovery and diagnostics were interleaved. Show one task at a time. Start on [Checks](manual/view-52.png), then select Network, Controls or Support. Omit the repeated connection string and meaningless Wi-Fi bars. | [Portable operation](manual/view-10.png), [recovery](manual/view-46.png) |
| Update | Compare cards side by side on desktop, in rows on tablet and stacked on phones. Keep channel selection separate from the three software tracks. Explain the consequences of each channel. Omit empty installation history. | [Updates](manual/view-14.png) |
| Settings | Group eight rows by purpose. The missing brightness entry now uses the same disclosure, icon spacing and chevron as its neighbours. Separate virtual size from TFT setup. Restore actions use secondary styling. | [Index](manual/view-49.png), [brightness](manual/view-45.png), [help](manual/view-50.png) |
| Terminal | Explain which password is required. Keep the unencrypted HTTP warning visible without opening help. | [Pi login](manual/view-43.png) |

## Evidence and limits

A second pass exercised Chromium and WebKit between 320 and 1280 CSS pixels. Help uses a centred glyph and a dark popover next to its trigger. Verify click-away and Escape separately on real devices. All illustrations come from synthetic inputs. The console browser test exercises the seven workspaces at 320, 375, 768 and 1080 CSS pixels, expands the settings rows, checks editable field coverage and exercises keyboard dismissal. Manual tests with assistive technology, mobile Safari, Android and zoom are recorded separately on the [field sheet](RC8-FIELD-TESTS.md). A software screenshot cannot demonstrate monitor overscan, outdoors legibility, power use or HDMI reconnection.

## Monitor layout

![Rendered HDMI dashboard with simulated reception](manual/panel-hdmi.png)

Read activity first, then the dial and mode. Check bridge, UTC and power across the first row. Compare CAT, received audio and decodes on the second. Use the bottom row for network and console access. The same renderer switches to interface information without sharing and removes stale readings. Automatic holds this layout on HDMI. Network remains selectable for private scans. No Wi-Fi key enters the dashboard.

Reproduce the illustration with the handbook dependencies and `python3 scripts/capture_manual.py /tmp/rc8-views`. The fixture calls the production model and renderer without opening a physical output. Compare with D2–D5 on the field sheet.
