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
    except (OSError, ValueError, KeyError, TypeError, RecursionError, OverflowError):
        pass
    return {"availability": "unavailable"}


def rows(status):
    if status.get("availability") != "current":
        return "Information unavailable", [
            ("Status", "Waiting for fresh readings"),
            ("Radio", "Not verified"),
        ], "Check the web console or SSH."
    process = status["bridge"]["process"]["value"]
    serial = status["radio"]["serial_candidates"]["value"]
    cards = status["audio"]["usb_cards"]["value"]
    address = status["network"]["value"]
    recovery = status.get("recovery", {}).get("value") or {}
    if recovery.get("mode") == "hotspot":
        title = "Maintenance hotspot"
        note = recovery["ssid"] + " / " + recovery["address"]
    elif process == "active":
        title = "Bridge process running"
        note = ""
    else:
        title = "Bridge needs attention"
        note = "Check console diagnostics."
    return title, [
        ("Bridge", process or "Unknown"),
        ("USB serial", "Detected" if serial else "None detected"),
        ("USB audio", "Detected" if cards else "None detected"),
        ("TCP clients", str(value(status, "bridge", "tcp_connections")) if value(status, "bridge", "tcp_connections") is not None else "Unavailable"),
        ("Address", address[0] if address else "Not reported"),
    ], note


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
    if recovery.get("mode") == "hotspot" or value(status, "network") == []:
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
        return "Unavailable" if v is None else str(v) + suffix

    if page == "radio":
        info = value(status, "information_server")
        if info and info.get("clients") == 1:
            def stream(key):
                return {True: "Open", False: "Closed"}.get(info.get(key), "Unknown")

            if info.get("sharing"):
                hz = info.get("frequency_hz")
                title = f"{hz/1e6:.6f}".rstrip("0").rstrip(".") + " MHz" if hz else "qFT8 radio"
                mode = " ".join(filter(None, (info.get("band"), info.get("mode"))))
                return title, [
                    ("Mode", mode or "-"), ("CAT", info.get("cat") or "-"),
                    ("Audio", fmt(info.get("level_dbfs"), " dBFS")),
                    ("Last slot", fmt(info.get("slot_decodes"))),
                    ("10 min", fmt(info.get("recent_decodes"))),
                ], "Transmitting" if info.get("keyed") else info.get("activity") or ""
            return "Client connected", [
                ("Serial", stream("serial_open")), ("Capture", stream("input_open")),
                ("Playback", stream("output_open")),
                ("Sample rate", fmt(info.get("sample_rate"), " Hz")),
                ("Encryption", info.get("encryption") or "-"),
            ], "Transmitting" if info.get("keyed") else "Bridge only"
        serial = value(status, "radio", "serial_candidates")
        cards = value(status, "audio", "usb_cards")
        capture = None if cards is None else any(c.get("capture") for c in cards)
        playback = None if cards is None else any(c.get("playback") for c in cards)
        return "Radio interfaces", [
            ("Serial", ", ".join(serial) if serial else ("None" if serial == [] else "Unavailable")),
            ("Capture", fmt("Detected" if capture else "None") if capture is not None else "Unavailable"),
            ("Playback", fmt("Detected" if playback else "None") if playback is not None else "Unavailable"),
            ("CAT", fmt(value(status, "radio", "cat"))),
            ("Model", fmt(value(status, "radio", "model"))),
        ], ""
    if page == "network":
        recovery = value(status, "recovery") or {}
        addresses = value(status, "network")
        hotspot = recovery.get("mode") == "hotspot"
        if hotspot and recovery.get("address"):
            addresses = [recovery["address"]]
        return status.get("button_notice") or ("Maintenance hotspot" if hotspot else "Network"), [
            ("Mode", fmt(recovery.get("mode"))),
            ("Address", addresses[0] if addresses else ("None" if addresses == [] else "Unavailable")),
            ("SSID", fmt(recovery.get("ssid")) if hotspot else "Not reported"),
            ("Console", (addresses[0] + ":8080") if addresses else "Unavailable"),
            ("Linked", fmt(recovery.get("associated"))) if hotspot else ("UTC sync", fmt(value(status, "clock"))),
        ], ""
    if page == "power":
        power = value(status, "power") or {}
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
        return fmt(value(system, key), suffix)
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
        limit = max_width or width - x - pad
        text = str(text)
        if draw.textlength(text, font=chosen) > limit:
            while text and draw.textlength(text + "...", font=chosen) > limit:
                text = text[:-1]
            text += "..."
        draw.text((x, y), text, font=chosen, fill=colour)

    title, values, note = page_rows(status, page)
    indicator = power_indicator(status)
    power = (value(status, "power") or {}) if indicator else {}
    percent = power.get("battery_percent")
    charging = power.get("direction") == "charging"
    warning = power.get("low_voltage_warning")
    hero = indicator and page == "power"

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
        draw.text((cx, cy+round(23*scale)), headline, anchor="mm", font=font(26, True),
                  fill=palette["warning" if warning else "heading"])
        minutes = power.get("runtime_minutes")
        detail = ""
        if minutes is not None and not warning:
            hours, mins = divmod(minutes, 60)
            detail = (f"{hours}h " if hours else "") + f"{mins}m left"
        elif power.get("bus_voltage_v") is not None:
            detail = f'{power["bus_voltage_v"]:.2f} V'
        draw.text((cx, cy+round(62*scale)), detail, anchor="mm",
                  font=font(17), fill=palette["text"])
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
                reading = "-" if level is None else f"{level:.0f}" + (" C" if i == 3 else "%")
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
    y += round(9 * scale)
    text_line(pad, y, title, 15, palette["heading"], True)
    y += round(28 * scale)
    for label, reading in values:
        left = pad
        if label in ("Bridge", "Serial", "USB serial", "USB audio", "Capture", "Playback", "UTC sync"):
            ok = reading in ("active", "Detected", "yes", "Open") or (label == "Serial" and reading.startswith("tty"))
            colour = "muted" if reading in ("Unavailable", "Unknown") else "success" if ok else "warning"
            r = max(2, round(4*scale))
            cy = y + round(7*scale)
            draw.ellipse((pad, cy-r, pad+2*r, cy+r), fill=palette[colour])
            left += 3*r
        text_line(left, y, label, 11, palette["muted"], max_width=width * .46-left)
        text_line(round(width * .48), y, reading, 11, palette["text"])
        y += round(22 * scale)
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


