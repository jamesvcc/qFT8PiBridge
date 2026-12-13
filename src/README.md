# Source code

The first appliance increment lives in qft8_appliance: passive host status, read-only console, independent network recovery and an optional display renderer. The upstream qFT8 program is not included.

Keep operating-system integration, radio-facing interfaces and presentation responsibilities distinct where the design requires them. Record the chosen architecture in [the design documentation](../docs/architecture/README.md).

Use the mandatory [source file header standard](../docs/development/SOURCE_HEADERS.md) in new original source files, including the `GPL-3.0-or-later` SPDX identifier. See the [full licence](../LICENSE) and [third-party attribution policy](../THIRD_PARTY.md).

For user interfaces, follow the [brand standard](../docs/brand/README.md) and import local [design tokens](../assets/brand/tokens.css) rather than defining unrelated colours or fonts.
