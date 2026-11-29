# Documentation development

The manual is authored in Markdown under `docs/`, built with MkDocs Material, and published through GitHub Actions. It is independent of the installed appliance.

## Build locally

Use a workstation with Python 3 and Internet access to install the documentation dependencies:

```bash
python3 -m venv .venv-docs
source .venv-docs/bin/activate
python -m pip install -r requirements-docs.txt
mkdocs serve
```

Open the address printed by MkDocs. For a production build, use:

```bash
mkdocs build --strict
```

The output is in `site/`. Do not commit that generated directory. The local build works without the optional screenshot capture.

## Screenshot gallery

The build workflow installs Playwright and starts the existing simulated portal fixture, which uses the actual generated UI and fake telemetry. A separate capture script visits all seven tabs and generates screenshot assets and a gallery page for the site. No Pi, real radio, user credentials or privileged actions are involved.

For optional local capture, run from the repository root in a disposable checkout with Python Pillow installed:

```bash
npm install --no-save --no-package-lock playwright@1.52.0
npx playwright install chromium
python3 tests/browser/serve.py
```

In a second terminal, run `node scripts/capture-manual.mjs`, then build the site. The capture script updates the gallery Markdown and writes generated assets under `docs/assets/screenshots/`. Do not commit the generated assets or gallery changes; the checked-in gallery explains how to obtain them.

## Built-in offline manual

The compatibility builder renders every canonical chapter into a lightweight, searchable local reader using only the Python standard library. The generated status helper contains a fixed route-to-content map for the chapters, diagrams, stylesheet and search index. No MkDocs or Node runtime is installed on the Pi. The local edition omits the generated browser screenshots, which remain in the hosted edition. Manual changes are included in the next appliance bundle, and rollback restores matching documentation. The local manual reflects the installed release rather than silently fetching newer instructions during operation.

## Publish the website

The repository's documentation workflow builds and checks the site on changes and pull requests. It uploads a static-site artifact and deploys from the default branch when GitHub Pages is configured.

An administrator must select **Settings → Pages → Build and deployment → Source → GitHub Actions**. Run the documentation workflow manually if no new commit is required. The intended project site is [jamesvcc.github.io/qFT8PiBridge](https://jamesvcc.github.io/qFT8PiBridge/). Deployment success is shown in the Actions run, not assumed from the existence of the URL.

## Offline use

Download the static manual ZIP from a successful documentation build's Actions artifacts and extract it. On a computer with Python installed, change into the extracted directory containing `index.html` and run:

```bash
python3 -m http.server 8000 --bind 127.0.0.1
```

Open `http://127.0.0.1:8000/` in your browser. The site uses local assets and search indexing; the external links naturally require connectivity. Do not confuse this documentation server with the Pi management portal on port 8080. The print stylesheet supports printing individual chapters or saving them as PDFs from the browser.

## Editorial standard

- Document current behaviour and exact interface labels, not intended future behaviour.
- Identify the appliance version and distinguish it from upstream qFT8.
- Prefer task-oriented procedures with prerequisites, expected results and recovery paths.
- Distinguish simulated measurements, estimates and uncommissioned hardware from verified facts.
- Never include real passwords, private Wi-Fi identifiers, unredacted logs or personal details.
- Update the relevant manual pages and edition label when UI, defaults or operational behaviour change.
- Run the strict build and browser validation before merging documentation-affecting changes.

## Portable document editions

The release workflow builds a single-volume PDF and EPUB from the canonical chapters and the exact appliance VERSION, using the same lightweight renderer as the bundled manual. The two files are attached to the matching public GitHub release and included in its checksums and provenance. The same bytes are embedded in the generated appliance helper, so the local manual offers PDF and EPUB downloads without Internet and rollback restores the matching edition. No PDF or EPUB rendering tool is installed on the Pi. The hosted documentation and README link to the matching public release assets. The documentation workflow also generates preview editions as temporary artifacts; these are not authoritative release downloads. All portable editions omit the hosted screenshot gallery.
