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
#  Purpose:     Test hardware preferences and output fallback.
#
# =============================================================================

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from qft8_appliance import hardware_settings as hs
from qft8_appliance.display import ManagedOutput, NullDriver


class FakeDriver(NullDriver):
    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True


class HardwareSettingsTests(unittest.TestCase):
    def test_alignment_grid_and_limits(self):
        from qft8_appliance.display import alignment_grid
        grid = alignment_grid(240,240)
        for x in (0,239):
            for y in (0,239):
                self.assertEqual(grid.getpixel((x,y)),(255,255,255))
        for origin in (-1,0,80):
            self.assertEqual(hs.validate(**{**hs.DEFAULT,"origin":origin})["origin"],origin)
        for origin in (False,81,-2):
            with self.assertRaises(ValueError):
                hs.validate(**{**hs.DEFAULT,"origin":origin})

    def test_round_trip_and_restrictions(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config"
            old = hs.current(path, True)
            data = {**hs.DEFAULT, "mode": "headless", "action": "apply", "revision": old["revision"]}
            new = hs.change(data, path, False)
            self.assertEqual(new["mode"], "headless")
            restored = hs.change({"action": "restore", "revision": new["revision"]}, path, False)
            self.assertEqual(restored["mode"], "configured")
            for invalid in ({**data, "mode": "st7789"}, {**data, "rotation": 45},
                            {**data, "width": 801}, {**data, "gpiochip": "/dev/gpiochip0"},
                            {**data, "actions": {"a_short": "reboot"}}):
                with self.assertRaises(ValueError):
                    hs.change(invalid, path, False)

    def test_output_switch_and_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "preview.png")
            first = FakeDriver()
            rotations = []
            def factory(rotation):
                rotations.append(rotation)
                if rotation == 90:
                    raise OSError("fixture")
                return first
            output = ManagedOutput(factory, path, "st7789")
            output.configure({**hs.DEFAULT, "mode": "headless"}, "a")
            self.assertTrue(first.closed)
            self.assertEqual(output.backend, "none")
            output.configure({**hs.DEFAULT, "mode": "image", "width": 320}, "b")
            self.assertEqual(output.width, 320)
            output.configure({**hs.DEFAULT, "rotation": 90}, "c")
            self.assertEqual(output.state, "fallback")
            self.assertEqual(output.backend, "image")
            self.assertEqual(rotations, [-1, 90])
            output.close()

    def test_headless_start_does_not_open_local_hardware(self):
        with tempfile.TemporaryDirectory() as tmp:
            def factory(rotation):
                self.fail("Headless startup must not open the local output.")
            out = ManagedOutput(factory, str(Path(tmp) / "preview.png"), "st7789",
                                {**hs.DEFAULT, "mode": "headless", "revision": "a"})
            self.assertEqual(out.backend, "none")
            self.assertEqual(out.revision, "a")
            out.close()
