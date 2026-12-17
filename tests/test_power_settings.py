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
#  Purpose:     Test UPS settings and advisory-only warning.
#
# =============================================================================

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from qft8_appliance import power_settings as ps
from qft8_appliance.power import Advisory
from qft8_appliance.browser_settings import Conflict


class PowerSettingsTests(unittest.TestCase):
    def test_persistence_restore_and_limits(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config"
            old = ps.current(path, True)
            payload = {**ps.DEFAULT, "action": "apply", "revision": old["revision"],
                       "shunt": "0.01", "capacity_mah": 3000, "warning_mv": 3500}
            new = ps.change(payload, path, False)
            self.assertEqual(new["capacity_mah"], 1000)
            self.assertEqual(ps.current(path, True), new)
            with self.assertRaises(Conflict):
                ps.change(payload, path, False)
            restored = ps.change({"action": "restore", "revision": new["revision"]}, path, False)
            self.assertEqual(restored["capacity_mah"], 1000)
            for bad in ({**payload, "shunt": "0.02"}, {**payload, "interval": 9},
                        {**payload, "capacity_mah": True}, {**payload, "warning_mv": 4200},
                        {**payload, "address": 67}, {**payload, "shutdown": True}):
                with self.assertRaises(ValueError):
                    ps.change(bad, path, False)

    def test_advisory_requires_consecutive_discharge(self):
        a = Advisory()
        low = {"bus_voltage_v": 3.45, "direction": "discharging"}
        self.assertFalse(a.sample(low, 3500))
        self.assertFalse(a.sample(low, 3500))
        self.assertTrue(a.sample(low, 3500))
        self.assertFalse(a.sample(None, 3500))
        self.assertFalse(a.sample(low, 3500))
        self.assertFalse(a.sample({**low, "direction": "charging"}, 3500))
        self.assertFalse(a.sample(low, None))

    def test_no_manual_override(self):
        with self.assertRaises(ValueError):
            ps.change({"action":"full"})
