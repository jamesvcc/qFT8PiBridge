# Hardware evidence at governance adoption

| Combination | Target | Evidence | Qualification |
|---|---|---|---|
| Zero 2 W, Trixie ARM64, QMX family, Waveshare C | Minimum | Owner station observations and [partial UPS record](../power/QUALIFICATION.md) | Partial, complete setup and endurance not verified |
| Pi 5 and IC-7300 MKII | Reference | No signed-off combination record | Not verified |
| QMX+ and native HDMI | Reference cases | Renderer fixtures only | Not verified |
| Pi 3–5, 400/500 series and eligible Compute Modules | Additional targets | Installer recognition and [carrier constraints](../architecture/DECISIONS.md) | Not verified per combination |
| ST7789 and GPIO buttons | Optional | Profile and driver fixtures | Experimental |
| QDX, G90 with DE-19 and PebbleHF | Candidates | No qualification evidence | Not verified |

Detection is an observation on one setup. Record configuration-specific evidence using [the test protocol](TESTING.md) before moving anything to qualified. No board is declared fully qualified here.

Use the [grouped bench sessions](FIELD-ACCEPTANCE.md) and keep a distinct result for each combination. No physical qualification has been added by the December resilience work.
