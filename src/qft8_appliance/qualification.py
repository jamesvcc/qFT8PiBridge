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
#  Purpose:     Collect passive hardware evidence for private review.
#
# =============================================================================

"""Build a private station report without probing a radio or opening a device."""

import argparse
from datetime import datetime, timezone
import io
import json
import math
import os
from pathlib import Path
import platform
import re
import sys
import time
import zipfile

if __package__:
    from . import radio
else:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from qft8_appliance import radio

ROOT = Path(__file__).resolve().parents[2]
STATUS = Path("/run/qft8-appliance/status.json")
CASES = ("inventory", "working", "missing", "audio", "cat", "display", "power", "network")
VERSION = r"[0-9]{1,3}(?:\.[0-9]{1,4}){1,3}(?:-(?:rc|beta)\.[0-9]{1,4})?"
BOARD = r"Raspberry Pi (?:Zero(?: 2)? W|[1-9](?: Model [AB]\+?)?|400|500\+?|Compute Module [1-9])(?: Rev [0-9.]{1,6})?"


def text(path):
    try:
        with path.open("rb") as stream:
            return stream.read(256).decode("ascii").strip("\0 \n")
    except (OSError, UnicodeError):
        return ""


def match(value, pattern):
    return value if type(value) is str and re.fullmatch(pattern, value) else None


def number(value):
    return value if type(value) in (int, float) and -1e10 < value < 1e10 and math.isfinite(value) else None


def mapping(value):
    return value if isinstance(value, dict) else {}


def sequence(value):
    return value[:64] if isinstance(value, list) else []


def current(path=STATUS):
    try:
        with path.open("rb") as stream:
            obj = json.loads(stream.read(262145))
        stamp = number(obj["monotonic"])
        if stamp is not None and 0 <= time.monotonic() - stamp <= 12:
            return mapping(obj["status"])
    except (KeyError, ValueError, TypeError, RecursionError, OSError):
        pass
    return {}


def usb_id(source):
    vendor = match(source.get("vendor_id"), "[a-fA-F0-9]{4}")
    product = match(source.get("product_id"), "[a-fA-F0-9]{4}")
    return (vendor + ":" + product).lower() if vendor and product else None


def inventory(sysfs=Path("/sys"), dev=Path("/dev"), proc=Path("/proc")):
    ids = []
    for device in sorted((sysfs / "bus/usb/devices").glob("[0-9]*-*"))[:128]:
        if ":" not in device.name:
            identity = usb_id(dict(vendor_id=text(device/"idVendor"), product_id=text(device/"idProduct")))
            if identity:
                ids.append(identity)
    devices = radio.inventory(dev, sysfs)
    ports = [usb_id(mapping(d["usb"])) for d in devices["serial"][:64]]
    cards = [dict(usb_id=usb_id(mapping(d["usb"])), capture=d["capture"], playback=d["playback"])
             for d in devices["audio"][:64]]
    return dict(board=match(text(proc/"device-tree/model"), BOARD),
                architecture=match(platform.machine(), "armv[67]l|aarch64|x86_64|riscv64"),
                kernel=match(platform.release().split("-")[0], VERSION),
                debian=match(text(Path("/etc/debian_version")), r"[0-9]{1,2}(?:\.[0-9]{1,2})?"),
                usb_ids=ids, serial_usb_ids=ports, usb_audio=cards,
                interfaces={key: len(list(dev.glob(pattern))) for key, pattern in (
                    ("spi", "spidev*"), ("gpio", "gpiochip*"), ("i2c", "i2c-*"), ("framebuffer", "fb*"))},
                connected_displays=sum(text(p) == "connected" for p in (sysfs/"class/drm").glob("*/status")))


def sample(status):
    def reading(item):
        item = mapping(item)
        return item.get("value") if item.get("state") == "known" else None

    def flag(value):
        return value if type(value) is bool else None

    api = mapping(reading(status.get("information_server")))
    power = mapping(reading(status.get("power")))
    audio = mapping(mapping(status.get("radio_diagnostics")).get("bridge_audio"))
    display = mapping(status.get("display_output"))
    system = mapping(status.get("system"))
    result = dict(station=status.get("schema") == 1,
                  appliance=match(status.get("appliance_version"), VERSION),
                  revision=match(mapping(status.get("updates")).get("commit"), r"[0-9a-f]{8}"),
                  qft8=match(status.get("qft8_version"), VERSION),
                  client=match(api.get("client_version"), VERSION),
                  health=match(api.get("health"), "ok|degraded|fault"),
                  clients=number(api.get("clients")), cat=match(api.get("cat"), "ok|error|fault"),
                  network=match(mapping(reading(status.get("recovery"))).get("mode"), "lan|hotspot|offline"),
                  clock=match(reading(status.get("clock")), "yes|no"),
                  display=match(display.get("backend"), r"st7789|hdmi|image|virtual|framebuffer|pygame"),
                  ups=match(power.get("backend"), "waveshare-c"))
    for field in ("sharing", "listening", "serial_open", "input_open", "output_open", "audio_error"):
        result[field] = flag(api.get(field))
    for key in ("sources", "sinks"):
        result["usb_" + key] = sum(1 for item in sequence(audio.get(key))
            if mapping(item).get("usb") is True and item.get("monitor") is False
            and item.get("null") is False) if audio.get("state") == "known" else None
    for key in ("temperature_c", "cpu_percent", "memory_available_mib", "disk_available_gib"):
        result[key] = number(reading(system.get(key)))
    for key in ("bus_voltage_v", "battery_current_ma", "battery_percent", "runtime_minutes"):
        result[key] = number(power.get(key))
    return result


