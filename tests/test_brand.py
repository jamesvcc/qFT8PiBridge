# =============================================================================
#  qFT8PiBridge
#  Raspberry Pi Appliance for qFT8 Bridge
# =============================================================================
#
#  Copyright (C) 2026 James Currie-Cathey (G5JCC)
#
#  SPDX-License-Identifier: GPL-3.0-or-later
#
#  This program is free software: you can redistribute it and/or modify
#  it under the terms of the GNU General Public License as published by
#  the Free Software Foundation, either version 3 of the License, or
#  (at your option) any later version.
#
#  This program is distributed in the hope that it will be useful,
#  but WITHOUT ANY WARRANTY; without even the implied warranty of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
#
#  See the LICENSE file for the full licence terms.
#
#  Project:     https://github.com/jamesvcc/qFT8PiBridge
#  Author:      James Currie-Cathey (G5JCC)
#  Maintainer:  James Currie-Cathey (G5JCC)
#
#  Purpose:     Verify brand assets, design tokens and contrast.
#
# =============================================================================

"""Validate the approved palette and reusable local brand assets."""

import json
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BRAND = ROOT / "assets" / "brand"
APPROVED = {
    "navy": "#0B1E34",
    "surface": "#F4F6F8",
    "slate": "#1F2A37",
    "signal": "#2D7DFF",
    "teal": "#0F7C7B",
    "copper": "#C58A44",
}


def luminance(colour):
    channels = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [
        value / 12.92 if value <= 0.04045
        else ((value + 0.055) / 1.055) ** 2.4
        for value in channels
    ]
    return sum(value * weight for value, weight in zip(
        linear, (0.2126, 0.7152, 0.0722)
    ))


def contrast(first, second):
    lighter, darker = sorted(
        (luminance(first), luminance(second)), reverse=True
    )
    return (lighter + 0.05) / (darker + 0.05)


class BrandTests(unittest.TestCase):
    def test_palette_and_theme_tokens(self):
        tokens = json.loads((BRAND / "tokens.json").read_text())
        css = (BRAND / "tokens.css").read_text()
        self.assertEqual(tokens["palette"], APPROVED)
        for key, value in APPROVED.items():
            self.assertIn(f"--brand-{key}: {value};", css)
        for mode, theme in tokens["theme"].items():
            for key, value in theme.items():
                self.assertIn(f"--theme-{key}: {value};", css)
            for background in ("background", "panel"):
                for foreground in (
                    "text", "heading", "muted", "link", "accent",
                    "highlight", "success", "warning", "error",
                ):
                    with self.subTest(mode=mode, fg=foreground, bg=background):
                        self.assertGreaterEqual(
                            contrast(theme[foreground], theme[background]), 4.5
                        )
                for foreground in ("focus", "border"):
                    self.assertGreaterEqual(
                        contrast(theme[foreground], theme[background]), 3
                    )
            self.assertGreaterEqual(
                contrast(theme["button-text"], theme["button"]), 4.5
            )
        for family in ("sans", "mono", "logo"):
            self.assertIn(
                f"--font-{family}: {tokens['typography'][family]};", css
            )
        self.assertNotRegex(css, r"(?i)@import|url\s*\(|@font-face")

    def test_vector_assets_are_local(self):
        names = [
            "wordmark-light", "wordmark-dark", "monogram-light",
            "monogram-dark", "qft8pibridge-light", "qft8pibridge-dark",
            "icon", "signal", "palette", "display-icon",
            "splash-square", "splash-landscape", "splash-portrait", "splash-compact",
        ]
        for name in names:
            with self.subTest(asset=name):
                root = ET.parse(BRAND / (name + ".svg")).getroot()
                self.assertTrue(root.tag.endswith("}svg"))
                self.assertIn("viewBox", root.attrib)
                self.assertTrue(any(el.tag.endswith("}title") for el in root))
                for el in root.iter():
                    self.assertNotIn(
                        el.tag.rsplit("}", 1)[-1], ("script", "foreignObject")
                    )
                    for key, value in el.attrib.items():
                        self.assertFalse(key.lower().startswith("on"))
                        if key.rsplit("}", 1)[-1] == "href":
                            self.assertTrue(value.startswith("#"))
                        self.assertNotRegex(value, r"(?i)url\((?!#)")

    def test_splash_reuses_canonical_icon(self):
        namespace = {"s": "http://www.w3.org/2000/svg"}
        icon = ET.parse(BRAND / "icon.svg")
        paths = {p.attrib["d"] for p in icon.findall(".//s:path", namespace)}
        for name in ("display-icon", "splash-square", "splash-landscape",
                     "splash-portrait", "splash-compact"):
            asset = ET.parse(BRAND / (name + ".svg"))
            actual = {p.attrib["d"] for p in asset.findall(".//s:path", namespace)}
            self.assertEqual(paths, actual)
            self.assertEqual(asset.getroot().find("s:rect", namespace).attrib["fill"],
                             APPROVED["navy"])

    def test_readme_uses_both_project_variants(self):
        readme = (ROOT / "README.md").read_text()
        for name in ("qft8pibridge-light.svg", "qft8pibridge-dark.svg"):
            self.assertIn("assets/brand/" + name, readme)


if __name__ == "__main__":
    unittest.main()
