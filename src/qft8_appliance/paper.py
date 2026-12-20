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
#  Purpose:     Compose monochrome dashboard snapshots.
#
# =============================================================================

"""Shared, hardware-independent presentation and preferences."""
import json
import time
import uuid
from datetime import datetime, timezone

from . import browser_settings as settings
from .settings import atomic

PATH = settings.PATH.with_name("paper.json")
PAGES = ("Field", "Connection", "Radio", "Power & Endurance", "Expedition")
PERIOD = {"Balanced": 600, "Responsive": 180, "Expedition": 1800,
          "On demand": 86400, "Static identity": 86400}
DEFAULT = dict(page="Field", profile="Balanced", order=list(PAGES), rotate=False,
               minutes=30, network=False, name=False, callsign=False, battery=True,
               frequency=True, flip=False)
last_write = -1.0


def validate(data):
    if not isinstance(data, dict) or data.keys() != DEFAULT.keys():
        raise ValueError("Invalid dashboard settings")
    if any(type(data[k]) is not type(v) for k, v in DEFAULT.items()):
        raise ValueError("Invalid setting type")
    order = data["order"]
    if (data["page"] not in PAGES or data["profile"] not in PERIOD
            or not 1 <= len(order) <= len(PAGES) or any(x not in PAGES for x in order)
            or len(set(order)) != len(order) or data["minutes"] not in (5, 10, 30, 60)):
        raise ValueError("Check order and interval")
    if data["rotate"] and (len(order) < 2 or data["page"] not in order
                           or 60 * data["minutes"] < PERIOD[data["profile"]]):
        raise ValueError("Rotation conflicts with profile or default")
    return data


def current(path=PATH):
    try:
        with path.open() as stream:
            record = json.loads(stream.read(2049))
        rev = record["revision"]
        if not isinstance(rev, str) or uuid.UUID(hex=rev).hex != rev:
            raise ValueError
        return dict(validate(record["values"]), revision=rev, test=record.get("test") is True)
    except FileNotFoundError:
        return dict(DEFAULT, revision="initial")
    except (OSError, KeyError, ValueError, TypeError, RecursionError):
        return None


def change(payload, path=PATH):
    global last_write
    with settings.LOCK:
        previous = current(path)
        if not previous or payload.get("revision") != previous["revision"]:
            raise settings.Conflict("Reload display settings")
        if set(payload) == {"revision", "values"}:
            values = validate(payload["values"])
        elif any(set(payload) == {"revision", k} and payload[k] is True for k in ("refresh", "test")):
            values = {k: previous[k] for k in DEFAULT}
        else:
            raise ValueError("Invalid action")
        if time.monotonic() - last_write < 1:
            raise settings.TooSoon("Please wait")
        atomic(path, json.dumps(dict(values=values, revision=uuid.uuid4().hex, test=payload.get("test", False))), 0o600)
        last_write = time.monotonic()
        return current(path)