def summary(data):
    last = data["samples"][-1]
    hw = last["hardware"]
    lines = ["qFT8PiBridge hardware check", data["utc"], "Operator selection: " + data["case"],
             "Samples: " + str(len(data["samples"])), "Board: " + (hw["board"] or "Unrecognised"),
             "USB IDs: " + (", ".join(hw["usb_ids"]) or "None observed"),
             "Serial interfaces: " + str(len(hw["serial_usb_ids"])),
             "USB audio cards: " + str(len(hw["usb_audio"])), "", "Latest observation"]
    if not last["station"]:
        lines.append("No fresh appliance snapshot. Hardware inventory only.")
    if not hw["usb_ids"]:
        lines.append("No USB device IDs visible. Check the data cable, adapter and power.")
    if not hw["serial_usb_ids"]:
        lines.append("No ACM or USB serial node. Check the interface and driver if CAT is expected.")
    if not hw["usb_audio"]:
        lines.append("No USB audio card. Check the interface and USB audio driver.")
    elif not any(card["capture"] for card in hw["usb_audio"]):
        lines.append("USB audio detected without a capture endpoint.")
    elif last["usb_sources"] == 0:
        lines.append("Capture exists in Linux but no USB input is visible to the bridge audio service.")
    if last["clients"] == 0:
        lines.append("No client connected. Repeat during receive for radio and stream evidence.")
    elif last["sharing"] is False:
        lines.append("Bridge-only client. Detailed CAT status may be unavailable.")
    if last["audio_error"] is True or last["input_open"] is False and last["clients"] == 1:
        lines.append("qFT8 reports an audio problem. Check the selected client devices.")
    if last["cat"] in ("error", "fault"):
        lines.append("Client reports a CAT fault. Check its selected radio and serial interface.")
    if any(s["hardware"] != hw for s in data["samples"]):
        lines.append("Hardware inventory changed during collection. Compare the samples.")
    lines.extend(["", "Latest readings (unknown means no evidence)"])
    lines.extend(f"{k}: {v if v is not None else 'unknown'}" for k,v in last.items() if k != "hardware")
    lines.extend(["", "These observations do not certify compatibility, RF safety or battery life.",
                  "Inspect both files. Share privately with the maintainer only if you choose.",
                  "Include the model, firmware, cable, client version and what you expected separately."])
    return "\n".join(lines) + "\n"


def report(case, snapshots):
    if case not in CASES:
        raise ValueError("Unknown check")
    start = time.monotonic()
    data = dict(schema=1, case=case, utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                tool=match(text(ROOT/"VERSION"), VERSION), samples=[])
    for status in snapshots:
        row = sample(mapping(status))
        row.update(elapsed_s=round(time.monotonic()-start, 2), hardware=inventory())
        data["samples"].append(row)
    return data


def archive(data):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as out:
        out.writestr("Read-me.txt", summary(data))
        out.writestr("hardware.json", json.dumps(data, indent=2, allow_nan=False))
    return stream.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=CASES, default="inventory")
    parser.add_argument("--samples", type=int, default=1, help="1 to 120 observations")
    parser.add_argument("--interval", type=int, default=5, help="3 to 300 seconds between observations")
    parser.add_argument("--output", type=Path, help="New ZIP path, never overwritten")
    args = parser.parse_args()
    if not (1 <= args.samples <= 120 and 3 <= args.interval <= 300):
        parser.error("Use 1–120 samples and a 3–300 second interval.")

    def snapshots():
        for i in range(args.samples):
            if i:
                time.sleep(args.interval)
            print(f"Reading {i+1} of {args.samples}", file=sys.stderr, flush=True)
            yield current()

    dest = args.output or Path("qFT8-hardware-" + datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S") + ".zip")
    if dest.suffix.lower() != ".zip" or dest.exists() or dest.is_symlink():
        parser.error("Choose a new .zip file.")
    try:
        data = report(args.case, snapshots())
        payload = archive(data)
        with os.fdopen(
                os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as stream:
            stream.write(payload)
        print(summary(data), "Saved", dest)
    except OSError as exc:
        parser.error(exc.strerror)


if __name__ == "__main__":
    main()
