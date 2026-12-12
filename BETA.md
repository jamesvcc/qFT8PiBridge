# Beta participation

v1.0.0-beta.2 is designated a limited public testing prerelease, not a stable release or certification. Participate only with recoverable hardware and local access.

## Before volunteering

Use a spare or recoverable Raspberry Pi OS Trixie ARM64 installation, external power for maintenance, and a trusted private LAN. Never forward the management port. Back up private configuration and the SD card; stop TX before installation, updates or clock changes. The reference stack and experimental headless profiles require qualification.

Existing RC installations must deliberately opt in using the published beta tag and local migration; the old RC updater cannot discover beta tags. Verify the published archive provenance and corresponding checkout independently first. Do not run a fresh installer over an existing appliance. Remote updates from beta require a trusted current GitHub CLI verifier.

## Report evidence

Use the existing GitHub hardware or bug issue template. Include exact appliance and upstream versions, Pi/OS, radio firmware/interface, test ID, expected and actual behaviour, reproducibility and redacted logs. Never attach credentials, private configuration or unredacted backups. Use private vulnerability reporting for security issues.

See [qualification gates](docs/assurance/beta-qualification.md), [compatibility](hardware/COMPATIBILITY.md), [support](SUPPORT.md) and [security](SECURITY.md). Beta fixes take priority over new features. No guaranteed support response or stable compatibility claim is made.
