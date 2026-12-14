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
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from qft8_appliance import discharge, power, power_settings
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

    def test_field_pulse_does_not_lose_session_below_four_volts(self):
        self.start()
        for t in range(6, 930, 3):
            reading = self.sample(t, shunt=40 if t == 600 else -363, voltage=990)
            if t == 600:
                self.assertEqual(reading["estimate_state"], "checking_charge")
                self.assertIsNone(reading["runtime_minutes"])
                self.assertIsNone(reading["battery_percent"])
        self.assertEqual(reading["estimate_state"], "tracking")
        self.assertEqual(reading["estimate_confidence"], "low")
        self.assertEqual(reading["last_interruption"]["reason"], "charge_pulse")
        self.assertIsNone(reading["last_reset"])
        self.assertEqual(reading["discharge_mah"], round(363 * 921 / 3600, 2))
        self.assertTrue(all(point["power_w"] < 0 for point in reading["history"]))

    def test_sustained_charge_needs_continuous_samples(self):
        reference = self.start()
        for t in range(6, 21, 3):
            self.assertEqual(self.sample(t, 338)["estimate_state"], "checking_charge")
        self.tracker.interrupt(21)
        for t in range(24, 39, 3):
            self.assertEqual(self.sample(t, 338)["estimate_state"], "checking_charge")
        charged = self.sample(39, 338)
        self.assertEqual(charged["estimate_state"], "charging")
        self.assertEqual(charged["last_reset"]["reason"], "sustained_charge")
        self.assertIsNone(self.tracker.checkpoint())
        new = self.sample(42, request=reference)
        self.assertIsNone(new["battery_percent"])
        self.assertTrue(new["full_reference"])
        self.assertNotEqual(new["full_reference"], reference)
        gap = self.sample(63, request=new["full_reference"])
        self.assertIsNone(gap["battery_percent"])
        self.tracker = BatteryTracker()
        self.assertIsNone(self.sample(66, request=gap["full_reference"])["battery_percent"])

    def test_first_qualifying_charge_sample_at_each_interval(self):
        for interval in range(2, 9):
            with self.subTest(interval=interval):
                self.tracker = BatteryTracker()
                first = self.sample(0, sampling_interval=interval)
                self.sample(interval, sampling_interval=interval, request=first["full_reference"])
                start = 2 * interval
                for seconds in range(0, 15, interval):
                    sample = self.sample(start + seconds, 338, sampling_interval=interval)
                    self.assertEqual(sample["estimate_state"], "checking_charge")
                result = self.sample(start + seconds + interval, 338, sampling_interval=interval)
                self.assertEqual(result["last_reset"]["reason"], "sustained_charge")

    def test_confidence_depends_on_continuous_load(self):
        self.start()
        for t in range(6, 64, 3):
            sample = self.sample(t)
            if t in (33, 48, 63):
                self.assertEqual(sample["estimate_confidence"],
                                 {33: "low", 48: "medium", 63: "high"}[t])
        self.assertEqual(self.sample(66, -800)["estimate_confidence"], "low")

    def test_delay_and_missing_budget(self):
        self.start()
        self.sample(6)
        delayed = self.sample(21, -700)
        self.assertEqual(delayed["unmeasured_seconds"], 15)
        self.assertEqual(delayed["discharge_mah"], 0.3)
        self.assertEqual(delayed["last_interruption"]["reason"], "sample_delay")
        self.assertIsNone(delayed["runtime_minutes"])
        self.assertEqual(self.sample(36)["discharge_mah"], 0.3)
        reset = self.sample(42)
        self.assertEqual(reset["last_reset"]["reason"], "repeated_gaps")
        self.assertIsNone(reset["battery_percent"])

    def test_gap_and_clock_reset(self):
        self.start()
        gap = self.sample(19, voltage=990)
        self.assertEqual(gap["estimate_state"], "awaiting_charge")
        self.assertEqual(gap["last_reset"]["reason"], "measurement_gap")
        self.assertIn("+00:00", gap["last_reset"]["at"])
        new = self.sample(22)
        self.sample(25, request=new["full_reference"])
        self.assertEqual(self.sample(24)["last_reset"]["reason"], "clock_change")

    def test_missing_calibration_and_warning(self):
        self.assertIsNone(self.sample(0, capacity_mah=None)["full_reference"])
        self.assertIsNone(self.sample(3, battery_current_ma=None)["full_reference"])
        self.assertIsNone(self.sample(6, voltage=950)["full_reference"])
        ref = self.sample(9)["full_reference"]
        self.sample(12, request=ref)
        warning = self.sample(15, voltage=840, low_voltage_warning=True)
        self.assertEqual(warning["estimate_state"], "low")
        self.assertEqual(warning["last_reset"]["reason"], "low_voltage")
        self.assertIsNone(warning["battery_percent"])
        self.assertIsNone(warning["runtime_minutes"])

    def test_field_samples_and_bounded_history(self):
        self.start()
        for i, shunt in enumerate((-518, -292, -287, -286, -395)):
            sample = self.sample(6 + i * 3, shunt=shunt)
        self.assertAlmostEqual(sample["discharge_mah"], 1.48)
        for t in range(21, 15003, 3):
            sample = self.sample(t, shunt=-1100)
        self.assertEqual(sample["battery_percent"], 0)
        self.assertEqual(sample["runtime_minutes"], 0)
        self.assertLessEqual(len(sample["history"]), 61)
        self.assertLessEqual(sample["history"][0]["age_s"], 900)
        self.assertEqual(sample["history"][-1]["age_s"], 0)
        self.assertLessEqual(len(sample["history_4h"]), 121)
        self.assertTrue(14280 <= sample["history_4h"][0]["age_s"] <= 14400)
        self.assertEqual(sample["history_4h"][-1]["age_s"], 0)
        self.assertLess(len(json.dumps(sample)), 20000)


