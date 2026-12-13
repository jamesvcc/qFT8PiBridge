# Contributing

Thank you for helping develop qFT8PiBridge. The project is at its foundation stage. Discuss substantial architecture or hardware changes in an issue before implementing them.

## Make a change

1. Fork the repository or use a short-lived working branch from main.
2. Keep the change focused and explain the intended operator outcome.
3. Add tests and update the relevant documentation. Run the available checks:

   ```bash
   python3 -m unittest discover -s tests -v
   ```

4. Open a pull request against main. Describe the change, the tests performed, the limitations and any compatibility or recovery implications.
5. Resolve review comments and wait for validation. Remove the working branch after merging.

Main is the only permanent branch. Do not rewrite public history or publish a release without maintainer approval.

## Engineering expectations

Prefer simple, maintainable, locally served software and explicit failure handling. Separate simulated evidence from physical hardware testing. Preserve access to a headless Pi and never trigger transmission through installation, routine diagnostics or automated tests. For hardware tests, disable TX unless an authorised operator is performing a deliberate, supervised transmit check.

Use British English in user documentation. Explain prerequisites, commands, expected results and recovery steps. Never commit passwords, tokens, private configuration, station logs or unsanitised diagnostics.

By contributing, you agree that your original contributions are provided under the project's [GNU General Public License, version 3 or later](LICENSE) (`GPL-3.0-or-later`). Follow the mandatory [source file header standard](docs/development/SOURCE_HEADERS.md) and use the supplied language templates. The project owner's original files carry James Currie-Cathey (G5JCC)'s copyright notice; other contributors retain their own copyright unless formally assigned. Preserve the notices and terms of any third-party material; discuss new dependencies and check licence compatibility before introducing them.

See the [community code of conduct](CODE_OF_CONDUCT.md) and [security policy](SECURITY.md).

## Visual identity

Follow the [G5JCC brand standard](docs/brand/README.md) for project visuals, interface design and documentation. Reuse the local assets and design tokens. Check normal-text contrast, keyboard focus, responsive layout and light/dark behaviour for interface changes. Do not reintroduce previous club branding.
