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
from qft8_appliance.battery import BatteryTracker
from qft8_appliance.display import page_rows, power_indicator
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


class BatteryTrackerTests(unittest.TestCase):
    def setUp(self):
        self.tracker = BatteryTracker()

    def sample(self, now, shunt=-360, voltage=1020, request=None, **fields):
        reading = WaveshareC(FakeBus(shunt=shunt, voltage=voltage), shunt_ohms=.01).sample()
        reading.update(capacity_mah=1000, sampling_interval=3, low_voltage_warning=False)
        reading.update(fields)
        self.tracker.update(reading, now, request)
        return reading

    def start(self):
        high = self.sample(0, shunt=2, voltage=1035)
        self.assertIsNone(high["battery_percent"])
        reference = high["full_reference"]
        self.assertTrue(reference)
        self.assertEqual(self.sample(3, request=reference)["battery_percent"], 100)
        return reference

    def test_rolling_load_and_display(self):
        self.start()
        for t in range(6, 33, 3):
            self.assertIsNone(self.sample(t)["runtime_minutes"])
        reading = self.sample(33)
        self.assertEqual(reading["discharge_mah"], 3)
        self.assertEqual(reading["average_draw_ma"], 360)
        self.assertEqual(reading["runtime_minutes"], 166)
        self.assertEqual(reading["estimate_confidence"], "low")
        for t in range(36, 94, 3):
            reading = self.sample(t, shunt=-720)
        self.assertEqual(reading["average_draw_ma"], 720)
        self.assertEqual(reading["runtime_minutes"], 82)
        status = {"availability": "current", "power": {"state": "known", "value": reading}}
        self.assertIn("~98%", power_indicator(status)[0])
        self.assertIn(("Est. time", "82 min"), page_rows(status, "power")[1])
        idle = self.sample(96, shunt=0)
        self.assertIsNone(idle["runtime_minutes"])
        self.assertEqual(idle["discharge_mah"], 15)
        self.assertIsNone(self.sample(99)["runtime_minutes"])

    def test_reference_cannot_replay_after_charging_gap_or_restart(self):
        reference = self.start()
        charging = self.sample(6, shunt=338, voltage=1049)
        self.assertIsNone(charging["battery_percent"])
        self.assertIsNone(charging["full_reference"])
        new = self.sample(9, request=reference)
        self.assertNotEqual(new["full_reference"], reference)
        gap = self.sample(30, request=new["full_reference"])
        self.assertIsNone(gap["battery_percent"])
        self.assertEqual(len(gap["history"]), 1)
        self.tracker = BatteryTracker()
        self.assertIsNone(self.sample(33, request=gap["full_reference"])["battery_percent"])

    def test_missing_calibration_and_warning(self):
        self.assertIsNone(self.sample(0, capacity_mah=None)["full_reference"])
        self.assertIsNone(self.sample(3, battery_current_ma=None)["full_reference"])
        self.assertIsNone(self.sample(6, voltage=950)["full_reference"])
        ref = self.sample(9)["full_reference"]
        self.sample(12, request=ref)
        warning = self.sample(15, voltage=840, low_voltage_warning=True)
        self.assertEqual(warning["estimate_state"], "low")
        self.assertIsNone(warning["battery_percent"])
        self.assertIsNone(warning["runtime_minutes"])

    def test_field_samples_and_bounded_history(self):
        self.start()
        for i, shunt in enumerate((-518, -292, -287, -286, -395)):
            sample = self.sample(6 + i * 3, shunt=shunt)
        self.assertAlmostEqual(sample["discharge_mah"], 1.48)
        for t in range(21, 3603, 3):
            sample = self.sample(t, shunt=-1100)
        self.assertEqual(sample["battery_percent"], 0)
        self.assertEqual(sample["runtime_minutes"], 0)
        self.assertLessEqual(len(sample["history"]), 61)
        self.assertLessEqual(sample["history"][0]["age_s"], 900)
        self.assertEqual(sample["history"][-1]["age_s"], 0)