def lines(status, cfg, page):
    from .display import live_link, value
    if status.get("availability") != "current":
        return ("Stale snapshot" if status.get("reason") == "stale" else "No snapshot",
                "Check the console", "Radio state unknown")
    identity = status.get("identity") or {}
    label = " · ".join(str(identity[k]) for k in ("name", "callsign")
                       if cfg[k] and identity.get(k)) or "qFT8PiBridge"
    if cfg["profile"] == "Static identity":
        return label, "qFT8 · Bridge server", "Equipment label only"
    info = value(status, "information_server") or {}
    power = value(status, "power") or {} if cfg["battery"] else {}
    link = live_link(status) if cfg["network"] else {}
    mode = link.get("mode", "Unknown" if cfg["network"] else "Private")
    address = link.get("address")
    voltage = power.get("bus_voltage_v")
    charge = power.get("battery_percent")
    runtime = power.get("runtime_minutes")
    current_ma = power.get("battery_current_ma")
    volts = f"{voltage:.2f} V" if voltage is not None else "UPS unknown"
    reserve = f"~{charge:.0f}%" if charge is not None else volts
    remaining = f"~{runtime:.0f} min" if runtime is not None else "Time unknown"
    bridge = info.get("health") or value(status, "bridge", "process") or "Unknown"
    count = info.get("clients")
    clients = "Clients ?" if count is None else f"Clients {count}"
    warning = ("Check TX in console" if info.get("keyed") or info.get("tx_armed") else
               "Bridge fault" if bridge == "fault" else
               "Low Pi battery" if power.get("low_voltage_warning") else "")
    if not warning and any(job.get("state") == "installing"
                           for job in status.get("updates", {}).get("jobs", {}).values()):
        warning = "Update in progress"
    if not warning and status.get("network_trial"):
        warning = "Check network trial"
    hz = info.get("frequency_hz") if cfg["frequency"] and count == 1 and info.get("sharing") is True else None
    dial = f"{hz/1e6:.6f} MHz" if hz else None
    if page == "Connection":
        return (f"{address}:8080" if address else label, link.get("ssid") or mode,
                warning or f"{mode} · Bridge 13498")
    if page == "Radio":
        if count != 1 or info.get("sharing") is not True:
            return ("Bridge only" if count == 1 and info.get("sharing") is False else "No dial data",
                    clients, warning or f"Bridge · {bridge}")
        audio = info.get("level_dbfs")
        level = f"{audio:.1f} dBFS" if audio is not None else "Audio ?"
        modes = " · ".join(filter(None, (info.get("band"), info.get("mode"),
                                         info.get("radio_mode"), info.get("model"))))
        activity = info.get("activity") or "Unknown"
        if activity == "transmitting":
            activity = "Check TX"
        return (dial or ("Dial hidden" if not cfg["frequency"] else "Dial unknown"),
                modes or "Mode unknown", warning or f"{activity} · {level}")
    if page == "Power & Endurance":
        if not cfg["battery"]:
            return "Power hidden", label, warning or "Privacy enabled"
        flow = f"{current_ma:+.0f} mA" if current_ma is not None else "Flow ?"
        direction = {"charging": "Charging", "discharging": "Discharging",
                     "near_zero": "Steady"}.get(power.get("direction"), "Pi battery")
        return (remaining if runtime is not None else direction, f"{reserve}   {volts}" if charge is not None else volts,
                warning or f"{direction} · {flow}")
    if page == "Expedition":
        return label, warning or address or f"Bridge · {bridge}", reserve if cfg["battery"] else clients
    operating = " ".join(filter(None, (info.get("band"), info.get("mode")))) if dial else clients
    summary = f"{reserve} · {remaining}" if power else address or mode
    return dial or label, warning or f"{bridge} · {operating}", summary


def render(page, rows, stamp=None, flip=False):
    from PIL import Image, ImageDraw, ImageFont
    frame = Image.new("1", (250, 122), 1)
    draw = ImageDraw.Draw(frame)
    draw.rectangle((0, 0, 249, 21), fill=0)

    def fit(text, top, size, ink=0):
        text = " ".join(str(text).split())[:64]
        for px in range(size, 11, -1):
            font = ImageFont.truetype("DejaVuSans-Bold.ttf", px)
            if draw.textlength(text, font=font) <= 238:
                break
        while draw.textlength(text, font=font) > 238:
            text = text[:-2] + "…"
        draw.text((6, top), text, font=font, fill=ink, anchor="lt")

    fit(page.upper(), 5, 14, 1)
    for row, top, size in zip(rows, (26, 59, 81), (28, 17, 15)):
        fit(row, top, size)
    draw.line((5, 100, 244, 100), 0)
    stamp = stamp or "Clock unverified"
    fit("Snapshot · " + stamp, 105, 13)
    return frame.transpose(Image.Transpose.ROTATE_180) if flip else frame


def test_frame(flip):
    from PIL import Image, ImageDraw
    frame = render("V4 · Panel test", ("Top left", "Check all four edges", ""))
    draw = ImageDraw.Draw(frame)
    draw.rectangle((0, 0, 249, 121), outline=0)
    for i in range(12):
        draw.rectangle((5 + i*20, 79, 24 + i*20, 97), fill=i % 2, outline=0)
    return frame.transpose(Image.Transpose.ROTATE_180) if flip else frame


def preview(status, options):
    """No preferences, device handles or filesystem writes."""
    if set(options) != DEFAULT.keys() - {"order", "rotate", "minutes"}:
        raise ValueError("Unexpected preview fields")
    cfg = validate({**DEFAULT, **options})
    return render(cfg["page"], lines(status, cfg, cfg["page"]), stamp(status), cfg["flip"])


def stamp(status):
    from .display import value
    when = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%MZ")
    return when if value(status, "clock") == "yes" else when + " ?"
