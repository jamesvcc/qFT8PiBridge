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
#  Purpose:     Render one status model to interchangeable displays.
#
# =============================================================================

"""Read the local snapshot without a web server or radio device handle."""

import argparse
import hashlib
import json
import os
import io
import subprocess
import signal
import sys
import time
from pathlib import Path

from .status import ROOT
from .display_input import GPIOButtons, Navigation, input_profile

SNAPSHOT = Path("/run/qft8-appliance/status.json")
TOKENS = json.loads((ROOT / "assets/brand/tokens.json").read_text())


def read_snapshot(path=SNAPSHOT, now=None):
    try:
        record = json.loads(path.read_text())
        if type(record["monotonic"]) not in (int, float):
            raise ValueError("Invalid sample clock")
        json.dumps(record, allow_nan=False)
        age = (time.monotonic() if now is None else now) - record["monotonic"]
        if 0 <= age <= 12 and record["status"]["schema"] == 1:
            return dict(record["status"], availability="current")
        if age > 12:
            return {"availability": "unavailable", "reason": "stale"}
    except (OSError, ValueError, KeyError, TypeError, RecursionError, OverflowError):
        pass
    return {"availability": "unavailable"}


def rows(status):
    if status.get("availability") != "current":
        return "Information unavailable", [
            ("Status", "Stale" if status.get("reason") == "stale" else "Unavailable"),
            ("Radio", "Not verified"),
        ], "Check console"
    process = value(status, "bridge", "process")
    serial = value(status, "radio", "serial_candidates")
    cards = value(status, "audio", "usb_cards")
    info = value(status, "information_server") or {}
    link = live_link(status)
    note = ""
    if info.get("keyed") is True:
        title, note = "Transmitting", "Leave station connected"
    elif info.get("health") == "fault":
        title = "Bridge fault"
        note = "Client closed connection" if info.get("client_closed") else "Client link lost" if any(x.get("active") for x in info.get("faults", [])) else "Check bridge status"
    elif process != "active":
        title, note = "Check bridge", "See Station diagnostics"
    elif link.get("mode") == "Hotspot":
        title, note = "Maintenance hotspot", link.get("ssid") or "Unknown"
    else:
        title = "Station overview"
        note = "TX armed" if info.get("tx_armed") else ""
    def detected(items):
        return "Unknown" if items is None else "Detected" if items else "None detected"
    count = info.get("clients")
    return title, [
        ("Bridge", info.get("health") or process or "Unknown"),
        ("USB serial", detected(serial)), ("USB audio", detected(cards)),
        ("Clients", str(count)) if count is not None else
        ("TCP peers", str(value(status, "bridge", "tcp_connections"))
         if value(status, "bridge", "tcp_connections") is not None else "Unknown"),
        ("Address", link.get("address") or ("Offline" if link.get("mode") == "Offline" else "Unknown")),
    ], note


def live_link(status):
    link = value(status, "connection")
    if link is not None:
        return link
    recovery = value(status, "recovery") or {}
    addresses = value(status, "network")
    if recovery.get("mode") == "hotspot" and recovery.get("address") in (addresses or []):
        return dict(recovery, mode="Hotspot")
    if addresses:
        return dict(mode="LAN", address=addresses[0])
    return dict(mode="Offline" if addresses == [] else "Unknown")


PAGES = ("overview", "radio", "network", "system", "power")


def value(status, *keys):
    item = status
    for key in keys:
        if not isinstance(item, dict):
            return None
        item = item.get(key)
    return item.get("value") if isinstance(item, dict) and item.get("state", "known") == "known" else None


