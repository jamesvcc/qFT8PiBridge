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
#  Purpose:     Store unprivileged browser presentation preferences.
#
# =============================================================================

"""No login: only bounded display preferences, never privileged operations."""

import json
import os
import threading
import time
import uuid
from pathlib import Path

from .settings import atomic, public_settings, validate

PATH = Path("/var/lib/qft8-display-preferences/preferences.json")
LOCK = threading.Lock()
LAST_WRITE = 0.0


class Conflict(ValueError):
    pass


class TooSoon(ValueError):
    pass


def enabled():
    return os.environ.get("QFT8_BROWSER_SETTINGS") == "1"


def load(path=PATH):
    try:
        text = path.read_text()
    except FileNotFoundError:
        return None
    if len(text) > 2048:
        raise ValueError("Preference file too large.")
    record = json.loads(text)
    if set(record) != {"current", "previous", "revision"}:
        raise ValueError("Invalid preference record.")
    for key in ("current", "previous"):
        if not isinstance(record[key], dict) or set(record[key]) != {"page", "interval"}:
            raise ValueError("Invalid preference values.")
        record[key] = validate(**record[key])
    if (not isinstance(record["revision"], str) or len(record["revision"]) != 16
            or any(c not in "0123456789abcdef" for c in record["revision"])):
        raise ValueError("Invalid preference revision.")
    return record


def current(path=PATH, base=None, writable=None):
    if writable is None:
        writable = enabled()
    if base is None:
        base = public_settings()
    if not writable:
        return dict(base, browser_write=False, can_restore=False)
    try:
        record = load(path)
        if record is None:
            if base.get("state") != "known":
                return dict(base, browser_write=False, can_restore=False)
            return dict(base, browser_write=True, can_restore=False)
        return {"state": "known", **record["current"], "revision": record["revision"],
                "browser_write": True, "can_restore": True}
    except (OSError, ValueError, TypeError, KeyError):
        return {"state": "unavailable", "browser_write": False, "can_restore": False}


def change(payload, path=PATH, base=None, throttle=True):
    global LAST_WRITE
    if not isinstance(payload, dict):
        raise ValueError("Expected a JSON object.")
    action = payload.get("action")
    fields = {"action", "revision", "page", "interval"} if action == "apply" else {"action", "revision"}
    if action not in ("apply", "restore") or set(payload) != fields:
        raise ValueError("Unsupported preference action.")
    if action == "apply":
        new = validate(payload["page"], payload["interval"])
    with LOCK:
        old = current(path, base, writable=True)
        if old.get("state") != "known":
            raise ValueError("Current settings unavailable.")
        if payload["revision"] != old["revision"]:
            raise Conflict("Settings changed; refresh and try again.")
        if action == "restore":
            record = load(path)
            if record is None:
                raise ValueError("No previous settings.")
            new = record["previous"]
        previous = {k: old[k] for k in ("page", "interval")}
        if new == previous:
            return old
        if throttle and time.monotonic() - LAST_WRITE < 1:
            raise TooSoon("Wait one second before changing settings again.")
        record = {"current": new, "previous": previous,
                  "revision": uuid.uuid4().hex[:16]}
        atomic(path, json.dumps(record) + "\n", 0o600)
        LAST_WRITE = time.monotonic()
        return current(path, base, writable=True)
