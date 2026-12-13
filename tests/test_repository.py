# Copyright (C) 2026 qFT8PiBridge contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Validate the open-source foundation and relative documentation links."""

import re
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]


class RepositoryTests(unittest.TestCase):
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
