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
#  Purpose:     Verify unauthenticated preference scope and request checks.
#
# =============================================================================

import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from qft8_appliance import browser_settings as bs, server

BASE = {"state": "known", "page": "auto", "interval": 8, "revision": "0123456789abcdef"}


class BrowserSettingsTests(unittest.TestCase):
    def test_persistence_restore_and_conflict(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.json"
            self.assertFalse(bs.current(path, BASE, False)["browser_write"])
            payload = {"action": "apply", "revision": BASE["revision"],
                       "page": "radio", "interval": 12}
            new = bs.change(payload, path, BASE, throttle=False)
            self.assertEqual(new["page"], "radio")
            self.assertEqual(bs.current(path, BASE, True), new)
            with self.assertRaises(bs.Conflict):
                bs.change(payload, path, BASE, throttle=False)
            restored = bs.change({"action": "restore", "revision": new["revision"]},
                                 path, BASE, throttle=False)
            self.assertEqual(restored["page"], "auto")
            self.assertEqual(restored["interval"], 8)
            for bad in ({**payload, "command": "reboot"}, {**payload, "interval": True},
                        {**payload, "page": "reboot"}, {"action": "shutdown"}):
                with self.assertRaises(ValueError):
                    bs.change(bad, path, BASE, throttle=False)

    def test_origin_checks(self):
        local, peer = ("192.168.1.2", 8080), ("192.168.1.3", 1234)
        self.assertTrue(server.allowed_origin("192.168.1.2:8080",
                                             "http://192.168.1.2:8080", local, peer))
        self.assertFalse(server.allowed_origin("example.com:8080",
                                              "http://example.com:8080", local, peer))
        self.assertFalse(server.allowed_origin("192.168.1.2:8080",
                                              "http://example.com", local, peer))
        self.assertFalse(server.allowed_origin("192.168.1.2:8080",
                                              "http://192.168.1.2:8080", local, ("8.8.8.8", 1234)))

    def test_http_write_scope(self):
        httpd = server.LimitedServer(("127.0.0.1", 0), server.Handler)
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        base = "http://127.0.0.1:" + str(httpd.server_address[1])
        data = json.dumps({"action": "apply", "revision": BASE["revision"],
                           "page": "auto", "interval": 12}).encode()
        def post(origin, path="/api/settings/display", body=data):
            return urllib.request.urlopen(urllib.request.Request(
                base + path, data=body, headers={"Origin": origin,
                                                "Content-Type": "application/json"}))
        try:
            with patch.object(bs, "enabled", return_value=True), patch.object(
                    bs, "change", return_value={**BASE, "interval": 12}) as change:
                with self.assertRaises(urllib.error.HTTPError) as error:
                    post("http://example.com")
                self.assertEqual(error.exception.code, 403)
                with self.assertRaises(urllib.error.HTTPError) as error:
                    post(base, "/api/reboot")
                self.assertEqual(error.exception.code, 501)
                with self.assertRaises(urllib.error.HTTPError) as error:
                    post(base, body=b"x" * 513)
                self.assertEqual(error.exception.code, 413)
                change.assert_not_called()
                with post(base) as response:
                    self.assertEqual(json.load(response)["interval"], 12)
                change.assert_called_once()
            with patch.object(server, "maintenance", return_value={"revision": "1234"}) as update:
                body = b'{"component":"os","action":"check"}'
                with self.assertRaises(urllib.error.HTTPError) as error:
                    post("http://example.com", "/api/updates", body)
                self.assertEqual(error.exception.code, 403)
                update.assert_not_called()
                with post(base, "/api/updates", body) as response:
                    self.assertEqual(json.load(response)["revision"], "1234")
                update.assert_called_once_with(json.loads(body))
            with patch.object(server, "station_control", return_value={"revision": "private-trial"}), \
                    patch.object(bs, "enabled", return_value=True), patch("builtins.print") as log:
                with post(base, "/api/control", b'{"action":"confirm-network"}') as response:
                    self.assertEqual(json.load(response)["revision"], "private-trial")
                log.assert_called_once_with("Request accepted:", "/api/control", flush=True)
            with patch.object(bs, "enabled", return_value=True), patch.object(server, "Path") as path:
                stream = path.return_value.open.return_value.__enter__.return_value
                stream.read.return_value = b"Public summary"
                with post(base, "/api/installation-log", b'{"download":true}') as response:
                    self.assertEqual(response.read(), b"Public summary")
                stream.read.assert_called_once_with(65536)
            with patch.object(bs, "enabled", return_value=False):
                with self.assertRaises(urllib.error.HTTPError) as error:
                    post(base)
                self.assertEqual(error.exception.code, 403)
        finally:
            httpd.shutdown()
            httpd.server_close()
            thread.join()
