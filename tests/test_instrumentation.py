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
#  Purpose:     Verify radio telemetry validity, session boundaries and history.
#
# =============================================================================

"""Synthetic read-only tests; no radio access."""
import math
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from qft8_appliance.instrumentation import Instrumentation, compact
from qft8_appliance import info
from test_info import fixture


def data(**kw):
    return dict(client_since=100, model="QMX+", frequency_hz=14074000, mode="FT8",
                radio_mode="USB", version="3.51", client_version="3.51", clients=1,
                sharing=True, serial_open=True, cat="ok", health="ok", snapshot_utc=200,
                keyed=True, activity="transmitting",
                rf_samples={"power_w":{"state":"reported","value":4.8},
                            "swr":{"state":"reported","value":1.3}}, **kw)


class Instruments(unittest.TestCase):
    def test_tx_rx_and_expiry(self):
        i = Instrumentation()
        d = data()
        r = i.update(d, 10)
        self.assertEqual(compact(r["power_w"]), "4.8 W")
        self.assertEqual(compact(r["swr"]), "1.3:1")
        self.assertEqual(r["voltage_v"]["state"], "not_exposed")
        self.assertEqual(r["current_a"]["value"], None)
        self.assertEqual(i.update(d, 23)["power_w"]["state"], "stale")
        d.update(keyed=False, activity="receiving")
        r = i.update(d, 25)
        self.assertEqual(r["power_w"]["observed_age_s"], 15)
        self.assertIsNone(compact(r["power_w"]))
        self.assertEqual(compact(r["power_w"], history=True), "4.8 W")
        self.assertEqual(i.update(d, 131)["swr"]["state"], "stale")

    def test_session_boundaries(self):
        for change in (dict(client_since=101),dict(model="QDX"),dict(frequency_hz=21074000),
                       dict(sharing=False),dict(clients=0),dict(cat=None),dict(serial_open=False),
                       dict(health="fault"),dict(sdr_receiver="rtl-usb")):
            i = Instrumentation()
            d = data()
            i.update(d, 10)
            d.update(keyed=False, activity="receiving")
            d.update(change)
            self.assertIsNone(i.update(d, 11)["swr"]["value"], change)
            self.assertFalse(i.last)

    def test_select_values_and_unknown(self):
        d = fixture()
        d["bridge"].update(client_pushes_status=True, clients_connected=1)
        for power, swr, expect in [(0,1,"reported"),(None,None,"unavailable"),
                                    (True,0,"invalid"),(-1,math.nan,"invalid")]:
            d["radio"].update(power_w=power,swr=swr)
            result=info.select(d)
            self.assertEqual(result["rf_samples"]["power_w"]["state"], expect)
            self.assertEqual(result["rf_samples"]["swr"]["state"], expect)
        i=Instrumentation()
        d=data()
        d["rf_samples"]={"power_w":{"state":"invalid"},"swr":{"state":"unavailable"}}
        self.assertEqual(i.update(d, 0)["power_w"]["state"], "invalid")
        self.assertEqual(i.update(d, 0)["swr"]["state"], "unavailable")
        self.assertIsNone(i.update(None, 1)["swr"]["value"])


if __name__ == "__main__":
    unittest.main()
