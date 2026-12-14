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
#  Purpose:     Check the full-charge control in a simulated browser session.
#
# =============================================================================

"""Optional browser regression test. All requests are served by local fixtures."""

import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
REVISION = "0123456789abcdef"
REFERENCE = "a" * 32
FILES = {"/": "web/index.html", "/app.js": "web/app.js", "/style.css": "web/style.css",
         "/tokens.css": "assets/brand/tokens.css", "/icon.svg": "assets/brand/icon.svg"}


def snapshot(state="confirm", **fields):
    reading = dict(estimate_state=state, direction="near_zero", bus_voltage_v=4.14,
                   full_reference=REFERENCE if state == "confirm" else None)
    reading.update(fields)
    return dict(availability="current", bridge={"process": {"value": "active"}},
                audio={"usb_cards": {"value": []}}, radio={"serial_candidates": {"value": []}},
                network={"value": []}, recovery={"value": None}, clock={"value": "yes"},
                power={"state": "known", "value": reading, "revision": REVISION},
                power_settings=dict(state="known", revision=REVISION, browser_write=True,
                                    mode="configured", shunt="0.01", capacity_mah=1000, interval=3))


def check(page):
    posts = []
    errors = []
    current = snapshot("charging", direction="charging", battery_current_ma=487,
                       bus_voltage_v=4.196)

    def serve(route):
        path = route.request.url.removeprefix("http://localhost")
        if path in FILES:
            route.fulfill(path=ROOT / FILES[path])
        elif path == "/api/status":
            route.fulfill(json=current)
        elif path == "/api/updates":
            posts.append(route.request.post_data_json)
            route.fulfill(json={"revision":"accepted"})
        elif path in ("/api/settings/power", "/api/settings/password"):
            posts.append(route.request.post_data_json)
            route.fulfill(json={"revision":"accepted"})
        else:
            route.abort()

    page.on("pageerror", lambda error: errors.append(str(error)))
    page.route("**/*", serve)
    page.goto("http://localhost/")
    page.locator('[data-view="power"]').click()
    button = page.locator("#battery-full")
    reason = page.locator("#battery-state")

    def disabled(text):

        expect(button).to_be_disabled()
        expect(reason).to_contain_text(text)

    def update(data):
        nonlocal current
        current = data
        page.evaluate("s => render(s)", data)

    disabled("487 mA")
    expect(button).to_have_attribute("aria-describedby", "battery-state battery-result")
    for width, theme in [(320, "light"), (375, "dark"), (1080, "light")]:
        page.set_viewport_size({"width": width, "height": 900})
        page.emulate_media(color_scheme=theme)
        disabled("487 mA")
        expect(page.locator("#battery-graphic .charging")).to_be_visible()
        expect(page.locator("#battery-charge")).to_have_text("Charging")
        expect(page.locator("#battery-report")).to_have_count(0)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    for state, text in [("setup", "capacity"), ("awaiting_charge", "4.00"),
                        ("checking_charge", "sustained"), ("low", "Low voltage"),
                        ("idle", "active"), ("sampling", "Measuring")]:
        update(snapshot(state))
        disabled(text)
    for state, text in [("disabled", "Resume"), ("unavailable", "live UPS"),
                        ("not_configured", "Set up")]:
        update(dict(snapshot(), power={"state": state, "value": None}))
        disabled(text)
    for setting, value, text in [("browser_write", False, "disabled"),
                                 ("revision", "b" * 16, "apply your UPS preferences")]:
        data = snapshot()
        data["power_settings"][setting] = value
        update(data)
        disabled(text)
    update(snapshot())
    expect(button).to_be_enabled()
    page.locator('[data-view="settings"]').click()
    page.locator(".power-config summary").click()
    page.locator("#power-capacity").fill("1200")
    page.locator('[data-view="power"]').click()
    disabled("Apply your UPS preferences")
    update(snapshot())
    disabled("Apply your UPS preferences")
    update({"availability": "unavailable"})
    disabled("live UPS")
    update(snapshot())
    expect(button).to_be_enabled()
    page.once("dialog", lambda dialog: dialog.dismiss())
    button.click()
    assert posts == []
    page.once("dialog", lambda dialog: dialog.accept())
    button.click()
    disabled("next UPS sample")
    update(snapshot())
    disabled("next UPS sample")
    assert posts == [{"action": "full", "revision": REVISION, "reference": REFERENCE}]
    active = snapshot("tracking", battery_percent=98, runtime_minutes=148,
                      estimate_confidence="low", direction="discharging")
    update(active)
    expect(page.locator("#battery-time")).to_have_text("2 h 28 min left")
    expect(button).to_be_hidden()
    expect(page.locator("#battery-charge")).to_have_text("98%")

    def sample(v):
        return {"state":"known","value":v}
    station = snapshot()
    station.update(bridge=dict(process=sample("active"),tcp_listener=sample(True),
                               tcp_connections=sample(1),tcp_idle=sample(False),
                               tcp_peers=sample(["192.0.2.2"])),
                   network=sample(["192.168.1.15"]),wifi_dbm=sample(-66),clock=sample("yes"),
                   recovery=sample({"mode":"lan","address":"192.168.50.1","ssid":"qFT8-Station"}),
                   audio={"usb_cards":sample([dict(capture=True,playback=True)])},
                   radio={"serial_candidates":sample(["ttyACM0"])},
                   system={k:sample(v) for k,v in dict(temperature_c=49.2,cpu_percent=23,
                           memory_used_percent=57,disk_used_percent=11,uptime_minutes=85,
                           memory_available_mib=209,disk_available_gib=15,load_1m=.56).items()})
    station["hardware"] = dict(board="Zero 2 W", interfaces={"i2c":["i2c-1"]})
    station["radio_diagnostics"] = dict(
        devices=dict(serial=[dict(node="ttyACM0",usb=None)],audio=[]),
        bridge_audio=dict(state="known",sinks=[dict(name="auto_null",null=True,
                          description="Dummy Output",state="IDLE")],
                          sources=[],default_sink="auto_null",default_source=None))
    update(station)
    for width in (320,375,768,1080):
        page.set_viewport_size({"width":width,"height":800})
        for view in ("overview","bridge","network","settings","update","power"):
            page.locator('[data-view="'+view+'"]').click()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (width,view)
    expect(page.locator("#audio-alert")).to_contain_text("unavailable")
    expect(page.locator("#radio-cards")).not_to_contain_text("ttyACM0")
    expect(page.locator("#details")).to_have_count(0)
    expect(page.locator("#interfaces")).to_contain_text("-66 dBm")
    expect(page.locator("#checks .ok")).to_have_count(7)
    data = dict(clients=1, sharing=True, client_version="3.47", health="ok", mode="FT8",
                band="15m", radio_mode="USB-D", cat="ok", frequency_hz=21074000,
                model="QRP Labs QMX", activity="receiving", input_open=True, output_open=True,
                level_dbfs=-77.8, encryption="on", serial_open=True, slot_decodes=14,
                recent_decodes=14, sample_rate=48000, offset_ms=2, tx_armed=False)
    station["information_server"] = sample(data)
    update(station)
    page.locator('[data-view="overview"]').click()
    expect(page.locator("#session-overview")).to_contain_text("14 decodes")
    expect(page.locator("#session-overview .signal-meter")).to_contain_text("-77.8 dBFS")
    update(dict(station, information_server=sample(dict(data,keyed=True))))
    expect(page.locator("#session-overview .transmitting")).to_contain_text("Transmitting")
    update(station)
    page.locator('[data-view="bridge"]').click()
    session = page.locator("#session")
    expect(session).to_contain_text("21.074")
    expect(session).to_contain_text("Receiving")
    expect(session.locator("meter")).to_have_count(1)
    for width in (320, 375, 768, 1080):
        page.set_viewport_size({"width":width,"height":900})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    station["information_server"] = sample(dict(clients=1, sharing=False, serial_open=True,
                                                 input_open=True, output_open=True, sample_rate=48000))
    update(station)
    expect(session).to_contain_text("Bridge only")
    expect(session).not_to_contain_text("21.074")
    expect(page.locator("#session-overview")).not_to_contain_text("14 decodes")
    expect(session.locator("meter")).to_have_count(0)
    station["information_server"] = sample(dict(clients=0))
    update(station)
    expect(session).to_contain_text("Waiting for client")
    expect(session).not_to_contain_text("Open")
    station.pop("information_server")
    update(station)
    expect(session).to_be_hidden()
    station["updates"] = dict(enabled=True, os_name="Trixie", commit="e7ec9bb3", jobs={
        key:dict(state="ready",label="3.47",revision="checked")
        for key in ("os","bridge","appliance")})
    update(station)
    for view, key in [("update","os"), ("update","appliance"), ("update","bridge")]:
        page.locator('[data-view="'+view+'"]').click()
        panel = page.locator("#update-"+key)
        expect(panel).to_be_visible()
        expect(panel.get_by_text("Install update")).to_be_disabled()
        expect(panel).to_contain_text("Disconnect client at 192.0.2.2")
    expect(page.locator("#bridge-cards")).to_contain_text("192.0.2.2")
    def change_password(target):
        page.locator('[data-view="settings"]').click()
        page.locator("#target").select_option(target)
        page.locator("#secret").fill("Sample-pass17")
        page.locator("#repeat").fill("Other-pass17")
        page.locator("#password-save").click()
        expect(page.locator("#password-result")).to_contain_text("match")
        page.locator("#repeat").fill("Sample-pass17")
        page.once("dialog", lambda dialog: dialog.accept())
        with page.expect_request("http://localhost/api/settings/password") as sent:
            page.locator("#password-save").click()
        assert sent.value.post_data_json == dict(target=target,password="Sample-pass17")
        expect(page.locator("#secret")).to_have_value("")
        expect(page.locator("#password-result")).to_contain_text("restarted" if target == "bridge" else "saved")

    station.update(identity=dict(browser_write=True), qft8_version="3.47")
    update(station)
    change_password("hotspot")
    page.locator("#target").select_option("bridge")
    expect(page.locator("#password-save")).to_be_disabled()
    station["recovery"] = sample(dict(mode="hotspot"))
    update(station)
    page.locator("#target").select_option("hotspot")
    expect(page.locator("#password-save")).to_be_disabled()
    page.locator('[data-view="update"]').click()
    station["bridge"].update(tcp_connections=sample(0),tcp_peers=sample([]))
    for idle, reason in [(False,"Connection closing"), (None,"Connection status unavailable"), (True,"")]:
        station["bridge"]["tcp_idle"] = sample(idle)
        update(station)
        for key in ("os","bridge","appliance"):
            panel = page.locator("#update-"+key)
            button = panel.get_by_text("Install update")
            if reason:
                expect(button).to_be_disabled()
                expect(panel).to_contain_text(reason)
            else:
                expect(button).to_be_enabled()
                expect(panel).not_to_contain_text("192.0.2.2")
    expect(page.locator("#bridge-cards")).not_to_contain_text("192.0.2.2")
    change_password("bridge")
    page.locator('[data-view="update"]').click()
    apply = page.locator("#update-bridge").get_by_text("Install update")
    expect(apply).to_be_enabled()
    page.once("dialog", lambda dialog: dialog.dismiss())
    apply.click()
    assert len(posts) == 3
    page.once("dialog", lambda dialog: dialog.accept())
    with page.expect_request("http://localhost/api/updates") as sent:
        apply.click()
    assert sent.value.post_data_json == dict(action="install", component="bridge",
                                            revision="checked", confirmed=True)
    update({"availability":"unavailable"})
    expect(page.locator(".meter")).to_have_count(0)
    expect(page.locator("#checks .ok")).to_have_count(0)
    assert not errors, errors


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        check(browser.new_page())
        browser.close()
    print("Power control browser checks passed.")
