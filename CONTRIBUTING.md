# Contributing

Do not edit generated installer or console bundles. Edit canonical source and run python3 scripts/build_compat.py /tmp/qft8-bundle for compatibility output. Local validation: /usr/bin/python3 tests/run.py; set QFT8_COVERAGE=1 when python3-coverage is installed. CI validates shell/JS, Python helpers, archive safety, pointer switching, settings and mobile-browser smoke tests against a fake sampler. Browser fixture never executes privileged actions. Ruff configuration targets critical static errors; use Ruff format and gradual typed interfaces for touched modules.

Changes to GPIO, network transitions, time stepping or updates require fault tests and physical commissioning. Do not claim CAT/PTT/SWR health from device detection. Preserve the recovery marker and private credentials. Follow the release process: update VERSION on main for tested RC packages; stable tagged versions require hardware commissioning. No stable label until acceptance checklist is complete.

## Documentation

Update the user manual with any user-facing change. See [documentation development](docs/manual/documentation.md). The website is built with MkDocs Material; validate with `mkdocs build --strict`.

## Assurance changes

Use isolated branches and incremental commits. Run the source, dependency, package and browser checks; never expose secret scanner matches in a public report. The package build includes the original MIT notice and a versioned digest manifest. No stable release without the real commissioning record in docs/assurance/stable-acceptance.md. See docs/assurance/commissioning-template.md. For a full rollback of repository changes, revert the reviewed commits; never rewrite public history. Local appliance rollback is a software rollback, not a restoration of host provisioning or settings.
