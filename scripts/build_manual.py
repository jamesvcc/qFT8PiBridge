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
#  Purpose:     Build matching print and EPUB editions from the manual.
#
# =============================================================================

"""Build portable documents on a CI runner, not on the appliance."""

import html
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    subprocess.run(args, check=True)


def build(destination):
    destination.mkdir(parents=True, exist_ok=True)
    version = (ROOT / "VERSION").read_text().strip()
    source = (ROOT / "docs/manual/index.html").read_text()
    match = re.search(r"<main>(.*?)</main>", source, re.S)
    if not match or f"Development edition {version}" not in match[1]:
        raise ValueError("Manual edition does not match VERSION.")
    body = match[1]
    headings = re.findall(r'<h2 id="([^"]+)">([^<]+)</h2>', body)
    if not headings:
        raise ValueError("Manual chapters have no contents anchors.")
    contents = "".join(
        f'<li><a href="#{html.escape(anchor)}">{html.escape(title)}</a></li>'
        for anchor, title in headings
    )
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        cover = work / "cover.png"
        run("rsvg-convert", "-w", "1100", "-o", str(cover),
            str(ROOT / "assets/brand/qft8pibridge-light.svg"))
        print_source = work / "manual.html"
        print_source.write_text(
            '<!doctype html><html lang="en-GB"><meta charset="utf-8">'
            '<title>qFT8PiBridge user manual</title><body>'
            '<section class="cover"><img src="cover.png" alt="qFT8PiBridge">'
            '<h1>User manual</h1><p>Development edition ' + html.escape(version) +
            '</p><p>James Currie-Cathey (G5JCC)</p></section>'
            '<section class="contents"><h1>Contents</h1><ol>' + contents +
            '</ol></section>' + body + '</body></html>'
        )
        pdf = destination / "qFT8PiBridge-manual.pdf"
        run("weasyprint", "-s", str(ROOT / "docs/manual/print.css"),
            str(print_source), str(pdf))
        epub_source = work / "epub.html"
        epub_source.write_text('<html lang="en-GB"><body>' + body + '</body></html>')
        epub = destination / "qFT8PiBridge-manual.epub"
        run("pandoc", str(epub_source), "--from=html", "--to=epub3",
            "--toc", "--split-level=2", "--metadata=lang:en-GB",
            "--metadata=title:qFT8PiBridge user manual - " + version,
            "--metadata=author:James Currie-Cathey (G5JCC)",
            "--epub-cover-image=" + str(cover), "-o", str(epub))
        run("epubcheck", str(epub))
        text = subprocess.check_output(("pdftotext", str(pdf), "-"), text=True)
        for expected in ("Contents", version, "Install and verify", "Recover"):
            if expected not in text:
                raise RuntimeError("Missing PDF text: " + expected)


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())
