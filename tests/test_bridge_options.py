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
#  Purpose:     Audit documented bridge capabilities and detect option drift.
#
# =============================================================================

"""Cross-check the dedicated bridge review table without running the radio."""

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from qft8_appliance import bridge


def inventory():
    source = ROOT / "docs/architecture/BRIDGE_OPTIONS.md"
    rows = re.findall(r"^\| `(--[a-z0-9-]+)[^`]*` \| ([a-z-]+) \|", source.read_text(), re.M)
    if not rows or len(rows) != len(dict(rows)):
        raise ValueError("Empty or duplicate option inventory.")
    return dict(rows)


def compare(help_text):
    observed = set(re.findall(r"(?<![\w-])--[a-zA-Z0-9][a-zA-Z0-9_-]*", help_text))
    if not observed:
        raise ValueError("No long options detected.")
    table = inventory()
    expected = {flag for flag, kind in table.items() if kind != "wrapper"}
    return {"target": "3.50", "policy": table, "added": sorted(observed - expected),
            "absent_from_help": sorted(expected - observed)}


class CapabilityTests(unittest.TestCase):
    def test_profile_coverage(self):
        table = inventory()
        schema = bridge.PROFILE_SCHEMA
        self.assertEqual({arg for arg, kind in table.items() if kind == "editable"},
                         {schema[key]["option"] for key in ("name", "tx_volume")})
        self.assertEqual(table["--password"], "credential")
        self.assertEqual(table["--allow-outside-lan"], "prohibited")
        self.assertEqual(table["--from-anywhere"], "prohibited")
        self.assertEqual(schema["version"], 1)
        unit = (ROOT / "systemd/qft8-bridge.service").read_text()
        for key in ("name", "tx_volume"):
            self.assertIn(schema[key]["option"] + " ", unit)

    def test_drift(self):
        sample = " ".join(key for key in inventory() if key != "--bridge")
        self.assertEqual(compare(sample)["added"], [])
        changed = compare(sample.replace("--name", "--renamed"))
        self.assertEqual(changed["added"], ["--renamed"])
        self.assertEqual(changed["absent_from_help"], ["--name"])
        with self.assertRaises(ValueError):
            compare("no flags")

    def test_profile_limits(self):
        old = ('BRIDGE_NAME="Field"\nTX_VOLUME=100\nXDG_RUNTIME_DIR=/run/user/999\n'
               'PULSE_SERVER=unix:/run/user/999/pulse/native\n')
        for name, level in (("a", 1), ("b" * 64, 100)):
            saved = bridge.proposed(old, name, level)
            self.assertEqual(bridge.parse_env(saved), {"name": name, "tx_volume": level})
        for name, level in (("a" * 65, 1), ("--show-password", 10), (" -x", 1),
                            ("Field", 0), ("Field", 101), ("Field", True), ("Field", 3.2)):
            with self.assertRaises(ValueError):
                bridge.proposed(old, name, level)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(2)
    try:
        with Path(sys.argv[1]).open(encoding="utf-8") as stream:
            sample = stream.read(65537)
        if len(sample) > 65536:
            raise ValueError("Oversized input.")
        result = compare(sample)
    except (OSError, ValueError):
        print("Cannot read a valid help capture.", file=sys.stderr)
        raise SystemExit(2)
    print(json.dumps(result, indent=2))
    raise SystemExit(int(bool(result["added"] or result["absent_from_help"])))
