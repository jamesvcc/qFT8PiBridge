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
#  Purpose:     Verify display state priorities and stale snapshot handling.
#
# =============================================================================

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from qft8_appliance.display import read_snapshot, rows


class DisplayTests(unittest.TestCase):
    def test_missing_and_stale_are_not_healthy(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "status.json"
            self.assertEqual(read_snapshot(path, 100)["availability"], "unavailable")
            path.write_text(json.dumps({"monotonic": 80, "status": {"schema": 1}}))
            self.assertEqual(read_snapshot(path, 100)["availability"], "unavailable")
            self.assertEqual(read_snapshot(path, 85)["availability"], "current")
        self.assertEqual(rows({"availability": "unavailable"})[0],
                         "Information unavailable")

    def test_hotspot_priority_and_unsupported_radio_state(self):
        sample = {"availability": "current",
                  "bridge": {"process": {"value": "active"}},
                  "radio": {"serial_candidates": {"value": ["ttyACM0"]}},
                  "audio": {"usb_cards": {"value": [{"card": "card1"}]}},
                  "network": {"value": ["192.168.50.1"]},
                  "recovery": {"value": {"mode": "hotspot", "ssid": "Example",
                                          "address": "192.168.50.1"}}}
        title, fields, note = rows(sample)
        self.assertEqual(title, "Maintenance hotspot")
        self.assertIn(("Client / CAT", "Unavailable"), fields)
        self.assertIn("Example", note)
