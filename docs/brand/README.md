# G5JCC brand identity

**James Currie-Cathey (G5JCC)** — amateur radio, technical consulting and open-source engineering.

The approved concept is the radio mast, curved horizon, signal waveform and copper connection point. The repository contains scalable vector interpretations of the approved concept, not pixel-exact extracts from the concept image. This identity replaces any inherited club branding. qFT8PiBridge is a project by James Currie-Cathey, not a product of HADARS or an official upstream qFT8 product.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../assets/brand/wordmark-dark.svg">
  <img src="../../assets/brand/wordmark-light.svg" alt="James Currie-Cathey, G5JCC">
</picture>

## Logo family

| Asset | Use |
|---|---|
| [Personal wordmark, light](../../assets/brand/wordmark-light.svg) / [dark](../../assets/brand/wordmark-dark.svg) | Personal websites, document covers, presentations |
| [JCC monogram, light](../../assets/brand/monogram-light.svg) / [dark](../../assets/brand/monogram-dark.svg) | Compact editorial and technical branding |
| [Radio icon](../../assets/brand/icon.svg) | Avatar, app icon, favicon and small spaces |
| [qFT8PiBridge lockup, light](../../assets/brand/qft8pibridge-light.svg) / [dark](../../assets/brand/qft8pibridge-dark.svg) | Project front page, manual and application identity |
| [Signal motif](../../assets/brand/signal.svg) | Optional visual divider on light surfaces |

Use the appropriate contrast variant. Keep the proportions, leave clear space of at least one quarter of the icon width, and use the icon alone when the text would be too small to read. Do not stretch, recolour or add effects to the mark. Use a visible text product name as well as the mark where appropriate. Avoid repetitive or oversized branding inside application controls. Never imply upstream or club endorsement.

## Colour palette

![Six approved brand colours](../../assets/brand/palette.svg)

| Token | Hex | Meaning |
|---|---|---|
| Navy | `#0B1E34` | Deep technical identity and dark background |
| Surface | `#F4F6F8` | Clean light canvas |
| Slate | `#1F2A37` | Primary light-mode text |
| Signal | `#2D7DFF` | Signal graphics and selected accents |
| Teal | `#0F7C7B` | Connectivity and identity |
| Copper | `#C58A44` | Restrained engineering heritage accent |

The six hex codes are transcribed from the approved board. The [machine-readable tokens](../../assets/brand/tokens.json) define the palette, typography, spacing and accessible semantic light/dark colours. Import [tokens.css](../../assets/brand/tokens.css) locally in web interfaces. Do not introduce competing hard-coded branding colours.

Use semantic theme variables for text, links, buttons, warnings, success and errors. Signal blue and copper do not meet normal-text contrast on light backgrounds; use the darker semantic variants instead. Never rely on colour alone to communicate readiness or faults. Pair state colours with text and, where helpful, an icon. Aim for WCAG 2.2 AA; the included contrast tests check defined colour pairings, not the accessibility of a complete future interface.

## Typography

The approved artwork uses a clean geometric sans-serif style but does not specify a named typeface. The implementation selects locally available system sans-serif fonts (system-ui, Apple system, Segoe UI, Arial) to keep the appliance fast and avoid font downloads. Use Arial/Helvetica for SVG wordmarks. Use the system monospace stack for commands, serial values, frequencies and technical identifiers where alignment matters.

| Role | Size | Weight |
|---|---:|---:|
| Display | 2.5 rem | 700 |
| H1 | 2 rem | 700 |
| H2 | 1.5 rem | 600 |
| H3 | 1.25 rem | 600 |
| Body | 1 rem | 400 |
| Caption | 0.8125 rem | 400 |

Use body line height 1.6 and heading line height 1.2. Use sentence case, clear hierarchy, restrained use of bold, and responsive relative font sizes. Never block text resizing. Documents should use an equivalent locally available sans-serif font, with legible body text and consistent hierarchy; do not bundle font files without checking their licence.

## Use across the project

- GitHub: project lockup, concise introduction, restrained badges, no previous club assets.
- Web and mobile: local tokens, responsive layout, visible focus, semantic states, no external font services.
- Manuals and PDFs: project lockup on the cover, navy titles, teal secondary headings, copper sparingly.
- Physical status screens: use the icon or short project identity only when space permits; prioritise legibility and operational information.
- Release and support material: consistent project name, attribution, colour and typography. Do not add branding where it would obscure diagnostic output.

Brand values: clear signal, trusted engineering, measured confidence and operator-first design.

Copyright (C) 2026 James Currie-Cathey (G5JCC). Original assets in this repository are covered by the [project licence](../../LICENSE); upstream and third-party marks remain subject to their own terms. The vector assets are project identifiers, not evidence of upstream affiliation.