class MonitorTests(unittest.TestCase):
    """Exercise the real snapshot loop with a simulated I²C bus and clock."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.snapshot = Path(temp.name) / "status.json"
        self.profile = Path(temp.name) / "profile.json"
        self.profile.write_text(json.dumps(dict(backend="waveshare-c", bus=1,
                                                address=67, shunt_ohms=.01)))
        self.prefs = dict(power_settings.DEFAULT, state="known", revision="fixture",
                          capacity_mah=1000)
        self.now = 100
        self.voltage = 1020

    def run_monitor(self, inputs):
        records = []
        results = iter(inputs)

        def bus(_):
            shunt = next(results)
            if shunt is None:
                raise OSError("read failed")
            device = FakeBus(shunt=shunt, voltage=self.voltage)
            device.close = lambda: None
            return device

        def sleep(seconds):
            records.append(json.loads(self.snapshot.read_text()))
            self.now += seconds
            if len(records) == len(inputs):
                raise StopIteration

        def confirm(_):
            return records[-1]["value"]["full_reference"] if len(records) == 1 else None

        clock = SimpleNamespace(monotonic=lambda: self.now, sleep=sleep)
        with patch.dict(sys.modules, smbus=SimpleNamespace(SMBus=bus)), \
                patch.dict(power.os.environ, POWER_MANAGED="1"), \
                patch.object(power_settings, "current", return_value=self.prefs), \
                patch.object(power_settings, "full_request", side_effect=confirm), \
                patch.object(power, "time", clock), self.assertRaises(StopIteration):
            power.monitor(self.profile, self.snapshot)
        self.assertEqual(len(records), len(inputs))
        return records

    def test_report_restart_charge_and_limit(self):
        import csv

        path = self.snapshot.with_name("discharge.csv")
        first = self.run_monitor([-363]*5)
        self.assertNotIn("report", first[0])
        report = self.run_monitor([-410]*3 + [550]*8)
        self.assertEqual(report[-1]["report"]["state"], "complete")
        rows = list(csv.DictReader(discharge.download(path).decode().splitlines()))
        self.assertEqual(rows[0]["event"], "start")
        self.assertEqual(float(rows[0]["elapsed_s"]), 0)
        self.assertEqual(float(rows[0]["battery_current_ma"]), -363)
        self.assertEqual(rows[4]["event"], "monitor_restart")
        self.assertEqual(rows[-1]["event"], "sustained_charge")
        self.assertGreater(float(rows[-1]["discharge_mah"]), 0)
        self.run_monitor([-363]*4)
        data = discharge.download(path)
        self.assertNotIn(b"sustained_charge", data)
        with patch.object(discharge, "LIMIT", len(data)):
            for _ in range(2):
                result = self.run_monitor([-363]*3)
                self.assertEqual(result[-1]["report"]["state"], "full")
                self.assertEqual(discharge.download(path), data)

    def test_single_read_failure_and_short_restart(self):
        with self.assertLogs(level="WARNING") as log:
            records = self.run_monitor([-363] * 8 + [None, -363])
            self.assertEqual(records[-2]["state"], "unavailable")
            self.assertIsNone(records[-2]["value"])
            before, after = records[-3]["value"], records[-1]["value"]
            self.assertEqual(after["discharge_mah"], before["discharge_mah"])
            self.assertTrue(after["history"][-1]["break_before"])
            self.assertEqual(after["unmeasured_seconds"], 6)
            self.assertEqual(after["last_interruption"]["reason"], "read_error")
            self.voltage = 983
            self.now += 5
            restored = self.run_monitor([-363] * 22)
        self.assertIn("read_error", " ".join(log.output))
        first = restored[0]["value"]
        self.assertEqual(first["discharge_mah"], after["discharge_mah"])
        self.assertEqual(first["unmeasured_seconds"], 14)
        self.assertIsNone(first["runtime_minutes"])
        self.assertEqual(first["last_interruption"]["reason"], "monitor_restart")
        self.assertEqual(restored[-1]["value"]["estimate_confidence"], "low")
        self.assertEqual(restored[-1]["value"]["average_draw_ma"], 363)
        public = power_status(self.profile, self.snapshot, self.now)
        self.assertNotIn("checkpoint", public)
        self.assertNotIn("identity", public)

    def test_long_outage_clears_even_while_unavailable(self):
        with self.assertLogs(level="WARNING") as log:
            records = self.run_monitor([-363] * 4 + [None] * 8 + [-363])
        self.assertEqual(sum("measurement_gap" in msg for msg in log.output), 1)
        self.assertNotIn("checkpoint", records[-2])
        self.assertEqual(records[-1]["value"]["last_reset"]["reason"], "measurement_gap")
        self.assertIsNone(records[-1]["value"]["battery_percent"])

    def test_checkpoint_expiry_configuration_and_corruption(self):
        original = self.run_monitor([-363] * 4)[-1]
        for delta, revision, reason in [(16, "fixture", "measurement_gap"),
                                        (3, "changed", "configuration_changed"),
                                        (3, "fixture", "invalid_checkpoint")]:
            with self.subTest(reason=reason), self.assertLogs(level="WARNING"):
                self.now = original["monotonic"] + delta
                self.prefs["revision"] = revision
                if reason == "invalid_checkpoint":
                    original["checkpoint"]["used"] = -1
                self.snapshot.write_text(json.dumps(original))
                fresh = self.run_monitor([-363])[0]
                self.assertEqual(fresh["value"]["last_reset"]["reason"], reason)
                self.assertNotIn("checkpoint", fresh)
        self.snapshot.write_text("{")
        self.assertEqual(power.resume(self.snapshot, "test", self.now).last_reset["reason"],
                         "invalid_checkpoint")
