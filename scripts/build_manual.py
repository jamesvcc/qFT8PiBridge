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
import shutil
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
    if not match or f"{version}" not in match[1]:
        raise ValueError("Manual edition does not match VERSION.")
    body = match[1][match[1].index("<h2 "):]
    headings = re.findall(r'<h2 id="([^"]+)">([^<]+)</h2>', body)
    if not headings:
        raise ValueError("Manual chapters have no contents anchors.")
    contents = "".join(
        f'<li><a href="#{html.escape(anchor)}">{html.escape(title)}</a></li>'
        for anchor, title in headings
    )
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        figures = set(re.findall(r'<img src="([^"]+)"', body))
        for name in figures:
            if not re.fullmatch(r"[a-z-]+\.png", name):
                raise ValueError("Expected a local manual illustration")
            shutil.copyfile(ROOT / "docs/manual" / name, work / name)
        cover = work / "cover.png"
        run("rsvg-convert", "-w", "1100", "-o", str(cover),
            str(ROOT / "assets/brand/qft8pibridge-light.svg"))
        print_source = work / "manual.html"
        print_source.write_text(
            '<!doctype html><html lang="en-GB"><meta charset="utf-8">'
            '<title>qFT8PiBridge user manual</title><body>'
            '<section class="cover"><img src="cover.png" alt="qFT8PiBridge">'
            '<h1>Operator manual</h1><p>Station setup · Console · Field operation</p><p>Service and command reference</p><p>Edition ' + html.escape(version) +
            '</p><p>James Currie-Cathey (G5JCC)</p></section>'
            '<section class="contents"><h1>Contents</h1><ol>' + contents +
            '</ol></section>' + body + '</body></html>'
        )
        for size in ("A4", "Letter"):
            pdf = destination / f"qFT8PiBridge-manual-{size}.pdf"
            css = work / "print.css"
            css.write_text((ROOT / "docs/manual/print.css").read_text().replace("size: A4;", f"size: {size};"))
            run("weasyprint", "-s", str(css), str(print_source), str(pdf))
            pages = subprocess.check_output(("pdftotext", str(pdf), "-"), text=True).split("\f")
            if version not in pages[0] or "Contents" not in pages[1]:
                raise RuntimeError("Missing edition or contents")
            if len(pages) != len(headings)+3:
                raise RuntimeError(f"Unexpected page count for {size}: {len(pages)-1}")
            for index, (_, title) in enumerate(headings, 2):
                if html.unescape(title) not in pages[index]:
                    raise RuntimeError("Check pagination for " + title)
        epub_source = work / "epub.html"
        epub_source.write_text('<html lang="en-GB"><body>' + body + '</body></html>')
        epub = destination / "qFT8PiBridge-manual.epub"
        run("pandoc", "--resource-path=" + str(work), str(epub_source), "--from=html", "--to=epub3",
            "--toc", "--split-level=2", "--metadata=lang:en-GB",
            "--metadata=title:qFT8PiBridge user manual - " + version,
            "--metadata=author:James Currie-Cathey (G5JCC)",
            "--epub-cover-image=" + str(cover), "-o", str(epub))
        run("epubcheck", str(epub))
        # The same final chapter supplies the GitHub release body.
        notes = body.rsplit("<h2 ", 1)[1].split("</h2>", 1)[1]
        if not headings[-1][0].startswith("release-") or "v"+version not in notes:
            raise ValueError("Append the current release notes at the back of the manual")
        subprocess.run(("pandoc", "-f", "html", "-t", "gfm", "--wrap=none",
                        "-o", str(destination / "RELEASE.md")), input=notes, text=True, check=True)


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())