class HDMIDriver:
    """Native OS window. On Lite, SDL KMSDRM must be independently qualified."""

    def __init__(self):
        import pygame
        self.pygame = pygame
        pygame.display.init()
        self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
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
                    "state": self.state, "buttons": getattr(self, "buttons", "missing")}) + "\n", 0o644)
        except OSError:
            pass


def hotspot_page(status, driver, selected, now, interval):
    if (selected != "network" or status.get("availability") != "current"
            or status.get("button_notice") or driver.backend not in ("st7789", "hdmi")
            or value(status, "bridge", "process") != "active"
            or (value(status, "recovery") or {}).get("mode") != "hotspot"):
        return None
    return (None, "Join Wi-Fi", "Open console")[int(now // max(8, interval)) % 3]


def hotspot_image(driver, label, recovery):
    """Render in memory only. Never send the key to an image backend or argv."""
    from PIL import Image, ImageDraw, ImageFont
    from .server import worker
    from ipaddress import IPv4Address
    address = str(IPv4Address(recovery["address"]))
    if label == "Join Wi-Fi":
        profile = worker({"action": "display-hotspot"}, 3)
        if profile["ssid"] != recovery["ssid"] or profile["address"] != address:
            raise ValueError("Hotspot changed")

        def escape(field):
            return "".join(("\\" if c in '\\;,:"' else "") + c for c in field)

        payload = f'WIFI:T:WPA;S:{escape(profile["ssid"])};P:{escape(profile["password"])};;'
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
        last_report = 0
        last_sleep = False
        can_sleep = getattr(driver, "can_sleep", False)
        while True:
            if getattr(driver, "should_exit", lambda: False)():
                return
            now = time.monotonic()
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
                if status.get("availability") == "current" and pages != nav.pages:
                    old_page = nav.page
                    nav.pages = pages
                    nav.index = pages.index(old_page) if old_page in pages else 0
                next_read = now + 1
            nav.tick(now)
            selected = page_for(status, 0, interval, nav.page)
            if now < notice_until:
                selected = "network"
                status = dict(status, button_notice=notice)
            elif "button_notice" in status:
                status.pop("button_notice")
            # A fault or recovery condition overrides user-selected sleep.
            priority = (status.get("availability") != "current" or
                        value(status, "bridge", "process") != "active" or
                        (value(status, "recovery") or {}).get("mode") == "hotspot" or
                        value(status, "network") == [])
            if priority:
                nav.sleeping = False
            if nav.sleeping:
                if not last_sleep:
                    driver.set_sleep(True)
                    last_sleep = True
                time.sleep(.05)
                continue
            if last_sleep:
                previous = previous_model = None
                last_sleep = False
            try:
                charging = (value(status, "power") or {}).get("direction") == "charging"
                phase = int(now) % 3 if selected == "power" and charging else 0
                metrics = status.get("system") if selected == "system" else None
                model = (selected, page_rows(status, selected), power_indicator(status), phase, metrics)
            except (KeyError, TypeError, ValueError, AttributeError, IndexError):
                phase = 0
                status, selected = {"availability": "unavailable"}, "overview"
                model = (selected, page_rows(status, selected))
            grid = getattr(driver, "grid", False) and driver.backend == "st7789"
            label = None if grid or once or not isinstance(driver, ManagedOutput) else (
                hotspot_page(status, driver, selected, now, interval))
            if label:
                recovery = value(status, "recovery")
                model = (label, recovery.get("ssid"), recovery.get("address"), driver.revision)
            if grid:
                model = ("grid", driver.revision)
            if isinstance(driver, ManagedOutput) and driver.backend == "none":
                previous_model = None
            elif model != previous_model:
                image = (alignment_grid(driver.width, driver.height) if grid else
                         render(status, driver.width, driver.height, selected, phase))
                if label:
                    try:
                        image = hotspot_image(driver, label, recovery)
                    except Exception:
                        # Retain the ordinary Network page on any optional QR failure.
                        pass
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
