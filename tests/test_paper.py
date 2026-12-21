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
        from copy import deepcopy
        self.station = deepcopy(paper.complications.DEMO)
        self.info = self.station["information_server"]["value"]
        self.cfg = dict(paper.DEFAULT, revision="initial")

    def test_state(self):
        self.assertEqual(paper.state(self.station), "Operating")
        self.info.update(clients=2)
        self.assertEqual(paper.state(self.station), "Operating")
        self.info.update(clients=0)
        self.assertEqual(paper.state(self.station), "Connection unavailable")
        self.station["bridge"]["tcp_connections"]["value"] = 0
        self.assertEqual(paper.state(self.station), "Radio only")
        self.info.update(serial_open=False)
        self.assertEqual(paper.state(self.station), "Radio only")
        self.station["radio"]["serial_candidates"]["value"] = []
        self.assertEqual(paper.state(self.station), "Standby")
        self.info.update(health="fault")
        self.assertEqual(paper.state(self.station), "Bridge unavailable")
        self.info.update(client_closed=True)
        self.assertEqual(paper.state(self.station), "Standby")
        self.info.update(keyed=True)
        self.assertEqual(paper.state(self.station), "Bridge unavailable")
        self.assertEqual(paper.state({}), "Connection unavailable")
        self.station["power"]["value"]["low_voltage_warning"] = True
        self.assertEqual(paper.state(self.station), "Low battery")

    def test_client_and_radio_presence(self):
        self.info.update(serial_open=False, sharing=False)
        self.station["radio"]["serial_candidates"]["value"] = []
        self.assertEqual(paper.state(self.station), "Operating")
        self.info.update(clients=0)
        self.station["bridge"]["tcp_connections"]["value"] = 0
        self.station["audio"] = dict(usb_cards=dict(value=[dict(card="card1")]))
        self.assertEqual(paper.state(self.station), "Standby")
        self.station["radio"]["serial_candidates"]["state"] = "unavailable"
        self.assertEqual(paper.state(self.station), "Connection unavailable")
        self.info.update(serial_open=True, health="fault", client_closed=True)
        self.assertEqual(paper.state(self.station), "Radio only")
        self.info.update(health="ok", keyed=True)
        self.assertEqual(paper.state(self.station), "Connection unavailable")
        self.info.update(keyed=False, serial_open=False)
        self.station["radio"]["serial_candidates"]["state"] = "known"
        self.station["bridge"]["tcp_connections"]["value"] = None
        self.assertEqual(paper.state(self.station), "Connection unavailable")

    def test_radio_only_uses_no_old_client_readings(self):
        self.station["bridge"]["tcp_connections"]["value"] = 0
        self.info.update(clients=0, serial_open=False)
        cfg = dict(paper.DEFAULT, slots=dict(self.cfg["slots"], A="radio", B="cat"))
        def image():
            return paper.preview(self.station, dict(values=cfg, source="live"))
        before = image()
        self.info.update(frequency_hz=7030000, model="Old radio", cat="failed",
                         level_dbfs=-1, mode="CW", tx_armed=False)
        self.assertEqual(before.tobytes(), image().tobytes())
        self.assertEqual(paper.state(self.station), "Radio only")
        self.info["serial_open"] = True
        self.assertNotEqual(before.tobytes(), image().tobytes())
        normal = image()
        cfg["flip"] = True
        self.assertEqual(normal.rotate(180).tobytes(), image().tobytes())
        cfg.update(flip=False, slots=dict.fromkeys("ABCDEF", "off"))
        self.assertEqual(image().crop((0,25,250,122)).getextrema(), (1,1))

    def test_matrix(self):
        from PIL import Image
        off = dict.fromkeys("ABCDEF", "off")
        base = paper.render(self.station, dict(self.cfg, slots=off), "Operating")
        self.assertEqual(base.crop((0,25,250,122)).getextrema(), (1,1))
        for item, slots in paper.complications.choices().items():
            for slot in slots:
                cfg = dict(paper.DEFAULT, slots={**off, slot:item})
                with self.subTest(item=item, slot=slot):
                    frame = paper.preview(self.station, dict(values=cfg, source="demo"))
                    self.assertEqual(len(epd_v4.packed(frame)), 4000)
                    self.assertEqual(frame.rotate(180).tobytes(), paper.render(
                        self.station, dict(cfg, flip=True), "Operating").tobytes())
        for phase, name in (("Standby","standby"), ("Operating","radio-face"),
                            ("Shutting down","shutdown")):
            with Image.open(ROOT/"docs"/"manual"/(name+".png")) as reference:
                self.assertEqual(reference.size, (250,122))
                self.assertEqual(reference.mode, "1")
                # FreeType rendering differs by distro. Compare layout, not rasteriser versions.
                frame = paper.render(self.station, self.cfg, phase)
                delta = sum((a ^ b).bit_count() for a,b in zip(frame.tobytes(), reference.tobytes()))
                self.assertLess(delta, 1200)

    def test_migration_and_recovery(self):
        old = dict(page="Field", profile="Balanced", order=["Field"], rotate=False,
                   minutes=30, network=False, name=False, callsign=False, battery=True,
                   frequency=False, flip=True)
        with tempfile.TemporaryDirectory() as temp, patch.object(paper, "last_write", -1):
            path = Path(temp)/"paper.json"
            rec = json.dumps(dict(values=old, revision="a"*32))
            path.write_text(rec)
            cfg = paper.current(path)
            self.assertEqual(cfg["slots"]["C"], "off")
            self.assertTrue(cfg["flip"])
            self.assertEqual(cfg["interval"], 15)
            self.assertEqual(path.read_text(), rec)
            payload = dict(values=paper.DEFAULT, revision=cfg["revision"])
            new = paper.change(payload, path)
            with self.assertRaises(browser_settings.Conflict):
                paper.change(payload, path)
            paper.last_write = -1
            paper.change(dict(revision=new["revision"], test=True), path)
            self.assertEqual(path.with_suffix(".legacy").read_text(), rec)
            path.write_text("bad")
            self.assertIsNone(paper.current(path))

    def test_invalid(self):
        for extra in (dict(interval=1), dict(interval=True), dict(slots={}),
                      dict(slots=dict(self.cfg["slots"], F="meter")), dict(flip=0),
                      dict(version=3), dict(password="secret")):
            with self.assertRaises(ValueError):
                paper.validate(dict(paper.DEFAULT, **extra))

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


    def test_preview(self):
        with patch.object(epd_v4, "panel") as device, patch.object(paper, "atomic") as write:
            options = dict(values=paper.DEFAULT, source="live")
            self.assertEqual(paper.preview(self.station, options).size, (250,122))
            with self.assertRaises(ValueError):
                paper.preview(self.station, dict(options, password="never"))
            device.assert_not_called()
            write.assert_not_called()

    def test_exclusive_access(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(epd_v4, "LAST", Path(folder)/"last"):
            with patch.object(epd_v4, "run_panel", side_effect=lambda read: epd_v4.serve(read)):
                with self.assertRaises(BlockingIOError):
                    epd_v4.serve(lambda: {})

    def test_reference_sheet(self):
        from PIL import Image
        sheet = reference_sheet()
        with Image.open(ROOT/"docs/display/radio-face-reference.png") as expected:
            self.assertEqual(sheet.size, expected.size)
            # Compare each tile separately, allowing FreeType hinting differences.
            for y in range(0, sheet.height, 132):
                for x in range(0, sheet.width, 260):
                    area = x, y, x+260, y+132
                    actual = sheet.crop(area).tobytes()
                    prior = expected.crop(area).tobytes()
                    self.assertLess(sum((a ^ b).bit_count() for a,b in zip(actual, prior)), 1200, area)


def reference_sheet():
    """Tile real renderer outputs in catalogue order. Never touch GPIO."""
    from copy import deepcopy
    from PIL import Image
    demo = paper.complications.DEMO
    default = paper.DEFAULT
    tiles = []

    def add(status=demo, phase="Operating", **changes):
        tiles.append(paper.render(status, dict(default, **changes), phase))

    add()
    add(slots=dict(default["slots"], A="runtime", D="battery"))
    add(slots=dict(default["slots"], A="radio", D="utc"))
    add(flip=True)
    for phase in ("Standby", "Connection unavailable", "Bridge unavailable", "Shutting down",
                  "Low battery", "Updating", "Starting"):
        add(phase=phase)
    add(slots=dict.fromkeys("ABCDEF", "off"))
    for identity in (dict(callsign="M0ABC/1234567890"), dict(name="W"*40)):
        add(dict(demo, identity=identity), "Standby")
    add({})
    add(dict(demo, power={}), slots=dict(default["slots"], A="runtime", D="battery"))
    add(dict(demo, wifi_dbm=dict(value=-95)))
    for changes in (dict(level_dbfs=0, clipping=True), dict(tx_armed=None, keyed=None),
                    dict(activity="transmitting", keyed=None)):
        sample = deepcopy(demo)
        sample["information_server"]["value"].update(changes)
        add(sample)
    for key, positions in paper.complications.choices().items():
        for position in positions:
            add(slots={**dict.fromkeys("ABCDEF", "off"), position:key})
    sheet = Image.new("1", (1040, ((len(tiles)+3)//4)*132), 1)
    for index, frame in enumerate(tiles):
        sheet.paste(frame, (5+260*(index%4), 5+132*(index//4)))
    return sheet
