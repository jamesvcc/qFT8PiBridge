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
#  Purpose:     Verify boot recovery independently of physical services.
#
# =============================================================================

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("recover_install", ROOT / "scripts/recover_install.py")
recovery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recovery)


class BootRecoveryTests(unittest.TestCase):
    def test_boot_preserves_existing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            old = root / "releases/old"
            old.mkdir(parents=True)
            (old / "REVISION").write_text("fixture")
            (root / "current").write_text("local data")
            pending = root / "pending.json"
            pending.write_text(json.dumps({"previous": str(old)}))
            with patch.multiple(recovery, APP=root, STATE=root):
                with self.assertRaisesRegex(RuntimeError, "software link"):
                    recovery.recover()
            self.assertEqual((root / "current").read_text(), "local data")
            self.assertTrue(pending.exists())

    def test_previous_release_selected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            app, state = root / "app", root / "state"
            old, new = app / "releases/old", app / "releases/new"
            old.mkdir(parents=True)
            (old / "REVISION").write_text("fixture")
            new.mkdir()
            state.mkdir()
            (app / "current").symlink_to(new)
            (state / "pending.json").write_text(json.dumps({"previous": str(old)}))
            with patch.object(recovery, "APP", app), patch.object(recovery, "STATE", state):
                recovery.recover()
            self.assertEqual((app / "current").resolve(), old)
            self.assertFalse((state / "pending.json").exists())

    def test_interrupted_first_install_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            pending = state / "pending.json"
            pending.write_text('{"previous": null}')
            with patch.object(recovery, "STATE", state):
                with self.assertRaises(RuntimeError):
                    recovery.recover()
            self.assertTrue(pending.exists())
