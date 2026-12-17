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
#  Purpose:     Test restricted settings validation and rollback.
#
# =============================================================================

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from qft8_appliance.settings import preferences, proposed, public_settings, revision, transaction


class SettingsTests(unittest.TestCase):
    def test_preserves_hardware_and_validates(self):
        old = "DISPLAY_BACKEND=st7789\nDISPLAY_PROFILE=/etc/qft8-display/panel.json\nDISPLAY_INTERVAL=8\n"
        new = proposed(old, "radio", 15)
        self.assertIn("DISPLAY_BACKEND=st7789\n", new)
        self.assertIn("DISPLAY_PROFILE=/etc/qft8-display/panel.json\n", new)
        self.assertEqual(preferences(new), {"page": "radio", "interval": 15})
        for page, interval in (("radio; reboot", 8), ("auto", 2), ("auto", 61), ("auto", True)):
            with self.assertRaises(ValueError):
                proposed(old, page, interval)
        with self.assertRaises(ValueError):
            preferences("DISPLAY_PAGE=auto\nDISPLAY_PAGE=radio\n")

    def test_public_projection(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "env"
            self.assertEqual(public_settings(p)["state"], "not_configured")
            p.write_text("DISPLAY_PAGE=radio\nDISPLAY_INTERVAL=10\nPRIVATE_VALUE=secret\n")
            result = public_settings(p)
            self.assertEqual(result, {"state": "known", "page": "radio", "interval": 10,
                                      "revision": revision({"page": "radio", "interval": 10})})
            p.write_text("DISPLAY_INTERVAL=999\n")
            self.assertEqual(public_settings(p)["state"], "unavailable")

    def test_activation_failure_restores_previous(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, backup = Path(tmp) / "env", Path(tmp) / "previous"
            old, new = "DISPLAY_PAGE=auto\n", "DISPLAY_PAGE=radio\n"
            path.write_text(old)
            calls = []
            def restart():
                calls.append(path.read_text())
                if len(calls) == 1:
                    raise RuntimeError("fixture")
            with self.assertRaises(RuntimeError):
                transaction(path, backup, old, new, 0o644, restart)
            self.assertEqual(calls, [new, old])
            self.assertEqual(path.read_text(), old)
            self.assertEqual(backup.stat().st_mode & 0o777, 0o600)

    def test_successful_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, backup = Path(tmp) / "env", Path(tmp) / "previous"
            path.write_text("old")
            transaction(path, backup, "old", "new", 0o644, lambda: None)
            self.assertEqual(path.read_text(), "new")
            self.assertEqual(backup.read_text(), "old")
