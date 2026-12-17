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
#  Purpose:     Observe USB and bridge audio layers without opening streams.
#
# =============================================================================

"""Passive radio diagnostics: no serial opens, CAT, audio streams or TX."""

import argparse
import json
import os
import pwd
import re
import subprocess
import time
from pathlib import Path

from .settings import atomic

SNAPSHOT = Path("/run/qft8-radio-audio/status.json")


def attribute(path):
    try:
        return path.read_text().strip()[:128] or None
    except (OSError, UnicodeError):
        return None


def usb_parent(path):
    try:
        resolved = path.resolve(strict=True)
        for node in (resolved, *resolved.parents):
            vendor, product = attribute(node / "idVendor"), attribute(node / "idProduct")
            if (vendor and product and re.fullmatch("[0-9a-fA-F]{4}", vendor)
                    and re.fullmatch("[0-9a-fA-F]{4}", product)):
                return {"port": node.name, "vendor_id": vendor.lower(),
                        "product_id": product.lower(),
                        "manufacturer": attribute(node / "manufacturer"),
                        "product": attribute(node / "product")}
    except (OSError, RuntimeError):
        pass
    return None


def inventory(dev=Path("/dev"), sys=Path("/sys")):
    serial, audio = [], []
    for path in sorted([*dev.glob("ttyACM*"), *dev.glob("ttyUSB*")]):
        serial.append({"node": path.name,
                       "usb": usb_parent(sys / "class/tty" / path.name / "device")})
    pcm = sorted(p.name for p in (dev / "snd").glob("pcmC*D*"))
    for card in sorted((sys / "class/sound").glob("card[0-9]*")):
        usb = usb_parent(card / "device")
        if usb is None:
            continue
        number = card.name[4:]
        nodes = [p for p in pcm if p.startswith("pcmC" + number + "D")]
        audio.append({"card": card.name, "usb": usb,
                      "capture": any(p.endswith("c") for p in nodes),
                      "playback": any(p.endswith("p") for p in nodes),
                      "pcm_nodes": nodes})
    return {"serial": serial, "audio": audio}


def pactl(*args):
    uid = os.getuid()
    if pwd.getpwuid(uid).pw_name != "qft8-bridge":
        raise ValueError("Audio observation must run as qft8-bridge.")
    env = dict(os.environ, XDG_RUNTIME_DIR=f"/run/user/{uid}",
               PULSE_SERVER=f"unix:/run/user/{uid}/pulse/native", LC_ALL="C")
    return subprocess.check_output(["/usr/bin/pactl", *args], env=env,
                                   text=True, timeout=3, stderr=subprocess.DEVNULL)


def endpoints(raw):
    data = json.loads(raw)
    if not isinstance(data, list):
        raise ValueError("Unexpected audio endpoint list.")
    result = []
    for obj in data[:128]:
        if not isinstance(obj, dict) or not isinstance(obj.get("name"), str):
            raise ValueError("Invalid audio endpoint.")
        props = obj.get("properties") or {}
        if not isinstance(props, dict):
            raise ValueError("Invalid audio properties.")
        name = obj["name"][:160]
        monitor = name.endswith(".monitor") or props.get("device.class") == "monitor"
        virtual = name == "auto_null" or name.startswith("auto_null.")
        result.append({"name": name, "description": str(obj.get("description") or name)[:160],
                       "state": str(obj.get("state") or "UNKNOWN")[:24],
                       "usb": props.get("device.bus") == "usb",
                       "monitor": monitor, "null": virtual})
    return result


def audio_observation(call=pactl):
    try:
        sinks = endpoints(call("-f", "json", "list", "sinks"))
        sources = endpoints(call("-f", "json", "list", "sources"))
        return {"state": "known", "sinks": sinks, "sources": sources,
                "default_sink": call("get-default-sink").strip()[:160],
                "default_source": call("get-default-source").strip()[:160]}
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        return {"state": "unavailable", "sinks": [], "sources": [],
                "default_sink": None, "default_source": None}


def audio_status(path=SNAPSHOT, now=None):
    try:
        record = json.loads(path.read_text())
        age = (time.monotonic() if now is None else now) - record["monotonic"]
        if 0 <= age <= 35 and isinstance(record["value"], dict):
            value = record["value"]
            if (value.get("state") in ("known", "unavailable") and
                    all(isinstance(value.get(key), list) for key in ("sinks", "sources")) and
                    all(key in value for key in ("default_sink", "default_source"))):
                return value
    except (OSError, ValueError, TypeError, KeyError):
        pass
    return {"state": "unavailable", "sinks": [], "sources": [],
            "default_sink": None, "default_source": None}


def monitor():
    while True:
        sample = audio_observation()
        atomic(SNAPSHOT, json.dumps({"monotonic": time.monotonic(),
                                    "value": sample}) + "\n", 0o644)
        time.sleep(10)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--monitor", action="store_true")
    args = parser.parse_args()
    if args.monitor:
        monitor()
    else:
        print(json.dumps(audio_observation(), indent=2))


if __name__ == "__main__":
    main()
