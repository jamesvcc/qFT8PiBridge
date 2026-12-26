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
#  Purpose:     Verify Radio Face scheduling and V4 commands on a fake bus.
#
# =============================================================================

import sys
import tempfile
import unittest
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import Mock, patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from qft8_appliance import epd_v4 as driver


class PanelTests(unittest.TestCase):
    def setUp(self):
        self.clock = 0
        self.device = Mock()
        self.schedule = driver.Schedule()
        self.cfg = dict(interval=5, revision="one", flip=False)
        path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for target, value in ((driver.time, dict(monotonic=lambda: self.clock)),
                              (driver, dict(LAST=path/"last", SHUTDOWN=path/"marker",
                                            panel=lambda: nullcontext(self.device))),
                              (driver.paper, dict(state=lambda data: data["state"],
                                                  render=self.render))):
            self.enterContext(patch.multiple(target, **value))

    @staticmethod
    def render(status, cfg, state):
        frame = Image.new("1", (250, 122), 1)
        frame.putpixel((status["pixel"], len(state)), 0)
        return frame

    def tick(self, now, pixel=0, state="Operating"):
        self.clock = now
        return self.schedule.tick(dict(pixel=pixel, state=state), self.cfg)

    def test_bus(self):
        for partial in (False, True):
            commands = []
            busy = iter(([False] if partial else [False]*3) + [True, False])
            data = bytes(4000)
            driver.transfer(lambda *args: commands.append(args), lambda _: None,
                            lambda: next(busy), data, partial)
            self.assertEqual(commands[-2:], [(0x22, [255 if partial else 247]), (0x20,)])
            self.assertIn((0x24, data), commands)
            self.assertEqual((0x26, data) in commands, not partial)
            self.assertIn((0x44, [0, 15]), commands)
        with self.assertRaises(TimeoutError):
            driver.wait_idle(lambda: True, 0)

    def test_diff_and_clean(self):
        self.tick(0)
        self.tick(5)
        self.assertEqual(self.schedule.face["skipped"], 1)
        for i in range(1, 6):
            self.tick(5+i*5, i)
            self.assertEqual(self.schedule.face["changed_bytes"], 2)
        self.assertEqual(self.schedule.face["bytes"], 28000)
        self.assertEqual(self.schedule.face["partials"], 5)
        self.assertIsNone(self.schedule.writer)
        self.tick(34, 8)
        self.assertEqual(self.device.call_count, 6)
        self.tick(35, 9)
        self.assertFalse(self.device.call_args.args[1])
        self.assertEqual(self.device.call_count, 7)

    def test_continuous_utc_slots_and_full_after_five(self):
        self.cfg["interval"] = 15
        with patch.object(driver.time, "time", lambda: 1 + self.clock):
            for i in range(13):
                self.tick(15*i, i)
                self.assertEqual(self.device.call_count, i+1)
                self.assertEqual(self.device.call_args.args[1], i % 6 != 0)
                self.assertEqual(self.schedule.face["next_check"], 16+15*i)
        self.assertEqual(self.schedule.face["partials"], 10)

    def test_settling_and_unchanged_slot(self):
        self.schedule = driver.Schedule(driver.elapsed_guard())
        self.assertEqual(self.tick(4), "waiting")
        self.assertEqual(self.device.call_count, 0)
        self.tick(5)
        self.tick(20)
        self.assertEqual(self.schedule.face["reason"], "Image unchanged")
        self.tick(35, 1)
        self.assertTrue(self.device.call_args.args[1])
        self.tick(81, 2)
        self.assertFalse(self.device.call_args.args[1])

    def test_early_dial_and_mode_changes(self):
        self.cfg["interval"] = 300
        radio = dict(clients=1, sharing=True, mode="FT8", frequency_hz=14074000)
        status = dict(availability="current", state="Operating", pixel=0,
                      information_server=dict(value=radio))
        self.schedule.tick(status, self.cfg)
        for n, change in enumerate((dict(frequency_hz=7074000), dict(mode="FT4")), 1):
            radio.update(change)
            status["pixel"] = n
            self.clock = 5*n-1
            self.assertEqual(self.schedule.tick(status, self.cfg), "waiting")
            self.clock += 1
            self.schedule.tick(status, self.cfg)
            self.assertEqual(self.device.call_count, n+1)
        radio["sharing"] = False
        self.clock = 15
        self.schedule.tick(status, self.cfg)
        radio["frequency_hz"] = 10136000
        status["pixel"] = 3
        self.clock = 21
        self.schedule.tick(status, self.cfg)
        self.assertEqual(self.device.call_count, 3)

    def test_standby_and_reconnect(self):
        self.tick(0)
        self.tick(2, state="Standby")
        self.tick(4)
        self.assertEqual(self.device.call_count, 1)
        self.tick(5, state="Standby")
        self.assertIsNone(self.schedule.writer)
        self.tick(86400, state="Standby")
        self.assertEqual(self.device.call_count, 2)
        self.tick(86401)
        self.assertEqual(self.device.call_count, 3)
        self.tick(86447)
        self.assertIsNone(self.schedule.writer)

    def test_diagnostic_fields_and_retry(self):
        import json
        self.tick(0)
        self.schedule.fault(TimeoutError("private diagnostic"))
        report = driver.LAST.parent / "report"
        report.write_text(json.dumps(dict(backend="epd-v4", state="fault", revision=None,
                                          monotonic=0, mode="configured", face=self.schedule.face)))
        result = driver.hardware_settings.report(report, now=1)["face"]
        self.assertEqual(result["reason"], "Retry after display fault")
        self.assertEqual(result["error_kind"], "TimeoutError")
        self.assertNotIn("private diagnostic", str(result))
        self.assertGreater(result["next_check"], result["refreshed"])
        self.assertEqual(self.tick(179, 1), "fault")
        self.assertEqual(self.tick(180, 1), "active")

    def test_failed_partial_invalidates_base(self):
        self.tick(0)
        image = self.schedule.previous
        self.device.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            self.tick(5, 8)
        self.schedule.fault()
        self.assertEqual(driver.elapsed_guard(), 5)
        self.assertEqual(self.schedule.previous, image)
        self.device.side_effect = None
        self.assertEqual(self.tick(184), "fault")
        self.assertEqual(self.tick(185), "active")
        self.assertFalse(self.device.call_args.args[1])
        self.assertIsNotNone(self.schedule.face["recovered"])

    def test_radio_survives_disconnect_and_last_interface_leaves(self):
        self.cfg["interval"] = 30
        self.tick(0)
        sample = dict(pixel=1, observed_at=1, state="Radio only",
                      radio=dict(serial_candidates=dict(value=["ttyACM0"])))
        self.clock = 5
        self.assertEqual(self.schedule.tick(sample, self.cfg), "active")
        self.assertIsNotNone(self.schedule.writer)
        self.assertEqual(self.schedule.face["state"], "Radio only")
        self.assertTrue(self.device.call_args.args[1])
        self.clock = 10
        absent = dict(pixel=2, observed_at=2, state="Standby")
        self.assertEqual(self.schedule.tick(absent, self.cfg), "waiting")
        self.assertEqual(self.schedule.tick(absent, self.cfg), "waiting")
        self.assertEqual(self.device.call_count, 2)
        self.schedule.tick(dict(absent, observed_at=3), self.cfg)
        self.assertIsNone(self.schedule.writer)
        self.assertEqual(self.schedule.face["state"], "Standby")
        self.clock = 15
        self.schedule.tick(dict(sample, observed_at=4), self.cfg)
        self.assertFalse(self.device.call_args.args[1])
        self.assertEqual(self.schedule.face["state"], "Radio only")
        self.tick(20)
        self.assertEqual(self.schedule.face["state"], "Operating")

    def test_cached_disconnect_and_identity(self):
        self.tick(0)
        self.clock = 5
        sample = dict(pixel=1, observed_at=1, state="Standby")
        twice = [self.schedule.tick(sample, self.cfg) for _ in range(2)]
        self.assertEqual(twice, ["waiting", "waiting"])
        self.assertEqual(self.device.call_count, 1)
        self.schedule.tick(dict(sample, observed_at=2), self.cfg)
        self.assertEqual(self.device.call_count, 2)
        self.clock = 181
        self.schedule.tick(dict(sample, identity={"name": "Demo"}, pixel=2), self.cfg)
        self.assertEqual(self.device.call_count, 3)

    def test_shutdown_and_expiry(self):
        self.tick(0)
        driver.SHUTDOWN.write_text("1")
        self.tick(5)
        self.assertEqual(self.schedule.face["state"], "Shutting down")
        self.clock = 62
        self.assertFalse(driver.shutting_down())
        self.tick(181)
        self.assertEqual(self.schedule.face["state"], "Operating")
