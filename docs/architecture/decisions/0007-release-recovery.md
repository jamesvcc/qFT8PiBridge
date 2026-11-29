# ADR-007: release format and recovery

Status: implemented in development; physical commissioning pending.

Use deterministic archives with an explicit schema, member digests and original MIT notice. Validate all members before activation. Keep the prior installed directory and use durable intent records for both forward activation and explicit rollback. A separate boot recovery unit gates normal appliance startup; operating-system networking and SSH remain available if recovery fails.

The legacy updater's fixed allowlist cannot accept the new files. Require a local, reviewed migration rather than weakening archive validation. Existing settings and upstream radio binary remain separate. Retain compatibility generation until a directly deployed package migration has been commissioned.

Checksums and manifest integrity are not independent publisher authentication. Publication verifies GitHub provenance; workstation verification is available. Device-enforced publisher trust remains outstanding.
