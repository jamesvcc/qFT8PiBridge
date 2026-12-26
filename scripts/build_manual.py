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

import hashlib
import html
import uuid
import zipfile
import xml.etree.ElementTree as ET
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    subprocess.run(args, check=True)


def prepare_pages(directory):
    """Give web assets independent cache keys after packaging the offline reader."""
    index = directory / "index.html"
    # Pages serves this file at arbitrary depths. Keep the return path absolute.
    (directory / "404.html").write_text(
        '<!doctype html><html lang="en-GB"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>Page missing · qFT8PiBridge</title>'
        '<link rel="stylesheet" href="/qFT8PiBridge/guide.css">'
        '<main id="reading"><h1>Page missing</h1>'
        '<p>The address may have changed. Open the manual and search by topic.</p>'
        '<a href="/qFT8PiBridge/">Open the qFT8PiBridge manual</a></main></html>'
    )

    def versioned(match):
        name = match["asset"]
        digest = hashlib.sha256((directory / name).read_bytes()).hexdigest()[:16]
        return f'{match["attr"]}="{name}?v={digest}"'

    pattern = r'(?P<attr>href|src)="(?P<asset>guide\.(?:css|js)|[a-z0-9-]+\.png)"'
    index.write_text(re.sub(pattern, versioned, index.read_text()))


def build(destination):
    destination.mkdir(parents=True, exist_ok=True)
    version = (ROOT / "VERSION").read_text().strip()
    source = (ROOT / "docs/manual/index.html").read_text()
    match = re.search(r'<div id="chapters">(.*?)</div><nav id="turn"', source, re.S)
    if not match or f"{version}" not in match[1]:
        raise ValueError("Manual edition does not match VERSION.")
    body = match[1][match[1].index("<section "):]
    headings = re.findall(r'<h2 id="([^"]+)">([^<]+)</h2>', body)
    if not headings:
        raise ValueError("Manual chapters have no contents anchors.")
    edition = "Field edition" if "-" in version else "Release edition"
    contents = "".join(
        f'<li><a href="#{html.escape(anchor)}">{html.escape(title)}</a></li>'
        for anchor, title in headings
    )
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        figures = set(re.findall(r'<img src="([^"]+)"', body))
        for name in figures:
            if not re.fullmatch(r"[a-z0-9-]+\.png", name):
                raise ValueError("Expected a local manual illustration")
            shutil.copyfile(ROOT / "docs/manual" / name, work / name)
        cover = work / "cover.png"
        run("rsvg-convert", "-w", "1600", "-o", str(cover),
            str(ROOT / "docs/author/cover.svg"))
        print_source = work / "manual.html"
        print_source.write_text(
            '<!doctype html><html lang="en-GB"><meta charset="utf-8">'
            '<title>qFT8PiBridge · ' + edition + ' ' + version + '</title><body>'
            '<section class="cover"><img src="cover.png" alt="qFT8PiBridge"></section>'
            '<section class="title"><h1>qFT8PiBridge</h1><h2>Operator and technical manual</h2>'
            '<p>' + edition + ' · ' + version + ' · December 2026</p>'
            '<p>James Currie-Cathey · G5JCC</p><p>© 2026 James Currie-Cathey. '
            'Distributed with qFT8PiBridge under GPL-3.0-or-later. See LICENSE in the source distribution. '
            'qFT8 is supplied separately by its author.</p>'
            '<p>For the Zero 2 W and later compatible Raspberry Pi boards. '
            'Check the version on the Station tab before starting. Keep a backup of your station card.</p></section>'
            '<section class="contents"><h1>Contents</h1><p>Operator and technical manual · ' +
            version + ' · G5JCC</p><ol>' + contents + '</ol></section>' + body + '</body></html>'
        )
        for size in ("A4", "Letter"):
            pdf = destination / f"qFT8PiBridge-manual-{size}.pdf"
            css = work / "print.css"
            css.write_text((ROOT / "docs/manual/print.css").read_text().replace("size: A4;", f"size: {size};").replace("99vh", "297mm" if size=="A4" else "279.4mm"))
            run("weasyprint", "-s", str(css), str(print_source), str(pdf))
            pages = subprocess.check_output(("pdftotext", str(pdf), "-"), text=True).split("\f")
            if version not in pages[1] or "Contents" not in pages[2]:
                raise RuntimeError("Missing edition or contents")
            text = " ".join(" ".join(pages[4:]).split())
            for _, title in headings:
                if html.unescape(title) not in text:
                    raise RuntimeError("Check pagination for " + title)
            print(size, len(pages)-1, "pages")
        epub_source = work / "epub.html"
        previous = None
        def part(m):
            nonlocal previous
            if previous == m[1]:
                return ""
            previous = m[1]
            return "<h1>"+previous+"</h1>"
        chapters = re.sub(r'<section data-part="([^"]+)">',part,body).replace("</section>", "")
        epub_source.write_text('<html lang="en-GB"><body>' + chapters + '</body></html>')
        epub = destination / "qFT8PiBridge-manual.epub"
        identifier = uuid.uuid5(uuid.NAMESPACE_URL, "https://jamesvcc.github.io/qFT8PiBridge/"+version+"/field")
        run("pandoc", "--resource-path=" + str(work), str(epub_source), "--from=html", "--to=epub3",
            "--toc", "--toc-depth=2", "--metadata=identifier:urn:uuid:"+str(identifier),
            "--css="+str(ROOT/"docs/manual/reader.css"), "--split-level=2", "--metadata=lang:en-GB",
            "--metadata=title:qFT8PiBridge · Operator and technical manual · " + edition + " " + version,
            "--metadata=author:James Currie-Cathey (G5JCC)",
            "--epub-cover-image=" + str(cover), "-o", str(epub))
        run("epubcheck", str(epub))
        with zipfile.ZipFile(epub) as book:
            opf = ET.fromstring(book.read(next(p for p in book.namelist() if p.endswith(".opf"))))
            items = opf.findall(".//{*}item")
            for prop in ("cover-image","nav"):
                if sum(prop in x.get("properties","").split() for x in items)!=1:
                    raise ValueError(prop)
            if not opf.findall(".//{*}itemref"):
                raise ValueError("Empty spine")
        # The same final chapter supplies the GitHub release body.
        notes = body.rsplit("<h2 ", 1)[1].split("</h2>", 1)[1].split("</section>")[0]
        if not headings[-1][0].startswith("release-") or "v"+version not in notes:
            raise ValueError("Append the current release notes at the back of the manual")
        notes = notes.replace('href="#', 'href="https://jamesvcc.github.io/qFT8PiBridge/#')
        subprocess.run(("pandoc", "-f", "html", "-t", "gfm", "--wrap=none",
                        "-o", str(destination / "RELEASE.md")), input=notes, text=True, check=True)


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())
