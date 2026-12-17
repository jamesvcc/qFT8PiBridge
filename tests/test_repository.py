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
#  Purpose:     Validate repository structure, links and licensing.
#
# =============================================================================

"""Validate the open-source foundation and relative documentation links."""

import json
import re
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]


class RepositoryTests(unittest.TestCase):
    def test_default_install_tracks_main(self):
        command = 'git clone https://github.com/jamesvcc/qFT8PiBridge.git'
        for path in ('README.md', 'docs/author/chapters.html', 'docs/manual/index.html'):
            source = (ROOT / path).read_text()
            self.assertIn(command, source)
            self.assertNotIn('git clone --branch', source)
        self.assertIn('beta', (ROOT / 'CONTRIBUTING.md').read_text())

    def test_beta_switch_instructions_and_publication_boundary(self):
        readme = (ROOT / "README.md").read_text()
        for branch in ("beta", "main"):
            block = next(code for code in readme.split("```sh")[1:] if
                         f'echo "Verified {branch}"' in code.split("```")[0]).split("```")[0]
            for command in ("git status --porcelain", "git fetch origin", "git switch " + branch,
                            "git merge --ff-only origin/" + branch, "./install.sh --check",
                            "./install.sh --verify", "/opt/qft8-appliance/current/REVISION"):
                self.assertIn(command, block)
            self.assertNotIn("git push", block)
        self.assertIn("Never open a pull request against or merge to `main` until the owner",
                      (ROOT / "AGENTS.md").read_text())

    def test_upgrade_keeps_the_original_checkout(self):
        source = (ROOT / "docs/author/chapters.html").read_text()
        upgrade = source.split('<h2 id="recovery">', 1)[1].split("<h2 ", 1)[0]
        for step in ("cd ~/qFT8PiBridge", "git fetch origin main",
                     "git merge --ff-only", "/opt/qft8-appliance/current/REVISION",
                     "histories diverge", "./install.sh --verify"):
            self.assertIn(step, upgrade)
        for unsafe in ("git clone", "git reset --hard", "git checkout --detach", "git switch --detach"):
            self.assertNotIn(unsafe, upgrade)

    def test_launch_release_traceability(self):
        chapters = (ROOT / "docs/author/chapters.html").read_text()
        release = chapters.split('<h2 id="release-100">', 1)[1].split('<h2 ', 1)[0]
        log = (ROOT / "CHANGELOG.md").read_text().split('## 1.0.0 ', 1)[1].split('\n## ', 1)[0]
        self.assertIn('v1.0.0', release)
        self.assertIn('<h3>Known issues</h3>', release)
        for number in (37, 48):
            url = f'https://github.com/jamesvcc/qFT8PiBridge/issues/{number}'
            for document in (release, log):
                self.assertIn(url, document)

    def test_required_project_files(self):
        required = (
            "README.md",
            "LICENSE",
            "CONTRIBUTING.md",
            "CODE_OF_CONDUCT.md",
            "SECURITY.md",
            "SUPPORT.md",
            "CHANGELOG.md",
            "THIRD_PARTY.md",
            ".gitignore",
            ".github/workflows/ci.yml",
            ".github/PULL_REQUEST_TEMPLATE.md",
            ".github/ISSUE_TEMPLATE/bug.yml",
            ".github/ISSUE_TEMPLATE/feature.yml",
            "docs/README.md",
            "src/README.md",
        )
        for name in required:
            with self.subTest(file=name):
                path = ROOT / name
                self.assertTrue(path.is_file())
                self.assertTrue(path.read_text(encoding="utf-8").strip())

    def test_required_workflow_checks(self):
        policy = json.loads((ROOT / ".github/main.ruleset.json").read_text())
        rules = {entry["type"]: entry for entry in policy["rules"]}
        checks = rules["required_status_checks"]["parameters"]["required_status_checks"]
        names = []
        for path in (ROOT / ".github/workflows").glob("*.yml"):
            workflow = path.read_text()
            names.extend(re.findall(r"^    name: (.+)$", workflow, re.M))
            for action in re.findall(r"uses: (\S+)", workflow):
                if not action.startswith("./"):
                    self.assertRegex(action, r"@[a-f0-9]{40}$")
        for check in checks:
            self.assertEqual(names.count(check["context"]), 1, check["context"])

    def test_project_licence(self):
        licence = (ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("GNU GENERAL PUBLIC LICENSE", licence)
        self.assertIn("Version 3, 29 June 2007", licence)
        self.assertIn("END OF TERMS AND CONDITIONS", licence)
        for name in ("README.md", "CONTRIBUTING.md", "THIRD_PARTY.md", "src/README.md"):
            with self.subTest(file=name):
                self.assertIn(
                    "GPL-3.0-or-later", (ROOT / name).read_text(encoding="utf-8")
                )

    def test_relative_markdown_links(self):
        for document in ROOT.rglob("*.md"):
            if any(
                part.startswith(".") or part in {"node_modules", "venv"}
                for part in document.relative_to(ROOT).parts
            ):
                continue
            content = document.read_text(encoding="utf-8")
            content = re.sub(r"```.*?```", "", content, flags=re.S)
            for target in re.findall(r"\]\(([^)\s]+)\)", content):
                url = urlsplit(target)
                if url.scheme or url.netloc or not url.path:
                    continue
                path = document.parent / unquote(url.path)
                with self.subTest(file=document.relative_to(ROOT), link=target):
                    self.assertTrue(path.exists(), f"Missing link: {path}")


if __name__ == "__main__":
    unittest.main()
