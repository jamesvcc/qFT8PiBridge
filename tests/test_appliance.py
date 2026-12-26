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
import subprocess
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
    def test_v4_dependencies(self):
        packages = installer.display_packages("epd-v4")
        self.assertNotIn("python3-pygame", packages)
        self.assertIn("python3-spidev", packages)
        self.assertIn("python3-libgpiod", packages)
        for backend in ("hdmi", ""):
            self.assertIn("python3-pygame", installer.display_packages(backend))

    def test_runtime_refresh(self):
        for ready in (True, False):
            with patch.object(installer, "BRIDGE_JAVA") as java, patch.object(installer, "run") as run:
                java.is_file.side_effect = [False, True]
                installer.ensure_bridge_runtime(index_ready=ready)
                self.assertEqual([c.args[1] for c in run.call_args_list],
                                 ["install"] if ready else ["update", "install"])

    def test_package_wait(self):
        import subprocess
        from unittest.mock import Mock
        proc = Mock()
        proc.wait.side_effect = [subprocess.TimeoutExpired("private", 20), 100]
        with tempfile.TemporaryFile() as trace, patch("builtins.print") as out:
            self.assertEqual(installer.wait_packages(proc, time.monotonic(), trace), 100)
            out.assert_called_once()
            self.assertNotIn("private", str(out.call_args))


    def test_mini_screen_and_existing_profile(self):
        from qft8_appliance.st7789 import profile
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "panel.json"
            read = Path.read_text
            def model(file, *args, **kwargs):
                if str(file) == "/proc/device-tree/model":
                    return "Raspberry Pi Zero 2 W Rev 1.0"
                return read(file, *args, **kwargs)
            with patch.object(Path, "read_text", model):
                with patch("builtins.input", side_effect=["2", "n"]), self.assertRaises(RuntimeError):
                    installer.choose_screen(path)
                self.assertFalse(path.exists())
                with patch("builtins.input", side_effect=["2", "yes"]):
                    self.assertEqual(installer.choose_screen(path), {"mini": True, "display": "st7789"})
                installer.write_mini_profile(path)
                config = profile(path)
                self.assertEqual([config[k] for k in ("width", "height", "dc", "backlight", "bus", "cs",
                                                     "rotation", "y_offset", "speed_hz", "reset")],
                                 [240, 240, 25, 22, 0, 0, 180, 80, 4000000, None])
                with patch("builtins.input", return_value="2"), self.assertRaises(RuntimeError):
                    installer.choose_screen(path)
                with patch("builtins.input", return_value="4"):
                    self.assertEqual(installer.choose_screen(path), {"display": "st7789"})
                path.write_text("local")
                with self.assertRaises(RuntimeError):
                    installer.write_mini_profile(path)
                self.assertEqual(path.read_text(), "local")

    def test_screen_choices_and_wrong_board(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "panel.json"
            for choice, name in (("", "none"), ("1", "none"), ("3", "hdmi"), ("5", "image"), ("hdmi", "hdmi")):
                with patch("builtins.input", return_value=choice):
                    self.assertEqual(installer.choose_screen(path), {"display": name})
            for choice in ("2", "4", "unknown"):
                with patch("builtins.input", return_value=choice), patch.object(
                        Path, "read_text", return_value="Raspberry Pi 5"), self.assertRaises((RuntimeError, ValueError)):
                    installer.choose_screen(path)

    def test_spi_activation_and_reboot(self):
        with patch.object(installer, "run") as run, patch.object(installer.shutil, "which", return_value="raspi-config"), \
                patch.object(installer.time, "sleep"), patch.object(Path, "is_char_device") as present:
            present.side_effect = [True, True]
            installer.prepare_mini_spi()
            run.assert_not_called()
            present.side_effect = [True, False, True]
            installer.prepare_mini_spi()
            run.assert_called_once_with("raspi-config", "nonint", "do_spi", "0")
            present.side_effect = [True] + [False] * 21
            with self.assertRaisesRegex(RuntimeError, "Reboot"):
                installer.prepare_mini_spi()
            present.side_effect = [False]
            with self.assertRaisesRegex(RuntimeError, "GPIO"):
                installer.prepare_mini_spi()

    def test_install_flow_clean_failure_and_retry(self):
        from qft8_appliance import network
        from contextlib import ExitStack
        with tempfile.TemporaryDirectory() as folder, ExitStack() as stack:
            root = Path(folder)
            paths = {key: root / key for key in ("APP", "UPSTREAM", "UNITS", "ETC", "STATE", "LOCAL_LIB")}
            paths["UNITS"].mkdir()
            stack.enter_context(patch.multiple(installer, **paths))
            stack.enter_context(patch.object(installer.os, "isatty", return_value=True))
            stack.enter_context(patch.object(installer.os, "umask"))
            stack.enter_context(patch.dict(installer.os.environ, SUDO_USER=""))
            stack.enter_context(patch.object(network, "provision", return_value=False))
            stack.enter_context(patch("builtins.input", side_effect=["yes", "yes", "Fixture", "24", "yes"]))
            target, release = root / "release", root / "3.48"
            target.mkdir()
            release.mkdir()
            calls = []
            def run(*args):
                calls.append(args[0])
                if args[0] == "systemd-analyze" and calls.count(args[0]) == 1:
                    raise RuntimeError("injected failure")
            for key, value in dict(preflight=None, check_station=None, start_log=None,
                                   obtain_upstream=None, latest_bridge=dict(version="3.49", sha256="a"*64, variant="bridge"),
                                   collect_options={"hotspot": False}, stage_release=target, output="abc",
                                   setup_audio="999", stage_upstream=release, options=[], verify=None,
                                   verify_revision=None, install_maintenance=None).items():
                stack.enter_context(patch.object(installer, key, return_value=value))
            stack.enter_context(patch.object(installer, "run", side_effect=run))
            with self.assertRaisesRegex(RuntimeError, "injected failure"):
                installer.install()
            self.assertFalse((installer.APP / "current").is_symlink())
            self.assertFalse((installer.UPSTREAM / "current").is_symlink())
            self.assertFalse((installer.STATE / "pending.json").exists())
            installer.install()
            self.assertEqual((installer.APP / "current").resolve(strict=True), target)
            self.assertIn('BRIDGE_NAME="Fixture"', (installer.ETC / "bridge.env").read_text())
            self.assertEqual(calls.count("systemd-analyze"), 2)

    def test_clean_install_validates_after_both_switches(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            app, upstream = root / "app", root / "upstream"
            target, release = app / "releases" / "new", upstream / "versions" / "3.48"
            for path in (target, release):
                path.mkdir(parents=True)
            (release / "qFT8").touch(mode=0o755)
            def verify(*args):
                self.assertEqual(args[:2], ("systemd-analyze", "verify"))
                self.assertEqual((app / "current").resolve(strict=True), target)
                self.assertTrue((upstream / "current" / "qFT8").is_file())
            with patch.multiple(installer, APP=app, UPSTREAM=upstream), patch.object(
                    installer, "run", side_effect=verify) as check:
                installer.activate_links(release, target)
                installer.activate_links(release, target)
                self.assertEqual(check.call_count, 2)

    def test_preflight_rejects_32_bit_userspace_on_64_bit_kernel(self):
        with patch.object(installer.os, "geteuid", return_value=0), patch.object(
                installer.platform, "machine", return_value="aarch64"), patch.object(
                installer, "output", return_value="armhf") as arch:
            with self.assertRaisesRegex(RuntimeError, "arm64"):
                installer.preflight()
            arch.assert_called_once_with("dpkg", "--print-architecture")

    def test_console_addresses_are_private_and_optional(self):
        devices = [{"addr_info": [{"local": ip} for ip in (
            "10.1.1.5", "172.16.0.2", "192.168.0.3", "10.1.1.5", "127.0.0.1", "8.8.8.8")]}]
        with patch.object(subprocess, "check_output", return_value=json.dumps(devices)):
            self.assertEqual(installer.local_addresses(), ["10.1.1.5", "172.16.0.2", "192.168.0.3"])
        with patch.object(subprocess, "check_output", side_effect=subprocess.TimeoutExpired("ip", 3)):
            self.assertEqual(installer.local_addresses(), [])

    def test_dependency_failure_guidance_omits_arguments(self):
        self.assertIn("dbus-user-session", installer.DEPS)
        reason = installer.failure_reason(subprocess.CalledProcessError(100, ["apt-get", "private"]))
        self.assertNotIn("private", reason)
        self.assertIn("dpkg --audit", reason)
        self.assertIn("100", reason)

    def test_invalid_bridge_recovery_does_not_modify_units(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            old = root / "releases/old"
            old.mkdir(parents=True)
            (old / "REVISION").write_text("fixture")
            marker = root / "pending.json"
            marker.write_text(json.dumps({"previous": str(old), "bridge_previous": "/invalid"}))
            with patch.multiple(installer, APP=root, STATE=root, UPSTREAM=root), patch(
                    "recover_install.restore_services") as restore:
                with self.assertRaisesRegex(RuntimeError, "unsafe"):
                    installer.recover_pending()
                restore.assert_not_called()
                self.assertTrue(marker.exists())

    def test_setup_defaults_and_log_privacy(self):
        for host, expected in (("Office", "qFT8-Office"), ("qFT8-Field", "qFT8-Field"),
                               ("QFT8-office", "QFT8-office")):
            self.assertEqual(installer.bridge_default(host), expected)
        with tempfile.TemporaryDirectory() as folder, patch.multiple(
                installer, LOG=Path(folder), logging_enabled=True):
            installer.run(sys.executable, "-c", "print('private-audio-cookie')")
            summary = (Path(folder) / "summary.log").read_text()
            self.assertIn("exit 0", summary)
            self.assertNotIn("private", summary)
            self.assertNotIn("cookie", (Path(folder) / "details.log").read_text())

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
                installer, "latest_bridge", return_value=dict(version="3.47", sha256="a"*64, variant="full")):
                installer.obtain_upstream()
                installer.obtain_upstream()
                self.assertEqual(launcher.stat().st_mode & 0o777, 0o750)
                self.assertEqual(data.stat().st_mode & 0o777, 0o640)
                chown.assert_any_call(launcher, user="root", group="qft8-bridge")
                run.assert_any_call("runuser", "-u", "qft8-bridge", "--",
                                    "test", "-x", str(launcher))
                self.assertEqual(run.call_count, 4)

    def test_restrictive_mask_stages_readable_release(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "VERSION").write_text("1.0.0")
            with patch.object(installer, "APP", root), patch.object(installer, "run"), patch.object(
                    subprocess, "check_output", side_effect=[b"VERSION\0", "a" * 40]):
                previous = installer.os.umask(0o077)
                try:
                    release = installer.stage_release(root)
                finally:
                    installer.os.umask(previous)
            for path in (release.parent, release):
                self.assertEqual(path.stat().st_mode & 0o777, 0o755)

    def test_fresh_recovery_preserves_non_link_and_journal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            current = root / "current"
            current.write_text("local data")
            app = root / "app"
            app.mkdir()
            (app / "current").symlink_to(root / "target")
            pending = root / "pending.json"
            pending.write_text(json.dumps({"previous": None, "fresh_bridge": True}))
            with patch.multiple(installer, APP=app, UPSTREAM=root, STATE=root), patch.object(
                    installer, "run") as run:
                with self.assertRaisesRegex(RuntimeError, "software link"):
                    installer.recover_pending()
                with self.assertRaisesRegex(RuntimeError, "software link"):
                    installer.switch(current, root / "release")
                run.assert_not_called()
            self.assertEqual(current.read_text(), "local data")
            self.assertTrue((app / "current").is_symlink())
            self.assertTrue(pending.exists())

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
                with patch.object(installer, "verify", side_effect=RuntimeError("no listener")):
                    with self.assertRaisesRegex(RuntimeError, "Retaining rollback"):
                        installer.recover_pending()
                self.assertTrue((state / "pending.json").exists())
                with patch.object(installer, "verify"), patch.object(
                        installer, "verify_revision", side_effect=RuntimeError("wrong revision")):
                    with self.assertRaisesRegex(RuntimeError, "Retaining rollback"):
                        installer.recover_pending()
                self.assertTrue((state / "pending.json").exists())
                with patch.object(installer, "verify"), patch.object(installer, "verify_revision") as check:
                    installer.recover_pending()
                    check.assert_called_once_with("fixture")
            self.assertEqual((app / "current").resolve(), old)
            self.assertFalse((state / "pending.json").exists())


if __name__ == "__main__":
    unittest.main()
