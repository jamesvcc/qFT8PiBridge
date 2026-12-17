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
#  Purpose:     Test identity and passive hardware inventory.
#
# =============================================================================

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from qft8_appliance import identity, hardware
from qft8_appliance.browser_settings import Conflict


class IdentityHardwareTests(unittest.TestCase):
    def test_identity_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "identity.json"
            old = identity.current(path, True)
            change = {"action": "apply", "revision": old["revision"],
                      "name": "Field station", "callsign": "g5jcc/p"}
            new = identity.change(change, path, throttle=False)
            self.assertEqual(new["name"], "Field station")
            self.assertEqual(new["callsign"], "G5JCC/P")
            self.assertEqual(identity.current(path, True), new)
            with self.assertRaises(Conflict):
                identity.change(change, path, throttle=False)
            restored = identity.change({"action": "restore", "revision": new["revision"]},
                                       path, throttle=False)
            self.assertEqual(restored["name"], old["name"])
            self.assertEqual(restored["callsign"], old["callsign"])
            for bad in ({**change, "name": "<script>"}, {**change, "callsign": "a b"},
                        {**change, "hostname": "changed"}, {**change, "name": "x" * 41}):
                with self.assertRaises(ValueError):
                    identity.change(bad, path, throttle=False)

    def test_inventory_missing_and_custom(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "display.env"
            self.assertEqual(hardware.display_inventory(path)["state"], "not_configured")
            path.write_text("DISPLAY_BACKEND=st7789\nDISPLAY_PROFILE=/etc/shadow\n")
            self.assertEqual(hardware.display_inventory(path)["panel"]["state"], "custom_profile")
            path.write_text("DISPLAY_BACKEND=unknown\n")
            self.assertEqual(hardware.display_inventory(path)["state"], "unavailable")

    def test_corrupt_identity_is_not_defaulted(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "identity.json"
            path.write_text("not json")
            self.assertEqual(identity.current(path, True)["state"], "unavailable")
