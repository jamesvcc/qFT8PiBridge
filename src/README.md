# Source code

The first appliance increment lives in qft8_appliance: passive host and audio diagnostics, a console with optional preference changes, independent network recovery, UPS monitoring and display rendering. The upstream qFT8 program is not included.

Keep operating-system integration, radio-facing interfaces and presentation responsibilities distinct where the design requires them. Record the chosen architecture in [the design documentation](../docs/architecture/README.md).

Use the mandatory [source file header standard](../docs/development/SOURCE_HEADERS.md) in new original source files, including the `GPL-3.0-or-later` SPDX identifier. See the [full licence](../LICENSE) and [third-party attribution policy](../THIRD_PARTY.md).

For user interfaces, follow the [brand standard](../docs/brand/README.md) and import local [design tokens](../assets/brand/tokens.css) rather than defining unrelated colours or fonts.

[qualification.py](qft8_appliance/qualification.py) provides the passive hardware snapshot used by Station and the standalone collector. The [manual](../docs/manual/index.html#hardware-check) describes collection without installation, repeated observations and private sharing.
