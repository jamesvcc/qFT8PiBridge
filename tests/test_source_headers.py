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
#  Purpose:     Enforce source header conventions and attribution.
#
# =============================================================================

"""Validate leading source headers using the project's comment templates."""

import json
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STANDARD = ROOT / "docs/development"
OWNER = "James Currie-Cathey (G5JCC)"
PURPOSE = "[Brief description of this file's responsibility]"
STYLES = {
    **dict.fromkeys((".py", ".sh", ".bash", ".yml", ".yaml", ".toml",
                     ".service", ".timer", ".socket", ".target", ".mount",
                     ".path", ".automount", ".slice"), "hash"),
    **dict.fromkeys((".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx"), "slash"),
    **dict.fromkeys((".css", ".c", ".h", ".cpp", ".hpp", ".cc", ".cxx"), "block"),
    **dict.fromkeys((".html", ".htm", ".svg"), "html"),
}


def header_pattern(style):
    template = (STANDARD / "templates" / (style + ".txt")).read_text(
        encoding="utf-8"
    )
    pattern = re.escape(template)
    pattern = pattern.replace(
        re.escape("Copyright (C) 2026 " + OWNER),
        r"Copyright \(C\) [0-9]{4}(?:-[0-9]{4})?(?:, [0-9]{4}(?:-[0-9]{4})?)* [^\r\n]+",
        1,
    )
    pattern = pattern.replace(
        re.escape("Author:      " + OWNER), r"Author:\ \ \ \ \ \ [^\r\n]+", 1
    )
    pattern = pattern.replace(re.escape(PURPOSE), r"[^\r\n]+", 1)
    return re.compile(pattern)


def source_body(text, suffix):
    lines = text.splitlines(keepends=True)
    if lines and lines[0].startswith("#!"):
        lines.pop(0)
    if suffix == ".py" and lines and re.match(
        r"^[ \t\f]*#.*?coding[:=][ \t]*[-\w.]+", lines[0]
    ):
        lines.pop(0)
    if suffix in (".html", ".htm") and lines and re.fullmatch(
        r"<!doctype html>\s*", lines[0], re.IGNORECASE
    ):
        lines.pop(0)
    if suffix == ".css" and lines and re.fullmatch(
        r'@charset "[^"]+";\s*', lines[0]
    ):
        lines.pop(0)
    return "".join(lines)


def header_error(text, suffix):
    style = STYLES[suffix]
    match = header_pattern(style).match(source_body(text, suffix))
    if not match:
        return "missing or non-standard leading source header"
    block = match.group()
    if not block.isascii() or any(len(line) > 80 for line in block.splitlines()):
        return "header must use ASCII and at most 80 columns"
    for line in block.splitlines():
        if "Purpose:" in line or "Author:" in line or "Copyright (C)" in line:
            value = line.split(":", 1)[-1].strip() if ":" in line else line
            if "[" in value or "]" in value or not value.strip():
                return "replace header placeholders with accurate values"
    if style == "html" and "--" in block[4:-4]:
        return "HTML header contains an invalid comment delimiter"
    if style == "block" and "*/" in block[:-3]:
        return "block header contains a premature comment delimiter"
    return None


class SourceHeaderTests(unittest.TestCase):
    def test_source_headers(self):
        names = subprocess.check_output(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            cwd=ROOT,
        ).decode("utf-8").split("\0")
        exceptions = json.loads(
            (STANDARD / "header-exceptions.json").read_text(encoding="utf-8")
        )
        self.assertIsInstance(exceptions, dict)
        for name, reason in exceptions.items():
            self.assertIn(name, names)
            self.assertIn(Path(name).suffix.lower(), STYLES)
            self.assertTrue((ROOT / name).is_file())
            self.assertIsInstance(reason, str)
            self.assertTrue(reason.strip())
        for name in sorted(set(names) - {""} - exceptions.keys()):
            path = ROOT / name
            suffix = path.suffix.lower()
            if suffix not in STYLES or not path.exists():
                continue
            with self.subTest(file=name):
                self.assertIsNone(
                    header_error(path.read_text(encoding="utf-8"), suffix)
                )

    def test_templates_and_rejections(self):
        for suffix, style in ((".py", "hash"), (".js", "slash"),
                              (".css", "block"), (".html", "html")):
            with self.subTest(style=style):
                template = (STANDARD / "templates" / (style + ".txt")).read_text(
                    encoding="utf-8"
                )
                valid = template.replace(PURPOSE, "Example source file.")
                self.assertIsNone(header_error(valid, suffix))
                self.assertIsNotNone(header_error(template, suffix))
                self.assertIsNotNone(
                    header_error(valid.replace("GPL-3.0-or-later", "MIT"), suffix)
                )
                self.assertIsNotNone(header_error("unrelated\n" + valid, suffix))
                other = valid.replace(
                    "Copyright (C) 2026 " + OWNER,
                    "Copyright (C) 2027 Another Contributor",
                ).replace("Author:      " + OWNER, "Author:      Another Contributor")
                self.assertIsNone(header_error(other, suffix))
        shell = (STANDARD / "templates/hash.txt").read_text(
            encoding="utf-8"
        ).replace(PURPOSE, "Example executable.")
        self.assertIsNone(header_error("#!/bin/sh\n" + shell, ".sh"))
        self.assertIsNone(
            header_error("#!/usr/bin/python3\n# coding: utf-8\n" + shell, ".py")
        )


if __name__ == "__main__":
    unittest.main()
