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

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from qft8_appliance import network
from qft8_appliance.network import decision, choose_subnet


class NetworkTests(unittest.TestCase):
    def test_lost_observations_cancel_outage_timer(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            config = root / "config"
            config.write_text("{}")
            stamp = root / "offline-since"
            with patch.multiple(network, CONFIG=config, RUNTIME=root, LOCK=root / "lock"), \
                    patch.object(network, "publish"), patch.object(network, "cmd") as cmd:
                stamp.write_text("0")
                cmd.return_value = "stopped"
                network.recover()
                self.assertFalse(stamp.exists())
                stamp.write_text("0")
                cmd.side_effect = OSError()
                with self.assertRaises(OSError):
                    network.recover()
                self.assertFalse(stamp.exists())

    def test_preserve_existing_network(self):
        info = {"device": "wlan0", "address": "192.168.50.1", "uuid": "fixture"}
        self.assertEqual(decision(info, [("eth0", "10.0.0.1")]), "lan")
        self.assertEqual(decision(info, [("wlan0", "192.168.50.1")], active="fixture"), "hotspot")
        self.assertEqual(decision(info, [("wlan0", "192.168.50.1")]), "lan")
        self.assertEqual(decision(info, [], wait_elapsed=False), "waiting")
        self.assertEqual(decision(info, []), "activate")
        self.assertEqual(decision(info, None), "unknown")
        self.assertEqual(decision(info, [("wlan0", "10.0.0.1")], force=True), "activate")

    def test_hotspot_requires_address(self):
        info = {"device":"wlan0","uuid":"ap","address":"192.168.50.1"}
        self.assertEqual(decision(info, [], active="ap"), "unavailable")
        self.assertEqual(decision(info, [("eth0","10.0.0.2")], active="ap"), "unavailable")
        from unittest.mock import patch
        with patch.object(network, "cmd", return_value="Station private1\nStation private2"):
            self.assertEqual(network.hotspot_health(info), 2)
        with patch.object(network, "cmd", side_effect=FileNotFoundError):
            self.assertIsNone(network.hotspot_health(info))

    def test_subnet_avoids_conflict(self):
        self.assertEqual(choose_subnet([{"dst": "192.168.50.0/24"}]),
                         "192.168.51.1")
        with self.assertRaises(RuntimeError):
            choose_subnet([{"dst": "192.168.0.0/16"}])

    def test_custom_hotspot_password_and_recovery(self):
        info = {"uuid": "00000000-0000-4000-8000-000000000002",
                "device": "wlan0", "ssid": "Field", "password": "Old-secret",
                "address": "192.168.50.1"}
        secret = "Example!+42"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch.multiple(network, CONFIG=root/"cfg", KEYFILES=root, LOCK=root/"lock", MARKER=root/"force"), \
                    patch.object(network.os, "geteuid", return_value=0), \
                    patch.object(network, "active_uuid", return_value=info["uuid"]) as active, \
                    patch.object(network, "addresses", return_value=[("wlan0", "192.0.2.1")]), \
                    patch.object(network, "cmd") as cmd:
                network.write(network.CONFIG, json.dumps(info), 0o600)
                profile = network.profile_path(info)
                network.write(profile, "original", 0o600)
                with self.assertRaises(RuntimeError):
                    network.rotate_password(secret)
                cmd.assert_not_called()
                active.return_value = "home"
                cmd.side_effect = ["", info["uuid"], "wrong", ""]
                with self.assertRaises(RuntimeError):
                    network.rotate_password(secret)
                self.assertEqual(profile.read_text(), "original")
                self.assertEqual(json.loads(network.CONFIG.read_text()), info)
                cmd.side_effect = ["", info["uuid"], secret]
                network.rotate_password(secret)
                self.assertEqual(json.loads(network.CONFIG.read_text())["password"], secret)
                self.assertIn("psk=" + secret, profile.read_text())
                self.assertNotIn(secret, str(cmd.call_args_list))

                cmd.side_effect = ["", info["uuid"], secret, "2 (optional)", ""]
                with self.assertRaises(RuntimeError):
                    network.rotate_password(secret, compatibility=True)
                self.assertIn("pmf=2", profile.read_text())
                self.assertNotIn("compatibility", json.loads(network.CONFIG.read_text()))
                for setting, value in [(True, "1"), (None, "1"), (False, "2")]:
                    cmd.side_effect = ["", info["uuid"], secret, value]
                    network.rotate_password(secret, compatibility=setting)
                    self.assertIn("pmf=" + value, profile.read_text())
                    self.assertIn("proto=rsn;", profile.read_text())
                    self.assertEqual(json.loads(network.CONFIG.read_text())["compatibility"], value == "1")
                    self.assertNotIn(secret, str(cmd.call_args_list))

    def test_loaded_password_must_match(self):
        info = {"uuid": "fixture", "password": "exampleabc23"}
        with patch.object(network, "cmd", side_effect=["fixture", info["password"]]):
            network.verify_profile(info)
        with patch.object(network, "cmd", side_effect=["fixture", "different"]):
            with self.assertRaisesRegex(RuntimeError, "differs") as error:
                network.verify_profile(info)
            self.assertNotIn(info["password"], str(error.exception))

    def test_explicit_recovery_security(self):
        info = {"uuid": "fixture", "device": "wlan0", "ssid": "Example",
                "password": "exampleabc23", "address": "192.168.50.1"}
        profile = network.profile_text(info)
        for setting in ("autoconnect=false", "band=bg", "pairwise=ccmp;", "group=ccmp;", "proto=rsn;",
                        "key-mgmt=wpa-psk", "pmf=2", "psk-flags=0"):
            self.assertIn(setting, profile)
