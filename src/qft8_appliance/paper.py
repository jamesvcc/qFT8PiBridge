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
#  Purpose:     Compose and validate retained Radio Face images.
#
# =============================================================================

"""Shared, hardware-independent presentation and preferences."""
import json
import math
import time
import uuid
from functools import lru_cache

from . import browser_settings as settings, complications
from .settings import atomic

PATH = settings.PATH.with_name("paper.json")
DEFAULT = dict(version=2, slots=dict(zip("ABCDEF", ("client", "meter", "dial", "wifi", "clock", "armed"))),
               interval=15, flip=False)
INTERVALS = (5, 10, 15, 30, 60, 120, 300)
last_write = -1.0


def validate(data):
    if (not isinstance(data, dict) or data.keys() != DEFAULT.keys()
            or type(data["version"]) is not int or data["version"] != 2
            or type(data["interval"]) is not int or data["interval"] not in INTERVALS
            or type(data["flip"]) is not bool or not isinstance(data["slots"], dict)
            or data["slots"].keys() != DEFAULT["slots"].keys()):
        raise ValueError("Invalid Radio Face settings")
    choices = complications.choices()
    for slot, item in data["slots"].items():
        if not isinstance(item, str) or slot not in choices.get(item, ""):
            raise ValueError("Incompatible Radio Complication")
    return data


def migrate(values):
    # Lazy conversion leaves the old record intact until the first explicit save.
    if isinstance(values, dict) and set(values) == set(
            "page profile order rotate minutes network name callsign battery frequency flip".split()):
        slots = DEFAULT["slots"].copy()
        if values["frequency"] is not True:
            slots["C"] = "off"
        return dict(DEFAULT, slots=slots, flip=values["flip"])
    return values


def current(path=PATH):
    try:
        with path.open() as stream:
            record = json.loads(stream.read(2049))
        rev = record["revision"]
        if not isinstance(rev, str) or uuid.UUID(hex=rev).hex != rev:
            raise ValueError
        return dict(validate(migrate(record["values"])), revision=rev, test=record.get("test") is True)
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
        elif set(payload) == {"revision", "test"} and payload["test"] is True:
            values = {k: previous[k] for k in DEFAULT}
        else:
            raise ValueError("Invalid action")
        if time.monotonic() - last_write < 1:
            raise settings.TooSoon("Please wait")
        if path.exists():
            original = path.read_text()
            if "version" not in json.loads(original)["values"]:
                atomic(path.with_suffix(".legacy"), original, 0o600)
            atomic(path.with_suffix(".previous"), original, 0o600)
        atomic(path, json.dumps(dict(values=values, revision=uuid.uuid4().hex, test=payload.get("test", False))), 0o600)
        last_write = time.monotonic()
        return current(path)


def public(status):
    cfg = current()
    if cfg:
        cfg.update(catalogue=complications.catalogue(status),
                   diagnostics=status.get("display_output", {}).get("face", {}))
    return cfg


ACTIVE_FACES = ("Operating", "Radio only")


def radio_link(status):
    """Match Overview's USB serial detection without inferring CAT or RF state."""
    info = complications.known(status.get("information_server")) or {}
    ports = complications.known((status.get("radio") or {}).get("serial_candidates"))
    if info.get("serial_open") is True:
        return "Port open"
    if isinstance(ports, list) and any(isinstance(p, str) and p for p in ports):
        return "USB detected"
    if ports == [] and info.get("serial_open") is False:
        return "Absent"
    return None


def state(status):
    if status.get("availability") != "current":
        return "Connection unavailable"
    jobs = status.get("updates", {}).get("jobs", {})
    if any(job.get("state") == "installing" for job in jobs.values()):
        return "Updating"
    if ((status.get("power") or {}).get("value") or {}).get("low_voltage_warning"):
        return "Low battery"
    info = complications.known(status.get("information_server")) or {}
    bridge = status.get("bridge") or {}
    peers = complications.known(bridge.get("tcp_connections"))
    closed = (info.get("client_closed") is True and info.get("health") == "fault"
              and info.get("clients") == 0 and peers == 0 and info.get("keyed") is False)
    if ((info.get("health") == "fault" and not closed) or info.get("listening") is False
            or bridge.get("process", {}).get("value") in ("failed", "inactive")):
        return "Bridge unavailable"
    clients = info.get("clients")
    if ((info.get("health") != "ok" and not closed) or info.get("listening") is not True
            or type(clients) is not int or clients < 0
            or (type(peers) is int and bool(clients) != bool(peers))):
        return "Connection unavailable"
    if clients:
        return "Operating"
    if info.get("keyed") is True or info.get("tx_armed"):
        return "Connection unavailable"
    link = radio_link(status)
    if link in ("Port open", "USB detected"):
        return "Radio only"
    if link == "Absent" and type(peers) is int and peers == 0 and info.get("keyed") is False:
        return "Standby"
    return "Connection unavailable"


@lru_cache(maxsize=24)
def font(size, mono):
    from PIL import ImageFont
    return ImageFont.truetype("DejaVuSansMono-Bold.ttf" if mono else "DejaVuSans-Bold.ttf", size)


