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
#  Purpose:     Test display input gestures and navigation.
#
# =============================================================================

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from qft8_appliance.display_input import Gestures, Navigation, input_profile

ACTIONS = {"a_short":"previous","b_short":"next","a_long":"pause","b_long":"sleep","both":"overview"}


class InputTests(unittest.TestCase):
    def test_short_press_and_debounce(self):
        g = Gestures(ACTIONS)
        for t, state in ((0, (True, False)), (.01, (False, False)),
                         (.02, (True, False)), (.10, (True, False)),
                         (.20, (False, False))):
            self.assertIsNone(g.update(state, t))
        self.assertEqual(g.update((False, False), .30), "previous")

    def test_long_press_fires_once(self):
        g = Gestures(ACTIONS)
        g.update((False, True), 0)
        g.update((False, True), .1)
        self.assertEqual(g.update((False, True), 1.2), "sleep")
        self.assertIsNone(g.update((False, True), 2))
        g.update((False, False), 2.1)
        self.assertIsNone(g.update((False, False), 2.2))

    def test_chord(self):
        g = Gestures(ACTIONS)
        g.update((True, False), 0)
        g.update((True, False), .1)
        g.update((True, True), .2)
        g.update((True, True), .3)
        self.assertEqual(g.update((True, True), 1.3), "overview")
        g.update((False, False), 1.4)
        self.assertIsNone(g.update((False, False), 1.5))

    def test_navigation_and_sleep(self):
        n = Navigation(("overview", "radio", "network"), "auto", 8, 0)
        n.tick(8)
        self.assertEqual(n.page, "radio")
        n.act("previous", 9, True)
        self.assertEqual(n.page, "overview")
        n.act("pause", 10, True)
        n.tick(20)
        self.assertEqual(n.page, "overview")
        n.act("sleep", 21, False)
        self.assertFalse(n.sleeping)
        n.act("sleep", 22, True)
        self.assertTrue(n.sleeping)
        n.act("next", 23, True)
        self.assertFalse(n.sleeping)
        self.assertEqual(n.page, "overview")

    def test_profile_validation(self):
        root = Path(__file__).resolve().parents[1]
        config = input_profile(root / "docs/display/buttons.example.json")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "input.json"
            config["b"] = config["a"]
            path.write_text(json.dumps(config))
            with self.assertRaises(ValueError):
                input_profile(path)

    def test_partial_release_cancels_network_request(self):
        g = Gestures(dict(ACTIONS, both="network"))
        for t, keys in [(0,(1,1)),(.1,(1,1)),(.3,(0,1)),(.4,(0,1)),(2,(0,0)),(2.1,(0,0))]:
            self.assertIsNone(g.update(keys,t))

    def test_network_only_on_deliberate_hold(self):
        from qft8_appliance import hardware_settings as hs
        with self.assertRaises(ValueError):
            hs.validate(**{**hs.DEFAULT, "actions":dict(ACTIONS, a_short="network")})
        g = Gestures(dict(ACTIONS, both="network"))
        for t, keys in [(0,(1,0)),(.1,(1,0)),(.8,(1,1)),(.9,(1,1)),(1.2,(1,1))]:
            self.assertIsNone(g.update(keys,t))
        self.assertEqual(g.update((1,1),2), "network")
        self.assertIsNone(g.update((1,1),3))
