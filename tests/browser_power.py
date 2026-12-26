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
#  Purpose:     Exercise console controls and radio telemetry in a browser.
#
# =============================================================================

"""Optional browser regression test. All requests are served by local fixtures."""

import io
import json
import sys
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from qft8_appliance import complications, paper, bridge_options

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
    busy = []
    errors = []
    current = snapshot("charging", direction="charging", battery_current_ma=487,
                       bus_voltage_v=4.196)

    def serve(route):
        path = route.request.url.removeprefix("http://localhost")
        if path in FILES:
            route.fulfill(path=ROOT / FILES[path])
        elif path == "/api/paper-catalogue":
            route.fulfill(json=complications.catalogue(complications.DEMO))
        elif path == "/api/paper-preview":
            png = io.BytesIO()
            paper.preview(current, route.request.post_data_json).save(png, format="PNG")
            route.fulfill(content_type="image/png", body=png.getvalue())
        elif path == "/api/settings/paper":
            route.fulfill(json=dict(revision="b"*32, **route.request.post_data_json.get("values",paper.DEFAULT)))
        elif path == "/api/status":
            route.fulfill(json=current)
        elif path == "/api/settings/bridge":
            data = route.request.post_data_json
            if data["action"] == "show-password":
                route.fulfill(json={"secret": "synthetic-reveal"})
                return
            cfg = data.get("options", bridge_options.DEFAULTS)
            route.fulfill(json=dict(name=data.get("name", "Field"), tx_volume=35,
                                    advanced=True, receivers=bridge_options.RECEIVERS, options=cfg,
                                    arguments=bridge_options.arguments(cfg, "[hidden]", 35),
                                    revision=REVISION, can_restore=True,
                                    schema={"version": 1, "name": {"option": "--name", "limit": 64},
                                            "tx_volume": {"option": "--tx-volume", "min": 1, "max": 100}}))
        elif path == "/api/installation-log":
            route.fulfill(content_type="text/plain", body="Installation complete")
        elif path == "/api/hardware-check":
            route.fulfill(content_type="application/zip", body=b"fixture")
        elif path == "/api/settings/light":
            route.fulfill(json=current["lighting"])
        elif path == "/api/control":
            route.fulfill(json={"revision":"confirmed"})
        elif path == "/api/updates":
            posts.append(route.request.post_data_json)
            if busy:
                route.fulfill(status=409, json={"error":busy.pop()})
            else:
                route.fulfill(json={"revision":"checked"})
        elif path in ("/api/settings/power", "/api/settings/password"):
            posts.append(route.request.post_data_json)
            route.fulfill(json={"revision":"accepted"})
        else:
            route.abort()

    page.on("pageerror", lambda error: errors.append(str(error)))
    page.route("**/*", serve)
    page.goto("http://localhost/")
    skip = page.locator('#skip-workspace')
    assert skip.bounding_box()['y'] < 0
    page.keyboard.press('Tab')
    expect(skip).to_be_focused()
    assert skip.bounding_box()['y'] >= 0
    page.keyboard.press('Enter')
    expect(page.locator('#overview h1')).to_be_focused()
    page.locator('[data-view="power"]').click()
    def update(data):
        nonlocal current
        current = data
        page.evaluate("s => render(s)", data)

    assert page.locator('input,select').evaluate_all(
        "fields=>fields.every(e=>e.labels.length || e.getAttribute('aria-label'))")
    expect(page.locator("#battery-full")).to_have_count(0)
    expect(page.locator("#battery-charge")).to_have_text("Charging")
    active = snapshot("tracking", battery_percent=98, runtime_minutes=148,
                      estimate_confidence="low", direction="discharging")
    update(active)
    expect(page.locator("#battery-time")).to_have_text("2 h 28 min left")

    expect(page.locator("#battery-charge")).to_have_text("98%")

    steady = snapshot("idle", direction="near_zero", battery_percent=98,
                      battery_current_ma=0, battery_power_w_estimate=0, bus_voltage_v=4.11)
    steady["recent"] = {"load":[dict(at=1800000000, watts=0, flow="near_zero")]}
    update(steady)
    expect(page.locator("#power-summary")).to_have_text("Battery steady")
    expect(page.locator("#load-log")).to_contain_text("0.00 W · Battery steady")

    from qft8_appliance import power_settings as ps
    x306 = snapshot()
    prefs = dict(ps.DEFAULT, profile=ps.X306, nominal_capacity_mah=3500)
    x306["power"] = dict(state="autonomous", value=None, hardware=ps.describe(prefs, False))
    x306["power_settings"].update(prefs, local_commissioned=False)
    x306["system"] = dict(power_health=dict(state="known", value=dict(
        undervoltage_supported=False, undervoltage_now=None, undervoltage_occurred=None, throttled_now=False)))
    update(x306)
    expect(page.locator("#battery-session")).to_be_hidden()
    expect(page.locator("#power-details")).to_be_hidden()
    expect(page.locator("#profile-power")).to_contain_text("Geekworm X306 V1.3")
    expect(page.locator("#profile-power")).to_contain_text("3500 mAh")
    expect(page.locator("#pi-power-reading")).to_contain_text("Undervoltage detection not supported on Pi Zero")
    page.locator('[data-view="overview"]').click()
    expect(page.locator("#overview-power")).to_contain_text("Check physical LEDs")
    page.locator('[data-view="settings"]').click()
    page.locator(".power-config > summary").click()
    expect(page.locator("#ups-profile")).to_have_value(ps.X306)
    expect(page.locator("#ups-capacity")).to_have_value("3500")
    expect(page.locator("#sensor-config")).to_be_hidden()
    assert page.locator('#ups-profile option[value="waveshare-c"]').evaluate("e=>e.disabled")
    page.locator("#ups-capacity").fill("3400")
    page.once("dialog", lambda dialog: dialog.accept())
    with page.expect_response(lambda r: r.url.endswith("/api/settings/power")):
        page.locator("#power-save").click()
    assert posts[-1]["profile"] == ps.X306 and posts[-1]["nominal_capacity_mah"] == 3400
    posts.clear()  # Isolate the later maintenance-request counting assertions.
    # Exercise actual narrow layout without replacing saved hardware preferences.
    page.set_viewport_size({"width":320,"height":800})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator(".power-config > summary").click()
    page.set_viewport_size({"width":1280,"height":720})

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
        for view in ("overview","bridge","network","settings","update","terminal","power"):
            page.locator('[data-view="'+view+'"]').click()
            expect(page.locator('[data-view][aria-current]')).to_have_attribute('aria-controls', view)
            skip.focus()
            page.keyboard.press('Enter')
            expect(page.locator('#'+view+' h1')).to_be_focused()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (width,view)
    # Exercise every disclosure, including the dynamically built gesture fields.
    page.locator('[data-view="settings"]').click()
    expect(page.locator('#settings summary .glyph')).to_have_count(9)
    page.locator('#settings details').evaluate_all('nodes=>nodes.forEach(n=>n.open=true)')
    expect(page.locator("#bridge-name")).to_have_value("Field")
    page.locator("#bridge-inspect").click()
    expect(page.locator("#bridge-preview")).to_contain_text("--name [hidden] --tx-volume 35")
    page.locator("#bridge-name").fill("--show-password")
    page.locator("#bridge-save").click()
    expect(page.locator("#bridge-result")).to_contain_text("hyphen")
    page.locator("#bridge-name").fill("Office")
    with page.expect_download() as download:
        page.locator("#bridge-export").click()
    assert json.loads(download.value.path().read_text()) == {"schema": 1, "tx_volume": 35}
    page.locator("#bridge-inspect").click()
    page.once("dialog", lambda dialog: dialog.accept())
    with page.expect_request("http://localhost/api/settings/bridge") as changed:
        page.locator("#bridge-save").click()
    assert changed.value.post_data_json == dict(action="apply", revision=REVISION,
                                                name="Office", tx_volume=35, confirmed=True, options=bridge_options.DEFAULTS)
    expect(page.locator("#bridge-result")).to_contain_text("Settings applied")
    expect(page.locator("#bo-receiver option")).to_have_count(22)
    page.locator("#bo-only").fill("QMX\n16d0:0afd")
    page.locator("#bo-mode").select_option("sdr")
    expect(page.locator("#bridge-volume")).not_to_be_visible()
    page.locator("#bo-receiver").select_option("kiwi")
    page.locator("#bo-host").fill("receiver.test")
    page.locator("#bo-rate").fill("48000")
    page.once("dialog", lambda dialog: dialog.accept())
    with page.expect_request("http://localhost/api/settings/bridge") as capture:
        page.locator("#bridge-save").click()
    opts = capture.value.post_data_json["options"]
    assert opts["only"] == ["QMX", "16d0:0afd"] and opts["mode"] == "sdr"
    expect(page.locator("#bridge-preview")).to_contain_text("--sdr kiwi:receiver.test,rate=48000")
    page.once("dialog", lambda dialog: dialog.accept())
    page.locator("#bo-show-password").click()
    expect(page.locator("#bo-secret")).to_have_text("synthetic-reveal")
    page.locator("#bo-show-password").click()
    expect(page.locator("#bo-secret")).to_have_text("")
    for width, appearance in [(320,'dark'),(375,'light'),(768,'dark'),(1080,'light')]:
        page.set_viewport_size(dict(width=width,height=800))
        page.emulate_media(color_scheme=appearance)
        assert page.evaluate("""() => document.documentElement.scrollWidth <= innerWidth &&
          [...document.querySelectorAll('#settings .field-row')].every(row =>
            !row.offsetWidth || row.scrollWidth <= row.clientWidth + 1)"""), width
    assert page.evaluate("""() => [...document.querySelectorAll('section input,section select')].every(el =>
        el.labels.length && fieldHelp[el.id]?.length>25 &&
        el.closest('.field-row').querySelector('button[type=button].help-dot'))""")
    for button in page.locator('#settings .help-dot:visible').all():
        button.focus()
        page.keyboard.press('Enter')
        expect(button).to_have_attribute('aria-expanded', 'true')
        expect(button).to_have_attribute('aria-describedby', 'guide-copy')
        expect(page.locator('#field-guide')).to_be_visible()
        tip = page.locator("#field-guide").bounding_box()
        anchor = button.bounding_box()
        assert min(abs(tip["y"] - anchor["y"] - anchor["height"]),
                   abs(anchor["y"] - tip["y"] - tip["height"])) <= 9
        assert len(page.locator('#guide-copy').inner_text()) > 25
        page.keyboard.press('Escape')
        expect(button).to_be_focused()
        expect(button).to_have_attribute('aria-expanded', 'false')
        assert button.get_attribute('aria-describedby') is None
    page.locator('#settings details').evaluate_all('nodes=>nodes.forEach(n=>n.open=false)')
    page.locator('[data-view="overview"]').click()
    help_button = page.locator('#cards .reading-help').first
    help_button.click()
    update(station)
    expect(help_button).to_be_focused()
    expect(help_button).to_have_attribute('aria-expanded', 'true')
    page.locator('#overview h1').click()
    expect(page.locator('#field-guide')).to_be_hidden()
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
    lane = page.locator('#session-overview .slot-lane')
    for mode,period in [('FT4','7.5 s'),('FT8','15 s'),('SSB',None),('OTHER',None)]:
        update(dict(station, observed_at=15, clock=sample('yes'),
                    information_server=sample(dict(data,mode=mode))))
        expect(lane).to_contain_text(mode)
        expect(lane.locator('svg')).to_have_count(int(bool(period)))
        if period:
            expect(lane).to_contain_text(period)
    update(dict(station,clock=sample('no')))
    expect(lane).to_contain_text('Waiting for clock')
    # Repeating the same warning must not trigger a new live announcement.
    assert page.evaluate('''() => {
      const warning = byId('faults').firstChild, network = byId('summary').firstChild;
      render(lastUpdates);
      return warning && network && warning === byId('faults').firstChild &&
        network === byId('summary').firstChild;
    }''')
    update(station)
    expect(page.locator("#session-overview .signal-meter")).to_contain_text("-77.8 dBFS")
    update(dict(station, information_server=sample(dict(data,activity="idle",tx_armed=True))))
    expect(page.locator("#session-overview")).to_contain_text("Idle")
    expect(page.locator("#session-overview")).to_contain_text("Armed")
    expect(page.locator("#session-overview .transmitting")).to_have_count(0)
    update(dict(station, information_server=sample(dict(data,keyed=True,activity="receiving"))))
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
    expect(page.locator("#session-overview")).to_contain_text("No reading")
    expect(page.locator("#session-overview")).not_to_contain_text("21.074")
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
        if not page.locator("#target").is_visible():
            page.locator("#passwords summary").click()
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
    expect(page.locator("#channel option")).to_have_text(["Current Release", "Beta Release"])
    station["qft8_version"] = "3.49"
    station["qft8_distribution"] = "Full distribution"
    station["updates"]["jobs"]["bridge"]["label"] = "3.49 · Dedicated bridge"
    update(station)
    expect(page.locator("#update-bridge")).to_contain_text("3.49 · Full distribution")
    expect(page.locator("#update-bridge")).to_contain_text("3.49 · Dedicated bridge available")

    station["bridge"].update(tcp_connections=sample(0),tcp_peers=sample([]))
    station["bridge"]["tcp_idle"] = sample(True)
    for reading, message in [(None, "Check qFT8 status"), (dict(clients=1), "Disconnect the qFT8 client"),
                             (dict(keyed=True), "Stop transmitting")]:
        station["information_server"] = sample(reading)
        update(station)
        expect(page.locator("#update-os")).to_contain_text(message)
        expect(page.locator("#update-os").get_by_text("Install update")).to_be_disabled()
    station["information_server"] = sample(dict(clients=1, maintenance_safe=True, tx_armed=False))
    update(station)
    expect(page.locator("#update-os").get_by_text("Install update")).to_be_disabled()
    station["bridge"].update(tcp_connections=sample(1), tcp_idle=sample(False))
    update(station)
    expect(page.locator("#update-os").get_by_text("Install update")).to_be_enabled()
    expect(page.locator("#recover-radio")).to_be_enabled()
    station["information_server"] = sample(dict(clients=1, maintenance_safe=True, tx_armed=True))
    update(station)
    expect(page.locator("#update-os").get_by_text("Install update")).to_be_disabled()
    expect(page.locator("#recover-radio")).to_be_disabled()
    station["bridge"].update(tcp_connections=sample(0))
    station["information_server"] = sample(dict(clients=0, maintenance_idle=True))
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
    assert len(posts) == 2
    busy.append("Maintenance busy: Network trial")
    page.once("dialog", lambda dialog: dialog.accept())
    page.locator("#force-update").click()
    expect(page.locator("#force-update")).to_have_text("Cancel wait")
    expect(page.locator("#force-update")).to_have_text("Force update", timeout=6500)
    assert posts[-1] == posts[-2] == dict(action="install", component="appliance",
                                        revision="checked", confirmed=True)
    page.once("dialog", lambda dialog: dialog.accept())
    with page.expect_request("http://localhost/api/updates") as sent:
        apply.click()
    assert sent.value.post_data_json == dict(action="install", component="bridge",
                                            revision="checked", confirmed=True)
    page.wait_for_function("() => !updateBusy")
    prior = station["information_server"]
    limited = dict(clients=1,maintenance_safe=False,operator_update=True,keyed=False,
                   tx_armed=None,activity=None,health="ok")
    station["information_server"]=sample(limited)
    station["bridge"].update(tcp_connections=sample(1),tcp_idle=sample(False))
    update(station)
    force=page.locator("#force-update")
    expect(force).to_be_enabled()
    expect(page.locator("#update-appliance").get_by_text("Install update")).to_be_disabled()
    expect(page.locator("#update-appliance")).to_contain_text("Limited client status")
    before=len(posts)
    page.once("dialog", lambda dialog: dialog.dismiss())
    force.click()
    assert len(posts)==before
    page.once("dialog", lambda dialog: dialog.accept())
    with page.expect_request("http://localhost/api/updates") as sent:
        force.click()
    assert sent.value.post_data_json==dict(component="appliance",action="install",confirmed=True,
                                           rf_inhibited=True,revision="checked")
    page.wait_for_function("() => !updateBusy")
    for change in [dict(keyed=True),dict(tx_armed=True),dict(operator_update=False)]:
        station["information_server"]=sample({**limited,**change})
        update(station)
        expect(force).to_be_disabled()
    station["information_server"]=prior
    station["bridge"].update(tcp_connections=sample(0),tcp_idle=sample(True))
    update(station)
    page.locator('[data-view="network"]').click()
    expect(page.locator("#station-checks")).to_be_visible()
    expect(page.locator("#station-links")).to_be_hidden()
    expect(page.locator("#addresses")).to_have_count(0)
    page.locator("#task-support").click()
    expect(page.locator("#station-checks")).to_be_hidden()
    with page.expect_download() as download:
        page.locator("#install-log").click()
    assert download.value.suggested_filename == "qFT8-install.log"
    page.locator("#hardware-case").select_option("audio")
    with page.expect_request("http://localhost/api/hardware-check") as report:
        page.locator("#check-hardware").click()
    assert report.value.post_data_json == {"case": "audio"}
    expect(page.locator("#hardware-download")).to_be_visible()
    page.locator("#hardware-case").select_option("inventory")
    expect(page.locator("#hardware-download")).to_be_hidden()
    station.update(lighting=dict(dim=0,shade=40,sleep=0,battery_sleep=-1,wake=True,revision=REVISION),
                   hardware_settings=dict(state="known",revision=REVISION,browser_write=True,
                     mode="configured",rotation=-1,origin=-1,width=240,height=240,grid=False,actions=None),
                   display_output=dict(state="active",light="on",buttons="ready"),
                   network_timing=[30,300], identity=dict(browser_write=True))
    update(station)
    page.locator('[data-view="settings"]').click()
    page.locator('#lighting summary').click()
    with page.expect_request("http://localhost/api/settings/light") as req:
        page.locator('#light-off').click()
    assert req.value.post_data_json["action"] == "off"
    update(station)
    page.locator('#sleep').select_option("300")
    with page.expect_request("http://localhost/api/settings/light") as req:
        page.locator('#light-save').click()
    assert req.value.post_data_json["prefs"]["sleep"] == 300
    station["display_output"]["light"] = "unsupported"
    update(station)
    expect(page.locator('#light-off')).to_be_disabled()
    station["paper"] = dict(paper.DEFAULT, revision="initial",
                            diagnostics=dict(reason="Panel settling", next_check=1797873357))
    station["display_output"].update(backend="epd-v4", revision=station["paper"]["revision"])
    update(station)
    page.locator('[data-view="network"]').click()
    page.locator('#task-support').click()
    expect(page.locator("#ep-test")).to_be_visible()
    page.once("dialog", lambda dialog: dialog.accept())
    with page.expect_request("http://localhost/api/settings/paper") as physical:
        page.locator("#ep-test").click()
    assert physical.value.post_data_json == dict(revision="initial", test=True)
    expect(page.locator("#ep-test-result")).to_contain_text("requested")
    station["paper"]["revision"] = "b"*32
    station["display_output"]["revision"] = "b"*32
    update(station)
    page.locator('[data-view="settings"]').click()
    page.locator("#paper > summary").click()
    expect(page.locator("#paper > summary svg.glyph")).to_be_visible()
    expect(page.locator("#ep-support")).to_be_hidden()
    expect(page.locator("#paper-timing,#ep-source,#ep-diagnostics,#paper #ep-test")).to_have_count(0)
    expect(page.locator("#paper")).not_to_contain_text("Panel settling")
    expect(page.locator("#ep-areas button")).to_have_text(list("123456"))
    expect(page.locator("#ep-caption")).to_contain_text("Layout preview")
    expect(page.locator("#ep-interval")).to_have_value("15")
    expect(page.locator("#ep-test")).to_be_enabled()
    for area in "ABCDEF":
        page.locator("#area-" + area).press("Enter")
        expect(page.locator("#area-" + area)).to_have_attribute("aria-pressed", "true")
        page.locator("#ep-choice").select_option("off")
    expect(page.locator("#ep-test")).to_be_disabled()
    page.locator("#ep-cancel").click()
    expect(page.locator("#ep-choice")).to_have_value("armed")
    page.locator("#ep-image[src]").wait_for()
    expect(page.locator("#ep-areas button")).to_have_text(list("123456"))
    page.locator("#target-D").click()
    page.locator("#ep-choice").select_option("bars")
    expect(page.locator("#ep-label")).to_have_text("Area 4 content")
    expect(page.locator("#area-D")).to_have_text("4")
    expect(page.locator("#area-D")).to_have_attribute("aria-label", "Area 4, Wi-Fi bars")
    page.locator("#ep-interval").select_option("30")
    page.locator("#ep-flip").check()
    page.once("dialog", lambda dialog: dialog.accept())
    with page.expect_request("http://localhost/api/settings/paper") as request:
        page.locator("#ep-save").click()
    assert request.value.post_data_json["values"] == dict(
        paper.DEFAULT, slots=dict(paper.DEFAULT["slots"], D="bars"), interval=30, flip=True)
    expect(page.locator("#ep-note")).to_contain_text("saved")
    page.locator("#ep-defaults").click()
    expect(page.locator("#ep-interval")).to_have_value("15")
    page.locator("#ep-cancel").click()
    expect(page.locator("#ep-interval")).to_have_value("30")
    page.locator("#paper > summary").click()
    page.locator('[data-view="network"]').click()
    page.locator('#task-links').click()
    page.locator('#retry-delay').select_option("0")
    with page.expect_request("http://localhost/api/control") as req:
        page.locator('#timing-save').click()
    assert req.value.post_data_json["values"] == [30,0]
    # Finish the visible save and its status refresh before measuring hidden polls.
    page.wait_for_function("() => !timingBusy && !busy")
    page.evaluate("Object.defineProperty(document,'hidden',{value:true,configurable:true})")
    page.wait_for_function("() => document.hidden && !busy")
    update({"availability":"unavailable"})
    expect(page.locator(".meter")).to_have_count(0)
    expect(page.locator("#checks .ok")).to_have_count(0)
    requests=[]
    page.on("request",lambda req:requests.append(req.url))
    page.evaluate("() => poll()")
    assert not requests,requests
    assert not errors, errors


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        check(browser.new_page())
        browser.close()
    print("Power control browser checks passed.")
