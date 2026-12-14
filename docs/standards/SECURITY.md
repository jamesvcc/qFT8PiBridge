# Security · §§4, 6 and 11

Apply the [reporting policy](../../SECURITY.md). Map every new operation to caller, data, origin, authority, fixed worker action and failure response. Preserve the owner-approved unauthenticated trusted LAN boundary. Document anyone-on-LAN access and clear-text HTTP. No public listener extension, port forwarding or additional authentication scheme without an explicit new decision.

Test denied peers, forged origins, malformed and excessive bodies, stale revisions, replay, concurrent operations, secret redaction and symlink handling as applicable. Review worker arguments, paths, subprocess environment and unit privileges. Check ZIP contents with synthetic canaries and inspect changes to CI permissions. Do not post private reports or station data. Escalate material residual exposure to the owner. No automated check certifies effective firewall or physical network isolation.
