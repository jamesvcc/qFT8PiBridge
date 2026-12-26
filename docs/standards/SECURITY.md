# Security · §§4, 6 and 11

Apply the [reporting policy](../../SECURITY.md). Map every new operation to caller, data, origin, authority, fixed worker action and failure response. Preserve the owner-approved unauthenticated trusted LAN boundary. Document anyone-on-LAN access and clear-text HTTP. No public listener extension, port forwarding or additional authentication scheme without an explicit new decision.

Test denied peers, forged origins, malformed and excessive bodies, stale revisions, replay, concurrent operations, secret redaction and symlink handling as applicable. Review worker arguments, paths, subprocess environment and unit privileges. Check ZIP contents with synthetic canaries and inspect changes to CI permissions. Do not post private reports or station data. Escalate material residual exposure to the owner. No automated check certifies effective firewall or physical network isolation.

## Integrated Terminal

The owner explicitly accepts HTTP for the integrated interactive Terminal. This replaces the earlier HTTPS requirement for Terminal in sections 6 and 7. Use the same private port 8080 with no external tab, certificate, extra management account or Internet dependency. Keep the ordinary console login-free. Require an existing non-root Linux login through pinned loopback SSH, exact Host and Origin checks, resource limits and disconnection cleanup. HTTP exposes credentials, output and session integrity to network interception. Use an isolated network. Do not expose either interface publicly.

The appliance-owned hotspot always uses WPA2-PSK with RSN, CCMP and PMF disabled. Verify PMF after loading the profile. No mode switch is permitted. Preserve home network profiles and keep credentials private. See the fixed portable hotspot decision in docs/architecture/DECISIONS.md.

## Beta 9 · Bridge configuration

On 21 December 2026 the owner requested all dedicated 3.50 arguments in the console and accepted the existing login-free HTTP channel for password reveal, off-LAN bridge access and encryption changes. This supersedes the fixed bridge and API ports and the blanket exclusion of those controls in §§4 and 6 for this profile. Retain local encrypted defaults, explicit risk confirmation, strict commissioning guards and a private management console. Never configure public forwarding. A confirmed bridge password reveal is a narrow exception to write-only access. Any LAN user can request it and HTTP traffic is observable. Keep keys, hotspot credentials and other secrets out of responses and logs.
