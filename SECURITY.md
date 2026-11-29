# Security policy

qFT8 Pi Bridge is a release-candidate project. The management console is intentionally unauthenticated HTTP on port 8080. Anyone on a reachable network can request administration operations. Keep it on a trusted private network and never forward the port to the internet. The qFT8 bridge password is separate and does not protect the console.

## Reporting a vulnerability

Use GitHub's private vulnerability reporting if enabled. Otherwise open a minimal issue requesting a private reporting channel; do not publish a working exploit, real passwords, private configuration or logs containing personal information. Include appliance and upstream qFT8 versions, affected component, impact and safe reproduction details.

## Software integrity

The updater checks GitHub's release asset SHA-256 digest and validates archive paths. The release workflow also generates an archive file inventory and build-provenance attestation. Attestations are for independent verification; the current device updater does not verify them. Upstream qFT8 and Raspberry Pi OS have their own release processes.

No security certification or service-level commitment is claimed. Security fixes are prioritised for the latest release candidate. Credential-bearing configuration backup and Wi-Fi setup remain local administrative operations.

## Accepted design decision

The maintainer explicitly retains the unauthenticated, unencrypted HTTP management console, including all existing administrative actions. This is not a security control or a claim of safe exposure to untrusted clients. The residual access-control, confidentiality and availability risks remain accepted only within the intended trusted-network operating model. Never expose the portal to an untrusted LAN or the Internet.
