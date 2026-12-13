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
#  Purpose:     Manage bounded UPS monitoring preferences.
#
# =============================================================================

"""Preferences for an already commissioned UPS; no power control."""

import json
import re
import threading
import time
import uuid
from pathlib import Path

from .browser_settings import enabled, Conflict, TooSoon
from .settings import atomic, revision

PATH = Path("/var/lib/qft8-display-preferences/power.json")
LOCK = threading.Lock()
LAST_WRITE = 0.0
DEFAULT = {"mode": "configured", "shunt": "profile", "capacity_mah": None,
           "interval": 3, "warning_mv": None}


def validate(mode, shunt, capacity_mah, interval, warning_mv):
    if mode not in ("configured", "disabled"):
        raise ValueError("Unknown UPS mode.")
    if shunt not in ("profile", "unknown", "0.01", "0.1"):
        raise ValueError("Invalid shunt calibration.")
    if capacity_mah is not None and (type(capacity_mah) is not int or
                                     not 100 <= capacity_mah <= 30000):
        raise ValueError("Invalid nominal battery capacity.")
    if type(interval) is not int or not 2 <= interval <= 8:
        raise ValueError("Sample interval must be 2-8 seconds.")
    if warning_mv is not None and (type(warning_mv) is not int or
                                   not 3200 <= warning_mv <= 3800):
        raise ValueError("Advisory threshold must be 3200-3800 mV or disabled.")
    return {"mode": mode, "shunt": shunt, "capacity_mah": capacity_mah,
            "interval": interval, "warning_mv": warning_mv}


def load(path):
    try:
        text = path.read_text()
    except FileNotFoundError:
        return None
    if len(text) > 4096:
        raise ValueError("UPS preferences too large.")
    record = json.loads(text)
    if not isinstance(record, dict) or set(record) != {"current", "previous", "revision"}:
        raise ValueError("Invalid UPS preference record.")
    for key in ("current", "previous"):
        if not isinstance(record[key], dict) or set(record[key]) != set(DEFAULT):
            raise ValueError("Invalid UPS preferences.")
        validate(**record[key])
    if not isinstance(record["revision"], str) or not re.fullmatch("[0-9a-f]{16}", record["revision"]):
        raise ValueError("Invalid UPS preference revision.")
    return record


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


def full_request(revision_id, path=PATH):
    """Only the monitor can match this request to a live reference."""
    try:
        data = json.loads(path.with_name("power-full.json").read_text())
        if (data["revision"] == revision_id and
                0 <= time.monotonic() - data["time"] <= 12):
            return data["reference"]
    except (OSError, TypeError, ValueError, KeyError):
        pass
    return None


def change(payload, path=PATH, throttle=True):
    global LAST_WRITE
    if not isinstance(payload, dict):
        raise ValueError("Expected object.")
    action = payload.get("action")
    fields = {"apply": set(DEFAULT), "restore": set(), "full": {"reference"}}
    if not isinstance(action, str) or action not in fields:
        raise ValueError("Unknown UPS action.")
    if set(payload) != {"action", "revision"} | fields[action]:
        raise ValueError("Unsupported UPS action.")
    if action == "apply":
        new = validate(**{k: payload[k] for k in DEFAULT})
    with LOCK:
        old = current(path, True)
        if old.get("state") != "known":
            raise ValueError("UPS preferences unavailable.")
        if payload["revision"] != old["revision"]:
            raise Conflict("UPS preferences changed; refresh.")
        if action == "full":
            from .power import power_status
            status = power_status()
            reference = payload["reference"]
            if (not isinstance(reference, str) or not re.fullmatch("[0-9a-f]{32}", reference)
                    or status.get("revision") != old["revision"]
                    or (status.get("value") or {}).get("full_reference") != reference):
                raise Conflict("Full charge confirmation expired.")
            if throttle and time.monotonic() - LAST_WRITE < 1:
                raise TooSoon("Wait before confirming full charge.")
            request = {"revision": old["revision"], "reference": reference,
                       "time": time.monotonic()}
            atomic(path.with_name("power-full.json"), json.dumps(request), 0o600)
            LAST_WRITE = time.monotonic()
            return old
        if action == "restore":
            record = load(path)
            if record is None:
                raise ValueError("No previous preferences.")
            new = record["previous"]
        previous = {k: old[k] for k in DEFAULT}
        if new == previous:
            return old
        if throttle and time.monotonic() - LAST_WRITE < 1:
            raise TooSoon("Wait before changing UPS preferences.")
        atomic(path, json.dumps({"current": new, "previous": previous,
                                 "revision": uuid.uuid4().hex[:16]}) + "\n", 0o600)
        LAST_WRITE = time.monotonic()
        return current(path, True)
