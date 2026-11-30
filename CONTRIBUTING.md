# Contributing

Read [Engineering standards](docs/ENGINEERING.md), [Architecture](docs/ARCHITECTURE.md), [Source map](SOURCE_MAP.md) and [Security](SECURITY.md) before making changes. [AGENTS.md](AGENTS.md) applies the same baseline to coding agents. Every change, including documentation and dependency updates, must maintain or improve the baseline.

## Development workflow

Create a focused branch from main. Edit canonical sources, never generated installer or console bundles. Build compatibility output with `python3 scripts/build_compat.py /tmp/qft8-bundle`. Use descriptive commits; preserve upstream MIT attribution and separate qFT8 licence terms.

Install the test dependencies (python3-pil, python3-coverage where needed), Ruff 0.11.13 and the browser tools specified in CI. Run `ruff check src scripts tests`, `python3 scripts/check_quality.py --base origin/main` and `/usr/bin/python3 tests/run.py`. Set QFT8_COVERAGE=1 for coverage evidence. CI also validates shell/JS, archive safety, pointer switching, browser behaviour, dependency risks, secrets and documentation. Browser fixtures must never execute privileged actions.

Use meaningful tests for changed behaviour, negative paths and recovery. Format new Python files with Ruff; avoid unrelated reformatting of legacy files. Do not weaken gates or conceal failures.

## Documentation and operational changes

Update the authoritative manual and affected developer/API references with user-facing changes. See [documentation development](docs/manual/documentation.md); validate with `mkdocs build --strict`. Changes to GPIO, network transitions, clock stepping, radio recovery or updates require fault tests and physical commissioning. Do not claim CAT/PTT/SWR health from enumeration. Preserve the recovery marker, private credentials and accepted trusted-network HTTP model.

## Review and release

Complete the pull request template with actual test evidence, risks, compatibility and rollback. Do not expose scanner matches or private diagnostics. Update VERSION only for an authorised release; stable tagged versions require real hardware commissioning evidence in docs/assurance/stable-acceptance.md. See [commissioning](docs/assurance/commissioning-template.md). Revert reviewed commits rather than rewriting public history. Appliance rollback restores software, not host provisioning or settings. Report any unperformed checks explicitly.
