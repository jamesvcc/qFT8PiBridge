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
#  Purpose:     Verify display state priorities and stale snapshot handling.
#
# =============================================================================

import json
import shutil
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from qft8_appliance.display import (read_snapshot, rows, splash_asset, render_splash,
                                   page_for, page_rows, power_indicator)
from qft8_appliance.st7789 import profile, rgb565


class DisplayTests(unittest.TestCase):
    def test_lite_hdmi_card_selection(self):
        from qft8_appliance.display import connected_hdmi
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            connector = root / "card1-HDMI-A-2"
            connector.mkdir()
            (connector / "status").write_text("disconnected")
            self.assertIsNone(connected_hdmi(root))
            (connector / "status").write_text("connected\n")
            self.assertEqual(connected_hdmi(root), "1")

    def test_hdmi_dashboard(self):
        from qft8_appliance.display import hdmi_model, hdmi_image
        info = dict(clients=1, sharing=True, activity="receiving", frequency_hz=14074000,
                    health="ok", cat="ok", recent_decodes=0)
        station = dict(availability="current", information_server=dict(value=info),
                       bridge=dict(process=dict(value="active")), clock=dict(value="yes"),
                       connection=dict(value=dict(mode="Ethernet", address="192.0.2.100")))
        model = hdmi_model(station)
        self.assertEqual(model[:2], ("14.074 MHz", "Receiving"))
        self.assertIn(("Decodes · 10 min", "0", "text"), model[-1])
        self.assertIn("192.0.2.100:8080", str(model))
        for size in [(800,480), (1024,768), (1280,720), (1920,1080)]:
            self.assertEqual(hdmi_image(model,*size).size, size)
        info["recent_decodes"] = 3
        self.assertNotEqual(model, hdmi_model(station))
        info["keyed"] = True
        self.assertEqual(hdmi_model(station)[1], "Transmitting")
        info.update(keyed=False, sharing=False)
        self.assertNotIn("MHz", str(hdmi_model(station)))
        info.update(health="fault", sharing=True)
        self.assertEqual(hdmi_model(station)[1], "Bridge fault")
        self.assertNotIn("MHz", str(hdmi_model(station)))
        station["availability"] = "unavailable"
        self.assertEqual(hdmi_model(station)[-1], ())

    def test_light_commands_and_safe_revisions(self):
        from qft8_appliance import hardware_settings as hw
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"prefs"
            payload = dict(action="save", revision=hw.lighting(path)["revision"],
                           prefs=dict(hw.LIGHT, sleep=300, battery_sleep=60))
            saved = hw.change_light(payload, path)
            self.assertEqual(saved["sleep"], 300)
            with self.assertRaises(hw.Conflict):
                hw.change_light(payload, path)
            payload.update(action="off", revision=saved["revision"])
            hw.change_light(payload, path)
            self.assertEqual(json.loads((path.parent/"light-request.json").read_text())["action"], "off")
            self.assertNotIn("action", hw.lighting(path))
            for invalid in (dict(dim=True), dict(shade=101), dict(wake=1), dict(sleep=3)):
                with self.assertRaises(ValueError):
                    hw.validate_light(dict(hw.LIGHT, **invalid))

    def test_hotspot_sleep_battery_and_wake(self):
        from qft8_appliance.display import ScreenTimer
        from qft8_appliance.display_input import Navigation
        from qft8_appliance.hardware_settings import LIGHT
        import time
        nav = Navigation(("network", "radio"), "auto", 8, 0)
        timer = ScreenTimer(0)
        power = dict(direction="discharging")
        data = dict(availability="current", bridge={"process":{"value":"active"}},
                    recovery={"value":{"mode":"hotspot"}}, power={"value":power},
                    lighting=dict(LIGHT, revision="one", dim=30, sleep=300, battery_sleep=60))
        self.assertEqual(timer.update(data, nav, 0, True), "on")
        self.assertEqual(timer.update(data, nav, 30, True), "dim")
        self.assertEqual(timer.update(data, nav, 60, True), "off")
        nav.act("next", 61, True)
        self.assertEqual(timer.update(data, nav, 61, True, True), "on")
        self.assertEqual(nav.page, "network")
        data["light_request"] = dict(id="a", at=time.time(), action="off")
        self.assertEqual(timer.update(data, nav, 62, True), "off")
        power["low_voltage_warning"] = True
        self.assertEqual(timer.update(data, nav, 63, True), "on")
        power["direction"] = "charging"
        self.assertEqual(timer.update(data, nav, 130, True), "dim")
        self.assertEqual(timer.update(data, nav, 400, True), "off")
        self.assertEqual(timer.update(data, nav, 401, False), "on")
        self.assertFalse(nav.sleeping)

    def test_display_entry_point(self):
        import subprocess
        result = subprocess.run([sys.executable, "-m", "qft8_appliance.display", "--help"],
                                cwd=Path(__file__).resolve().parents[1]/"src",
                                check=True, capture_output=True, text=True, timeout=10)
        self.assertIn("--backend", result.stdout)

    def test_live_network_without_recovery(self):
        from qft8_appliance import display, status
        from unittest.mock import patch
        from types import SimpleNamespace
        interfaces = [dict(ifname="wlan0", addr_info=[
            dict(family="inet", scope="global", local="10.0.0.165")])]
        with patch.object(status, "command", return_value="type managed\n ssid Field demo"):
            link = status.connection(interfaces, None)
        sample = dict(availability="current", connection={"value":link},
                      bridge={"process":{"value":"active"}})
        readings = dict(page_rows(sample, "network")[1])
        self.assertEqual(readings["Mode"], "Wi-Fi")
        self.assertEqual(readings["SSID"], "Field demo")
        self.assertEqual(readings["Console"], "10.0.0.165:8080")
        physical = SimpleNamespace(backend="st7789")
        self.assertIn("join", display.screen_pages(sample, physical, display.PAGES))
        self.assertEqual(display.screen_pages(sample, SimpleNamespace(backend="image"),
                                              display.PAGES), display.PAGES)
        link.update(mode="Ethernet")
        self.assertNotIn("join", display.screen_pages(sample, physical, display.PAGES))
        self.assertEqual(display.hotspot_page(sample, physical, "network", 8, 8), "Open console")
        self.assertEqual(display.status_signal("CAT", "fault"), ("error", "×"))
        self.assertEqual(display.status_signal("Mode", "Unknown"), ("muted", "?"))

    def test_private_hotspot_rotation(self):
        from qft8_appliance.display import hotspot_page
        from types import SimpleNamespace
        driver = SimpleNamespace(backend="st7789")
        sample = dict(availability="current", bridge={"process": {"value":"active"}},
                      recovery={"value": {"mode":"hotspot"}})
        def page(t):
            return hotspot_page(sample, driver, "network", t, 8)
        self.assertEqual([page(t) for t in (0, 8, 16, 24)], [None, "Join Wi-Fi", "Open console", None])
        for driver.backend in ("none", "image"):
            self.assertIsNone(page(8))
        driver.backend = "hdmi"
        sample["availability"] = "unavailable"
        self.assertIsNone(page(8))
        sample["availability"] = "current"
        sample["recovery"]["value"]["mode"] = "home"
        self.assertIsNone(page(8))

    def test_hotspot_payload(self):
        from qft8_appliance import display, server
        from unittest.mock import patch
        from types import SimpleNamespace
        from PIL import Image
        import io
        buffer = io.BytesIO()
        Image.new("RGB", (41,41)).save(buffer, "PNG")
        driver = SimpleNamespace(width=240, height=240)
        recovery = dict(ssid="Lab;test", address="192.168.50.1")
        with patch.object(server, "worker", return_value=dict(recovery, password="fixture-only")) as get, patch.object(
                display.subprocess, "run", return_value=SimpleNamespace(stdout=buffer.getvalue())) as encoder:
            display.hotspot_image(driver, "Open console", recovery)
            get.assert_not_called()
            self.assertEqual(encoder.call_args.kwargs["input"], b"http://192.168.50.1:8080/")
            display.hotspot_image(driver, "Join Wi-Fi", recovery)
            self.assertEqual(encoder.call_args.kwargs["input"], rb"WIFI:T:WPA;S:Lab\;test;P:fixture-only;;")
            self.assertNotIn("fixture-only", str(encoder.call_args.args))
            with self.assertRaises(ValueError):
                display.hotspot_image(driver, "Join Wi-Fi", dict(recovery, ssid="changed"))

    def test_system_instruments_distinguish_missing_and_zero(self):
        from qft8_appliance.display import render
        for width, height in [(128, 128), (240, 240), (320, 240)]:
            system = {}
            status = dict(availability="current", system=system)
            frames = set()
            for level in (None, 0, 50, 100):
                system["cpu_percent"] = dict(value=level)
                frames.add(render(status, width, height, "system").tobytes())
            self.assertEqual(len(frames), 4)

    def test_battery_graphic(self):
        from qft8_appliance.display import render
        power = dict(bus_voltage_v=4.016, direction="charging")
        status = dict(availability="current", power=dict(state="known", value=power))

        for width, height in [(128, 128), (240, 240), (320, 240)]:
            def frame(phase=0):
                return render(status, width, height, "power", phase).tobytes()

            power.update(direction="charging", low_voltage_warning=False,
                         battery_percent=None, runtime_minutes=None)
            self.assertNotEqual(frame(), frame(1))
            power.update(direction="discharging")
            unknown = frame()
            power.update(battery_percent=96, runtime_minutes=149)
            self.assertNotEqual(frame(), unknown)
            self.assertEqual(frame(), frame(1))
            measured = frame()
            power.update(low_voltage_warning=True)
            self.assertNotEqual(frame(), measured)

    def test_missing_and_stale_are_not_healthy(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "status.json"
            self.assertEqual(read_snapshot(path, 100)["availability"], "unavailable")
            path.write_text(json.dumps({"monotonic": 80, "status": {"schema": 1}}))
            self.assertEqual(read_snapshot(path, 100)["availability"], "unavailable")
            self.assertEqual(read_snapshot(path, 85)["availability"], "current")
        self.assertEqual(rows({"availability": "unavailable"})[0],
                         "Information unavailable")

    def test_hotspot_priority_and_unsupported_radio_state(self):
        sample = {"availability": "current",
                  "bridge": {"process": {"value": "active"}},
                  "radio": {"serial_candidates": {"value": ["ttyACM0"]}},
                  "audio": {"usb_cards": {"value": [{"card": "card1"}]}},
                  "network": {"value": ["192.168.50.1"]},
                  "recovery": {"value": {"mode": "hotspot", "ssid": "Example",
                                          "address": "192.168.50.1"}}}
        title, fields, note = rows(sample)
        self.assertEqual(title, "Maintenance hotspot")
        self.assertIn(("TCP peers", "Unknown"), fields)
        sample["bridge"]["tcp_connections"] = {"state": "known", "value": 1}
        self.assertIn(("TCP peers", "1"), rows(sample)[1])
        self.assertIn(("CAT", "Unknown"), page_rows(sample, "radio")[1])
        self.assertIn("Example", note)
        sample["network"]["value"].insert(0, "10.0.0.2")
        sample["recovery"]["value"]["associated"] = 2
        fields = page_rows(sample, "network")[1]
        self.assertIn(("Console", "192.168.50.1:8080"), fields)
        self.assertIn(("Linked", "2"), fields)

    def test_spi_colour_encoding_and_profile_validation(self):
        self.assertEqual(rgb565(bytes([255, 0, 0, 0, 255, 0, 0, 0, 255])),
                         bytes.fromhex("f80007e0001f"))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "profile.json"
            config = {"gpiochip": "/dev/gpiochip0", "dc": 25, "reset": None,
                      "backlight": 22, "bus": 0, "cs": 0, "speed_hz": 4000000,
                      "width": 240, "height": 240, "ram_width": 240,
                      "ram_height": 320, "x_offset": 0, "y_offset": 80,
                      "rotation": 180, "invert": True, "bgr": False}
            path.write_text(json.dumps(config))
            self.assertEqual(profile(path), config)
            config["y_offset"] = 81
            path.write_text(json.dumps(config))
            with self.assertRaises(ValueError):
                profile(path)

    def test_adaptive_splash_layouts(self):
        for width, height, name in ((240, 240, "square"), (128, 128, "compact"),
                                    (1920, 1080, "landscape"), (240, 400, "portrait")):
            asset = splash_asset(width, height)
            self.assertEqual(asset.name, "splash-" + name + ".svg")
            self.assertTrue(asset.is_file())
        with self.assertRaises(ValueError):
            splash_asset(64, 64)

    @unittest.skipUnless(shutil.which("rsvg-convert") and
                         importlib.util.find_spec("PIL") and Path(
                             "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf").exists(),
                         "Optional display rasterisation dependencies unavailable")
    def test_splash_exact_geometry(self):
        for width, height in ((128, 128), (240, 240), (320, 480), (800, 480)):
            image = render_splash(width, height)
            self.assertEqual(image.size, (width, height))
            self.assertEqual(image.mode, "RGB")
            self.assertEqual(image.getpixel((0, 0)), (11, 30, 52))
            self.assertGreater(len(image.getcolors(width * height)), 1)

    def test_page_rotation_and_priority(self):
        sample = {"availability": "current", "bridge": {"process": {"value": "active"}},
                  "network": {"value": ["10.0.0.1"]}}
        self.assertEqual([page_for(sample, i * 8) for i in range(5)],
                         ["overview", "radio", "network", "system", "overview"])
        self.assertEqual(page_for(sample, 0, requested="system"), "system")
        sample["recovery"] = {"value": {"mode": "hotspot", "ssid": "test"}}
        self.assertEqual(page_for(sample, 24), "network")
        sample["bridge"]["process"]["value"] = "failed"
        self.assertEqual(page_for(sample, 24), "overview")
        self.assertEqual(page_for({"availability": "unavailable"}, 24), "overview")

    def test_unknown_metrics_are_not_fabricated(self):
        title, fields, _ = page_rows({"availability": "current"}, "system")
        self.assertEqual(title, "System health")
        self.assertTrue(all(v == "Unknown" for _, v in fields))
        _, fields, _ = page_rows({"availability": "current",
                                  "system": {"memory_available_mib": {"value": 200,
                                                                     "state": "known"}}},
                                 "system")
        self.assertIn(("RAM free", "200 MiB"), fields)

    def test_power_indicator_never_invents_charge_percent(self):
        status = {"availability": "current", "power": {"state": "known",
                  "value": {"bus_voltage_v": 4.076, "direction": "discharging"}}}
        self.assertEqual(power_indicator(status), ("-4.08V", "highlight"))
        status["power"]["state"] = "unavailable"
        self.assertEqual(power_indicator(status), ("UPS ?", "muted"))
        status["power"]["state"] = "not_configured"
        self.assertIsNone(power_indicator(status))
        status["availability"] = "unavailable"
        self.assertIsNone(power_indicator(status))
