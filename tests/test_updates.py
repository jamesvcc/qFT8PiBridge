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
import io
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
    def test_private_password_action(self):
        from src.qft8_appliance import bridge_settings as module
        read = {"revision":"rev"}
        request = dict(action="show-password", revision="rev", confirmed=True, risk=True)
        with patch.object(module, "profile", return_value=read), patch.object(
                module.bridge, "secure_path"), patch.object(module.bridge, "require_settled_installation"), \
                patch.object(updates.host, "ETC", self.root), patch.object(updates, "bridge_password") as rotate:
            (self.root/"bridge-password.env").write_text('QFT8_BRIDGE_PASSWORD="Example.1234"\n')
            for change in ({"risk":False},{"confirmed":1},{"revision":"old"},{"unexpected":True}):
                with self.assertRaises(updates.Refused):
                    updates.credential_action(dict(request, **change), module)
            self.assertEqual(updates.credential_action(request, module), {"secret":"Example.1234"})
            rotated = updates.credential_action(dict(request, action="new-password"), module)
            rotate.assert_called_once()
            self.assertNotIn(rotate.call_args.args[0], str(rotated))

    def test_migrate_only_managed_launcher(self):
        h = updates.host
        directory = self.root / "qft8-bridge.service.d"
        directory.mkdir()
        managed = directory/"50-local-info.conf"
        with patch.multiple(h, LOCAL_LIB=self.root, UNITS=self.root):
            managed.write_text("[Service]\nExecStart=/custom\n")
            with self.assertRaises(RuntimeError):
                h.configure_launcher(ROOT)
            self.assertIn("/custom", managed.read_text())
            managed.write_text("[Service]\nExecStart=\nExecStart=/opt/qft8/current/qFT8 --bridge "
                               "--name ${BRIDGE_NAME} --tx-volume ${TX_VOLUME} --info-port 13502 --info-access device\n")
            h.configure_launcher(ROOT)
            h.configure_launcher(ROOT)
            self.assertIn("ExecStartPre=+", managed.read_text())
            self.assertIn("ExecStartPost=+", managed.read_text())
            self.assertEqual((self.root/"qft8-bridge-options.py").read_bytes(),
                             (ROOT/"src/qft8_appliance/bridge_options.py").read_bytes())

    def test_devices_isolated_and_restarted_on_failure(self):
        from src.qft8_appliance import bridge_settings as module
        import pwd
        import subprocess
        with patch.object(module, "available", return_value=True), patch.object(
                module, "profile", return_value={"options":module.opts.DEFAULTS, "revision":"r"}), \
                patch.object(module.bridge, "require_settled_installation"), \
                patch.object(updates, "quiesce") as stop, patch.object(updates, "resume") as restart, \
                patch.object(pwd,"getpwnam"), patch.object(updates.os,"chown"), \
                patch.object(subprocess,"run",side_effect=OSError) as run:
            req = dict(action="devices", revision="r", confirmed=True)
            with self.assertRaises(updates.Refused):
                updates.inspect_bridge(dict(req, revision="stale"), module)
            stop.assert_not_called()
            with self.assertRaises(OSError):
                updates.inspect_bridge(req, module)
            stop.assert_called_once_with(commissioning=True)
            restart.assert_called_once()
            self.assertIn("--list-devices", run.call_args.args[0])

    def test_commissioning_stops_before_write_and_verifies_rollback(self):
        events = []
        def command(*args):
            events.append(args[1])
        def save(path, value, mode):
            self.assertEqual(mode, 0o600)
            events.append((path, value))
        with patch.object(updates, "require_idle") as idle, patch.object(
                updates, "command", command), patch.object(updates, "stopped", return_value=True), patch.object(
                updates.host, "verify", side_effect=[RuntimeError(), None]), patch.object(
                updates, "record_result") as record:
            with self.assertRaisesRegex(updates.Refused, "Previous settings restored"):
                updates.apply_profile("old", "new", "env", "backup", save)
            idle.assert_called_once_with()
            self.assertEqual(events, ["stop", ("backup", "old"), ("env", "new"), "start",
                                      ("env", "old"), "start"])
            record.assert_called_once_with("control", "bridge settings", "failed")

    def test_commissioning_refusal_leaves_live_configuration_untouched(self):
        with patch.object(updates, "require_idle", side_effect=updates.Refused("TX")), patch.object(
                updates, "command") as command, patch.object(updates, "record_result"):
            writes = []
            with self.assertRaisesRegex(updates.Refused, "TX"):
                updates.apply_profile("old", "new", "env", "backup", lambda *args: writes.append(args))
            command.assert_not_called()
            self.assertEqual(writes, [])

    def test_service_upgrade_preserves_edits_and_restores_exact_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            old, target, unit = root/"old", root/"new", root/"test.service"
            for directory in (old, target):
                directory.mkdir()
                (directory/unit.name).write_text(directory.name)
            (root/"infrastructure.sha256").write_text("before")
            with patch.object(updates.host, "STATE", root), patch.object(recovery, "STATE", root), \
                    patch.object(recovery, "service_files", return_value={unit:unit.name}), \
                    patch.object(updates.host, "run"), patch.object(recovery.subprocess, "run"):
                unit.write_text("custom")
                with self.assertRaises(updates.Refused):
                    updates.service_plan(old, target)
                unit.write_text("old")
                changes = updates.service_plan(old, target)
                updates.apply_services(changes)
                self.assertEqual(unit.read_text(), "new")
                recovery.restore_services({"services":{str(k):v[0] for k,v in changes.items()}})
                self.assertEqual(unit.read_text(), "old")
                self.assertEqual((root/"infrastructure.sha256").read_text(), "before")
                with self.assertRaises(RuntimeError):
                    recovery.restore_services({"services":{str(root/"outside"):"bad"}})

    def test_interrupted_switch_offers_recovery_and_checks_idle(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(updates.host, "STATE", Path(folder)), \
                patch.object(updates, "require_idle") as idle, patch.object(updates.host, "recover_pending") as restore:
            (Path(folder)/"pending.json").write_text(json.dumps({"previous":"saved"}))
            with self.assertRaisesRegex(updates.Refused, "^Interrupted installation"):
                updates.process(dict(component="appliance", action="check"), self.fail)
            replies = []
            updates.process(dict(component="appliance", action="recover", confirmed=True), replies.append)
            idle.assert_called_once()
            restore.assert_called_once()
            self.assertIn("revision", replies[0])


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

    def test_recovery_timing_validation_and_stale_write(self):
        net = updates.hotspot_module()
        with patch.object(net, "TIMING", self.root/"timing"):
            payload = dict(action="control", command="timing", confirmed=True,
                           previous=[30,300], values=[120,0])
            replies = []
            updates.control(payload, replies.append)
            self.assertEqual(net.timing(), [120,0])
            self.assertTrue(replies)
            with self.assertRaises(updates.Refused):
                updates.control(payload, replies.append)
            for invalid in ([0,0], [60,False], ["60",600], [300,20]):
                with self.assertRaises(updates.Refused):
                    updates.control(dict(payload, previous=[120,0], values=invalid), replies.append)

    def test_install_history_and_stages(self):
        with patch.object(updates, "LAST", self.root/"last"):
            for i in range(12):
                updates.record_result("bridge", str(i), "installed")
            history = json.loads((self.root/"qft8-update-history").read_text())
            self.assertEqual(len(history), 10)
            self.assertEqual(history[0]["label"], "11")
        stages = []
        with patch.object(updates.host, "preflight"), patch.object(updates, "require_idle"), \
                patch.object(updates, "appliance_candidate", return_value=("a"*40, "v7", True)), \
                patch.object(updates, "stage_app"), patch.object(updates, "activate"):
            updates.install("appliance", dict(target="a"*40, label="v7"), stages.append)
        self.assertEqual(stages, ["Checking station","Verifying offer","Downloading and staging",
                                  "Activating and checking services"])

    def test_button_request_is_local_and_requires_idle(self):
        from src.qft8_appliance import server
        packet = {"action":"button-network"}
        with self.assertRaises(ValueError):
            server.station_control(packet)
        with patch.object(updates, "require_idle", side_effect=updates.Refused("Busy")), \
                patch.object(updates, "hotspot_module") as module:
            with self.assertRaises(updates.Refused):
                updates.process(packet, lambda result: None)
            module.assert_not_called()

    def test_password_changes_are_scoped_and_write_only(self):
        from src.qft8_appliance import network, server
        request = dict(action="password", target="hotspot", password="Example.2026")
        replies = []
        with patch.object(network, "rotate_password") as change:
            for altered in [dict(target="os"), dict(password="weak"), dict(password="bad\nentry"),
                            dict(password="x"*64), dict(component="os")]:
                with self.assertRaises(updates.Refused):
                    updates.process({**request, **altered}, replies.append)
            change.assert_not_called()
            updates.process(request, replies.append)
            change.assert_called_once_with(request["password"])
        self.assertEqual(list(replies[0]), ["revision"])
        self.assertNotIn(request["password"], str(replies))
        with self.assertRaises(ValueError):
            server.maintenance(dict(request, component="bridge"))
        with self.assertRaises(ValueError):
            server.password(request)
        with patch.object(network, "rotate_password", side_effect=RuntimeError(request["password"])):
            with self.assertRaises(updates.Refused) as error:
                updates.process(request, replies.append)
            self.assertNotIn(request["password"], str(error.exception))

    def test_private_bridge_override_and_rollback(self):
        host = updates.host
        folder = host.UPSTREAM / "versions" / "3.47"
        folder.mkdir(parents=True)
        (host.UPSTREAM / "current").symlink_to(folder)
        with patch.object(host, "ETC", self.root), patch.object(host, "UNITS", self.root), \
                patch.object(updates, "require_idle") as idle, patch.object(host, "run") as run, \
                patch.object(host, "verify") as verify:
            env = self.root / "bridge-password.env"
            idle.side_effect = updates.Refused("Busy")
            with self.assertRaises(updates.Refused):
                updates.bridge_password("Test-pass1")
            self.assertFalse(env.exists())
            idle.side_effect = None
            verify.side_effect = [RuntimeError(), None]
            with self.assertRaisesRegex(updates.Refused, "restored"):
                updates.bridge_password("Test-pass1")
            self.assertFalse(env.exists())
            verify.side_effect = None
            updates.process(dict(action="password", target="bridge", password="Test-pass1"), lambda _: None)
            self.assertEqual(env.stat().st_mode & 0o777, 0o600)
            self.assertEqual(env.read_text(), 'QFT8_BRIDGE_PASSWORD="Test-pass1"\n')
            self.assertNotIn("Test-pass1", str(run.call_args_list))
            verify.side_effect = [RuntimeError(), None]
            with self.assertRaisesRegex(updates.Refused, "restored"):
                updates.bridge_password("Test-pass2")
            self.assertIn("Test-pass1", env.read_text())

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

    def test_confirmed_job_reaches_verified_state_without_browser(self):
        check = dict(action="check", component="os")
        with patch.object(updates, "candidate", return_value=("sha", "2 packages", True)):
            updates.process(check, lambda _: None)
        revision = updates.read_status()["os"]["revision"]
        request = dict(check, action="install", confirmed=True, revision=revision)
        with patch.object(updates, "LAST", self.root / "last"), patch.object(
                updates.host, "preflight"), patch.object(updates, "require_idle"), patch.object(
                updates, "apt_plan", return_value=("sha", 2)), patch.object(
                updates, "command", side_effect=["", "inactive", "0", "", ""]), patch.object(
                updates.host, "run"), patch.object(updates.host, "verify") as verify:
            updates.process(request, lambda _: None)
            verify.assert_called_once()
            job = updates.read_status()["os"]
            self.assertEqual((job["state"], job["phase"]), ("installed", "completed"))

    def test_lifecycle_rejects_early_completion_and_handles_recovery(self):
        stages = []
        cycle = updates.Lifecycle(stages.append)
        with self.assertRaises(updates.Refused):
            cycle.move("completed")
        for stage in ("quiescing", "stopping", "maintaining", "recovering", "restarting",
                      "verifying", "failed"):
            cycle.move(stage)
        self.assertEqual(stages[-1], "failed")

    def test_staging_runtime_requires_verified_stop(self):
        root = updates.host.UPSTREAM
        old = root / "versions" / "3.48"
        old.mkdir(parents=True)
        (root / "current").symlink_to(old)
        target = old.with_name("3.50-bridge")
        package = dict(version="3.50", variant="bridge", sha256="a"*64)
        with patch.object(updates, "quiesce", side_effect=updates.Refused("Unsafe")), patch.object(
                updates.host, "stage_upstream") as stage, self.assertRaisesRegex(updates.Refused, "Unsafe"):
            updates.activate(True, target, package=package)
        stage.assert_not_called()

    def test_recovery_checks_station_even_with_broken_console(self):
        with patch.object(updates.host, "console_ready", return_value=False), patch.object(
                updates.host, "bridge_listener", return_value=True), patch.object(
                updates, "command", return_value="LISTEN 0 50 *:13498 *:* ino:100"), patch.object(
                updates.info, "snapshot", return_value={"maintenance_idle": True}) as snapshot:
            with self.assertRaises(updates.Refused):
                updates.require_idle(interrupt=True)
            updates.require_idle(interrupt=True, recovery=True)
            snapshot.return_value = dict(maintenance_idle=False, keyed=True)
            with self.assertRaises(updates.Refused):
                updates.require_idle(interrupt=True, recovery=True)

    def test_connected_interrupt_has_two_consistent_samples(self):
        rx = dict(maintenance_safe=True, maintenance_idle=False, clients=1)
        peer = "ESTAB 0 0 192.0.2.1:13498 192.0.2.2:43001 ino:456"
        sockets = "LISTEN 0 50 *:13498 *:* ino:123\n" + peer
        with patch.object(updates.info, "snapshot", return_value=rx), patch.object(
                updates.host, "bridge_listener", return_value=True), patch.object(
                updates.host, "console_ready", return_value=True), patch.object(
                updates, "command", return_value=sockets) as probe:
            with self.assertRaises(updates.Refused):
                updates.require_idle()
            updates.require_idle(interrupt=True)
            for later in (sockets.replace("43001", "43999"), sockets + "\n" + peer,
                          sockets + "\nSYN-RECV 0 0", ""):
                probe.side_effect = [sockets, later]
                with self.assertRaises(updates.Refused):
                    updates.quiesce()

    def test_stop_verified_before_restart(self):
        request = dict(action="control", command="restart", confirmed=True)
        with patch.object(updates, "require_idle") as check, patch.object(
                updates, "command", side_effect=["", "inactive", "0", "", ""]) as run, patch.object(
                updates.host, "verify") as verify:
            updates.control(request, lambda _: None)
            self.assertEqual(run.call_args_list[0].args, ("systemctl", "stop", updates.BRIDGE_UNIT))
            self.assertEqual(run.call_args_list[-1].args, ("systemctl", "start", updates.BRIDGE_UNIT))
            check.assert_called_once_with(interrupt=True)
            verify.assert_called_once()
            for responses in (["", "active"], ["", "inactive", "123"], ["", "inactive", "0", "LISTEN"]):
                run.side_effect = responses
                with self.assertRaisesRegex(updates.Refused, "still active"):
                    updates.control(request, lambda _: None)
            verify.assert_called_once()

    def test_power_handoff_and_failure(self):
        for action in ("shutdown", "reboot"):
            request = dict(action="control", command=action, confirmed=True)
            with patch.object(updates, "quiesce") as stop, patch.object(
                    updates, "command") as run, patch.object(updates, "resume") as restore:
                with self.assertRaises(updates.Refused):
                    updates.control(dict(request, confirmed=False), self.fail)
                stop.assert_not_called()
                updates.control(request, lambda _: None)
                stop.assert_called_once()
                restore.assert_not_called()
                run.side_effect = OSError()
                with self.assertRaises(OSError):
                    updates.control(request, self.fail)
                restore.assert_called_once()

    def test_failed_packages_restore_bridge(self):
        with patch.object(updates.host, "preflight"), patch.object(updates, "require_idle"), patch.object(
                updates, "apt_plan", return_value=("reviewed", 1)), patch.object(
                updates, "quiesce") as stop, patch.object(updates.host, "run", side_effect=OSError()), patch.object(
                updates, "resume") as restore:
            with self.assertRaises(OSError):
                updates.install("os", {"target": "reviewed"})
            stop.assert_called_once()
            restore.assert_called_once()

    def test_clients_and_missing_listener_block_install(self):
        for sockets in ("", "ESTAB 0 0", "LISTEN 0 0\nSYN-RECV 0 0"):
            with patch.object(updates.info, "snapshot", return_value={"maintenance_idle": True}), patch.object(updates.host, "bridge_listener", return_value=True), patch.object(updates, "command", return_value=sockets), self.assertRaises(updates.Refused):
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
                with patch.object(updates.info, "snapshot", return_value={"maintenance_idle": True}), patch.object(updates, "command", return_value=raw) as probe, \
                        patch.object(updates.host, "bridge_listener", return_value=True), \
                        patch.object(updates.host, "console_ready", return_value=True):
                    if allowed:
                        updates.require_idle()
                    else:
                        with self.assertRaises(updates.Refused):
                            updates.require_idle()
                    self.assertEqual(probe.call_count, 2 if allowed else 1)
                    for call in probe.call_args_list:
                        self.assertEqual(call.args, ("ss", "-H", "-Otane", "sport = :13498"))
        self.assertFalse(bridge.observe(lambda *args: orphan)["idle"])
        with patch.object(updates, "command", return_value=listener + "\n" + orphan), \
                patch.object(updates.host, "bridge_listener", return_value=False), self.assertRaises(updates.Refused):
            updates.require_idle()

    def test_late_client_or_listener_loss_blocks_maintenance(self):
        listener = "LISTEN 0 50 *:13498 *:* ino:100"
        for later in ("", listener + "\nESTAB 0 0", RuntimeError("Socket probe failed")):
            with self.subTest(later=later), patch.object(updates.info, "snapshot", return_value={"maintenance_idle": True}), \
                    patch.object(updates, "command", side_effect=[listener, later]), \
                    patch.object(updates.host, "bridge_listener", return_value=True), \
                    patch.object(updates.host, "console_ready", return_value=True):
                with self.assertRaises(RuntimeError if isinstance(later, RuntimeError) else updates.Refused):
                    updates.require_idle()

    def test_maintenance_rechecks_telemetry_after_health_probes(self):
        for later in (None, {"maintenance_idle": False, "keyed": True},
                      {"maintenance_idle": False, "clients": 1}):
            with self.subTest(later=later), patch.object(
                    updates.info, "snapshot", side_effect=[{"maintenance_idle": True}, later]), \
                    patch.object(updates, "command", return_value="LISTEN 0 50 *:13498 *:*"), \
                    patch.object(updates.host, "bridge_listener", return_value=True), \
                    patch.object(updates.host, "console_ready", return_value=True):
                with self.assertRaises(updates.Refused):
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

    def test_downgrade_keeps_new_preferences_and_does_not_interrupt(self):
        from src.qft8_appliance import paper, power_settings
        prefs = self.root / "preferences"
        prefs.mkdir()
        previous, target = (updates.host.APP / "releases" / name for name in ("new", "old"))
        previous.mkdir(parents=True)
        target.mkdir()
        (updates.host.APP / "current").symlink_to(previous)
        (target / "VERSION").write_text("1.1.0-beta.10")
        path = prefs / "power.json"
        power = dict(current=power_settings.DEFAULT, previous=power_settings.DEFAULT, revision="a"*16)
        path.write_text(json.dumps(power))
        original = path.read_bytes()
        with patch.object(updates, "PREFERENCES", prefs), patch.object(updates, "quiesce") as stop:
            with self.assertRaisesRegex(updates.Refused, "UPS preferences require a matching backup"):
                updates.activate(False, target)
            stop.assert_not_called()
            self.assertEqual(path.read_bytes(), original)
            self.assertEqual((updates.host.APP / "current").resolve(), previous)
            self.assertFalse((updates.host.STATE / "pending.json").exists())
            (target / "VERSION").write_text("1.1.0-rc.1")
            updates.require_compatible_preferences(target)
            path.unlink()
            (target / "VERSION").write_text("1.1.0-beta.3")
            (prefs / "paper.json").write_text(json.dumps(dict(values=paper.DEFAULT)))
            with self.assertRaisesRegex(updates.Refused, "Radio Face preferences require a matching backup"):
                updates.require_compatible_preferences(target)
            (prefs / "paper.json").unlink()
            updates.require_compatible_preferences(target)
            legacy = {k: v for k, v in power_settings.DEFAULT.items()
                      if k not in ("profile", "nominal_capacity_mah")}
            path.write_text(json.dumps(dict(current=legacy, previous=legacy, revision="a"*16)))
            updates.require_compatible_preferences(target)
            path.unlink()
            path.symlink_to(self.root / "missing")
            with self.assertRaisesRegex(updates.Refused, "UPS preferences unavailable"):
                updates.require_compatible_preferences(target)

    def test_optional_service_report_distinguishes_readiness_and_stale_data(self):
        host = updates.host
        path = self.root / "display.json"
        with patch.object(host, "DISPLAY_REPORT", path), patch.object(
                host.subprocess, "check_output", return_value="active"):
            for state, good in (("fault", False), ("fallback", False), ("waiting", True),
                                ("paused", True), ("active", True), ("testing", True)):
                path.write_text(json.dumps(dict(monotonic=100, state=state)))
                message, healthy = host.optional_service_report("qft8-display", since=99, now=101)
                self.assertIn("display reports " + state, message)
                self.assertIs(healthy, good)
            self.assertIn("awaiting fresh", host.optional_service_report("qft8-display", since=101, now=102)[0])
            self.assertIn("awaiting fresh", host.optional_service_report("qft8-display", now=113)[0])
            path.unlink()
            path.symlink_to(self.root / "missing")
            self.assertIn("awaiting fresh", host.optional_service_report("qft8-display", now=101)[0])
            self.assertEqual(host.optional_service_report("qft8-power")[1], True)
        with patch.object(host.subprocess, "check_output", return_value="failed"):
            self.assertEqual(host.optional_service_report("qft8-display"), ("failed", False))
        with patch.object(host, "run", side_effect=[OSError(), None, None]), patch.object(
                host, "optional_service_report", return_value=("service active", True)) as report:
            failures = host.report_optional_services(["qft8-display", "qft8-power"], start=True)
            self.assertEqual(failures, ["qft8-display"])
            self.assertEqual(report.call_args.args[0], "qft8-power")

    def test_rollback_and_commit(self):
        for bridge in (True, False):
            root = updates.host.UPSTREAM if bridge else updates.host.APP
            previous = root / ("versions" if bridge else "releases") / ("3.48" if bridge else "old")
            target = previous.with_name("3.49" if bridge else "new")
            previous.mkdir(parents=True)
            target.mkdir()
            link = root / "current"
            link.symlink_to(previous)
            (target / "REVISION").write_text("b"*40)
            (target / "VERSION").write_text("1.1.0-beta.11")
            with patch.object(updates, "quiesce"), patch.object(updates, "stopped", return_value=True), patch.object(updates, "service_plan", return_value={}), \
                    patch.object(updates.host, "verify_revision"), patch.object(
                    updates, "restart", side_effect=[RuntimeError(), None, None]):
                with self.assertRaisesRegex(updates.Refused, "restored"):
                    updates.activate(bridge, target)
                self.assertEqual(link.resolve(), previous)
                updates.activate(bridge, target)
                self.assertEqual(link.resolve(), target)
            self.assertFalse(list(self.root.glob("*pending.json")))

    def test_hotspot_failure_preserves_signal_only(self):
        from scripts import support
        event = "AP-STA-POSSIBLE-PSK-MISMATCH"
        row = {"__REALTIME_TIMESTAMP": "123", "MESSAGE": "wlan0: " + event + " aa:bb:cc:dd:ee:ff PrivateExample"}
        with patch.object(support, "run", return_value=json.dumps(row)):
            result = support.events()
        self.assertIn(event, result[0]["signals"])
        self.assertNotIn("PrivateExample", str(result))
        self.assertNotIn("aa:bb", str(result))

    def test_private_support_bundle(self):
        import base64
        import io
        import zipfile
        from scripts import support
        private = "PersonalSecret123"
        status = self.root / "status.json"
        status.write_text(json.dumps(dict(monotonic=0, status=dict(
            display_output=dict(backend="epd-v4", state="active", revision=private,
                                face=dict(state="Operating", reason="Panel settling",
                                          error_kind=private, next_check=1000, partials=7,
                                          errors=0, wakes=private, image=private)),
            paper=dict(interval=15, revision=private, slots=dict(A=private)),
            identity=dict(callsign=private), recovery=dict(value=dict(ssid=private, mode="lan")),
            bridge_settings=dict(name=private), power=dict(value=dict(battery_percent=74)),
            bridge=dict(tcp_peers=dict(value=[private]))))))
        def source(*args):
            if args[0] == "journalctl":
                return json.dumps(dict(__REALTIME_TIMESTAMP="1", MESSAGE="PermissionError " + private))
            raise FileNotFoundError
        with patch.object(support,"run",source), patch.object(support,"LOCK",self.root/"lock"), patch.object(
                support,"STATUS",status):
            results = []
            updates.process({"action":"support"},results.append)
            with zipfile.ZipFile(io.BytesIO(base64.b64decode(results[0]["archive"]))) as z:
                self.assertIsNone(z.testzip())
                self.assertIn(b"PermissionError",z.read("journal/qft8-bridge.json"))
                self.assertIn("systemd",json.loads(z.read("manifest.json"))["missing"])
                self.assertEqual(json.loads(z.read("station.json"))["data"]["power"]["battery_percent"],74)
                face = json.loads(z.read("station.json"))["data"]["display"]["face"]
                self.assertEqual(face, dict(state="Operating", reason="Panel settling", applied=True,
                                            interval=15, next_check=1000, partials=7, errors=0))
                for name in z.namelist():
                    self.assertNotIn(private.encode(), z.read(name))

    def test_branch_offers(self):
        folder = updates.host.APP / "current"
        folder.mkdir(parents=True)
        sha = "b" * 40
        for choice, branch, label in (("stable", "main", "Current Release"), ("beta", "beta", "Beta Release")):
            ref = "refs/heads/" + branch
            row = sha + "\t" + ref
            with patch.object(updates, "command", return_value=row) as run:
                for installed in ("a" * 40, sha):
                    (folder / "REVISION").write_text(installed)
                    self.assertEqual(updates.appliance_candidate(choice),
                                     (sha, label + " · " + sha[:8], installed != sha))
                    run.assert_called_with("git", "ls-remote", "--exit-code", "--heads", updates.REPO, ref)
                for bad in ("", row + "\n" + row, row.replace("heads", "tags"), row[1:]):
                    run.return_value = bad
                    with self.assertRaises(updates.Refused):
                        updates.appliance_candidate(choice)
        with self.assertRaises(updates.Refused):
            updates.stage_app(sha, "other")

    def test_running_revision(self):
        from io import BytesIO
        folder = updates.host.APP / "current"
        folder.mkdir(parents=True)
        with self.assertRaises(OSError):
            updates.host.verify_revision()
        (folder / "VERSION").write_text("test")
        (folder / "REVISION").write_text("a"*40)
        for running in ("a", "b"):
            body = json.dumps(dict(status="current", version="test", revision=running*40))
            with patch.object(updates.host.urllib.request, "urlopen", return_value=BytesIO(body.encode())):
                if running == "a":
                    updates.host.verify_revision()
                else:
                    with self.assertRaises(RuntimeError):
                        updates.host.verify_revision()
        with self.assertRaises(RuntimeError):
            updates.host.verify_revision("b"*40)

    def test_rc_channel_selection(self):
        versions = ["0.9.0-beta.1", "1.0.0-beta.9", "1.0.0-rc.1", "1.0.0-rc.10", "1.0.0"]
        self.assertEqual(sorted(reversed(versions), key=updates.version_key), versions)
        for invalid in ("1.0.0-rc.01", "1.0-rc.1", "1.0.0-alpha.1", "1.0.0-rc", "v1.0.0"):
            with self.assertRaises(ValueError):
                updates.version_key(invalid)

    def test_saved_choice(self):
        path = updates.host.APP.parent / "choice"
        with patch.object(updates, "CHANNEL", path):
            self.assertEqual(updates.channel(), "stable")
            for old in ("development", "stable", "beta"):
                path.write_text(old)
                self.assertEqual(updates.channel(), "beta" if old == "beta" else "stable")
            path.write_text("custom")
            with self.assertRaises(updates.Refused):
                updates.channel()

    def test_release_channels(self):
        self.assertLess(updates.version_key("0.9.0-beta.9"), updates.version_key("0.9.0-beta.10"))
        self.assertLess(updates.version_key("0.9.0-beta.10"), updates.version_key("0.9.0"))
        release = dict(tag_name="v4.01", draft=False, prerelease=False, assets=[
            dict(name="qFT8-v4.01-bridge.jar",state="uploaded",digest="sha256:"+"a"*64)])
        with patch.object(updates.host, "github_json", return_value=release):
            self.assertEqual(updates.host.latest_bridge()["version"], "4.01")
            release["assets"][0]["digest"] = None
            with self.assertRaises(RuntimeError):
                updates.host.latest_bridge()

    @patch.object(updates.host, "latest_bridge", return_value=dict(version="3.49", sha256="a"*64, variant="bridge"))
    def test_qft8_digest_and_version(self, latest):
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

    def test_bridge_only_same_version_and_bad_catalogue(self):
        h = updates.host
        item = dict(version="3.49", sha256="a"*64, variant="bridge")
        self.assertTrue(h.bridge_upgrade(item, ("3.49", "full")))
        self.assertFalse(h.bridge_upgrade(item, ("3.49", "bridge")))
        self.assertFalse(h.bridge_upgrade(item, ("3.50", "full")))
        self.assertEqual(h.bridge_identity("3.49-bridge"), ("3.49", "bridge"))
        with self.assertRaises(RuntimeError):
            h.bridge_identity("3.49-other")
        release = dict(tag_name="v3.49", draft=False, prerelease=False, assets=[
            dict(name="qFT8-v3.49-linux-arm64.tar.gz", state="uploaded", digest="sha256:"+"a"*64)])
        with patch.object(h, "github_json", return_value=release):
            with self.assertRaises(RuntimeError):
                h.latest_bridge()
            self.assertEqual(h.latest_bridge(full=True)["variant"], "full")

    def test_dedicated_verified_cache_and_tamper(self):
        import hashlib
        h = updates.host
        payload = b"test bridge JAR fixture"
        checksum = hashlib.sha256(payload).hexdigest()
        with patch.object(h.urllib.request, "urlopen", side_effect=lambda *a, **kw: io.BytesIO(payload)) as get, \
                patch.object(h, "ensure_bridge_runtime"), patch.object(h, "prepare_upstream_permissions"), \
                patch.object(h.subprocess, "check_output", return_value="qFT8 bridge 3.49\n"):
            dest = h.stage_upstream("3.49", checksum)
            self.assertEqual(dest.name, "3.49-bridge")
            self.assertEqual((dest / "bridge.jar").read_bytes(), payload)
            self.assertIn('shift;', (dest / "qFT8").read_text())
            self.assertEqual(h.stage_upstream("3.49", checksum), dest)
            self.assertEqual(get.call_count, 1)
            (dest / "qFT8").write_text("tampered")
            with self.assertRaisesRegex(RuntimeError, "verified package"):
                h.stage_upstream("3.49", checksum)

    def test_dedicated_preflight_fails_before_switch(self):
        import hashlib
        h = updates.host
        payload = b"test bridge"
        with patch.object(h.urllib.request, "urlopen", side_effect=lambda *a, **kw: io.BytesIO(payload)), \
                patch.object(h, "prepare_upstream_permissions"), patch.object(h, "ensure_bridge_runtime", side_effect=RuntimeError("Java unavailable")):
            with self.assertRaisesRegex(RuntimeError, "Java unavailable"):
                h.stage_upstream("3.49", hashlib.sha256(payload).hexdigest())
            self.assertFalse((h.UPSTREAM / "current").exists())

    def test_dedicated_blocks_legacy_appliance_rollback(self):
        h = updates.host
        dest = h.UPSTREAM / "versions/3.49-bridge"
        dest.mkdir(parents=True)
        (h.UPSTREAM / "current").symlink_to(dest)
        previous, target = h.APP / "releases/new", h.APP / "releases/old"
        for folder in (previous, target):
            (folder / "scripts").mkdir(parents=True)
        (target / "scripts/install.py").write_text("# legacy")
        (h.APP / "current").symlink_to(previous)
        with patch.object(updates, "require_idle"), self.assertRaisesRegex(updates.Refused, "Restore the full bridge"):
            updates.activate(False, target)
        self.assertEqual((h.APP / "current").resolve(), previous)

    def test_boot_recovery_rejects_invalid_location(self):
        with patch.object(recovery, "STATE", self.root):
            (self.root / "bridge-pending.json").write_text(json.dumps({"previous":str(self.root)}))
            with self.assertRaises(RuntimeError):
                recovery.recover()

    def test_operator_order_is_scoped_to_one_fresh_appliance_offer(self):
        item = dict(state="ready", checked=5, revision="sample")
        request = dict(action="install", component="appliance", revision="sample",
                       rf_inhibited=True, confirmed=True)
        for component in ("bridge", "os", "appliance"):
            data = {component:item}
            payload = dict(request, component=component)
            if component == "appliance":
                updates.validate(payload, data, 6)
            else:
                with self.assertRaises(updates.Refused):
                    updates.validate(payload, data, 6)
        for changes in (dict(confirmed=False), dict(rf_inhibited=1), dict(revision="old"),
                        dict(rf_inhibited=False), dict(action="check"), dict(force=True)):
            with self.assertRaises(updates.Refused):
                updates.validate({**request, **changes}, {"appliance":item}, 6)
        with self.assertRaises(updates.Refused):
            updates.validate(request, {"appliance":item}, updates.TTL + 10)

    def test_ordered_stop_with_reconnecting_client(self):
        limited = dict(maintenance_safe=False, maintenance_idle=False, operator_update=True,
                       clients=1, keyed=False, tx_armed=None, activity=None, health="ok")
        listener = "LISTEN 0 50 *:13498 *:* ino:123"
        sockets = listener+"\nTIME-WAIT 0 0 192.0.2.1:13498 192.0.2.2:49000\nESTAB 36 0 192.0.2.1:13498 192.0.2.2:49001"
        with patch.object(updates.info, "snapshot", return_value=limited) as info, patch.object(
                updates.host, "bridge_listener", return_value=True), patch.object(
                updates.host, "console_ready", return_value=True), patch.object(
                updates, "command") as command:
            with self.assertRaises(updates.Refused):
                updates.require_idle(interrupt=True)
            command.assert_not_called()
            command.side_effect = [sockets, sockets.replace("49001","49002"), "", "inactive", "0", ""]
            cycle = updates.Lifecycle(lambda _: None, operator_update=True)
            updates.quiesce(cycle=cycle)
            self.assertEqual(cycle.state, "maintaining")
            self.assertEqual(command.call_args_list[2].args, ("systemctl", "stop", updates.BRIDGE_UNIT))
            for later in (None, dict(limited, keyed=True), dict(limited, tx_armed=True),
                          dict(limited, activity="transmitting"), dict(limited, health="fault"),
                          dict(limited, operator_update=False)):
                command.reset_mock()
                command.side_effect = [sockets]
                info.side_effect = [limited, later]
                with self.assertRaises(updates.Refused):
                    updates.quiesce(cycle=updates.Lifecycle(lambda _: None, operator_update=True))
                self.assertEqual(command.call_count, 1)

    def test_operator_order_expires_during_transport_checks(self):
        state = dict(operator_update=True, maintenance_idle=True, clients=0, keyed=False, health="ok")
        with patch.object(updates.info, "snapshot", return_value=state), patch.object(
                updates.host, "bridge_listener", return_value=True), patch.object(
                updates.host, "console_ready", return_value=True), patch.object(
                updates, "command", return_value="LISTEN 0 50 *:13498 *:* ino:123") as command, patch.object(
                updates.time, "monotonic", side_effect=[0, 120]):
            with self.assertRaisesRegex(updates.Refused, "too long"):
                updates.quiesce(cycle=updates.Lifecycle(lambda _: None, operator_update=True))
            self.assertEqual(command.call_count, 2)
            self.assertTrue(all(call.args[0]=="ss" for call in command.call_args_list))
