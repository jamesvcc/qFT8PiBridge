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
#  Purpose:     Exercise retained snapshots without accessing hardware.
#
# =============================================================================

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from qft8_appliance import browser_settings, epd_v4, paper, settings


class PaperTests(unittest.TestCase):
    def setUp(self):
        self.cfg = dict(paper.DEFAULT, revision="initial")
        self.station = dict(availability="current", identity=dict(name="SECRET", callsign="SECRET"),
                            connection=dict(value=dict(mode="Hotspot", address="192.0.2.1",
                                                       ssid="SECRET", password="SECRET")),
                            information_server=dict(value=dict(sharing=True, clients=1,
                                frequency_hz=14074000, mode="FT8", level_dbfs=0.0)))

    def test_matrix(self):
        for page in paper.PAGES:
            for profile in paper.PERIOD:
                with self.subTest(page=page, profile=profile):
                    cfg = dict(self.cfg, profile=profile, page=page)
                    clock = epd_v4.Schedule()
                    model = clock.pending(0, self.station, cfg)
                    self.assertEqual(model[0], page)
                    self.assertNotIn("SECRET", str(model))
                    frame = paper.render(*model)
                    self.assertEqual(frame.size, (250, 122))
                    self.assertEqual(len(epd_v4.packed(frame)), 4000)
                    clock.commit(0, model, cfg["revision"])
                    self.assertIsNone(clock.pending(179, {}, dict(cfg, revision="next")))
                    self.assertIsNone(clock.pending(1800, self.station, cfg))
                    self.assertTrue(clock.pending(86400, self.station, cfg))
                    self.assertEqual(paper.lines({"reason":"stale"}, cfg, page)[0], "Stale snapshot")

    def test_shared_and_private(self):
        self.assertIn("0.0 dBFS", str(paper.lines(self.station, self.cfg, "Radio")))
        self.station["information_server"]["value"]["sharing"] = False
        self.assertEqual(paper.lines(self.station, self.cfg, "Radio")[0], "Bridge only")
        self.assertNotIn("14.074", str(paper.lines(self.station, self.cfg, "Field")))
        self.assertNotIn("192.0.2", str(paper.lines(self.station, self.cfg, "Connection")))
        self.station["connection"]["value"]["ssid"] = "A" * 100
        rows = paper.lines(self.station, dict(self.cfg, network=True), "Connection")
        self.assertIn("192.0.2.1:8080", rows)
        self.assertNotIn("SECRET", str(rows))

    def test_rotation(self):
        clock = epd_v4.Schedule()
        cfg = dict(self.cfg, rotate=True, order=["Field", "Radio"], minutes=10)
        clock.commit(0, clock.pending(0, self.station, cfg), cfg["revision"])
        self.assertIsNone(clock.pending(599, self.station, cfg))
        self.assertEqual(clock.pending(600, self.station, cfg)[0], "Radio")
        for extra in (dict(profile="On demand"), dict(order=["Radio", "Radio"]),
                      dict(minutes=5), dict(network=1), dict(password="sensitive")):
            with self.assertRaises(ValueError):
                paper.validate(dict(paper.DEFAULT, rotate=True, **extra))

    def test_preferences(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(paper, "last_write", -1):
            path = Path(temp)/"paper.json"
            payload = dict(values=dict(paper.DEFAULT, page="Radio"), revision="initial")
            paper.change(payload, path)
            self.assertEqual(paper.current(path)["page"], "Radio")
            with self.assertRaises(browser_settings.Conflict):
                paper.change(payload, path)
            path.write_text("bad")
            self.assertIsNone(paper.current(path))

    def test_busy_timeout(self):
        with self.assertRaises(TimeoutError):
            epd_v4.wait_idle(lambda: True, 0)

    def test_retired_access(self):
        for name in ("web/app.js", "web/index.html", "scripts/maintenance.py",
                     "scripts/install.py", "scripts/support.py", "src/qft8_appliance/display.py",
                     "src/qft8_appliance/server.py"):
            self.assertNotRegex((ROOT/name).read_text(), r"qrencode|/api/qr|display-(wifi|hotspot)|join-code")
        for old in ("join", "console"):
            self.assertEqual(settings.preferences("DISPLAY_PAGE="+old)["page"], "network")
            with tempfile.TemporaryDirectory() as temp:
                path = Path(temp)/"preferences.json"
                page = dict(page=old, interval=8)
                path.write_text(json.dumps(dict(current=page, previous=page, revision="a"*16)))
                self.assertEqual(browser_settings.load(path)["previous"]["page"], "network")

    def test_preview_and_clock(self):
        options = {k:v for k,v in paper.DEFAULT.items() if k not in ("order", "rotate", "minutes")}
        self.assertTrue(paper.stamp(self.station).endswith("?"))
        self.station["clock"] = {"value":"yes"}
        self.assertFalse(paper.stamp(self.station).endswith("?"))
        with patch.object(epd_v4, "present") as device:
            self.assertEqual(paper.preview(self.station, options).size, (250,122))
            with self.assertRaises(ValueError):
                paper.preview(self.station, dict(options, password="never"))
            device.assert_not_called()

    def test_exclusive_access(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(epd_v4, "LAST", Path(folder)/"last"):
            with patch.object(epd_v4, "run_panel", side_effect=lambda read: epd_v4.serve(read)):
                with self.assertRaises(BlockingIOError):
                    epd_v4.serve(lambda: {})

    def test_panel_failure(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(epd_v4, "LAST", Path(folder)/"last"):
            with patch.object(epd_v4, "present", side_effect=TimeoutError):
                with self.assertRaises(TimeoutError):
                    epd_v4.write_frame(paper.test_frame(False))
                clock = epd_v4.Schedule(epd_v4.elapsed_guard())
                self.assertIsNone(clock.pending(clock.last + 179, self.station, self.cfg))
