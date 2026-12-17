# Source file headers

Every original, maintained source file must start with the qFT8PiBridge header. It identifies the project, the actual copyright holder and author, the maintainer, the GPL-3.0-or-later licence and the file's responsibility. The convention applies equally to human-authored and AI-assisted work.

## Standard header

Use the following template for original files authored by or on behalf of the project owner, where he owns the copyright. The year is the actual copyright year.

```text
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
#  Purpose:     [Brief description of this file's responsibility]
#
# =============================================================================
```

Replace the purpose placeholder with a concise, accurate description. Do not retain placeholder text. Use ASCII-compatible characters in the header and keep each line at or below 80 columns. The project URL and maintainer are fixed unless the project governance changes. Do not add file version numbers, modification dates, revision logs or decorative logos; Git records changes.

## Templates and coverage

Copy the matching template, keeping the comment syntax appropriate to the file.

| Files | Template |
|---|---|
| Python, shell, YAML, TOML, systemd units and timers | [Hash comments](templates/hash.txt) |
| JavaScript and TypeScript | [Slash comments](templates/slash.txt) |
| CSS, C and C++ | [Block comments](templates/block.txt) |
| HTML, SVG | [HTML comments](templates/html.txt) |

The validator checks extensions listed in the test; extend that mapping and add tests before adopting another source language. Place a shebang before the header when required. Keep a Python encoding declaration in its required first or second line. Preserve an HTML doctype or CSS charset declaration before the header if needed by the format. Do not add comments to JSON, lockfiles, binary assets or other formats that cannot safely contain this header. Markdown prose uses the central licence notice rather than repeated source banners.

## Copyright and attribution

James Currie-Cathey (G5JCC) is the copyright holder and maintainer for his original project work. Do not claim that he owns or authored another person's contribution. For independently authored files, replace the copyright holder and author with the actual parties; retain the project maintainer. Preserve additional copyright notices and accurate years. Contributors retain their copyright unless formally assigned. GPL-3.0-or-later is the project licence, not an assignment of copyright.

When adapting third-party code, preserve its original notices and licence terms. Where compatible and appropriate, retain the project header and add an attribution section immediately afterwards in the same comment syntax:

```text
#  Attribution:
#    Adapted from [original project or component].
#    Copyright (C) [year] [original copyright holder].
#    Source: [original source URL]
#    Original licence: [SPDX identifier]
```

Record the component in [third-party notices](../../THIRD_PARTY.md). Verify licence compatibility before including it. Never relabel incompatible code or alter the original licence text. If applying this header would be inappropriate for a vendored, generated or externally licensed file, retain its required notices and record the exact repository-relative path and rationale in [header exceptions](header-exceptions.json). No blanket directory or wildcard exemptions are permitted.

## Validate

From the repository root:

```bash
python3 -m unittest discover -s tests -p 'test_source_headers.py' -v
```

The same check runs on every main push and pull request through the existing CI workflow. It checks the leading header, not a stray SPDX string elsewhere in a file. Fix failures before merging; never weaken the check to accept an incomplete header.
