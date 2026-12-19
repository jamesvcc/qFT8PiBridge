# Publishing the field edition

[Read the handbook](https://jamesvcc.github.io/qFT8PiBridge/) · [Inventory](coverage.json) · [Acceptance](ACCEPTANCE.md) · [Definition of Done](../development/DONE.md)

## Author once

Edit [chapters.html](chapters.html) in reading order. Each h2 needs a permanent unique ID. Keep past IDs when renaming chapters. The final chapter is the current release body. Add the next release after it with a dated heading, v-prefixed version, highlights, prerequisites, upgrade, recovery, limitations and relevant links. Update VERSION, cover text, imprint, chronology, release navigation and roadmap together. Do not present a development preview as a release.

The compiler combines source chapters, the illustration descriptions in scripts/capture_manual.py and paths.json. The static output works with a local file URL, a GitHub Pages subdirectory and the Pi's /manual path. No package manager, network search, web fonts, database or rendering service is needed on the Pi. Without JavaScript the complete text and native disclosure navigation remain available. This is why we use a small static reader instead of a hosted documentation platform.

## Editorial and illustration standard

- Write in British English for a radio operator. Start with the decision or task, then show the tab, action, expected reading, limits and way back. Define terms at first use. Avoid claims of radio readiness based on a process check.
- Match case and units to the interface. Distinguish missing, false, zero, stale and unsupported. For a setting include scope, permitted values, defaults, dependencies, effect, persistence and recovery. For CLI work include privilege, prerequisites, examples, expected output and failure handling.
- Put safety instructions before disruptive actions. Use readable labels alongside colour. Never photograph a secret, QR payload, private station detail or live TX operation.
- Keep the G5JCC mast proportions. Edit [cover.svg](cover.svg) as vector artwork. Keep the title legible at thumbnail size. Regenerate cover.png at 520 pixels wide. The builder renders the full 1600 × 2560 master separately.
- Bind numbered explanations to stable selectors. Use real console components and the intercepted browser fixture. Add a new scenario for new behaviour. Check zoom, narrow layouts, number placement and contrast. Keep system-specific browser chrome out of the book.
- Update paths.json for changed signal paths. Run diagrams.py to emit editable SVG and PNG. Compare arrows and terminology against the implementation. The icon key reads the console path data.

## Reproduce and review

Use Python 3.12, Beautiful Soup, Pillow, Playwright Chromium, DejaVu fonts, librsvg, WeasyPrint, Pandoc 3, Poppler and EPUBCheck. See the [workflow](../../.github/workflows/manual.yml) for runner installation. Set CHROMIUM_PATH if using a system Chromium. Run from the checkout root.

```sh
python3 scripts/capture_manual.py
python3 scripts/diagrams.py
rsvg-convert -w 520 docs/author/cover.svg -o docs/manual/cover.png
python3 scripts/handbook.py --write
python3 scripts/handbook.py
python3 tests/browser_manual.py
python3 scripts/build_manual.py dist
cp dist/*.pdf dist/*.epub docs/manual/
sha256sum docs/author/{chapters.html,cover.svg,paths.json,views.json} docs/manual/{index.html,*.css,guide.js,*.pdf,*.epub} > docs/author/edition.sha256
sha256sum -c docs/author/edition.sha256
```

Review the diff before accepting a new baseline. Never regenerate digests simply to clear a failure. The compiler inventories control targets, options, status groups, service inputs, figures and image hashes. CI captures the views again and compares semantic bindings. Raster antialiasing can differ across hosts. Inspect image diffs manually. Short-lived prompts are checked in the browser. The acceptance record identifies exceptions to screenshot coverage.

Update IMPACT.md for code changes. The required build rejects an unrecorded change. An exception must identify the affected area, why the documented behaviour is identical and what evidence was reviewed. Human review determines whether the explanation is sufficient.

## Publish

Push through a pull request. The required manual job builds both paper formats and EPUB from the checkout, runs EPUBCheck and prepares a source archive, offline ZIP, quality report, coverage data, revision and checksums. Only main deploys the reader and downloads. An owner-approved workflow dispatch on the exact current main revision publishes a matching release; on beta, the owner may dispatch a matching beta/RC prerelease without deploying Pages. All publication checks remain mandatory. Keep earlier releases and checksums immutable. Verify the downloaded assets against SHA256SUMS and inspect the public site before announcing it.

### Verify the published layout

Package the plain offline reader first. Run prepare_pages on the staged public directory only. It adds a content hash to each reader asset URL so a revised chapter cannot reuse an obsolete stylesheet at the previous address. Run `python3 tests/browser_manual.py public` to check the staged URLs and layout. Run without arguments for the offline source. Check that the sidebar and article start alongside one another on desktop and that Chapters opens the navigation on a phone. A visible skip link before keyboard focus and two-column numbered contents above the article indicate a mismatched stylesheet.

For Development and Beta, including RCs, include the exact tag and **Field test only.** in the last chapter. Explain unverified equipment and recovery. Follow the [channel rules](../standards/RELEASE.md).
