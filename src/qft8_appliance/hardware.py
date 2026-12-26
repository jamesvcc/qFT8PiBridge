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
#  Purpose:     Describe configured hardware and passive Linux inventory.
#
# =============================================================================

"""Read-only inventory; never probe buses or claim hardware readiness."""

import platform
import re
import socket
from pathlib import Path

from .st7789 import profile as panel_profile
from .display_input import input_profile
from .power import load_profile as ups_profile

DISPLAY_ENV = Path("/etc/qft8-display/display.env")


def text(path):
    try:
        return path.read_text().strip("\0\n ")[:160] or None
    except (OSError, UnicodeError):
        return None


def profile_state(path, reader, keys):
    try:
        data = reader(path)
        return {"state": "configured", **{key: data[key] for key in keys}}
    except FileNotFoundError:
        return {"state": "not_configured"}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {"state": "unavailable"}


def display_inventory(env=DISPLAY_ENV):
    try:
        values = {}
        for line in env.read_text().splitlines():
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            match = re.fullmatch(r"([A-Z_][A-Z0-9_]*)=([A-Za-z0-9_./-]+)", line)
            if not match:
                raise ValueError("Unsupported environment.")
            values[match[1]] = match[2]
        backend = values.get("DISPLAY_BACKEND", "image")
        if backend not in ("image", "hdmi", "st7789", "epd-v4"):
            raise ValueError("Unknown display backend.")
        result = {"state": "configured", "backend": backend}
        if backend == "st7789":
            path = Path(values.get("DISPLAY_PROFILE", "/etc/qft8-display/panel.json"))
            # Only inspect explicit standard profile files; never follow arbitrary
            # environment paths into other application configuration.
            if path == Path("/etc/qft8-display/panel.json"):
                result["panel"] = profile_state(path, panel_profile,
                    ("width", "height", "rotation", "bus", "cs", "speed_hz"))
            else:
                result["panel"] = {"state": "custom_profile"}
        if values.get("DISPLAY_INPUT_PROFILE") == "/etc/qft8-display/buttons.json":
            result["buttons"] = profile_state(Path("/etc/qft8-display/buttons.json"),
                input_profile, ("a", "b", "actions"))
        else:
            result["buttons"] = {"state": "custom_profile" if values.get("DISPLAY_INPUT_PROFILE") else "not_configured"}
        return result
    except FileNotFoundError:
        return {"state": "not_configured"}
    except (OSError, ValueError, UnicodeError):
        return {"state": "unavailable"}


def inventory():
    return {
        "hostname": socket.gethostname(),
        "board": text(Path("/proc/device-tree/model")),
        "architecture": platform.machine(),
        "kernel": platform.release(),
        "display": display_inventory(),
        "ups": profile_state(Path("/etc/qft8-power/profile.json"), ups_profile,
                             ("backend", "bus", "address", "shunt_ohms")),
        "interfaces": {key: sorted(p.name for p in Path("/dev").glob(pattern))
                       for key, pattern in (("spi", "spidev*"), ("i2c", "i2c-*"),
                                            ("gpio", "gpiochip*"))},
    }
