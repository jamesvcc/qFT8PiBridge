# Product readiness roadmap

## 0.9 RC — recovery and supportability

Persistent activation journal, boot recovery helper, safe-mode marker, more fixed management actions, local private backup/restore planning, service retirement, installer checks, contextual manual help, release inventory and provenance, compatibility and support records.

## Before stable 1.0

- [ ] Physical reference-stack commissioning and radio compatibility records.
- [ ] Interrupted upgrade and explicit rollback power-loss qualification.
- [ ] Unified atomic admission across broker and systemd handoffs.
- [x] Upstream qFT8 binary/metadata recovery journal; simulated tests added.
- [ ] Physical qualification of upstream recovery.
- [ ] Full clean-install, partial-install recovery and migration testing on ARM64.
- [ ] Credential-safe network management and verified configuration restore.
- [ ] Hardware capability abstraction and optional device qualification.
- [ ] Full formatting, typing and broader hardware-independent coverage.
- [ ] Browser/device and multi-day endurance qualification.
- [ ] Review service privileges, runtime dependency inventory and attestation verification.
- [ ] Verified documentation, photographs and demo of actual hardware.

No custom SD-card image is planned. Optional Debian packaging and further hardware profiles follow qualification, not before.

## Assurance remediation

See [the assurance record](docs/assurance/remediation.md) for the implementation and unresolved qualification items. The unauthenticated local portal is an explicit maintainer decision, not a pending authentication feature.

## 1.0 beta preparation

Feature freeze: accept reliability, security, interoperability, accessibility and documentation corrections; defer new feature scope. See [beta participation](BETA.md) and [qualification gates](docs/assurance/beta-qualification.md). Historical v1.0.0-rc.1–rc.5 tags remain reserved; the eventual genuine RC begins at rc.6 or later. The public testing beta requires a version-specific acceptance decision, passing software gates and an explicit record of unperformed physical tests. Full hardware qualification remains a beta exit requirement.
