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
#  Purpose:     Exercise network recovery decisions without changing the host.
#
# =============================================================================

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from qft8_appliance.network import decision, choose_subnet


class NetworkTests(unittest.TestCase):
    def test_preserve_existing_network(self):
        info = {"device": "wlan0", "address": "192.168.50.1", "uuid": "fixture"}
        self.assertEqual(decision(info, [("eth0", "10.0.0.1")]), "lan")
        self.assertEqual(decision(info, [("wlan0", "192.168.50.1")], active="fixture"), "hotspot")
        self.assertEqual(decision(info, [("wlan0", "192.168.50.1")]), "lan")
        self.assertEqual(decision(info, [], wait_elapsed=False), "waiting")
        self.assertEqual(decision(info, []), "activate")
        self.assertEqual(decision(info, None), "unknown")
        self.assertEqual(decision(info, [("wlan0", "10.0.0.1")], force=True), "activate")

    def test_subnet_avoids_conflict(self):
        self.assertEqual(choose_subnet([{"dst": "192.168.50.0/24"}]),
                         "192.168.51.1")
        with self.assertRaises(RuntimeError):
            choose_subnet([{"dst": "192.168.0.0/16"}])
