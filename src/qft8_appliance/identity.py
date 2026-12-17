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
#  Purpose:     Persist appliance presentation identity.
#
# =============================================================================

"""Presentation identity only; no hostname, radio or network changes."""

import json
import re
import socket
import threading
import time
import uuid
from pathlib import Path

from .browser_settings import enabled, Conflict, TooSoon
from .settings import atomic, revision

PATH = Path("/var/lib/qft8-display-preferences/identity.json")
LOCK = threading.Lock()
LAST_WRITE = 0.0


def validate(name, callsign):
    if not isinstance(name, str) or not isinstance(callsign, str):
        raise ValueError("Identity fields must be text.")
    name, callsign = name.strip(), callsign.strip().upper()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ._-]{0,39}", name):
        raise ValueError("Use a name of 1-40 simple characters.")
    if callsign and not re.fullmatch(r"[A-Z0-9]+(?:/[A-Z0-9]+)*", callsign):
        raise ValueError("Use a callsign without spaces or punctuation except slash.")
    if len(callsign) > 16:
        raise ValueError("Callsign must be at most 16 characters.")
    return {"name": name, "callsign": callsign}


def default():
    name = socket.gethostname()[:40]
    try:
        return validate(name, "")
    except ValueError:
        return {"name": "qFT8 appliance", "callsign": ""}


def load(path):
    try:
        text = path.read_text()
    except FileNotFoundError:
        return None
    if len(text) > 2048:
        raise ValueError("Identity file too large.")
    record = json.loads(text)
    if not isinstance(record, dict) or set(record) != {"current", "previous", "revision"}:
        raise ValueError("Invalid identity record.")
    for key in ("current", "previous"):
        if not isinstance(record[key], dict) or set(record[key]) != {"name", "callsign"}:
            raise ValueError("Invalid identity fields.")
        if validate(**record[key]) != record[key]:
            raise ValueError("Non-canonical identity.")
    if not isinstance(record["revision"], str) or not re.fullmatch("[0-9a-f]{16}", record["revision"]):
        raise ValueError("Invalid identity revision.")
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
    fields = {"action", "revision", "name", "callsign"} if action == "apply" else {"action", "revision"}
    if action not in ("apply", "restore") or set(payload) != fields:
        raise ValueError("Unsupported identity action.")
    if action == "apply":
        new = validate(payload["name"], payload["callsign"])
    with LOCK:
        old = current(path, writable=True)
        if old["state"] != "known":
            raise ValueError("Identity unavailable.")
        if payload["revision"] != old["revision"]:
            raise Conflict("Identity changed; refresh and try again.")
        if action == "restore":
            record = load(path)
            if record is None:
                raise ValueError("No previous identity.")
            new = record["previous"]
        previous = {k: old[k] for k in ("name", "callsign")}
        if new == previous:
            return old
        if throttle and time.monotonic() - LAST_WRITE < 1:
            raise TooSoon("Wait one second before changing identity again.")
        atomic(path, json.dumps({"current": new, "previous": previous,
                                 "revision": uuid.uuid4().hex[:16]}) + "\n", 0o600)
        LAST_WRITE = time.monotonic()
        return current(path, writable=True)
