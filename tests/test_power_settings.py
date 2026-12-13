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
            self.assertEqual(new["capacity_mah"], 3000)
            self.assertEqual(ps.current(path, True), new)
            with self.assertRaises(Conflict):
                ps.change(payload, path, False)
            restored = ps.change({"action": "restore", "revision": new["revision"]}, path, False)
            self.assertIsNone(restored["capacity_mah"])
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

    def test_full_charge_request_requires_live_session_and_expires(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "power.json"
            old = ps.current(path, True)
            prefs = ps.change({**ps.DEFAULT, "action": "apply", "revision": old["revision"],
                               "capacity_mah": 1000, "shunt": "0.01"}, path, False)
            ref = "a" * 32
            payload = {"action": "full", "reference": ref, "revision": prefs["revision"]}
            snapshot = {"revision": prefs["revision"], "value": {"full_reference": ref}}
            with patch("qft8_appliance.power.power_status", return_value=snapshot):
                with self.assertRaises(Conflict):
                    ps.change({**payload, "reference": "b" * 32}, path, False)
                with patch.object(ps.time, "monotonic", return_value=20):
                    ps.change(payload, path, False)
                    self.assertEqual(ps.full_request(prefs["revision"], path), ref)
                    self.assertIsNone(ps.full_request(old["revision"], path))
                with patch.object(ps.time, "monotonic", return_value=33):
                    self.assertIsNone(ps.full_request(prefs["revision"], path))
            self.assertEqual(ps.current(path, True), prefs)
