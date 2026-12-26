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

"""UPS selection and monitoring preferences; no power control or bus commissioning."""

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
LOCAL_PROFILE = Path("/etc/qft8-power/profile.json")
X306 = "geekworm-x306-v1.3"
DEFAULT = {"mode": "configured", "shunt": "profile", "capacity_mah": 1000,
           "interval": 3, "warning_mv": None, "profile": "local",
           "nominal_capacity_mah": None}


def selected_profile(prefs, commissioned):
    selection = prefs.get("profile", "local")
    return ("waveshare-c" if commissioned else "none") if selection == "local" else selection


def describe(prefs, commissioned):
    """Configured identity and capabilities, not detection or qualification."""
    profile = selected_profile(prefs, commissioned)
    waveshare = profile == "waveshare-c"
    autonomous = profile == X306
    return dict(profile=profile, kind="telemetry" if waveshare else "autonomous" if autonomous else "external",
                manufacturer="Waveshare" if waveshare else "Geekworm" if autonomous else None,
                model="UPS HAT (C)" if waveshare else "X306" if autonomous else None,
                hardware_revision="V1.3" if autonomous else None,
                battery_type="18650 lithium-ion (single cell)" if autonomous else
                    "Single-cell lithium-ion" if waveshare else None,
                nominal_capacity_mah=prefs.get("nominal_capacity_mah") if autonomous else
                    1000 if waveshare else None,
                identity_source="operator configuration", detection="not_verified",
                physical_qualification="not_verified",
                capabilities=dict(battery_voltage=waveshare, battery_current=waveshare,
                                  battery_power=waveshare, charge_estimate=waveshare,
                                  charging_status=waveshare, runtime_estimate=waveshare,
                                  external_power=False, nominal_capacity=autonomous or waveshare,
                                  software_power_control=False),
                locally_commissioned=commissioned)


def validate(mode, shunt, capacity_mah, interval, warning_mv, profile="local",
             nominal_capacity_mah=None):
    if profile not in ("local", "none", "waveshare-c", X306):
        raise ValueError("Unknown UPS hardware profile.")
    if nominal_capacity_mah is not None and (type(nominal_capacity_mah) is not int or
                                            not 100 <= nominal_capacity_mah <= 10000):
        raise ValueError("Nominal capacity must be 100–10000 mAh or blank.")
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
            "interval": interval, "warning_mv": warning_mv, "profile": profile,
            "nominal_capacity_mah": nominal_capacity_mah}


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
        if isinstance(record[key], dict):
            # Upgrade beta.10 and earlier without rewriting commissioned settings.
            record[key].setdefault("profile", "local")
            record[key].setdefault("nominal_capacity_mah", None)
        if not isinstance(record[key], dict) or set(record[key]) != set(DEFAULT):
            raise ValueError("Invalid UPS preferences.")
        validate(**record[key])
    if not isinstance(record["revision"], str) or not re.fullmatch("[0-9a-f]{16}", record["revision"]):
        raise ValueError("Invalid UPS preference revision.")
    return record


def current(path=PATH, writable=None, commissioned=None):
    writable = enabled() if writable is None else writable
    commissioned = LOCAL_PROFILE.is_file() if commissioned is None else commissioned
    try:
        record = load(path) if writable else None
        if record is None:
            return {"state": "known", **DEFAULT, "revision": revision(DEFAULT),
                    "browser_write": writable, "can_restore": False, "local_commissioned": commissioned}
        return {"state": "known", **record["current"], "capacity_mah": 1000, "revision": record["revision"],
                "browser_write": writable, "can_restore": True, "local_commissioned": commissioned}
    except (OSError, ValueError, TypeError, KeyError):
        return {"state": "unavailable", "browser_write": False, "can_restore": False}


def change(payload, path=PATH, throttle=True, commissioned=None):
    global LAST_WRITE
    if not isinstance(payload, dict):
        raise ValueError("Expected object.")
    action = payload.get("action")
    commissioned = LOCAL_PROFILE.is_file() if commissioned is None else commissioned
    # Accept legacy monitoring-only writes, preserving any existing selection.
    fields = {"apply": set(DEFAULT), "restore": set()}
    if not isinstance(action, str) or action not in fields:
        raise ValueError("Unknown UPS action.")
    legacy = action == "apply" and set(payload) == ({"action", "revision"} |
                 (set(DEFAULT) - {"profile", "nominal_capacity_mah"}))
    if not legacy and set(payload) != {"action", "revision"} | fields[action]:
        raise ValueError("Unsupported UPS action.")
    with LOCK:
        old = current(path, True, commissioned)
        if old.get("state") != "known":
            raise ValueError("UPS preferences unavailable.")
        if payload["revision"] != old["revision"]:
            raise Conflict("UPS preferences changed; refresh.")
        if action == "apply":
            new = validate(**{k: payload.get(k, old[k]) for k in DEFAULT})
            if new["profile"] == "waveshare-c" and not commissioned:
                raise ValueError("Commission Waveshare locally before enabling its monitor.")
        if action == "restore":
            record = load(path)
            if record is None:
                raise ValueError("No previous preferences.")
            new = record["previous"]
            if new["profile"] == "waveshare-c" and not commissioned:
                raise ValueError("Commission Waveshare locally before restoring its monitor.")
        previous = {k: old[k] for k in DEFAULT}
        new["capacity_mah"] = 1000
        if new == previous:
            return old
        if throttle and time.monotonic() - LAST_WRITE < 1:
            raise TooSoon("Wait before changing UPS preferences.")
        atomic(path, json.dumps({"current": new, "previous": previous,
                                 "revision": uuid.uuid4().hex[:16]}) + "\n", 0o600)
        LAST_WRITE = time.monotonic()
        return current(path, True, commissioned)
