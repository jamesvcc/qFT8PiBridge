# Security policy

## Supported versions

There is no published or supported software release yet. Security reporting is welcome for the current development source.

## Report a vulnerability

Use GitHub's private vulnerability reporting feature if available on the [Security Advisories page](https://github.com/jamesvcc/qFT8PiBridge/security/advisories). If it is not enabled, contact the repository maintainer privately through an available contact method on their GitHub profile.

Do not open a public issue containing exploit details, credentials or personal information. Include the affected commit, the impact, reproducible steps and any suggested mitigation, with secrets removed. Allow the maintainer time to investigate before public disclosure.

## Development expectations

Treat the Pi, browser, radio and network as distinct trust boundaries. Document management access, privileges, credential storage, network exposure and recovery. Automated testing must not initiate radio transmission. Never present a security or hardware test as passed unless it was performed.

The console intentionally has no authentication. With browser preferences enabled, any permitted LAN client can change display, identity and UPS preferences and stage bridge settings. Applying a proposed bridge name or TX level requires local maintenance. When the maintenance socket and browser preferences are enabled, anyone with console access can replace the hotspot and qFT8 bridge passwords. The latter restarts the idle bridge. New passwords travel over plain HTTP. Use distinct credentials on a trusted network. Never expose port 8080 to an untrusted network. Host/Origin checks are browser request safeguards, not client authentication. No root command endpoint is provided.

## Maintenance access

The installer enables [confirmed updates](docs/UPDATES.md) on the same unauthenticated private LAN console. Treat every LAN user as a maintenance operator. On networks where this is inappropriate, disable the update socket and isolate the console.

## Portable station and support access

With browser settings and maintenance enabled, every allowed LAN client can manage saved Wi-Fi profiles, issue restart and shutdown requests, change an unsynchronised clock and collect a support ZIP. QR codes for joining a hotspot contain the entered key. Treat them like passwords. Support files can disclose hardware, software, frequency, timing and faults. Inspect them and send them privately. Never post diagnostic archives to public issues.

## Optional Terminal

The owner approved a separate interactive Linux login on 15 December 2026. Only the HTTPS origin on port 8443 accepts the password and binary terminal traffic. Use a verified bookmark, a trusted certificate, a restricted network and a dedicated non-admin account. HTTP links can be altered in transit. Never enter credentials on port 8080. Restrict both services by firewall. The local gateway handles the password in memory and forwards it to pinned loopback SSH. The SSH account retains all its privileges and can bypass station interlocks. SSH logs and shell history follow the Pi configuration. No terminal transcript is collected by the gateway. A client occupying the single connection can deny service. Disable with `sudo systemctl disable --now qft8-terminal.service`.
