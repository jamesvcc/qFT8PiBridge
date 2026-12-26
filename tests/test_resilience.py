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
#  Purpose:     Exercise station interlocks and interrupted recovery.
#
# =============================================================================

import http.client
import json
from pathlib import Path
import sys
import shutil
import subprocess
import tempfile
import threading
import unittest
from unittest.mock import patch, Mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import maintenance, recover_install as boot
from src.qft8_appliance import info, network, server, power, display


class Resilience(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_installer_and_isolated_worker_import_paths(self):
        # The installer imports maintenance for its digest before installing
        # the standalone worker. The installed service runs with python -I.
        local = "import sys; sys.path[:0]=['scripts','src']; import maintenance; maintenance.infrastructure(maintenance.host.ROOT)"
        subprocess.run([sys.executable, "-I", "-c", local], cwd=ROOT, check=True, timeout=10)
        for name in ("scripts/maintenance.py", "scripts/install.py",
                     "src/qft8_appliance/info.py", "src/qft8_appliance/bridge_transport.py"):
            shutil.copyfile(ROOT/name, self.root/Path(name).name)
        worker = """
import sys
sys.path.insert(0, str(__import__('pathlib').Path.cwd()))
import maintenance, info
info.snapshot = lambda **kwargs: None
try:
    maintenance.require_idle()
except maintenance.Refused:
    pass
else:
    raise AssertionError('Worker accepted missing status')
"""
        subprocess.run([sys.executable, "-I", "-c", worker], cwd=self.root, check=True, timeout=10)

    def test_interlock(self):
        for change, value, allowed in [
                ("radio.keyed", False, True), ("radio.keyed", 0, False),
                ("radio.keyed", True, False), ("bridge.listening", False, False),
                ("bridge.clients_connected", 1, False), ("bridge.clients_connected", False, False),
                ("activity.tx_armed", True, False), ("activity.tx_armed", 0, False),
                ("activity.state", "transmitting", False), ("activity.state", "unknown", False),
                ("health.state", "degraded", False), ("health.state", None, False)]:
            with self.subTest(change=change, value=value):
                doc = dict(app="qFT8", api_version=1, served_by="bridge",
                           bridge=dict(port=13498, role="server", clients_connected=0, listening=True),
                           radio=dict(keyed=False), activity=dict(tx_armed=None, state=None),
                           health=dict(state="ok"))
                part, key = change.split(".")
                doc[part][key] = value
                with patch.object(info, "fetch", side_effect=[doc, doc["health"]]):
                    self.assertIs(info.snapshot()["maintenance_idle"], allowed)

    def test_worker_rejects_missing_api_before_service_work(self):
        with patch.object(info, "snapshot", return_value=None), patch.object(maintenance, "restart") as run:
            with self.assertRaises(maintenance.Refused):
                maintenance.control(dict(action="control", command="restart", confirmed=True), Mock())
            run.assert_not_called()

    def test_disconnect_during_wifi_delay(self):
        config = self.root / "config"
        config.write_text('{"uuid":"ap","device":"wlan0"}')
        with patch.multiple(network, CONFIG=config, RUNTIME=self.root, TRIAL=self.root/"trial",
                            ACCEPT=self.root/"accept", MARKER=self.root/"marker",
                            active_uuid=Mock(return_value="home"), saved_networks=Mock(return_value={}),
                            expose_networks=Mock(), activate=Mock()), patch.object(network.time, "sleep"):
            network.wifi("hotspot", None, None, Mock(), Mock(side_effect=maintenance.Refused()))
            network.activate.assert_not_called()
            self.assertFalse(network.TRIAL.exists())

    def test_atomic_failure_keeps_file_and_cleans_up(self):
        path = self.root/"profile"
        for writer in (maintenance.host.atomic_text, network.write):
            path.write_text("original")
            with patch("os.fsync", side_effect=OSError("full")), self.assertRaises(OSError):
                writer(path, "replacement", 0o600)
            self.assertEqual(path.read_text(), "original")
            self.assertEqual(list(self.root.iterdir()), [path])

    def test_combined_rollback_prevalidation_and_retry(self):
        app, bridge = self.root/"app", self.root/"bridge"
        previous, older = app/"releases/old", bridge/"versions/old"
        previous.mkdir(parents=True)
        (previous/"REVISION").write_text("fixture")
        (bridge/"versions").mkdir(parents=True)
        (app/"current").symlink_to("new")
        marker = self.root/"pending.json"
        marker.write_text(json.dumps(dict(previous=str(previous), bridge_previous=str(older))))
        outside = self.root/"outside"
        outside.mkdir()
        (outside/"qFT8").touch()
        older.symlink_to(outside)
        with patch.multiple(boot, STATE=self.root, APP=app, UPSTREAM=bridge):
            with self.assertRaises(RuntimeError):
                boot.recover()
            self.assertEqual((app/"current").readlink(), Path("new"))
            older.unlink()
            outside.rename(older)
            with patch.object(boot, "sync", side_effect=[None, OSError("power loss")]):
                with self.assertRaises(OSError):
                    boot.recover()
            self.assertTrue(marker.exists())
            boot.recover()
            self.assertEqual((app/"current").resolve(), previous)
            self.assertEqual((bridge/"current").resolve(), older)
            self.assertFalse(marker.exists())

    def test_invalid_clocks_and_measurements(self):
        path = self.root/"sample"
        for stamp in (True, 14, -20, float("nan")):
            with patch.object(server, "snapshot", (stamp, {})), patch.object(server.time, "monotonic", return_value=13):
                self.assertEqual(server.current()["availability"], "unavailable")
            path.write_text(json.dumps(dict(monotonic=stamp, state="known", value={}, status=dict(schema=1))))
            self.assertEqual(display.read_snapshot(path, 13)["availability"], "unavailable")
            self.assertEqual(power.power_status(path, path, 13)["state"], "unavailable")
        path.write_text('{"monotonic":12,"state":"known","value":{"battery_percent":NaN}}')
        self.assertEqual(power.power_status(path, path, 13)["state"], "unavailable")

    def test_http_boundary(self):
        with server.LimitedServer(("127.0.0.1", 0), server.Handler) as httpd:
            thread = threading.Thread(target=httpd.serve_forever)
            thread.start()
            host = "127.0.0.1:" + str(httpd.server_port)
            try:
                for name, body, extra, expected in [
                        ("foreign.invalid", None, [], 403), (host, None, [("Host",host)], 403),
                        (host, b'{"a":1,"a":2}', [], 400), (host, b'{"value":NaN}', [], 400),
                        (host, b'{}', [("Content-Type","application/json")], 415),
                        (host, b'{}', [("Transfer-Encoding","")], 415)]:
                    client = http.client.HTTPConnection(host, timeout=3)
                    try:
                        client.putrequest("POST" if body else "GET", "/api/updates" if body else "/api/status", skip_host=True)
                        client.putheader("Host", name)
                        for key, value in extra:
                            client.putheader(key, value)
                        if body:
                            client.putheader("Content-Length", str(len(body)))
                            client.putheader("Content-Type", "application/json")
                            client.putheader("Origin", "http://" + host)
                        client.endheaders(body)
                        self.assertEqual(client.getresponse().status, expected)
                    finally:
                        client.close()
            finally:
                httpd.shutdown()
                thread.join()