def render(status, cfg, phase):
    from PIL import Image, ImageDraw
    frame = Image.new("1", (250, 122), 1)
    draw = ImageDraw.Draw(frame)
    draw.fontmode = "1"

    def label(value, x, y, width, height, sizes, mono=False, align="center"):
        text = " ".join(str(value).split())[:64]
        for size in sizes:
            face = font(size, mono)
            left, top, right, bottom = draw.textbbox((0, 0), text, font=face)
            if right-left <= width and bottom-top <= height:
                break
        else:
            while text and draw.textlength(text + "…", font=face) > width-2:
                text = text[:-1]
            text += "…"
            left, top, right, bottom = draw.textbbox((0, 0), text, font=face)
        gap = width - (right-left)
        offset = {"left": 0, "right": gap, "center": gap//2}[align]
        draw.text((x+offset-left, y+(height-bottom-top)//2), text, font=face, fill=0)

    if phase not in ACTIVE_FACES:
        identity = status.get("identity") or {}
        name = identity.get("callsign") or identity.get("name") or "qFT8PiBridge"
        label(name, 5, 6, 240, 49, (46, 32, 22, 15), True)
        label(phase, 4, 60, 242, 29, (24, 18, 15))
        hint = {"Standby": "Waiting for connection", "Shutting down": "Keep power connected",
                "Updating": "Keep power connected", "Starting": "Checking connection",
                "Low battery": "Check Pi power"}.get(phase, "Check the console")
        label(hint, 5, 93, 240, 22, (15, 13))
    else:
        items = complications.values(status, set(cfg["slots"].values()) | {"audio_status", "activity"})
        label("qFT8 Bridge", 5, 0, 143, 25, (19,), align="left")
        link = radio_link(status)
        flag = "Client only" if link == "Absent" else "Connected"
        if phase == "Radio only":
            flag = "No client" if "radio" in cfg["slots"].values() else link or "Radio only"
            # No client is sharing CAT, operating mode or a dial reading.
            items.update(client="Waiting for client", radio=link or "—", cat="CAT unknown",
                         dial="Dial unavailable")
        info = complications.known(status.get("information_server")) or {}
        if info.get("sdr_receiver") and not info.get("tx_armed"):
            flag = "SDR · RX only"
        if items.get("activity") == "TX":
            flag = "TX reported"
        label(flag, 148, 0, 97, 25, (14, 12), align="right")
        # Hide unsuitable readings for this frame only; never overwrite saved regions.
        slots = {slot: "off" if complications.incompatible(status, key) else key
                 for slot, key in cfg["slots"].items()}
        for slot, y, height, sizes in (("A", 25, 15, (13, 11)), ("B", 40, 22, (16, 13)),
                                       ("C", 62, 20, (18, 14, 12))):
            key = slots[slot]
            if key == "off":
                continue
            value = items.get(key, "—")
            if key != "meter":
                label(value, 5, y, 240, height, sizes, slot == "C")
                continue
            if phase == "Radio only":
                cards = complications.known((status.get("audio") or {}).get("usb_cards"))
                audio = "USB audio detected" if isinstance(cards, list) and cards else "Audio unavailable"
                label(audio, 5, y, 240, height, sizes)
                continue
            valid = type(value) in (int, float) and math.isfinite(value)
            count = min(18, max(0, round((value+90)/5))) if valid else 0
            label("CLIP" if items.get("audio_status") == "Clipping" else "AF",
                  4, y, 32, height, (12,), align="left")
            if valid:
                for i in range(18):
                    x = 38 + i*7
                    draw.rectangle((x, y+5, x+4, y+height-6), outline=0, fill=int(i >= count))
            else:
                label("Unavailable", 38, y, 125, height, (12,))
            label(f"{value:.0f} dBFS" if valid else "— dBFS", 164, y, 81, height, (13, 11), True, "right")
        if any(slots[k] != "off" for k in "DEF"):
            draw.line((5, 84, 244, 84), 0)
        names = complications.CAPTIONS
        for i, slot in enumerate("DEF"):
            key = slots[slot]
            if key == "off":
                continue
            x = 2 + 83*i
            title = {"wifi": "Wi-Fi", "armed": "TX", "clock": "Clock"}.get(key, names.get(key, key))
            if key in ("wifi", "clock", "armed", "bars"):
                cx = x+18
                if key in ("wifi", "bars"):
                    for radius in (4, 8, 11):
                        draw.arc((cx-radius, 99-radius, cx+radius, 99+radius), 225, 315, fill=0, width=2)
                    draw.point((cx, 99), fill=0)
                elif key == "clock":
                    draw.ellipse((cx-5, 89, cx+5, 99), outline=0)
                    draw.line((cx, 91, cx, 94, cx+3, 95), fill=0)
                else:
                    draw.line((cx-5, 94, cx, 89, cx+5, 94), fill=0, width=2)
                    draw.line((cx, 90, cx, 99), fill=0, width=2)
                label(title, x+29, 87, 49, 14, (11, 10), align="left")
            else:
                label(title, x, 87, 79, 14, (11, 10))
            label(items.get(key, "—"), x, 101, 79, 19, (15, 13, 11))
    return frame.transpose(Image.Transpose.ROTATE_180) if cfg["flip"] else frame


def test_frame(flip):
    from PIL import ImageDraw
    frame = render({}, DEFAULT, "Panel test")
    draw = ImageDraw.Draw(frame)
    draw.rectangle((0, 0, 249, 121), outline=0)
    draw.rectangle((0, 0, 11, 11), fill=0)
    return frame.rotate(180) if flip else frame


def preview(status, options):
    if set(options) != {"values", "source"} or options["source"] not in ("demo", "live", "standby"):
        raise ValueError("Unknown preview")
    cfg = validate(options["values"])
    if options["source"] == "demo":
        example = complications.DEMO
        if status.get("power", {}).get("state") == "autonomous":
            # Never illustrate a synthetic battery reading for this selected profile.
            example = {**example, "power": status["power"]}
        return render(example, cfg, "Operating")
    return render(status, cfg, "Standby" if options["source"] == "standby" else state(status))
