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
#  Purpose:     Manage bounded display hardware presentation choices.
#
# =============================================================================

"""Select only existing local wiring or software-only display modes."""

import json
import re
import threading
import time
import uuid
from pathlib import Path

from .browser_settings import enabled, Conflict, TooSoon
from .settings import atomic, revision
from .display_input import ACTIONS

PATH = Path("/var/lib/qft8-display-preferences/hardware.json")
REPORT = Path("/run/qft8-display/hardware.json")
LOCK = threading.Lock()
LAST_WRITE = 0.0
GESTURES = ("a_short", "b_short", "a_long", "b_long", "both")
DEFAULT = {"mode": "configured", "rotation": -1, "width": 240, "height": 240,
           "actions": None, "origin": -1, "grid": False}
CATALOGUE = [
    {"id": "configured", "name": "Locally configured display",
     "description": "Use the existing hardware profile (ST7789, HDMI or image)."},
    {"id": "image", "name": "Virtual image", "description": "Software-only PNG preview."},
    {"id": "headless", "name": "Headless", "description": "No physical or preview output."},
]


def validate(mode, rotation, width, height, actions, origin=-1, grid=False):
    if type(origin) is not int or origin not in (-1, 0, 80) or type(grid) is not bool:
        raise ValueError("Choose a supported panel window.")
    if mode not in ("configured", "image", "headless"):
        raise ValueError("Unknown display mode.")
    if type(rotation) is not int or rotation not in (-1, 0, 90, 180, 270):
        raise ValueError("Invalid rotation.")
    if (type(width) is not int or type(height) is not int or
            not 128 <= width <= 800 or not 128 <= height <= 800 or width * height > 384000):
        raise ValueError("Preview geometry must be 128-800 pixels and at most 384000 pixels.")
    if actions is not None and (not isinstance(actions, dict) or
            set(actions) != set(GESTURES) or any(
                a not in ACTIONS or (a == "network" and key.endswith("_short"))
                for key, a in actions.items())):
        raise ValueError("Invalid button mappings.")
    return {"mode": mode, "rotation": rotation, "width": width, "height": height,
            "actions": actions, "origin": origin, "grid": grid}


def load(path):
    try:
        text = path.read_text()
    except FileNotFoundError:
        return None
    if len(text) > 4096:
        raise ValueError("Hardware preferences too large.")
    record = json.loads(text)
    if not isinstance(record, dict) or set(record) != {"current", "previous", "revision"}:
        raise ValueError("Invalid hardware preference record.")
    for key in ("current", "previous"):
        if isinstance(record[key], dict):
            record[key].setdefault("origin", -1)
            record[key].setdefault("grid", False)
        if not isinstance(record[key], dict) or set(record[key]) != set(DEFAULT):
            raise ValueError("Invalid hardware preferences.")
        validate(**record[key])
    if not isinstance(record["revision"], str) or not re.fullmatch("[0-9a-f]{16}", record["revision"]):
        raise ValueError("Invalid hardware preference revision.")
    return record


def report(path=REPORT, now=None):
    try:
        record = json.loads(path.read_text())
        age = (time.monotonic() if now is None else now) - record["monotonic"]
        if 0 <= age <= 12:
            result = {k: record[k] for k in ("mode", "backend", "revision", "state")}
            if record.get("light") in ("on", "off", "dim", "unsupported"):
                result["light"] = record["light"]
            if record.get("buttons") in ("ready", "missing", "failed"):
                result["buttons"] = record["buttons"]
            face = record.get("face")
            if record.get("backend") == "epd-v4" and isinstance(face, dict):
                fields = "refreshed full recovered partials skipped errors wakes bytes duration_ms changed_bytes next_check"
                result["face"] = {key: face[key] for key in fields.split()
                                  if type(face.get(key)) is int and 0 <= face[key] < 2**53}
                for key in ("state", "reason", "error_kind"):
                    if isinstance(face.get(key), str):
                        result["face"][key] = face[key][:32]
            return result
    except (OSError, ValueError, TypeError, KeyError):
        pass
    return {"state": "unavailable"}