def page_for(status, elapsed, interval=8, requested="auto"):
    if status.get("availability") != "current":
        return "overview"
    if value(status, "bridge", "process") != "active":
        return "overview"
    recovery = value(status, "recovery") or {}
    if requested in ("join", "console"):
        return requested
    if (value(status, "connection") is None and recovery.get("mode") == "hotspot") or value(status, "network") == []:
        return "network"
    pages = available_pages(status)
    return pages[int(max(0, elapsed) // interval) % len(pages)] if requested == "auto" else requested


def available_pages(status):
    return PAGES if status.get("power", {}).get("state") in ("known", "unavailable") else PAGES[:-1]


def power_indicator(status):
    """Compact measured voltage and direction; show estimates only with a reference."""
    if status.get("availability") != "current":
        return None
    if status.get("power", {}).get("state") not in ("known", "unavailable"):
        return None
    power = value(status, "power") or {}
    voltage = power.get("bus_voltage_v")
    if not isinstance(voltage, (int, float)):
        return ("UPS ?", "muted")
    if power.get("low_voltage_warning") is True:
        return (f"!{voltage:.2f}V", "warning")
    direction = power.get("direction")
    prefix, colour = {"charging": ("+", "success"), "discharging": ("-", "highlight"),
                      "near_zero": ("", "muted")}.get(direction, ("?", "muted"))
    percent = power.get("battery_percent")
    estimate = f" ~{percent}%" if type(percent) is int else ""
    return (f"{prefix}{voltage:.2f}V{estimate}", colour)


def page_rows(status, page):
    if status.get("availability") != "current" or page == "overview":
        return rows(status)

    def fmt(v, suffix=""):
        return "Unknown" if v is None else str(v) + suffix

    if page == "radio":
        info = value(status, "information_server")
        if info and info.get("clients") == 1:
            def stream(key):
                return {True: "Open", False: "Closed"}.get(info.get(key), "Unknown")

            if info.get("sharing") is True:
                hz = info.get("frequency_hz")
                title = f"{hz/1e6:.6f}".rstrip("0").rstrip(".") + " MHz" if hz else "qFT8 radio"
                mode = " ".join(filter(None, (info.get("band"), info.get("mode"), info.get("radio_mode"))))
                return title, [
                    ("Mode", mode or "Unknown"), ("CAT", info.get("cat") or "Unknown"),
                    ("Audio", "Clipping" if info.get("clipping") else "Closed" if info.get("input_open") is False else fmt(info.get("level_dbfs"), " dBFS")),
                    ("Last slot", fmt(info.get("slot_decodes"))),
                    ("10 min", fmt(info.get("recent_decodes"))),
                ], "Transmitting" if info.get("keyed") else info.get("activity") or ""
            return "Client connected", [
                ("Serial", stream("serial_open")), ("Capture", stream("input_open")),
                ("Playback", stream("output_open")),
                ("Sample rate", fmt(info.get("sample_rate"), " Hz")),
                ("Encryption", info.get("encryption") or "-"),
            ], "Transmitting" if info.get("keyed") else ("Bridge only" if info.get("sharing") is False else "Sharing unknown")
        serial = value(status, "radio", "serial_candidates")
        cards = value(status, "audio", "usb_cards")
        capture = None if cards is None else any(c.get("capture") for c in cards)
        playback = None if cards is None else any(c.get("playback") for c in cards)
        missing = "No client" if info and info.get("clients") == 0 else "Unknown"
        return "Radio interfaces", [
            ("Serial", ", ".join(serial) if serial else ("None" if serial == [] else "Unknown")),
            ("Capture", "Unknown" if capture is None else "Detected" if capture else "None"),
            ("Playback", "Unknown" if playback is None else "Detected" if playback else "None"),
            ("CAT", value(status, "radio", "cat") or missing),
            ("Model", value(status, "radio", "model") or missing),
        ], "Check bridge" if info and info.get("health") == "fault" else ""
    if page == "network":
        link = live_link(status)
        recovery = value(status, "recovery") or {}
        mode, address = link["mode"], link.get("address")
        hotspot = mode == "Hotspot"
        absent = "Offline" if mode == "Offline" else "Unknown"
        ssid = link.get("ssid") or ("N/A" if mode in ("Ethernet", "LAN", "Offline") else "Unknown")
        return status.get("button_notice") or ("Maintenance hotspot" if hotspot else "Network"), [
            ("Mode", mode), ("Address", address or absent), ("SSID", ssid),
            ("Console", address + ":8080" if address else absent),
            ("Linked", fmt(recovery.get("associated"))) if hotspot else ("UTC sync", fmt(value(status, "clock"))),
        ], ("Keep connection?" if status.get("network_trial") else
            fmt(value(status, "wifi_dbm"), " dBm") if mode == "Wi-Fi" else
            ("Field hotspot" if recovery.get("manual") else "Auto recovery" if recovery.get("manual") is False else "") if hotspot else "")
    if page == "power":
        power = value(status, "power") or {}
        if not power:
            state = status.get("power", {}).get("state")
            return "Power status", [("UPS", {"not_configured":"Not set", "unavailable":"Unavailable",
                                             "stale":"Stale"}.get(state, "Unknown"))], "Check Power in console"
        direction = {"near_zero": "Near zero", "charging": "Charging",
                     "discharging": "Discharging"}.get(power.get("direction"), "Unavailable")
        return "Power status", [
            ("Voltage", fmt(power.get("bus_voltage_v"), " V")),
            ("Direction", direction),
            ("Current", fmt(power.get("battery_current_ma"), " mA")),
            ("Est. charge", fmt(power.get("battery_percent"), "%")),
            ("Est. time", fmt(power.get("runtime_minutes"), " min")),
        ], ("Low voltage - advisory only." if power.get("low_voltage_warning") is True else
            "Confirm shunt calibration." if power and power.get("shunt_ohms") is None else
            "" if power else "Waiting for monitor.")
    system = status.get("system", {})
    def metric(key, suffix=""):
        return fmt(value(system, key), suffix) if key in system else "Unknown"
    return "System health", [
        ("CPU temp", metric("temperature_c", " C")),
        ("RAM free", metric("memory_available_mib", " MiB")),
        ("Load 1m", metric("load_1m")),
        ("Disk free", metric("disk_available_gib", " GiB")),
        ("Uptime", metric("uptime_minutes", " min")),
    ], ""


def splash_asset(width, height):
    if min(width, height) < 128:
        raise ValueError("Display must be at least 128 x 128 pixels.")
    if width / height >= 1.4:
        name = "landscape"
    elif height / width >= 1.4:
        name = "portrait"
    elif min(width, height) < 200:
        name = "compact"
    else:
        name = "square"
    return ROOT / "assets/brand" / ("splash-" + name + ".svg")


def render_splash(width, height):
    """Rasterise local vector artwork once, at the actual display geometry."""
    from PIL import Image, ImageDraw, ImageFont

    asset = splash_asset(width, height)
    palette = TOKENS["theme"]["dark"]
    scale = min(width, height) / 240
    reserved = max(18, round(28 * scale))
    try:
        png = subprocess.check_output(
            ["rsvg-convert", "--keep-aspect-ratio", "--width", str(width),
             "--height", str(height - reserved), str(asset)], timeout=10)
    except FileNotFoundError as exc:
        raise RuntimeError("Install librsvg2-bin for the branded display.") from exc
    with Image.open(io.BytesIO(png)) as source:
        mark = source.convert("RGBA")
    image = Image.new("RGB", (width, height), palette["background"])
    image.paste(mark, ((width - mark.width) // 2,
                      (height - reserved - mark.height) // 2), mark)
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        max(8, round(10 * scale)))
    draw.text((width // 2, height - reserved // 2), "Starting display...",
              font=font, fill=palette["muted"], anchor="mm")
    return image


def status_signal(label, reading):
    """Pair colour with a glyph. Neutral numbers carry no implied health."""
    if reading in ("failed", "fault", "error", "Clipping"):
        return "error", "×"
    if reading in ("Unknown", "Unavailable", "Stale", "Not reported", "-"):
        return "muted", "?"
    if reading in ("None detected", "None", "Closed", "no", "Offline", "degraded"):
        return "warning", "!"
    if reading in ("active", "Detected", "yes", "Open", "ok", "Wi-Fi", "Ethernet", "Hotspot"):
        return "success", "✓"
    if label == "CAT" and reading != "No client":
        return "warning", "!"
    return "text", ""


def hdmi_model(status):
    """Only visible data enters the redraw key. Never retain stale radio readings."""
    if status.get("availability") != "current":
        return ("Station unavailable", "Check the console", "warning", "", ())
    info = value(status, "information_server") or {}
    active = value(status, "bridge", "process") == "active"
    shared = active and info.get("clients") == 1 and info.get("sharing") is True
    _, _, note = rows(status)
    error = not active or info.get("health") == "fault"
    tx = info.get("keyed") is True or info.get("activity") == "transmitting"
    armed = info.get("tx_armed") is True
    if tx:
        state = "Transmitting"
    elif error:
        state = "Bridge fault" if active else "Check bridge"
    elif armed:
        state = "TX armed"
    elif info.get("clients") == 0:
        state = "Waiting for client"
    elif shared:
        state = str(info.get("activity") or "Connected").capitalize()
    else:
        state = "Bridge only" if info.get("sharing") is False else "Status unknown"
    tone = "error" if tx or error else "warning" if armed else "accent"
    radio, readings, _ = page_rows(status, "radio")
    if error or not shared:
        radio = "qFT8 bridge"
        if not active:
            readings = []
    fields = dict(readings)
    link = live_link(status)
    address = link.get("address")
    power = power_indicator(status)
    clock = value(status, "clock")
    power_label = {"charging": "Charging", "discharging": "On battery"}.get(
        (value(status, "power") or {}).get("direction"), "Power")
    if (value(status, "power") or {}).get("low_voltage_warning"):
        power_label = "Low voltage"
    cards = [
        ("Bridge", ("Healthy" if info.get("health") == "ok" else info.get("health") or "Unknown") if active else "Check service",
         "error" if error else "success" if info.get("health") == "ok" else "muted"),
        ("UTC sync", {"yes": "In sync", "no": "Check clock"}.get(clock, "Unknown"),
         "success" if clock == "yes" else "warning"),
        (power_label, power[0].lstrip("+-") if power else "No monitor", power[1] if power else "muted"),
    ]
    if shared and not error:
        cards += [("CAT", "Connected" if fields["CAT"] == "ok" else fields["CAT"], "success" if fields["CAT"] == "ok" else "warning"),
                  ("Audio in", fields["Audio"], "warning" if fields["Audio"] in ("Closed", "Clipping") else "text"),
                  ("Decodes · 10 min", fields["10 min"], "text")]
    else:
        cards += [("Clients", str(info.get("clients", "Unknown")) if active else "Unknown", "text"),
                  ("Serial", fields.get("Serial", "Unknown") if not shared else "Unknown", "text"),
                  ("Audio in", fields.get("Capture", "Unknown"), "text")]
    cards += [("Network", link["mode"], "accent"),
              ("Console", str(address)+":8080" if address else "No address", "text")]
    detail = fields.get("Mode", "") if shared and not error else note
    if armed and not tx and error:
        detail = "TX armed · " + detail
    return radio, state, tone, detail, tuple(cards)


def hdmi_image(model, width, height):
    """Scale from a 16:9 canvas. Keep the two address tiles wide on 4:3 displays."""
    from PIL import Image, ImageDraw, ImageFont
    palette = TOKENS["theme"]["dark"]
    image = Image.new("RGB", (width, height), palette["background"])
    draw = ImageDraw.Draw(image)
    title, state, tone, detail, cards = model
    scale = min(width / 1280, height / 720)
    pad = max(3, round(38 * scale))
    gap = max(2, round(16 * scale))

    def line(x, y, text, size, ink, space, bold=False):
        name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/"+name,
                                  max(7, round(size * scale)))
        text = str(text)[:128]
        while font.size > max(7, round(17 * scale)) and draw.textlength(text, font=font) > space:
            font = font.font_variant(size=font.size-1)
        if draw.textlength(text, font=font) > space:
            while text and draw.textlength(text+"…", font=font) > space:
                text = text[:-1]
            text += "…"
        draw.text((x, y), text, fill=palette[ink], font=font, anchor="lm")

    usable = width - pad*2
    line(pad, height*.07, "qFT8PiBridge", 26, "muted", usable*.48, True)
    line(width//2, height*.07, state, 32, tone, usable*.5, True)
    line(pad, height*.195, title, 78, "heading", usable, True)
    line(pad, height*.30, detail, 31, "accent", usable)
    for i, (label, reading, colour) in enumerate(cards):
        count = 3 if i < 6 else 2
        row, col = divmod(i, 3) if i < 6 else (2, i-6)
        w = (usable + gap) / count
        h = (height*.65 - pad + gap) / 3
        x, y = round(pad+col*w), round(height*.35+row*h)
        draw.rounded_rectangle((x,y,x+w-gap,y+h-gap), radius=gap, fill=palette["panel"])
        line(x+gap, y+(h-gap)*.29, label, 22, "muted", w-3*gap)
        line(x+gap, y+(h-gap)*.68, reading, 34, colour, w-3*gap, True)
    return image


def render(status, width, height, page="overview", phase=0):
    from PIL import Image, ImageDraw, ImageFont

    if width < 128 or height < 128:
        raise ValueError("This first renderer requires at least 128 x 128 pixels.")
    palette = TOKENS["theme"]["dark"]
    image = Image.new("RGB", (width, height), palette["background"])
    draw = ImageDraw.Draw(image)
    scale = min(width / 240, height / 240)
    pad = max(5, round(10 * scale))
    font_root = Path("/usr/share/fonts/truetype/dejavu")

    def font(size, bold=False):
        return ImageFont.truetype(str(font_root / ("DejaVuSans-Bold.ttf" if bold else
                                  "DejaVuSans.ttf")), max(8, round(size * scale)))

    def text_line(x, y, text, size, colour, bold=False, max_width=None):
        chosen = font(size, bold)
        limit = max_width if max_width is not None else width - x - pad
        while chosen.size > 8 and draw.textlength(str(text), font=chosen) > limit:
            chosen = chosen.font_variant(size=chosen.size-1)
        text = str(text)
        if draw.textlength(text, font=chosen) > limit:
            while text and draw.textlength(text + "…", font=chosen) > limit:
                text = text[:-1]
            text += "…"
        draw.text((x, y), text, font=chosen, fill=colour)

    title, values, note = page_rows(status, page)
    indicator = power_indicator(status)
    power = (value(status, "power") or {}) if indicator else {}
    percent = power.get("battery_percent")
    charging = power.get("direction") == "charging"
    warning = power.get("low_voltage_warning")
    hero = page == "power" and power.get("bus_voltage_v") is not None

    def battery(cx, cy, size):
        h = max(5, round(size * scale))
        x, y = cx - h, cy - h // 2
        stroke = max(1, h // 18)
        ink = palette["warning" if warning else "success" if charging else "accent"]
        draw.rounded_rectangle((x, y, x+2*h, y+h), radius=h//6,
                               outline=ink, width=stroke)
        draw.rectangle((x+2*h, y+h//3, x+2*h+2*stroke, y+2*h//3), fill=ink)
        if warning or (not charging and percent is None):
            draw.text((cx, cy), "!" if warning else "?", font=font(size*.72, True),
                      anchor="mm", fill=ink)
        elif charging:
            draw.polygon([(x+round(u*h), y+round(v*h)) for u, v in
                          [(1.16,.12), (.7,.56), (1,.56), (.84,.88), (1.3,.42), (1,.42)]],
                         fill=ink)
            if hero:
                for i in range(3):
                    left = x + round((1.39 + i*.17)*h)
                    draw.line([(left, cy-h//7), (left+h//11, cy), (left, cy+h//7)],
                              fill=ink if i == phase else palette["border"], width=stroke)
        elif percent:
            inset = 2*stroke
            extent = round((2*h-2*inset)*min(100, max(0, percent))/100)
            draw.rounded_rectangle((x+inset, y+inset, x+inset+extent, y+h-inset),
                                   radius=min(extent//2, h//10), fill=ink)

    if indicator and not hero:
        label = f"{percent}%" if percent is not None and not warning else ""
        right = width - pad - round(draw.textlength(label, font=font(11, True)))
        space = right - 2*pad - round(34*scale)
        identity = "qFT8PiBridge | G5JCC"
        if draw.textlength(identity, font=font(11, True)) > space:
            identity = "qFT8"
        text_line(pad, pad, identity, 11, palette["accent"], True, max_width=space)
        battery(right-round(17*scale), pad+round(8*scale), 12)
        draw.text((right, pad), label, font=font(11, True), fill=palette["heading"])
    else:
        text_line(pad, pad, "qFT8PiBridge | G5JCC", 11, palette["accent"], True)
    y = pad + round(26 * scale)
    draw.line((pad, y, width - pad, y), fill=palette["border"])
    if hero:
        cx, cy = width//2, (height+y)//2
        battery(cx, cy-round(44*scale), 68)
        state = {"charging": "Charging", "near_zero": "Idle",
                 "discharging": "Discharging"}.get(power.get("direction"), "No reading")
        headline = "Low voltage" if warning else f"{percent}%" if percent is not None else state
        headline_font = font(22 if len(headline) > 8 else 26, True)
        while draw.textlength(headline, font=headline_font) > width-2*pad and headline_font.size > 8:
            headline_font = headline_font.font_variant(size=headline_font.size-1)
        draw.text((cx, cy+round(23*scale)), headline, anchor="mm", font=headline_font,
                  fill=palette["warning" if warning else "heading"])
        minutes = power.get("runtime_minutes")
        detail = ""
        if minutes is not None and not warning:
            hours, mins = divmod(minutes, 60)
            detail = (f"{hours}h " if hours else "") + f"{mins}m left"
        elif power.get("bus_voltage_v") is not None:
            detail = f'{power["bus_voltage_v"]:.2f} V'
        if not warning and percent is not None:
            detail = state + (" · " + detail if detail else "")
        detail_font = font(14)
        while draw.textlength(detail, font=detail_font) > width-2*pad and detail_font.size > 8:
            detail_font = detail_font.font_variant(size=detail_font.size-1)
        draw.text((cx, cy+round(62*scale)), detail, anchor="mm",
                  font=detail_font, fill=palette["text"])
        return image
    if status.get("availability") == "current":
        pages = available_pages(status)
        dot = max(1, round(2.5*scale))
        for index, name in enumerate(pages):
            cx = round(width/2 + (index-(len(pages)-1)/2)*13*scale)
            cy = height-pad
            draw.ellipse((cx-dot, cy-dot, cx+dot, cy+dot),
                         fill=palette["accent" if page == name else "border"])
        if page == "system":
            for i, (label, key) in enumerate((("CPU", "cpu_percent"), ("RAM", "memory_used_percent"),
                                             ("Disk", "disk_used_percent"), ("Temp", "temperature_c"))):
                level = value(status, "system", key)
                top = y + round((19+i*42)*scale)
                text_line(pad, top, label, 14, palette["heading"], True)
                reading = ("Unavailable" if status.get("system", {}).get(key, {}).get("state") == "unavailable" else "Unknown") if level is None else f"{level:.0f}" + (" C" if i == 3 else "%")
                draw.text((width-pad, top), reading, font=font(14), anchor="ra", fill=palette["text"])
                top += round(23*scale)
                bar = max(2, round(6*scale))
                if level is None:
                    continue
                draw.rounded_rectangle((pad, top, width-pad, top+bar), bar//2, fill=palette["border"])
                if level > 0:
                    end = pad + round((width-2*pad)*min(1,level/100))
                    draw.rounded_rectangle((pad, top, end, top+bar), bar//2, fill=palette["accent"])
            return image
    y += round(8 * scale)
    text_line(pad, y, title, 16, palette["error" if "fault" in title else "heading"], True)
    y += round(29 * scale)
    for label, reading in values:
        colour, symbol = status_signal(label, reading)
        if width < 170:
            label = {"USB serial": "Serial", "USB audio": "Audio", "Last slot": "Slot",
                     "UTC sync": "Sync", "Address": "IP", "Console": "Web"}.get(label, label)
        r = max(4, round(7*scale))
        cx, cy = pad+r, y+round(8*scale)
        if symbol:
            draw.ellipse((cx-r, cy-r, cx+r, cy+r), fill=palette[colour])
            draw.text((cx, cy), symbol, anchor="mm", font=font(10, True), fill=palette["background"])
        split = max(pad+2*r+4, round(width*.41))
        text_line(pad+2*r+3, y, label, 12, palette["muted"], max_width=split-pad-2*r-6)
        text_line(split, y, reading, 12, palette[colour], True)
        y += round(24*scale)
    if page == "radio":
        info = value(status, "information_server") or {}
        level = info.get("level_dbfs")
        if info.get("sharing") and level is not None:
            bar = max(2, round(5 * scale))
            end = pad + round((width - 2*pad) * max(0, min(1, (level + 90)/90)))
            draw.rectangle((pad, y, width-pad, y+bar), fill=palette["border"])
            if end > pad:
                draw.rectangle((pad, y, end, y+bar), fill=palette["warning" if info.get("clipping") else "accent"])
    text_line(pad, min(y + pad, height - round(21 * scale)), note, 10,
              palette["highlight"])
    return image


class ImageDriver:
    def __init__(self, output, width, height):
        self.output = Path(output)
        self.width, self.height = width, height

    def present(self, image):
        temporary = self.output.with_suffix(".tmp.png")
        image.save(temporary, "PNG")
        os.replace(temporary, self.output)

    def close(self):
        pass


def connected_hdmi(root=Path("/sys/class/drm")):
    for path in sorted(root.glob("card*-HDMI-A-*/status")):
        index = path.parent.name.split("-")[0][4:]
        if index.isdecimal() and path.read_text().strip() == "connected":
            return index
    return None


class HDMIDriver:
    """Native OS window. On Lite, SDL KMSDRM must be independently qualified."""

    def __init__(self):
        # Lite has no window server. Select the connector's DRM card, which
        # can differ from card0 on a Pi 5. Never count a dummy window as HDMI.
        direct = not (os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY"))
        if direct:
            card = connected_hdmi()
            if card is None:
                raise RuntimeError("Waiting for an HDMI monitor")
            os.environ.update(SDL_VIDEODRIVER="kmsdrm", SDL_KMSDRM_DEVICE_INDEX=card)
        import pygame
        self.pygame = pygame
        try:
            pygame.display.init()
            if direct and pygame.display.get_driver().lower() != "kmsdrm":
                raise RuntimeError("Direct HDMI output unavailable")
            self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        except (pygame.error, RuntimeError) as exc:
            pygame.display.quit()
            raise RuntimeError("Cannot open HDMI display") from exc
        self.width, self.height = self.screen.get_size()
        pygame.mouse.set_visible(False)

    def present(self, image):
        surface = self.pygame.image.fromstring(image.tobytes(), image.size, "RGB")
        self.screen.blit(surface, (0, 0))
        self.pygame.display.flip()

    def close(self):
        self.pygame.display.quit()

    def should_exit(self):
        return any(event.type == self.pygame.QUIT or
                   (event.type == self.pygame.KEYDOWN and
                    event.key == self.pygame.K_ESCAPE)
                   for event in self.pygame.event.get())


class NullDriver:
    width = height = 128

    def present(self, image):
        pass

    def close(self):
        pass


def alignment_grid(width, height):
    from PIL import Image, ImageDraw
    image = Image.new("RGB", (width, height), "#0b2035")
    draw = ImageDraw.Draw(image)
    for i in range(1, 8):
        draw.line((width*i//8, 0, width*i//8, height), "#486678")
        draw.line((0, height*i//8, width, height*i//8), "#486678")
    draw.rectangle((0, 0, width-1, height-1), outline="white", width=2)
    for x, y, label, colour in [(4,4,"TL","red"),(width-28,4,"TR","green"),
                                 (4,height-28,"BL","blue"),(width-28,height-28,"BR","purple")]:
        draw.rectangle((x,y,x+23,y+23),fill=colour)
        draw.text((x+5,y+5),label,fill="white")
    draw.text((width//2-12,8),"TOP",fill="white")
    draw.ellipse((width//2-15,height//2-15,width//2+15,height//2+15),outline="white")
    return image


class ManagedOutput:
    """Switch between local hardware, image and null without changing wiring."""

    def __init__(self, factory, output, backend, initial=None):
        self.factory, self.output, self.local_backend = factory, output, backend
        self.driver = None
        self.revision = None
        self.mode = "configured"
        self.backend = backend
        self.state = "active"
        initial = initial or {"mode": "configured", "rotation": -1, "width": 240, "height": 240}
        self.configure(initial, initial.get("revision"))

    @property
    def width(self):
        return self.driver.width

    @property
    def height(self):
        return self.driver.height

    @property
    def can_sleep(self):
        return getattr(self.driver, "can_sleep", False)

    def set_sleep(self, sleeping):
        if self.can_sleep:
            self.driver.set_sleep(sleeping)

    def should_exit(self):
        return getattr(self.driver, "should_exit", lambda: False)()

    def present(self, image):
        self.driver.present(image)

    def close(self):
        if self.driver is not None:
            driver, self.driver = self.driver, None
            driver.close()

    def configure(self, prefs, revision):
        self.close()
        self.preferences = prefs
        self.retry_at = time.monotonic() + 15
        self.grid = prefs.get("grid", False)
        self.mode = prefs["mode"]
        self.actions = prefs.get("actions")
        self.revision = revision
        self.state = "active"
        try:
            Path(self.output).unlink(missing_ok=True)
            if self.mode == "configured":
                self.driver = (self.factory(prefs["rotation"], prefs["origin"])
                               if self.local_backend == "st7789" and prefs.get("origin", -1) != -1
                               else self.factory(prefs["rotation"]))
                self.backend = self.local_backend
            elif self.mode == "image":
                self.driver = ImageDriver(self.output, prefs["width"], prefs["height"])
                self.backend = "image"
            else:
                self.driver = NullDriver()
                self.backend = "none"
        except (OSError, ValueError, RuntimeError, ImportError) as exc:
            print("Display selection failed; virtual fallback:", str(exc), file=sys.stderr)
            self.driver = ImageDriver(self.output, 240, 240)
            self.backend = "image"
            self.state = "fallback"

    def report(self, path=Path("/run/qft8-display/hardware.json")):
        from .settings import atomic
        try:
            atomic(path, json.dumps({"monotonic": time.monotonic(), "mode": self.mode,
                    "backend": self.backend, "revision": self.revision,
                    "light": getattr(self, "light", "on") if self.can_sleep else "unsupported",
                    "state": self.state, "buttons": getattr(self, "buttons", "missing")}) + "\n", 0o644)
        except OSError:
            pass


def screen_pages(status, driver, pages):
    if getattr(driver, "backend", None) not in ("hdmi", "st7789"):
        return pages
    link = live_link(status)
    if not link.get("address"):
        return pages
    extra = ("join", "console") if link["mode"] in ("Wi-Fi", "Hotspot") else ("console",)
    return pages[:3] + extra + pages[3:]


def hotspot_page(status, driver, selected, now, interval):
    if selected in ("join", "console") and driver.backend in ("hdmi", "st7789"):
        return "Join Wi-Fi" if selected == "join" else "Open console"
    if (selected != "network" or status.get("availability") != "current"
            or status.get("button_notice") or driver.backend not in ("st7789", "hdmi")
            or value(status, "bridge", "process") != "active"
            or (not live_link(status).get("address") and
                (value(status, "recovery") or {}).get("mode") != "hotspot")):
        return None
    if live_link(status)["mode"] not in ("Wi-Fi", "Hotspot") and live_link(status).get("address"):
        return (None, "Open console")[int(now // max(8, interval)) % 2]
    return (None, "Join Wi-Fi", "Open console")[int(now // max(8, interval)) % 3]


def hotspot_image(driver, label, recovery):
    """Render in memory only. Never send the key to an image backend or argv."""
    from PIL import Image, ImageDraw, ImageFont
    from .server import worker
    from ipaddress import IPv4Address
    address = str(IPv4Address(recovery["address"]))
    if label == "Join Wi-Fi":
        device = recovery.get("device")
        profile = worker({"action": "display-wifi", "device": device} if device else
                         {"action": "display-hotspot"}, 3)
        if profile["ssid"] != recovery["ssid"] or profile["address"] != address:
            raise ValueError("Hotspot changed")

        def escape(field):
            return "".join(("\\" if c in '\\;,:"' else "") + c for c in field)

        kind = profile.get("kind", "WPA")
        key = "" if kind == "nopass" else f'P:{escape(profile["password"])};'
        payload = f'WIFI:T:{kind};S:{escape(profile["ssid"])};{key};'
    else:
        payload = f"http://{address}:8080/"
    png = subprocess.run(["qrencode", "-s", "1", "-m", "4", "-o", "-"],
                         input=payload.encode(), capture_output=True, check=True, timeout=2)
    code = Image.open(io.BytesIO(png.stdout)).convert("RGBA").convert("RGB")
    w, h = driver.width, driver.height
    bar = max(18, min(w, h) // 8)
    size = min(w, h - bar) // code.width * code.width
    if size < 2 * code.width:
        raise ValueError("Display too small")
    image = Image.new("RGB", (w, h), "white")
    font = ImageFont.truetype("DejaVuSans-Bold.ttf", int(bar * .56))
    ImageDraw.Draw(image).text((w // 2, bar // 2), label, font=font, fill="black", anchor="mm")
    image.paste(code.resize((size, size), Image.Resampling.NEAREST),
                ((w - size) // 2, (h + bar - size) // 2))
    return image


def request_network():
    from .server import worker
    try:
        response = worker({"action": "button-network"}, 12)
        if response.get("switching"):
            return "Switching Wi-Fi"
    except Exception:
        # A rejected switch must never take down the independent display.
        print("Network switch refused or unavailable", file=sys.stderr)
    return "Check Station"


class ScreenTimer:
    def __init__(self, now):
        self.active = now
        self.started = time.time()
        self.command = self.revision = None
        self.warning = False

    def update(self, status, nav, now, capable, pressed=False, grid=False):
        from .hardware_settings import LIGHT
        prefs = status.get("lighting") or LIGHT
        request = status.get("light_request") or {}
        power = value(status, "power") or {}
        info = value(status, "information_server") or {}
        warning = bool(power.get("low_voltage_warning") or info.get("health") == "fault")
        critical = (status.get("availability") != "current" or
                    value(status, "bridge", "process") != "active" or
                    value(status, "network") == [] or grid or not capable)
        if pressed or prefs.get("revision") != self.revision:
            self.active = now
            if self.revision != prefs.get("revision"):
                nav.sleeping = False
            self.revision = prefs.get("revision")
        if (isinstance(request, dict) and request.get("id") != self.command and
                type(request.get("at")) in (int, float) and request["at"] >= self.started and
                0 <= time.time() - request["at"] < 15):
            self.command = request["id"]
            self.active = now
            nav.sleeping = request.get("action") == "off"
        if critical or (warning and not self.warning and prefs["wake"]):
            self.active = now
            nav.sleeping = False
        self.warning = warning
        timeout = prefs["sleep"]
        if power.get("direction") == "discharging" and prefs["battery_sleep"] >= 0:
            timeout = prefs["battery_sleep"]
        if timeout and now - self.active >= timeout:
            nav.sleeping = True
        if nav.sleeping:
            return "off"
        return "dim" if prefs["dim"] and now - self.active >= prefs["dim"] else "on"


def run(driver, once=False, splash_only=False, page="auto", interval=8, buttons=None):
    previous = None
    previous_model = None
    try:
        if splash_only or not once:
            if not isinstance(driver, ManagedOutput) or driver.backend != "none":
                image = render_splash(driver.width, driver.height)
                driver.present(image)
            if splash_only:
                return
            # Show the mark immediately on backend startup, then move to
            # live status. A missing collector must not hold the splash forever.
            started = time.monotonic()
            while time.monotonic() - started < 12:
                if getattr(driver, "should_exit", lambda: False)():
                    return
                if (time.monotonic() - started >= 2 and
                        read_snapshot().get("availability") == "current"):
                    break
                time.sleep(.25)
        status = read_snapshot()
        pages = available_pages(status)
        if page == "power" and page not in pages:
            pages = PAGES
        nav = Navigation(pages, "overview" if once and page == "auto" else page,
                         interval, time.monotonic())
        next_read = 0
        applied_revision = None
        hardware_revision = getattr(driver, 'revision', None)
        original_actions = dict(buttons.gestures.actions) if buttons is not None else None
        if buttons is not None and isinstance(driver, ManagedOutput):
            buttons.gestures.actions = driver.actions or original_actions
        notice, notice_until = "", 0
        timer = ScreenTimer(time.monotonic())
        last_report = 0
        last_sleep = False
        can_sleep = getattr(driver, "can_sleep", False)
        while True:
            if getattr(driver, "should_exit", lambda: False)():
                return
            now = time.monotonic()
            action = None
            if buttons is not None:
                try:
                    action = buttons.poll(now)
                    if action == "network" and not nav.sleeping:
                        notice = request_network()
                        notice_until = time.monotonic() + 5
                    else:
                        nav.act(action, now, can_sleep)
                except OSError as exc:
                    print("Optional display input unavailable: " + str(exc), file=sys.stderr)
                    buttons.close()
                    buttons = None
                    if isinstance(driver, ManagedOutput):
                        driver.buttons = "failed"
                    nav.sleeping = False
            if now >= next_read:
                status = read_snapshot()
                if isinstance(driver, ManagedOutput):
                    from .hardware_settings import validate, DEFAULT
                    hw = status.get("hardware_settings", {})
                    if hw.get("state") == "known" and hw.get("browser_write"):
                        try:
                            prefs = validate(**{key: hw[key] for key in DEFAULT})
                        except (ValueError, KeyError, TypeError):
                            pass
                        else:
                            if hw["revision"] != hardware_revision:
                                driver.configure(prefs, hw["revision"])
                                hardware_revision = hw["revision"]
                                previous = previous_model = None
                                nav.sleeping = last_sleep = False
                                can_sleep = driver.can_sleep
                                if buttons is not None:
                                    buttons.gestures.actions = prefs["actions"] or original_actions
                    if (driver.local_backend == "hdmi" and driver.mode == "configured"
                            and driver.state == "fallback" and now >= driver.retry_at):
                        driver.retry_at = now + 15
                        try:
                            attached = connected_hdmi() is not None
                        except OSError:
                            attached = False
                        if attached:
                            driver.configure(driver.preferences, driver.revision)
                            previous = previous_model = None
                    if now - last_report >= 3:
                        driver.report()
                        last_report = now
                cfg = status.get("display_settings", {})
                if (not once and cfg.get("browser_write") and cfg.get("state") == "known"
                        and cfg.get("revision") != applied_revision):
                    from .settings import validate
                    try:
                        prefs = validate(cfg.get("page"), cfg.get("interval"))
                    except ValueError:
                        pass
                    else:
                        page, interval = prefs["page"], prefs["interval"]
                        pages = available_pages(status)
                        if page == "power" and page not in pages:
                            pages = PAGES
                        nav = Navigation(pages, page, interval, now)
                        applied_revision = cfg["revision"]
                pages = available_pages(status)
                if page == "power" and page not in pages:
                    pages = PAGES
                pages = screen_pages(status, driver, pages)
                if status.get("availability") == "current" and pages != nav.pages:
                    old_page = nav.page
                    nav.pages = pages
                    nav.index = pages.index(old_page) if old_page in pages else 0
                next_read = now + 1
            nav.interval = max(8, interval) if nav.page in ("join", "console") else interval
            # HDMI Auto stays on Overview. Manual page and QR requests still win.
            monitor = getattr(driver, "backend", None) == "hdmi"
            if not monitor:
                nav.tick(now)
            elif not nav.paused and now - nav.changed >= nav.interval:
                nav.index = 0
            selected = page_for(status, 0, interval, nav.page)
            if now < notice_until:
                selected = "network"
                status = dict(status, button_notice=notice)
            elif "button_notice" in status:
                status.pop("button_notice")
            light = timer.update(status, nav, now, can_sleep and not once, bool(action), getattr(driver, "grid", False))
            if isinstance(driver, ManagedOutput):
                driver.light = light
            if nav.sleeping:
                if not last_sleep:
                    driver.set_sleep(True)
                    last_sleep = True
                time.sleep(.05)
                continue
            if last_sleep:
                driver.set_sleep(False)
                previous = previous_model = None
                last_sleep = False
            if monitor and status.get("network_trial") and selected == "overview":
                selected = "network"
            qr_choice = selected
            if selected in ("join", "console"):
                selected = "network"
            dashboard = monitor and selected == "overview" and not status.get("network_trial")
            try:
                charging = (value(status, "power") or {}).get("direction") == "charging"
                phase = int(now) % 3 if selected == "power" and charging else 0
                metrics = status.get("system") if selected == "system" else None
                model = (selected, page_rows(status, selected), power_indicator(status), phase, metrics)
                if dashboard:
                    monitor_data = hdmi_model(status)
                    model = ("hdmi", monitor_data)
            except (KeyError, TypeError, ValueError, AttributeError, IndexError):
                dashboard = False
                phase = 0
                status, selected = {"availability": "unavailable"}, "overview"
                model = (selected, page_rows(status, selected))
            grid = getattr(driver, "grid", False) and driver.backend == "st7789"
            label = None if grid or once or not isinstance(driver, ManagedOutput) else (
                hotspot_page(status, driver, qr_choice, now, interval)
                if qr_choice != "network" or nav.paused or "console" not in nav.pages else None)
            if label:
                recovery = live_link(status)
                model = (label, recovery.get("ssid"), recovery.get("address"), driver.revision,
                         recovery.get("device"), int(now // 15) if nav.paused else None)
            if grid:
                model = ("grid", driver.revision)
            shade = status["lighting"]["shade"] if light == "dim" else 100
            model = (model, shade)
            if isinstance(driver, ManagedOutput) and driver.backend == "none":
                previous_model = None
            elif model != previous_model:
                image = (alignment_grid(driver.width, driver.height) if grid else
                         hdmi_image(monitor_data, driver.width, driver.height) if dashboard else
                         render(status, driver.width, driver.height, selected, phase))
                if label:
                    try:
                        image = hotspot_image(driver, label, recovery)
                    except Exception:
                        image = render(dict(status, button_notice="QR unavailable"),
                                       driver.width, driver.height, "network")
                if shade < 100:
                    from PIL import ImageEnhance
                    image = ImageEnhance.Brightness(image).enhance(shade / 100)
                digest = hashlib.sha256(image.tobytes()).digest()
                if digest != previous:
                    driver.present(image)
                    previous = digest
                previous_model = model
            if once:
                return
            time.sleep(.02 if buttons is not None else 1)
    finally:
        try:
            if buttons is not None:
                buttons.close()
        finally:
            driver.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", choices=("image", "hdmi", "st7789"), required=True)
    parser.add_argument("--profile", help="Explicit ST7789 wiring and geometry JSON")
    parser.add_argument("--input-profile", default=os.environ.get("DISPLAY_INPUT_PROFILE"),
                        help="Optional two-button GPIO input JSON")
    parser.add_argument("--output", default="/tmp/qft8-status.png")
    parser.add_argument("--width", type=int, default=240)
    parser.add_argument("--height", type=int, default=240)
    parser.add_argument("--page", choices=("auto", *PAGES), default="auto")
    parser.add_argument("--interval", type=int, default=8,
                        help="Seconds per page in automatic mode (3-60)")
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--splash", action="store_true",
                        help="Render the branded startup frame only")
    args = parser.parse_args()
    if not 3 <= args.interval <= 60:
        parser.error("--interval must be 3-60 seconds")
    def factory(rotation=-1, origin=-1):
        if args.backend == "image":
            return ImageDriver(args.output, args.width, args.height)
        if args.backend == "hdmi":
            return HDMIDriver()
        from .st7789 import ST7789Driver, profile
        if not args.profile:
            parser.error("--profile is required for ST7789; no GPIO defaults are assumed")
        config = profile(args.profile)
        if rotation != -1:
            config["rotation"] = rotation
        if origin != -1:
            if (config["width"],config["height"],config["ram_height"]) != (240,240,320):
                raise ValueError("Select the installed profile for this panel.")
            config["y_offset"] = origin
        return ST7789Driver(config)

    managed = (os.environ.get("DISPLAY_MANAGED") == "1" and not args.once and not args.splash)
    initial = None
    if managed:
        from .hardware_settings import current
        saved = current(writable=True)
        if saved.get('state') == 'known':
            initial = saved
    driver = ManagedOutput(factory, args.output, args.backend, initial) if managed else factory()
    buttons = None
    if args.input_profile and not args.once and not args.splash:
        try:
            config = input_profile(args.input_profile)
            if args.backend == "st7789":
                from .st7789 import profile
                panel = profile(args.profile)
                outputs = ({panel[k] for k in ("dc", "reset", "backlight")}
                           if config["gpiochip"] == panel["gpiochip"] else set())
                if outputs.intersection((config["a"], config["b"])):
                    raise ValueError("Input profile conflicts with display outputs.")
            buttons = GPIOButtons(config)
        except (OSError, ValueError, TypeError, KeyError, ImportError) as exc:
            print("Optional display input unavailable: " + str(exc), file=sys.stderr)
    if managed:
        driver.buttons = "ready" if buttons is not None else "failed" if args.input_profile else "missing"
    run(driver, args.once, args.splash, args.page, args.interval, buttons)


def terminate(_signum, _frame):
    raise KeyboardInterrupt


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, terminate)
    try:
        main()
    except KeyboardInterrupt:
        pass
