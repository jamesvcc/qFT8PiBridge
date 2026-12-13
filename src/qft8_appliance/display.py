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
#  Purpose:     Render one status model to interchangeable displays.
#
# =============================================================================

"""Read the local snapshot without a web server or radio device handle."""

import argparse
import hashlib
import json
import os
import time
from pathlib import Path

from .status import ROOT

SNAPSHOT = Path("/run/qft8-appliance/status.json")
TOKENS = json.loads((ROOT / "assets/brand/tokens.json").read_text())


def read_snapshot(path=SNAPSHOT, now=None):
    try:
        record = json.loads(path.read_text())
        age = (time.monotonic() if now is None else now) - record["monotonic"]
        if 0 <= age <= 12 and record["status"]["schema"] == 1:
            return dict(record["status"], availability="current")
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return {"availability": "unavailable"}


def rows(status):
    if status.get("availability") != "current":
        return "Information unavailable", [
            ("Status", "Waiting for fresh readings"),
            ("Radio", "Not verified"),
        ], "Check the web console or SSH."
    process = status["bridge"]["process"]["value"]
    serial = status["radio"]["serial_candidates"]["value"]
    cards = status["audio"]["usb_cards"]["value"]
    address = status["network"]["value"]
    recovery = status.get("recovery", {}).get("value") or {}
    if recovery.get("mode") == "hotspot":
        title = "Maintenance hotspot"
        note = recovery["ssid"] + " / " + recovery["address"]
    elif process == "active":
        title = "Bridge process running"
        note = "CAT and qFT8 audio state not verified."
    else:
        title = "Bridge needs attention"
        note = "Check console diagnostics."
    return title, [
        ("Bridge", process or "Unknown"),
        ("USB serial", "Detected" if serial else "None detected"),
        ("USB audio", "Detected" if cards else "None detected"),
        ("Client / CAT", "Unavailable"),
        ("Address", address[0] if address else "Not reported"),
    ], note


def render(status, width, height):
    from PIL import Image, ImageDraw, ImageFont

    if width < 128 or height < 128:
        raise ValueError("This first renderer requires at least 128 x 128 pixels.")
    palette = TOKENS["theme"]["dark"]
    image = Image.new("RGB", (width, height), palette["background"])
    draw = ImageDraw.Draw(image)
    scale = min(width / 240, height / 240)
    pad = max(5, round(10 * scale))
    font_root = Path("/usr/share/fonts/truetype/dejavu")

    def font(size, bold=False):
        return ImageFont.truetype(str(font_root / ("DejaVuSans-Bold.ttf" if bold else
                                  "DejaVuSans.ttf")), max(8, round(size * scale)))

    def text_line(x, y, text, size, colour, bold=False, max_width=None):
        chosen = font(size, bold)
        limit = max_width or width - x - pad
        text = str(text)
        if draw.textlength(text, font=chosen) > limit:
            while text and draw.textlength(text + "...", font=chosen) > limit:
                text = text[:-1]
            text += "..."
        draw.text((x, y), text, font=chosen, fill=colour)

    title, values, note = rows(status)
    text_line(pad, pad, "qFT8PiBridge | G5JCC", 11, palette["accent"], True)
    y = pad + round(26 * scale)
    draw.line((pad, y, width - pad, y), fill=palette["border"])
    y += round(9 * scale)
    text_line(pad, y, title, 15, palette["heading"], True)
    y += round(28 * scale)
    for label, value in values:
        text_line(pad, y, label, 11, palette["muted"], max_width=width * .42)
        text_line(round(width * .48), y, value, 11, palette["text"])
        y += round(22 * scale)
    text_line(pad, min(y + pad, height - round(21 * scale)), note, 10,
              palette["highlight"])
    return image


class ImageDriver:
    def __init__(self, output, width, height):
        self.output = Path(output)
        self.width, self.height = width, height

    def present(self, image):
        temporary = self.output.with_suffix(".tmp.png")
        image.save(temporary, "PNG")
        os.replace(temporary, self.output)

    def close(self):
        pass


class HDMIDriver:
    """Native OS window. On Lite, SDL KMSDRM must be independently qualified."""

    def __init__(self):
        import pygame
        self.pygame = pygame
        pygame.display.init()
        self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        self.width, self.height = self.screen.get_size()
        pygame.mouse.set_visible(False)

    def present(self, image):
        surface = self.pygame.image.fromstring(image.tobytes(), image.size, "RGB")
        self.screen.blit(surface, (0, 0))
        self.pygame.display.flip()

    def close(self):
        self.pygame.display.quit()

    def should_exit(self):
        return any(event.type == self.pygame.QUIT or
                   (event.type == self.pygame.KEYDOWN and
                    event.key == self.pygame.K_ESCAPE)
                   for event in self.pygame.event.get())


def run(driver, once=False):
    previous = None
    try:
        while True:
            if getattr(driver, "should_exit", lambda: False)():
                return
            try:
                image = render(read_snapshot(), driver.width, driver.height)
            except (KeyError, TypeError, ValueError):
                image = render({"availability": "unavailable"}, driver.width, driver.height)
            digest = hashlib.sha256(image.tobytes()).digest()
            if digest != previous:
                driver.present(image)
                previous = digest
            if once:
                return
            time.sleep(1)
    finally:
        driver.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", choices=("image", "hdmi", "st7789"), required=True)
    parser.add_argument("--profile", help="Explicit ST7789 wiring and geometry JSON")
    parser.add_argument("--output", default="/tmp/qft8-status.png")
    parser.add_argument("--width", type=int, default=240)
    parser.add_argument("--height", type=int, default=240)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    if args.backend == "image":
        driver = ImageDriver(args.output, args.width, args.height)
    elif args.backend == "hdmi":
        driver = HDMIDriver()
    else:
        from .st7789 import ST7789Driver, profile
        if not args.profile:
            parser.error("--profile is required for ST7789; no GPIO defaults are assumed")
        driver = ST7789Driver(profile(args.profile))
    run(driver, args.once)


if __name__ == "__main__":
    main()
