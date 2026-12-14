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
#  Purpose:     Manage confirmed appliance maintenance requests.
#
# =============================================================================

import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import maintenance as updates
from scripts import recover_install as recovery


class UpdateTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for context in (patch.object(updates, "STATUS", self.root / "jobs"),
                        patch.object(updates.host, "STATE", self.root),
                        patch.object(updates.host, "APP", self.root / "app"),
                        patch.object(updates.host, "UPSTREAM", self.root / "bridge")):
            context.start()
            self.addCleanup(context.stop)

    def test_fixed_actions_and_confirmation(self):
        request = dict(action="install", component="os", confirmed=True, revision="checked")
        jobs = dict(os=dict(state="ready", revision="checked", checked=50))
        updates.validate(request, jobs, 100)
        for extra in [dict(confirmed=False), dict(confirmed=1), dict(revision="stale"),
                      dict(url="file"), dict(command="reboot"), dict(component="other")]:
            with self.assertRaises(updates.Refused):
                updates.validate({**request, **extra}, jobs, 100)
        with self.assertRaises(updates.Refused):
            updates.validate(request, jobs, 1000)
        with self.assertRaises(updates.Refused):
            updates.validate(dict(action="check", component="bridge", version="other"), {}, 0)

    def test_request_consumed_even_on_failure(self):
        check = dict(component="os", action="check")
        with patch.object(updates, "candidate", return_value=("sha", "2 packages", True)):
            updates.process(check, lambda result: None)
        job = updates.read_status()["os"]
        request = dict(component="os", action="install", revision=job["revision"], confirmed=True)
        with patch.object(updates, "install", side_effect=updates.Refused("Busy")):
            updates.process(request, lambda result: None)
        self.assertEqual(updates.read_status()["os"]["state"], "failed")
        with self.assertRaises(updates.Refused):
            updates.process(request, lambda result: None)

    def test_clients_and_missing_listener_block_install(self):
        for sockets in ("", "ESTAB 0 0", "LISTEN 0 0\nSYN-RECV 0 0"):
            with patch.object(updates, "command", return_value=sockets), self.assertRaises(updates.Refused):
                updates.require_idle()

    def test_closing_bridge_socket_with_fresh_listener(self):
        from src.qft8_appliance import bridge

        listener = "LISTEN 0 50 *:13498 *:* ino:100"
        peer = "0 119 [::ffff:192.0.2.1]:13498 [::ffff:192.0.2.2]:59236"
        orphan = f"FIN-WAIT-1 {peer} timer:(on,3sec,2) ino:0 sk:701"
        for row, allowed in [
                (orphan, True), (f"FIN-WAIT-2 {peer} ino:0", True),
                (f"FIN-WAIT-1 {peer} ino:902", False), (f"FIN-WAIT-1 {peer}", False),
                (f"ESTAB {peer} ino:0", False), (f"SYN-RECV {peer} ino:0", False),
                (f"CLOSE-WAIT {peer} ino:0", False), (f"OTHER {peer} ino:0", False),
                (orphan + f"\nESTAB {peer} ino:903", False)]:
            with self.subTest(row=row):
                raw = listener + "\n" + row
                self.assertEqual(bridge.observe(lambda *args: raw)["idle"], allowed)
                with patch.object(updates, "command", return_value=raw) as probe, \
                        patch.object(updates.host, "bridge_listener", return_value=True), \
                        patch.object(updates.host, "console_ready", return_value=True):
                    if allowed:
                        updates.require_idle()
                    else:
                        with self.assertRaises(updates.Refused):
                            updates.require_idle()
                    probe.assert_called_once_with("ss", "-H", "-Otane", "sport = :13498")
        self.assertFalse(bridge.observe(lambda *args: orphan)["idle"])
        with patch.object(updates, "command", return_value=listener + "\n" + orphan), \
                patch.object(updates.host, "bridge_listener", return_value=False), self.assertRaises(updates.Refused):
            updates.require_idle()

    def test_os_plan_must_match(self):
        with patch.object(updates, "command", return_value="Inst package [1] (2)"):
            digest, count = updates.apt_plan()
        self.assertEqual(count, 1)
        with patch.object(updates, "command", return_value="Remv package"), self.assertRaises(updates.Refused):
            updates.apt_plan()
        with patch.object(updates.host, "preflight"), patch.object(updates, "require_idle"), \
                patch.object(updates, "command", return_value="Inst package [1] (3)"), \
                patch.object(updates.host, "run") as run, self.assertRaises(updates.Refused):
            updates.install("os", {"target":digest})
        run.assert_not_called()

    def test_application_changed_after_review(self):
        updates.host.APP.mkdir()
        with patch.object(updates, "command", side_effect=["", "a"*40]), \
                patch.object(updates.host, "stage_release") as stage, self.assertRaises(updates.Refused):
            updates.stage_app("b"*40)
        stage.assert_not_called()

    def test_rollback_and_commit(self):
        for bridge in (True, False):
            root = updates.host.UPSTREAM if bridge else updates.host.APP
            previous = root / ("versions" if bridge else "releases") / "old"
            target = previous.with_name("new")
            previous.mkdir(parents=True)
            target.mkdir()
            link = root / "current"
            link.symlink_to(previous)
            with patch.object(updates, "require_idle"), patch.object(
                    updates, "restart", side_effect=[RuntimeError(), None, None]):
                with self.assertRaisesRegex(updates.Refused, "restored"):
                    updates.activate(bridge, target)
                self.assertEqual(link.resolve(), previous)
                updates.activate(bridge, target)
                self.assertEqual(link.resolve(), target)
            self.assertFalse(list(self.root.glob("*pending.json")))

    def test_qft8_digest_and_version(self):
        with patch.object(updates.host, "APP", self.root):
            (self.root / "current").symlink_to(ROOT)
            item = updates.catalogue()
            self.assertRegex(item["sha256"], "^[0-9a-f]{64}$")
            upstream = updates.host.UPSTREAM
            old = upstream / "versions" / "3.46"
            old.mkdir(parents=True)
            (upstream / "current").symlink_to(old)
            self.assertTrue(updates.candidate("bridge")[2])
            with patch.object(updates.host.urllib.request, "urlopen") as download:
                download.return_value.__enter__.return_value.read.side_effect = [b"wrong", b""]
                with self.assertRaisesRegex(RuntimeError, "SHA-256"):
                    updates.host.stage_upstream(item["version"], item["sha256"])
            self.assertEqual((upstream / "current").resolve(), old)

    def test_boot_recovery_rejects_invalid_location(self):
        with patch.object(recovery, "STATE", self.root):
            (self.root / "bridge-pending.json").write_text(json.dumps({"previous":str(self.root)}))
            with self.assertRaises(RuntimeError):
                recovery.recover()