def current(path=PATH, writable=None):
    writable = enabled() if writable is None else writable
    try:
        record = load(path) if writable else None
        if record is None:
            return {"state": "known", **DEFAULT, "revision": revision(DEFAULT),
                    "browser_write": writable, "can_restore": False}
        return {"state": "known", **record["current"], "revision": record["revision"],
                "browser_write": writable, "can_restore": True}
    except (OSError, ValueError, TypeError, KeyError):
        return {"state": "unavailable", "browser_write": False, "can_restore": False}


def change(payload, path=PATH, throttle=True):
    global LAST_WRITE
    if not isinstance(payload, dict):
        raise ValueError("Expected object.")
    action = payload.get("action")
    keys = {"action", "revision"} | (set(DEFAULT) if action == "apply" else set())
    if action not in ("apply", "restore") or set(payload) != keys:
        raise ValueError("Unsupported hardware action.")
    if action == "apply":
        new = validate(**{k: payload[k] for k in DEFAULT})
    with LOCK:
        old = current(path, True)
        if old.get("state") != "known":
            raise ValueError("Hardware preferences unavailable.")
        if payload["revision"] != old["revision"]:
            raise Conflict("Hardware preferences changed; refresh.")
        if action == "restore":
            record = load(path)
            if record is None:
                raise ValueError("No previous preferences.")
            new = record["previous"]
        previous = {k: old[k] for k in DEFAULT}
        if new == previous:
            return old
        if throttle and time.monotonic() - LAST_WRITE < 1:
            raise TooSoon("Wait before changing hardware preferences.")
        atomic(path, json.dumps({"current": new, "previous": previous,
                                 "revision": uuid.uuid4().hex[:16]}) + "\n", 0o600)
        LAST_WRITE = time.monotonic()
        return current(path, True)


LIGHT_PATH = PATH.with_name("lighting.json")
LIGHT = dict(dim=0, sleep=0, battery_sleep=-1, shade=40, wake=True)
DELAYS = (0, 30, 60, 120, 300, 600, 1800)


def validate_light(data):
    if (not isinstance(data, dict) or set(data) != set(LIGHT) or
            type(data["wake"]) is not bool or
            any(type(data[k]) is not int for k in ("dim", "sleep", "battery_sleep", "shade")) or
            data["dim"] not in DELAYS or data["sleep"] not in DELAYS or
            data["battery_sleep"] not in (-1, *DELAYS) or data["shade"] not in (20, 40, 60, 80)):
        raise ValueError("Invalid screen timers")
    return data


def lighting(path=LIGHT_PATH):
    try:
        data = json.loads(path.read_text())
        prefs = validate_light(data["prefs"])
        if not re.fullmatch("[a-f0-9]{16}", data["revision"]):
            raise ValueError()
        return dict(**prefs, revision=data["revision"])
    except FileNotFoundError:
        return dict(**LIGHT, revision=revision(LIGHT))
    except (ValueError, KeyError, TypeError, OSError):
        return {}


def change_light(payload, path=LIGHT_PATH):
    if not isinstance(payload, dict) or set(payload) != {"action", "revision", "prefs"}:
        raise ValueError("Invalid display request")
    action = payload["action"]
    if action not in ("save", "on", "off"):
        raise ValueError("Invalid backlight action")
    prefs = validate_light(payload["prefs"])
    with LOCK:
        current = lighting(path)
        if not current or payload["revision"] != current["revision"]:
            raise Conflict("Screen preferences changed. Refresh and try again.")
        if action != "save" and any(prefs[k] != current[k] for k in LIGHT):
            raise ValueError("Save preferences first")
        # Only the timers persist. A one-shot command expires with the display session.
        if action == "save":
            atomic(path, json.dumps(dict(prefs=prefs, revision=uuid.uuid4().hex[:16])), 0o600)
        else:
            atomic(path.with_name("light-request.json"),
                   json.dumps(dict(action=action, at=time.time(), id=uuid.uuid4().hex)), 0o600)
        return lighting(path)
