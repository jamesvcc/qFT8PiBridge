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
#  Purpose:     Verify bridge evidence, staging and local rollback.
#
# =============================================================================

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from qft8_appliance import bridge, bridge_settings

ENV = 'BRIDGE_NAME="Field station"\nTX_VOLUME=100\nXDG_RUNTIME_DIR=/run/user/999\nPULSE_SERVER=unix:/run/user/999/pulse/native\n'


class BridgeTests(unittest.TestCase):
    def test_transport_evidence(self):
        self.assertEqual(bridge.observe(lambda *a: None)["connections"], None)
        self.assertEqual(bridge.observe(lambda *a: "")["connections"], 0)
        self.assertFalse(bridge.observe(lambda *a: "")["listener"])
        self.assertIsNone(bridge.observe(lambda *a: None)["idle"])
        self.assertFalse(bridge.observe(lambda *a: "")["idle"])

    def test_update_socket_lifecycle(self):
        listener = "LISTEN 0 50 *:13498 *:*"
        mapped = "ESTAB 0 0 [::ffff:192.0.2.1]:13498 [::ffff:192.0.2.2]:59220"
        other = "ESTAB 0 0 [2001:db8::1]:13498 [2001:db8::2]:55001"

        def snapshot(*rows):
            return bridge.observe(lambda *args: "\n".join((listener, *rows)))

        self.assertTrue(snapshot()["idle"])
        self.assertEqual(snapshot(mapped)["peers"], ["192.0.2.2"])
        self.assertEqual(snapshot(mapped, mapped, other)["connections"], 3)
        self.assertEqual(snapshot(mapped, mapped, other)["peers"], ["192.0.2.2", "2001:db8::2"])
        self.assertEqual(bridge.peer_address("192.0.2.12:56000"), "192.0.2.12")
        self.assertFalse(snapshot(mapped)["idle"])
        self.assertFalse(snapshot("ESTAB 0 0 unknown unknown")["idle"])
        self.assertFalse(snapshot("SYN-RECV 0 0")["idle"])
        self.assertFalse(snapshot("CLOSE-WAIT 0 0")["idle"])
        ended = snapshot(mapped.replace("ESTAB", "TIME-WAIT"))
        self.assertTrue(ended["idle"])
        self.assertEqual(ended["connections"], 0)
        self.assertEqual(ended["peers"], [])

    def test_environment_validation(self):
        self.assertEqual(bridge.parse_env(ENV), {"name": "Field station", "tx_volume": 100})
        new = bridge.proposed(ENV, "Office", 40)
        self.assertEqual(bridge.parse_env(new)["tx_volume"], 40)
        self.assertIn("PULSE_SERVER=unix:/run/user/999/pulse/native", new)
        for name, volume in (("bad; reboot", 100), ("name", True), ("name", 101)):
            with self.assertRaises(ValueError):
                bridge.proposed(ENV, name, volume)
        with self.assertRaises(ValueError):
            bridge.parse_env(ENV + "LD_PRELOAD=bad\n")

    def test_transport_guard(self):
        with patch.object(bridge, "owned_listener", return_value=False):
            self.assertFalse(bridge.idle_transport())
        with patch.object(bridge, "owned_listener", return_value=True), patch.object(
                bridge.info, "snapshot", return_value={"maintenance_idle": True}), patch.object(
                bridge, "run_output", return_value="LISTEN fixture\nESTAB fixture"):
            self.assertFalse(bridge.idle_transport())
        with patch.object(bridge, "owned_listener", return_value=True), patch.object(
                bridge, "run_output", return_value="LISTEN fixture"):
            with patch.object(bridge.info, "snapshot", return_value={"maintenance_idle": True}):
                self.assertTrue(bridge.idle_transport())

    def test_rollback(self):
        with tempfile.TemporaryDirectory() as tmp:
            env, backup = Path(tmp) / "env", Path(tmp) / "backup"
            env.write_text(ENV)
            new = bridge.proposed(ENV, "Office", 40)
            seen = []
            def restart():
                seen.append(env.read_text())
                if len(seen) == 1:
                    raise RuntimeError("fixture")
            with self.assertRaises(RuntimeError):
                bridge.activate(ENV, new, env, backup, restart)
            self.assertEqual(seen, [new, ENV])
            self.assertEqual(env.read_text(), ENV)

    def test_confirmed_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = Path(tmp) / "bridge.env"
            env.write_text(ENV)
            original = bridge.activate
            with patch.multiple(bridge, ENV=env, STATE=Path(tmp)), patch.object(
                    bridge, "secure_path"), patch.object(bridge, "activate") as activate:
                def save(old, new, path, backup):
                    original(old, new, path, backup, lambda: None)
                activate.side_effect = save
                read = bridge_settings.profile({"action": "read"}, None)
                request = dict(action="apply", revision=read["revision"], name="Office", tx_volume=40)
                for extra in ({}, {"confirmed": 1}, {"confirmed": True, "other": 0},
                              {"confirmed": True, "tx_volume": 101}):
                    with self.assertRaises(ValueError):
                        bridge_settings.profile({**request, **extra}, None)
                request["confirmed"] = True
                for marker in ("pending.json", "bridge-pending.json"):
                    pending = Path(tmp) / marker
                    pending.touch()
                    self.assertEqual(bridge_settings.profile({"action": "read"}, None), read)
                    with self.assertRaisesRegex(ValueError, "Interrupted installation"):
                        bridge_settings.profile(request, self.fail)
                    with self.assertRaisesRegex(ValueError, "Interrupted installation"):
                        bridge_settings.profile(dict(action="restore", confirmed=True,
                                                     revision=read["revision"]), self.fail)
                    activate.assert_not_called()
                    pending.unlink()
                def busy():
                    raise RuntimeError("Busy")
                with self.assertRaises(RuntimeError):
                    bridge_settings.profile(request, busy)
                activate.assert_not_called()
                result = bridge_settings.profile(request, lambda: None)
                self.assertEqual(bridge.parse_env(env.read_text())["tx_volume"], 40)
                with self.assertRaises(ValueError):
                    bridge_settings.profile(request, lambda: None)
                backup = Path(tmp) / "bridge-settings.previous"
                backup.write_text(ENV.replace("100", "45"))
                with self.assertRaisesRegex(ValueError, "Settings changed"):
                    bridge_settings.profile(dict(action="restore", revision=result["revision"],
                                                 confirmed=True), self.fail)
                backup.write_text(ENV)
                bridge_settings.profile(dict(action="restore", revision=result["revision"],
                                             confirmed=True), lambda: None)
                self.assertEqual(bridge.parse_env(env.read_text()), bridge.parse_env(ENV))
