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
#  Purpose:     Verify INA219 measurement decoding and failure states.
#
# =============================================================================

import sys
import tempfile
import json
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from qft8_appliance.power import WaveshareC, power_status


class FakeBus:
    def __init__(self, shunt=2500, voltage=1000, flags=2, config=0x399f):
        self.registers = {0: config, 1: shunt & 0xffff, 2: voltage << 3 | flags}

    def read_i2c_block_data(self, address, index, length):
        assert address == 0x43 and length == 2
        word = self.registers[index]
        return [word >> 8, word & 255]


class PowerTests(unittest.TestCase):
    def test_charging_and_discharging(self):
        positive = WaveshareC(FakeBus(), shunt_ohms=.1).sample()
        self.assertEqual(positive["bus_voltage_v"], 4.0)
        self.assertEqual(positive["battery_current_ma"], 250.0)
        self.assertEqual(positive["direction"], "charging")
        negative = WaveshareC(FakeBus(shunt=-2500), shunt_ohms=.1).sample()
        self.assertEqual(negative["battery_current_ma"], -250.0)
        self.assertEqual(negative["direction"], "discharging")
        self.assertEqual(negative["battery_power_w_estimate"], -1.0)
        self.assertIsNone(negative["battery_percent"])
        self.assertIsNone(negative["runtime_minutes"])
        self.assertIsNone(negative["external_power"])

    def test_unusable_measurements(self):
        for bus in (FakeBus(flags=0), FakeBus(flags=3),
                    FakeBus(config=0x3998), FakeBus(voltage=1500),
                    FakeBus(shunt=32000)):
            with self.assertRaises(ValueError):
                WaveshareC(bus).sample()

    def test_near_zero_is_not_external_power_detection(self):
        reading = WaveshareC(FakeBus(shunt=-1)).sample()
        self.assertEqual(reading["direction"], "near_zero")
        self.assertIsNone(reading["external_power"])

    def test_shunt_calibration_is_explicit(self):
        unknown = WaveshareC(FakeBus(shunt=-358)).sample()
        self.assertIsNone(unknown["battery_current_ma"])
        self.assertIsNone(unknown["battery_power_w_estimate"])
        self.assertEqual(unknown["direction"], "discharging")
        for resistance, expected in ((.1, -35.8), (.01, -358.0)):
            sample = WaveshareC(FakeBus(shunt=-358), shunt_ohms=resistance).sample()
            self.assertEqual(sample["battery_current_ma"], expected)

    def test_snapshot_freshness(self):
        with tempfile.TemporaryDirectory() as tmp:
            profile, snapshot = Path(tmp) / "profile", Path(tmp) / "status"
            self.assertEqual(power_status(profile, snapshot, 100)["state"], "not_configured")
            profile.touch()
            self.assertEqual(power_status(profile, snapshot, 100)["state"], "unavailable")
            snapshot.write_text(json.dumps({"monotonic": 95, "state": "known",
                                            "value": {"bus_voltage_v": 4.1}}))
            self.assertEqual(power_status(profile, snapshot, 100)["state"], "known")
            self.assertEqual(power_status(profile, snapshot, 110)["state"], "unavailable")
