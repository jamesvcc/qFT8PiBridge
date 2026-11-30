# Assurance remediation record

Baseline: ad67f072d456a212cbdbb79026302be5f7dd85b5 (0.9.0-rc.1). Development branch: engineering/assurance-remediation; version 0.95.0-rc.1 (release candidate). No stable release or physical qualification is claimed.

| Area | Implemented in development | Outstanding assurance |
|---|---|---|
| Portal | Maintainer decision recorded; HTTP, no login/token/TLS, unchanged actions | Residual access-control and transport risk accepted within trusted-network operating model; no claim of secure exposure |
| Licence | Preserve original MIT notice; include third-party terms and manifest in bundle and installation; explicit fork attribution | Verify resulting release before distribution; confirm upstream redistribution rights if contemplated |
| Installation | Literal configuration, required Pi/storage/network preflight, deterministic state directory, resumable fresh provisioning, selected host baseline | Clean Pi installation, full transaction recovery, safe complete uninstall, credential visibility and host changes |
| Maintenance | Lock admission checks, worker-state reconciliation, journalled explicit rollback, recovery ordering, version health check, opt-in automatic updates | End-to-end atomic admission across all entry points; physical fault testing, upstream radio readiness |
| Privilege | Selected service sandbox restrictions in local provisioning | Real systemd validation, CAP_SYS_ADMIN necessity, dedicated service identity and further hardening |
| Supply chain | Pinned action references, separated publish job, deterministic manifest archive, provenance verification at publication and workstation script | On-device publisher trust, fully locked dependencies, installed component licence/dependency audit |
| Testing | Manifest and package repeatability, actual HTTP/broker boundary with harmless fake worker, rollback failure, host restore and malformed input checks | Physical and ARM64 integration, failure injection, accessibility, endurance, measured resource/power benchmarks |
| Documentation | Updated installation/operation/recovery, ADRs, privacy and commissioning template | Verify all editions, actual hardware photos and complete developer handover |
| Governance | Pull request template, CODEOWNERS, redacted local scanning workflow | Repository administrator must verify/enable branch and tag protection and private vulnerability reporting; no history rewrite |
| Architecture | Preserve lightweight service model, improve contracts at existing boundaries | Direct deployed package and shared platform adapters; avoid large unqualified rewrite |
| Data | Local inventory and history clearing | Complete retention and secure-disposal assessment |

An existing release must migrate locally to the new archive allowlist before later web updates can use it. Review docs/UPDATES.md. Do not use the fresh installer over an existing appliance. The prior release and original Git refs remain intact. Existing saved automatic-update preferences are preserved.

Physical C01–C23 results are not yet available. The commissioning template is not acceptance evidence. Do not release as stable until genuine commissioning evidence is recorded and all release blockers except the explicitly accepted portal design are resolved or individually accepted with evidence. Do not claim security certification.

## Beta preparation addendum

PR #16 closed the five original CodeQL alerts; alert #6 concerns intentional broker group access and needs deployed permission evidence and formal disposition. The beta-ready remote updater enforces independent publisher attestation with an externally provisioned trusted verifier; ARM64 execution and local migration trust remain qualification items. See [beta qualification](beta-qualification.md) for the current evidence gates. No physical test is asserted by this addendum.

On 30 November 2026 the maintainer reported dismissal of alert #6 and supplied deployed stat, group, id and systemd identity output matching the expected permissions. This establishes the reported configuration on one appliance, not an active access-denial test. See [public beta acceptance](beta-acceptance.md).
