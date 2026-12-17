# Brand assets

The reusable G5JCC identity for qFT8PiBridge. See the [brand standard](../../docs/brand/README.md) for logo selection, colour, typography and accessibility. Use local SVG and CSS files, not external image or font requests. These assets are vector interpretations of the approved concept. The original project and artwork are attributed to James Currie-Cathey (G5JCC) under the project GPL-3.0-or-later licence.

`tokens.json` is the machine-readable design reference. `tokens.css` is the local web representation; keep them in sync. The tests verify the shared palette, semantic colours and contrast.

## Display identity

The canonical `icon.svg` remains the approved personal mark. `display-icon.svg` preserves its geometry on a full navy canvas. The self-contained `splash-square.svg`, `splash-landscape.svg`, `splash-portrait.svg` and `splash-compact.svg` use that same mark, local fonts and approved semantic colours. They are resolution-independent; the display renderer chooses the closest layout, scales it without distortion and centres it against the navy background. No network requests or external SVG resources are required. The live renderer adds a truthful startup status, rather than an invented progress bar. Do not replace the canonical icon with a separate redesign.
