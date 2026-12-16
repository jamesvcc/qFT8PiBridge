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
#  Purpose:     Exercise passive status and installation transaction helpers.
#
# =============================================================================

import importlib.util
import json
import threading
import urllib.error
import urllib.request
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from qft8_appliance import server, status

spec = importlib.util.spec_from_file_location("installer", ROOT / "scripts/install.py")
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


class ApplianceTests(unittest.TestCase):
    def test_installer_only_enables_confirmed_button_wiring(self):
        with tempfile.TemporaryDirectory() as folder:
            panel = Path(folder) / "display.env"
            panel.write_text("DISPLAY_BACKEND=st7789\n")
            with patch("builtins.input", return_value="no"):
                installer.configure_buttons(panel)
            self.assertFalse(panel.with_name("buttons.json").exists())
            with patch("builtins.input", return_value="yes") as prompt:
                installer.configure_buttons(panel)
                installer.configure_buttons(panel)
                prompt.assert_called_once()
            self.assertIn("DISPLAY_INPUT_PROFILE=", panel.read_text())
            self.assertIn("DISPLAY_BACKEND=st7789", panel.read_text())

    def test_system_instruments(self):
        with patch.object(status, "_previous_cpu", None), patch.object(Path, "read_text", side_effect=[
                "cpu 10 0 10 80 0 0 0 0", "cpu 30 0 15 155 0 0 0 0",
                "cpu 0 0 0 1 0 0 0 0"]):
            self.assertIsNone(status.cpu_usage())
            self.assertEqual(status.cpu_usage(), 25)
            self.assertIsNone(status.cpu_usage())
        row = "wlan0: 0000 52. -58. -256."
        for lines, expected in [(row, -58), (row+"\n"+row, None), ("", None), ("bad", None)]:
            with patch.object(Path, "read_text", return_value="header\nheader\n"+lines):
                self.assertEqual(status.wifi_level(), expected)

    def test_stale_snapshot_is_unavailable(self):
        with patch.object(server, "snapshot", (time.monotonic() - 20, {"secret": "old"})):
            self.assertEqual(server.current(), {"schema": 1, "availability": "unavailable"})
        with patch.object(server, "snapshot", (time.monotonic(), {"schema": 1})):
            self.assertEqual(server.current()["availability"], "current")

    def test_passive_evidence_is_not_radio_readiness(self):
        with patch.object(status, "command", return_value=None):
            snapshot = status.collect()
        self.assertEqual(snapshot["radio"]["cat"]["state"], "unsupported")
        self.assertIsNone(snapshot["audio"]["input"]["value"])
        self.assertIsNone(snapshot["network"]["value"])
        self.assertIsNone(snapshot["bridge"]["process"]["value"])
        self.assertIn("memory_available_mib", snapshot["system"])
        self.assertIn("temperature_c", snapshot["system"])

    def test_http_routes_and_read_only_boundary(self):
        httpd = server.LimitedServer(("127.0.0.1", 0), server.Handler)
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        base = "http://127.0.0.1:" + str(httpd.server_address[1])
        try:
            with patch.object(server, "snapshot", (time.monotonic(), {"schema": 1})):
                with urllib.request.urlopen(base + "/api/status") as response:
                    self.assertEqual(json.load(response)["availability"], "current")
                    self.assertEqual(response.headers["Referrer-Policy"], "no-referrer")
                    self.assertIn("base-uri 'none'", response.headers["Content-Security-Policy"])
                for path in ("/", "/manual", "/tokens.css", "/icon.svg", "/app.js"):
                    with urllib.request.urlopen(base + path) as response:
                        self.assertEqual(response.status, 200)
                for path in ("/api/power/discharge.csv", "/etc/passwd", "/api/action"):
                    with self.assertRaises(urllib.error.HTTPError) as error:
                        urllib.request.urlopen(base + path)
                    self.assertEqual(error.exception.code, 404)
                with self.assertRaises(urllib.error.HTTPError) as error:
                    urllib.request.urlopen(urllib.request.Request(
                        base + "/api/action", data=b"{}", method="POST"))
                self.assertEqual(error.exception.code, 501)
        finally:
            httpd.shutdown()
            httpd.server_close()
            thread.join()

    def test_upstream_permissions_for_fresh_and_cached_package(self):
        with tempfile.TemporaryDirectory() as tmp:
            upstream = Path(tmp)
            dest = upstream / "versions/3.47"
            dest.mkdir(parents=True)
            (dest / ".archive-sha256").write_text("a"*64)
            launcher = dest / "qFT8"
            launcher.write_text("fixture")
            launcher.chmod(0o750)
            data = dest / "data"
            data.write_text("fixture")
            data.chmod(0o600)
            (dest.parent / (".3.47-" + "a"*64 + ".tree")).write_text(installer.upstream_digest(dest))
            with patch.object(installer.urllib.request, "urlopen", side_effect=AssertionError("Unexpected network access")), patch.object(installer, "UPSTREAM", upstream), patch.object(
                installer.shutil, "chown"
            ) as chown, patch.object(installer, "run") as run, patch.object(
                installer, "latest_bridge", return_value=dict(version="3.47", sha256="a"*64)):
                installer.obtain_upstream()
                installer.obtain_upstream()
                self.assertEqual(launcher.stat().st_mode & 0o777, 0o750)
                self.assertEqual(data.stat().st_mode & 0o777, 0o640)
                chown.assert_any_call(launcher, user="root", group="qft8-bridge")
                run.assert_any_call("runuser", "-u", "qft8-bridge", "--",
                                    "test", "-x", str(launcher))
                self.assertEqual(run.call_count, 4)

    def test_staging_and_switch(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = Path(tmp)
            with patch.object(installer, "APP", app):
                first = installer.stage_release()
                self.assertEqual(first, installer.stage_release())
                self.assertTrue((first / "web/index.html").is_file())
                self.assertEqual((first / "VERSION").read_text(), (ROOT / "VERSION").read_text())
                installer.switch(app / "current", first)
                self.assertEqual((app / "current").resolve(), first)
                self.assertEqual((first / "web/index.html").stat().st_mode & 0o777, 0o644)

    def test_recovery_restores_previous_pointer(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            app, state = root / "app", root / "state"
            old, new = app / "releases/old", app / "releases/new"
            old.mkdir(parents=True)
            (old / "REVISION").write_text("fixture")
            new.mkdir()
            state.mkdir()
            installer.switch(app / "current", new)
            installer.atomic_text(state / "pending.json",
                                  '{"previous": "' + str(old) + '"}')
            with patch.object(installer, "APP", app), patch.object(installer, "STATE", state), patch.object(installer, "run"):
                with patch.object(installer, "console_ready", return_value=False), patch.object(installer.time, "sleep"):
                    with self.assertRaisesRegex(RuntimeError, "Retaining rollback"):
                        installer.recover_pending()
                self.assertTrue((state / "pending.json").exists())
                with patch.object(installer, "console_ready", side_effect=[False, True]), patch.object(installer.time, "sleep"):
                    installer.recover_pending()
            self.assertEqual((app / "current").resolve(), old)
            self.assertFalse((state / "pending.json").exists())


if __name__ == "__main__":
    unittest.main()
