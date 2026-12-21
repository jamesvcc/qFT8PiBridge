# Security policy

## Supported versions

Report security issues affecting the latest stable release or current source. Include the exact installed revision.

## Report a vulnerability

Use GitHub's private vulnerability reporting feature if available on the [Security Advisories page](https://github.com/jamesvcc/qFT8PiBridge/security/advisories). If it is not enabled, contact the repository maintainer privately through an available contact method on their GitHub profile.

Do not open a public issue containing exploit details, credentials or personal information. Include the affected commit, the impact, reproducible steps and any suggested mitigation, with secrets removed. Allow the maintainer time to investigate before public disclosure.

## Development expectations

Treat the Pi, browser, radio and network as distinct trust boundaries. Document management access, privileges, credential storage, network exposure and recovery. Automated testing must not initiate radio transmission. Never present a security or hardware test as passed unless it was performed.

The console intentionally has no authentication. With browser preferences enabled, any permitted LAN client can change display, identity and UPS preferences. With maintenance enabled, trusted LAN users can also apply and restore the bridge name and TX audio level. Confirmation, idle checks and listener verification cannot guarantee physical RF inhibition. Keep clients disconnected throughout. Station exposes only the installation summary. Private package and diagnostic output stays on the Pi. When the maintenance socket and browser preferences are enabled, anyone with console access can replace the hotspot and qFT8 bridge passwords. The latter restarts the idle bridge. New passwords travel over plain HTTP. Use distinct credentials on a trusted network. Never expose port 8080 to an untrusted network. Host/Origin checks are browser request safeguards, not client authentication. No root command endpoint is provided.

## Maintenance access

The installer enables [confirmed updates](docs/UPDATES.md) on the same unauthenticated private LAN console. Treat every LAN user as a maintenance operator. On networks where this is inappropriate, disable the update socket and isolate the console.

## Portable station and support access

With browser settings and maintenance enabled, every allowed LAN client can manage saved Wi-Fi profiles, issue restart and shutdown requests, change an unsynchronised clock and collect a support ZIP. Support files can disclose hardware, software, frequency, timing and faults. Inspect them and send them privately. Never post diagnostic archives to public issues.

## Integrated Terminal

The owner explicitly accepts HTTP for the integrated interactive Terminal. This replaces the earlier HTTPS requirement for Terminal in sections 6 and 7. Use the same private port 8080 with no external tab, certificate, extra management account or Internet dependency. Keep the ordinary console login-free. Require an existing non-root Linux login through pinned loopback SSH, exact Host and Origin checks, resource limits and disconnection cleanup. HTTP exposes credentials, output and session integrity to network interception. Use an isolated network. Do not expose either interface publicly.

The gateway processes credentials in memory. The shell retains normal permissions, sudo policy and history. It can interrupt the bridge outside the console interlocks. Disconnect clients and disable TX first. Ordinary SSH is preferable when the network cannot be isolated.

## Physical access and maintenance

The physical display shows the active network even with recovery paused. Join manually and type the address shown on Network. A successful button switch keeps the new network. Web switches retain their two-minute trial. Update can wait for a busy installer and recover interrupted switches.

Back up the card, inhibit TX and close operating clients. The installer preserves unrecognised service edits. Use Update for compatible appliance releases including managed services. Keep the network and screen private.

Owner amendment on physical access and updates. Never request network credentials for display. A reviewed channel revision can supply privileged helpers and units. Protect the repository and use Development only on a spare card. Preserve exclusive installation and station safety checks.

## Beta 9 · Bridge configuration

On 21 December 2026 the owner requested all dedicated 3.50 arguments in the console and accepted the existing login-free HTTP channel for password reveal, off-LAN bridge access and encryption changes. This supersedes the fixed bridge and API ports and the blanket exclusion of those controls in §§4 and 6 for this profile. Retain local encrypted defaults, explicit risk confirmation, strict commissioning guards and a private management console. Never configure public forwarding. A confirmed bridge password reveal is a narrow exception to write-only access. Any LAN user can request it and HTTP traffic is observable. Keep keys, hotspot credentials and other secrets out of responses and logs.
