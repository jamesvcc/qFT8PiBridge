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
#  Purpose:     Persist a proposed bridge configuration only.
#
# =============================================================================

"""Stage bridge settings without starting, stopping or controlling qFT8."""

import json
import re
import threading
import time
import uuid
from pathlib import Path

from .browser_settings import enabled, Conflict, TooSoon
from .settings import atomic, revision
from .bridge import validate

PATH = Path("/var/lib/qft8-display-preferences/bridge.json")
LOCK = threading.Lock()
LAST_WRITE = 0.0


def default():
    return {"name": "", "tx_volume": None}


def load(path):
    try:
        text = path.read_text()
    except FileNotFoundError:
        return None
    if len(text) > 2048:
        raise ValueError("Bridge proposal file too large.")
    record = json.loads(text)
    if not isinstance(record, dict) or set(record) != {"current", "previous", "revision"}:
        raise ValueError("Invalid bridge proposal record.")
    for key in ("current", "previous"):
        if not isinstance(record[key], dict) or set(record[key]) != {"name", "tx_volume"}:
            raise ValueError("Invalid bridge proposal fields.")
        if record[key] != default() and validate(**record[key]) != record[key]:
            raise ValueError("Non-canonical bridge proposal.")
    if not isinstance(record["revision"], str) or not re.fullmatch("[0-9a-f]{16}", record["revision"]):
        raise ValueError("Invalid bridge proposal revision.")
    return record


def current(path=PATH, writable=None):
    writable = enabled() if writable is None else writable
    try:
        record = load(path) if writable else None
        if record is None:
            values = default()
            return {"state": "known", **values, "revision": revision(values),
                    "browser_write": writable, "can_restore": False}
        return {"state": "known", **record["current"], "revision": record["revision"],
                "browser_write": writable, "can_restore": True}
    except (OSError, ValueError, KeyError, TypeError):
        return {"state": "unavailable", "browser_write": False, "can_restore": False}


def change(payload, path=PATH, throttle=True):
    global LAST_WRITE
    if not isinstance(payload, dict):
        raise ValueError("Expected JSON object.")
    action = payload.get("action")
    fields = {"action", "revision", "name", "tx_volume"} if action == "apply" else {"action", "revision"}
    if action not in ("apply", "restore") or set(payload) != fields:
        raise ValueError("Unsupported bridge proposal action.")
    if action == "apply":
        new = validate(payload["name"], payload["tx_volume"])
    with LOCK:
        old = current(path, writable=True)
        if old["state"] != "known":
            raise ValueError("Bridge proposal unavailable.")
        if payload["revision"] != old["revision"]:
            raise Conflict("Bridge proposal changed; refresh and try again.")
        if action == "restore":
            record = load(path)
            if record is None:
                raise ValueError("No previous bridge proposal.")
            new = record["previous"]
        previous = {k: old[k] for k in ("name", "tx_volume")}
        if new == previous:
            return old
        if throttle and time.monotonic() - LAST_WRITE < 1:
            raise TooSoon("Wait one second before changing bridge proposal again.")
        atomic(path, json.dumps({"current": new, "previous": previous,
                                 "revision": uuid.uuid4().hex[:16]}) + "\n", 0o600)
        LAST_WRITE = time.monotonic()
        return current(path, writable=True)
