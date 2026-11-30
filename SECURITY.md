# Security policy

qFT8 Pi Bridge is a release-candidate project. The management console is intentionally unauthenticated HTTP on port 8080. Anyone on a reachable network can request administration operations. Keep it on a trusted private network and never forward the port to the internet. The qFT8 bridge password is separate and does not protect the console.

## Reporting a vulnerability

Use GitHub's private vulnerability reporting if enabled. Otherwise open a minimal issue requesting a private reporting channel; do not publish a working exploit, real passwords, private configuration or logs containing personal information. Include appliance and upstream qFT8 versions, affected component, impact and safe reproduction details.

## Software integrity

The updater checks GitHub's release asset SHA-256 digest and validates archive paths. The release workflow also generates an archive file inventory and build-provenance attestation. Attestations are for independent verification; the current device updater does not verify them. Upstream qFT8 and Raspberry Pi OS have their own release processes.

No security certification or service-level commitment is claimed. Security fixes are prioritised for the latest release candidate. Credential-bearing backups remain local administrative operations. The console can replace bridge and hotspot passwords and create saved WPA personal profiles over unencrypted HTTP; credentials are not returned by the API.

## Accepted design decision

The maintainer explicitly retains the unauthenticated, unencrypted HTTP management console, including all existing administrative actions. This is not a security control or a claim of safe exposure to untrusted clients. The residual access-control, confidentiality and availability risks remain accepted only within the intended trusted-network operating model. Never expose the portal to an untrusted LAN or the Internet.

The release pipeline separates read-only build from publication and verifies the generated provenance before publishing. Local package installation checks a manifest of every archive member. Independent workstation verification is available through scripts/verify-release.sh. Device-side cryptographic publisher verification remains an open assurance item; checksums and manifest validation are integrity checks, not authentication of the publisher.

The broker runtime directory is root:qft8-web mode 0750 and the Unix socket root:qft8-web mode 0660. The directory is not group-writable; the socket needs group access for the unprivileged portal. It is initially bound owner-only, then ownership and mode are set and verified before accepting requests. Other local users are not granted access by these modes. The dedicated group must not contain unrelated users. These intentional permissions implement privilege separation, not unrestricted local access.

Beta-ready remote appliance installation fails closed if GitHub CLI publisher attestation verification is missing or unsuccessful. The verifier must be independently provisioned by an administrator; local migration remains an explicit trust boundary. No automatic verifier bootstrap or digest-only fallback is permitted for remote installation. Physical qualification is outstanding.
