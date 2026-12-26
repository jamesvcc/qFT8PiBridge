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


class AutonomousUpsTests(unittest.TestCase):
    def test_migration_selection_capacity_restore_and_stale_rejection(self):
        import json
        from qft8_appliance.power import power_status
        with tempfile.TemporaryDirectory() as tmp:
            path, profile, sample = (Path(tmp) / name for name in ("prefs", "profile", "sample"))
            legacy = {k: v for k, v in ps.DEFAULT.items() if k not in ("profile", "nominal_capacity_mah")}
            legacy.update(shunt="0.01", warning_mv=3500)
            path.write_text(json.dumps(dict(current=legacy, previous=legacy, revision="a"*16)))
            old = ps.current(path, True, commissioned=True)
            self.assertEqual(ps.selected_profile(old, True), "waveshare-c")
            selection = dict(ps.DEFAULT, **dict(profile=ps.X306, nominal_capacity_mah=3500,
                                               shunt="0.01", warning_mv=3500))
            new = ps.change(dict(action="apply", revision=old["revision"], **selection),
                            path, False, commissioned=True)
            self.assertEqual(new["nominal_capacity_mah"], 3500)
            self.assertEqual(ps.current(path, True, commissioned=True), new)
            profile.touch()
            sample.write_text(json.dumps(dict(monotonic=1, state="known", revision=old["revision"],
                                               value={"battery_percent": 100, "battery_current_ma": 500})))
            status = power_status(profile, sample, 2, new)
            self.assertEqual(status["state"], "autonomous")
            self.assertIsNone(status["value"])
            self.assertEqual(status["hardware"]["hardware_revision"], "V1.3")
            self.assertEqual(status["hardware"]["nominal_capacity_mah"], 3500)
            self.assertTrue(status["hardware"]["capabilities"]["nominal_capacity"])
            self.assertFalse(any(v for k, v in status["hardware"]["capabilities"].items()
                                 if k != "nominal_capacity"))
            self.assertEqual(status["hardware"]["detection"], "not_verified")
            restored = ps.change(dict(action="restore", revision=new["revision"]), path, False,
                                 commissioned=True)
            self.assertEqual(restored["shunt"], "0.01")
            self.assertEqual(restored["warning_mv"], 3500)
            self.assertEqual(power_status(profile, sample, 2, restored)["state"], "unavailable")

    def test_no_sensor_commissioning_or_invalid_capacity(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings"
            old = ps.current(path, True, commissioned=False)
            self.assertEqual(ps.selected_profile(old, False), "none")
            for profile, capacity in (("geekworm-x306-v1.5", 3000), ("waveshare-c", None),
                                       (ps.X306, True), (ps.X306, 0), (ps.X306, 3000.1),
                                       (ps.X306, 10001)):
                payload = dict(ps.DEFAULT, profile=profile, nominal_capacity_mah=capacity,
                               action="apply", revision=old["revision"])
                with self.assertRaises(ValueError):
                    ps.change(payload, path, False, commissioned=False)
            new = ps.change(dict(ps.DEFAULT, profile=ps.X306, action="apply", revision=old["revision"]),
                            path, False, commissioned=False)
            self.assertIsNone(new["nominal_capacity_mah"])

    def test_commissioned_monitor_dormant_without_bus_or_snapshot(self):
        import json
        from unittest.mock import patch
        from qft8_appliance import power
        with tempfile.TemporaryDirectory() as tmp:
            profile, snapshot = Path(tmp) / "profile", Path(tmp) / "snapshot"
            profile.write_text(json.dumps(dict(backend="waveshare-c", bus=1, address=67, shunt_ohms=.01)))
            snapshot.touch()
            prefs = dict(ps.DEFAULT, profile=ps.X306, state="known", revision="a"*16)
            with patch.dict(power.os.environ, POWER_MANAGED="1"), \
                 patch.object(ps, "current", return_value=prefs), \
                 patch.dict(sys.modules, smbus=None), \
                 patch.object(power.time, "sleep", side_effect=StopIteration) as sleep, \
                 self.assertRaises(StopIteration):
                power.monitor(profile, snapshot)
            sleep.assert_called_once_with(8)
            self.assertFalse(snapshot.exists())

    def test_complications_preserved_and_renderers(self):
        from copy import deepcopy
        from qft8_appliance import complications, display, paper
        status = deepcopy(complications.DEMO)
        status["power"] = dict(state="autonomous", value=None,
                               hardware=ps.describe(dict(ps.DEFAULT, profile=ps.X306), False))
        self.assertIsNone(display.power_indicator(status))
        self.assertIn("power", display.available_pages(status))
        self.assertEqual(display.page_rows(status, "power")[1][0], ("UPS", "X306 V1.3"))
        self.assertEqual({row["availability"] for row in complications.catalogue(status)
                          if row["group"] == "Pi battery"}, {"No battery telemetry"})
        cfg = deepcopy(paper.DEFAULT)
        cfg["slots"]["D"] = "battery"
        hidden = deepcopy(cfg)
        hidden["slots"]["D"] = "off"
        self.assertEqual(paper.render(status, cfg, "Operating").tobytes(),
                         paper.render(status, hidden, "Operating").tobytes())
        self.assertEqual(cfg["slots"]["D"], "battery")

    def test_pi_power_flags_are_separate_and_bounded(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        from qft8_appliance import status
        with patch.object(status, "_power_health", (None, None)), \
             patch.object(status.subprocess, "run", return_value=SimpleNamespace(stdout="throttled=0x10005")) as run:
            self.assertEqual(status.pi_power_health(0)["value"], dict(undervoltage_now=True,
                             undervoltage_occurred=True, throttled_now=True))
            status.pi_power_health(29)
            zero = status.pi_power_health(29, "Raspberry Pi Zero 2 W Rev 1.0")["value"]
            self.assertFalse(zero["undervoltage_supported"])
            self.assertIsNone(zero["undervoltage_now"])
            self.assertTrue(zero["throttled_now"])
            run.assert_called_once()
            run.return_value.stdout = "bad response"
            self.assertEqual(status.pi_power_health(30)["state"], "unavailable")

    def test_diagnostics_and_history_do_not_leak_previous_battery(self):
        import importlib.util
        from unittest.mock import patch
        from qft8_appliance import status
        module_path = Path(__file__).resolve().parents[1] / "scripts" / "support.py"
        spec = importlib.util.spec_from_file_location("support_x306_fixture", module_path)
        support = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(support)
        selection = ps.describe(dict(ps.DEFAULT, profile=ps.X306, nominal_capacity_mah=3500), False)
        power = dict(state="autonomous", hardware=selection, value=None)
        record = support.snapshot(dict(power=power, system={"power_health": {
            "state": "known", "value": {"undervoltage_supported": False, "undervoltage_now": None}}}))
        self.assertEqual(record["power"], {})
        self.assertEqual(record["ups_state"], "autonomous")
        self.assertFalse(record["ups_profile"]["capabilities"]["battery_voltage"])
        self.assertEqual(record["ups_profile"]["nominal_capacity_mah"], 3500)
        self.assertFalse(record["pi_power_health"]["flags"]["undervoltage_supported"])
        with patch.object(status, "_loads", [(1, 1.5, 1, "discharging")]):
            self.assertEqual(status.recent_readings(None, power, 100)["load"], [])
