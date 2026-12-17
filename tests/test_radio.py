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
#  Purpose:     Test passive radio diagnostics and audio evidence.
#
# =============================================================================

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from qft8_appliance import radio


class RadioTests(unittest.TestCase):
    def test_usb_parent_association(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            parent = root / "1-1"
            interface = parent / "1-1:1.0"
            interface.mkdir(parents=True)
            (parent / "idVendor").write_text("0483\n")
            (parent / "idProduct").write_text("a34c\n")
            (parent / "product").write_text("QMX\n")
            (root / "class-device").symlink_to(interface)
            info = radio.usb_parent(root / "class-device")
            self.assertEqual(info["port"], "1-1")
            self.assertEqual(info["vendor_id"], "0483")
            self.assertEqual(info["product"], "QMX")
            self.assertIsNone(radio.usb_parent(root / "missing"))

    def test_endpoint_distinctions(self):
        raw = json.dumps([
            {"name": "auto_null", "state": "SUSPENDED"},
            {"name": "auto_null.monitor"},
            {"name": "usb", "properties": {"device.bus": "usb"}}])
        result = radio.endpoints(raw)
        self.assertTrue(result[0]["null"])
        self.assertTrue(result[1]["monitor"])
        self.assertTrue(result[2]["usb"])
        self.assertFalse(result[2]["monitor"])

    def test_audio_server_failure_and_stale_data(self):
        def fail(*args):
            raise OSError("fixture")
        self.assertEqual(radio.audio_observation(fail)["state"], "unavailable")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "status.json"
            path.write_text(json.dumps({"monotonic": 100, "value": {"state": "known", "sinks": [], "sources": [],
                                  "default_sink": None, "default_source": None}}))
            self.assertEqual(radio.audio_status(path, 120)["state"], "known")
            self.assertEqual(radio.audio_status(path, 136)["state"], "unavailable")

    def test_audio_observation_does_not_open_stream(self):
        calls = []
        def call(*args):
            calls.append(args)
            return "[]" if "list" in args else "auto_null"
        result = radio.audio_observation(call)
        self.assertEqual(result["state"], "known")
        self.assertEqual(result["default_sink"], "auto_null")
        self.assertEqual(calls, [("-f", "json", "list", "sinks"),
                                 ("-f", "json", "list", "sources"),
                                 ("get-default-sink",), ("get-default-source",)])

    def test_inventory_matches_same_usb_parent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dev, sys = root / "dev", root / "sys"
            (dev / "snd").mkdir(parents=True)
            (dev / "ttyACM0").touch()
            (dev / "snd/pcmC1D0c").touch()
            (dev / "snd/pcmC1D0p").touch()
            parent = sys / "devices/usb1/1-1"
            parent.mkdir(parents=True)
            (parent / "idVendor").write_text("0483")
            (parent / "idProduct").write_text("a34c")
            for name in ("class/tty/ttyACM0", "class/sound/card1"):
                node = sys / name
                node.mkdir(parents=True)
                (node / "device").symlink_to(parent)
            devices = radio.inventory(dev, sys)
            self.assertEqual(devices["serial"][0]["usb"], devices["audio"][0]["usb"])
            self.assertTrue(devices["audio"][0]["capture"])
            self.assertTrue(devices["audio"][0]["playback"])
