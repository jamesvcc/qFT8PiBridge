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
#  Purpose:     Collect passive host evidence with explicit unknown states.
#
# =============================================================================

import json
import os
import shutil
import subprocess
import time
from pathlib import Path

from .power import power_status
from .browser_settings import current as display_settings
from .identity import current as appliance_identity
from .hardware import inventory
from . import hardware_settings, power_settings
from .bridge import observe
from . import bridge_settings

ROOT = Path(__file__).resolve().parents[2]


def command(*args):
    try:
        result = subprocess.run(args, capture_output=True, text=True,
                                timeout=2, check=True)
        return result.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def reading(value, source, state=None):
    return {"value": value, "source": source,
            "state": state or ("known" if value is not None else "unavailable")}


def system_readings():
    def safe(fn, source):
        try:
            return reading(fn(), source)
        except (OSError, ValueError, KeyError, IndexError, OverflowError):
            return reading(None, source)

    def memory():
        fields = dict(line.split(":", 1) for line in
                      Path("/proc/meminfo").read_text().splitlines() if ":" in line)
        return round(int(fields["MemAvailable"].split()[0]) / 1024)

    def temperature():
        for zone in sorted(Path("/sys/class/thermal").glob("thermal_zone*")):
            try:
                if (zone / "type").read_text().strip() in ("cpu-thermal", "cpu_thermal"):
                    return round(int((zone / "temp").read_text()) / 1000, 1)
            except (OSError, ValueError):
                continue
        return None

    return {
        "temperature_c": safe(temperature, "Linux CPU thermal zone"),
        "memory_available_mib": safe(memory, "/proc/meminfo"),
        "load_1m": safe(lambda: round(os.getloadavg()[0], 2), "Linux load average"),
        "disk_available_gib": safe(lambda: round(shutil.disk_usage("/").free / 1024**3, 1),
                                   "Linux root filesystem"),
        "uptime_minutes": safe(lambda: int(float(Path("/proc/uptime").read_text().split()[0]) // 60),
                               "/proc/uptime"),
    }


def collect():
    service = command("systemctl", "show", "qft8-bridge.service",
                      "--property=ActiveState", "--value")
    transport = observe(command)
    serial = sorted(p.name for p in Path("/dev").glob("ttyACM*"))
    serial += sorted(p.name for p in Path("/dev").glob("ttyUSB*"))
    pcm = sorted(p.name for p in Path("/dev/snd").glob("pcmC*D*"))
    usb_audio = []
    for card in Path("/sys/class/sound").glob("card[0-9]*"):
        try:
            if "/usb" in str(card.resolve(strict=True)):
                number = card.name[4:]
                usb_audio.append({
                    "card": card.name,
                    "capture": any(p.startswith("pcmC"+number+"D") and
                                   p.endswith("c") for p in pcm),
                    "playback": any(p.startswith("pcmC"+number+"D") and
                                    p.endswith("p") for p in pcm),
                })
        except OSError:
            continue
    raw = command("ip", "-j", "address", "show", "up")
    addresses = []
    if raw:
        try:
            addresses = [a["local"] for i in json.loads(raw)
                         if i["ifname"] != "lo" for a in i.get("addr_info", [])
                         if a.get("family") == "inet" and a.get("scope") == "global"
                         and not a["local"].startswith("169.254.")]
        except (ValueError, KeyError, TypeError):
            raw = None
    recovery = None
    try:
        record = json.loads(Path("/run/qft8-recovery/status.json").read_text())
        if 0 <= time.monotonic() - record["monotonic"] <= 100:
            recovery = {k: record[k] for k in ("mode", "ssid", "address")}
    except (OSError, ValueError, KeyError, TypeError):
        pass
    unknown = lambda: reading(None, "qFT8", "unsupported")
    return {
        "schema": 1, "observed_at": time.time(),
        "appliance_version": (ROOT / "VERSION").read_text().strip(),
        "qft8_version": "3.46",
        "bridge": {"process": reading(service, "systemd"),
                   "listener": unknown(), "client": unknown(),
                   "tcp_listener": reading(transport["listener"], "Linux TCP port 13498; ownership unverified"),
                   "tcp_connections": reading(transport["connections"], "Linux established TCP port 13498; not qFT8 sessions")},
        "radio": {"serial_candidates": reading(serial, "Linux inventory"),
                  "cat": unknown(), "model": unknown(), "frequency": unknown(),
                  "band": unknown(), "mode": unknown()},
        "audio": {"usb_cards": reading(usb_audio, "Linux inventory"),
                  "input": unknown(), "output": unknown(),
                  "level": unknown(), "silence": unknown()},
        "activity": unknown(), "last_decode": unknown(),
        "network": reading(addresses if raw else None, "Linux IP inventory"),
        "recovery": reading(recovery, "Independent network recovery"),
        "clock": reading(command("timedatectl", "show", "-p",
                                 "NTPSynchronized", "--value"), "systemd"),
        "system": system_readings(),
        "power": power_status(),
        "display_settings": display_settings(),
        "identity": appliance_identity(),
        "hardware": inventory(),
        "hardware_settings": hardware_settings.current(),
        "power_settings": power_settings.current(),
        "bridge_settings": bridge_settings.current(),
        "display_output": hardware_settings.report(),
        "information_server": "Not enabled: upstream contract unverified",
    }
