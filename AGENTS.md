# Repository instructions

These instructions apply to every change in this repository, including documentation, dependencies, workflows and maintenance fixes. Follow [CONTRIBUTING.md](CONTRIBUTING.md) and [Engineering standards](docs/ENGINEERING.md). If a requested change conflicts with an accepted architectural decision, identify the conflict rather than silently changing the design.

- Inspect the relevant canonical source, tests, release constraints and architecture before editing. Keep changes focused and backwards compatible; avoid unnecessary dependencies, rewrites and speculative abstractions.
- Preserve the MIT notice, upstream attribution and separate qFT8 licensing. Never fabricate authorship, results or compatibility claims.
- Edit canonical sources, not generated bundles. Use SOURCE_MAP.md to locate responsibilities. Keep one authoritative settings schema and manual source; generate distribution formats through existing tooling.
- Maintain service ownership: upstream qFT8 owns CAT/audio; controller owns hardware; unprivileged HTTP forwards validated fixed actions to the broker. Preserve the trusted-LAN HTTP decision (ADR-003); do not introduce authentication/TLS without explicit maintainer approval. Never expose secrets in API responses, logs, fixtures or exports.
- Validate external input at trust boundaries, use argument arrays rather than shell interpolation, bound resource use and timeouts, preserve locks, rollback and boot recovery. Do not infer TX safety from enumeration or a TCP socket. Do not add automatic disruptive actions without documented safe defaults and physical commissioning.
- Write idiomatic, readable code with explicit interfaces, useful type annotations and comments explaining constraints. Use UK English in prose; preserve established API identifiers. Keep documentation factual, accessible and free of decorative or self-referential filler.
- Add meaningful regression tests for defects and changed behaviour, including negative paths. Run the applicable commands in the engineering guide. Distinguish executed tests, CI evidence and hardware tests not performed. Never weaken a gate to make a change pass.
- Update affected user/developer documentation, API contracts, compatibility and changelog when relevant. Do not bump VERSION for routine changes; release only when explicitly authorised and validation passes. Never replace published artifacts or rewrite published history.
- Before completing a change, inspect the diff, record validation and residual risks, and identify unverified assumptions. Do not claim completion beyond the evidence. A clean CI run does not establish physical qualification or security certification.

For the exact gate commands and exception policy, see [Engineering standards](docs/ENGINEERING.md).

Maintain complete independently parseable JavaScript source files and review CodeQL extraction diagnostics and security alerts. Do not suppress findings merely to pass a gate; document narrowly scoped, evidence-backed dispositions.
