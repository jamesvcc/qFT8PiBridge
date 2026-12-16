# Security · §§4, 6 and 11

Apply the [reporting policy](../../SECURITY.md). Map every new operation to caller, data, origin, authority, fixed worker action and failure response. Preserve the owner-approved unauthenticated trusted LAN boundary. Document anyone-on-LAN access and clear-text HTTP. No public listener extension, port forwarding or additional authentication scheme without an explicit new decision.

Test denied peers, forged origins, malformed and excessive bodies, stale revisions, replay, concurrent operations, secret redaction and symlink handling as applicable. Review worker arguments, paths, subprocess environment and unit privileges. Check ZIP contents with synthetic canaries and inspect changes to CI permissions. Do not post private reports or station data. Escalate material residual exposure to the owner. No automated check certifies effective firewall or physical network isolation.

## Owner amendment · 15 December 2026 · §§6–7

The owner authorises Terminal as a seventh workspace with a full interactive Linux shell only in a separately authenticated, encrypted service. This supersedes the shell prohibition solely for that service. The archived standard remains verbatim. The trusted LAN HTTP console must never accept shell input, issue login tokens, embed a credential form or proxy terminal traffic. Keep the authenticated page top-level and independent of console updates. Preserve all other safety and release gates.

## Superseding owner decision · 15 December 2026 · RC3

The owner explicitly accepts HTTP for the integrated interactive Terminal. This replaces the earlier HTTPS requirement for Terminal in sections 6 and 7. Use the same private port 8080 with no external tab, certificate, extra management account or Internet dependency. Keep the ordinary console login-free. Require an existing non-root Linux login through pinned loopback SSH, exact Host and Origin checks, resource limits and disconnection cleanup. HTTP exposes credentials, output and session integrity to network interception. Use an isolated network. Do not expose either interface publicly.

The appliance-owned hotspot always uses WPA2-PSK with RSN, CCMP and PMF disabled. Verify PMF after loading the profile. No mode switch is permitted. Preserve home network profiles and keep credentials private. See the fixed portable hotspot decision in docs/architecture/DECISIONS.md.
