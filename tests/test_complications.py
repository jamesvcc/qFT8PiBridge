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
#  Purpose:     Verify Radio Complications with synthetic readings.
#
# =============================================================================

import json
import sys
import unittest
from copy import deepcopy
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from qft8_appliance.complications import DEMO, UNKNOWN, catalogue, choices, values


class ComplicationTests(unittest.TestCase):
    def setUp(self):
        self.station = deepcopy(DEMO)
        self.info = self.station["information_server"]["value"]

    def test_catalogue(self):
        rows = catalogue(self.station)
        self.assertEqual(len(rows), len({item["id"] for item in rows}))
        self.assertEqual(set(choices()), set(values(self.station)))
        self.assertEqual(choices()["off"], "ABCDEF")
        self.assertEqual(choices()["meter"], "B")
        for item in rows:
            self.assertTrue(all(item.values()), item)
            self.assertEqual(item["id"] in choices(), item["availability"] in ("Available", "Unavailable"))
            self.assertTrue(set(item["slots"]) <= set("ABCDEF"))
        self.assertFalse({"peak", "permission", "client_device", "grid", "station"} & choices().keys())
        self.assertEqual(values(self.station, {"dial"}), {"dial": "FT8 · 14.074 MHz"})

    def test_zero_negative_and_missing(self):
        self.info.update(level_dbfs=0.0, offset_ms=-9, slot_decodes=0, clipping=False)
        sample = values(self.station)
        self.assertEqual(sample["decodes"], "0 decoded")
        self.assertEqual(sample["offset"], "-9 ms")
        self.assertEqual(sample["meter"], 0)
        self.assertEqual(sample["audio_status"], "No clip")
        self.info.update(clipping=True, level_dbfs=None)
        self.assertEqual(values(self.station)["audio_status"], "Clipping")
        self.assertIsNone(values(self.station)["meter"])
        self.info.update(clipping=None, level_dbfs=-1.6)
        self.assertEqual(values(self.station)["audio_status"], UNKNOWN)
        self.assertEqual(values(self.station)["level"], "-1.6 dBFS")

    def test_tx_precedence_and_sharing(self):
        for update in (dict(activity="transmitting"), dict(keyed=True)):
            self.info.update(activity="receiving", keyed=False)
            self.info.update(update)
            self.assertEqual(values(self.station)["armed"], "TX")
        self.info.update(keyed=None)
        self.assertEqual(values(self.station)["armed"], UNKNOWN)
        for count, sharing in ((1, False), (0, True), (2, True), (True, True), (1, 1)):
            self.info.update(clients=count, sharing=sharing, keyed=False)
            sample = values(self.station)
            for field in ("radio", "mode", "dial", "frequency", "activity", "armed", "offset", "slot"):
                self.assertEqual(sample[field], UNKNOWN)
            self.assertIsNone(sample["meter"])

    def test_missing_or_stale_snapshot(self):
        self.station["availability"] = "unavailable"
        for status in (self.station, None, {}, {"availability": "current", "information_server": 3}):
            self.assertTrue(set(values(status).values()) <= {UNKNOWN, None, ""})
        for invalid in (False, float("inf"), float("nan"), [], {}, "0", 10**30):
            self.info.update(level_dbfs=invalid)
            self.assertIsNone(values(DEMO | {"information_server": self.station["information_server"]})["meter"])

    def test_snapshot_time(self):
        self.assertEqual(values(self.station)["slot"], "Even")
        self.station["observed_at"] += 15
        self.assertEqual(values(self.station)["slot"], "Odd")
        self.info.update(mode="FT4")
        self.assertEqual(values(self.station)["slot"], UNKNOWN)
        self.station["clock"]["value"] = "no"
        self.assertEqual(values(self.station)["utc"], UNKNOWN)

    def test_wireless_and_privacy(self):
        self.station["wifi_dbm"]["value"] = -100
        self.assertEqual(values(self.station)["bars"], "1/4")
        self.station["connection"]["value"].update(mode="Hotspot", ssid="SECRET", password="SECRET")
        self.assertEqual(values(self.station)["wifi"], UNKNOWN)
        self.assertNotIn("SECRET", json.dumps([values(self.station), catalogue(self.station)]))

    def test_ups_capability_and_measurements(self):
        self.assertEqual(values(self.station)["current"], "-382 mA")
        self.assertEqual(values(self.station)["runtime"], "~2h 14m")
        for state, expected in (("unavailable", "Unavailable"), ("not_configured", "UPS required")):
            self.station["power"]["state"] = state
            self.assertEqual(values(self.station)["battery"], UNKNOWN)
            rows = [row for row in catalogue(self.station) if row["group"] == "Pi battery"]
            self.assertTrue(rows)
            self.assertTrue(all(row["availability"] == expected for row in rows))
