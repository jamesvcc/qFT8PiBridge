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
import re
import platform
import shutil
import subprocess
import time
from pathlib import Path

from .power import power_status
from .browser_settings import current as display_settings
from .identity import current as appliance_identity
from .hardware import inventory
from . import hardware_settings, power_settings
from . import paper
from .bridge import observe
from . import radio as radio_diagnostics
from . import info
from .instrumentation import Instrumentation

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


_previous_cpu = None


def cpu_usage():
    """Compute busy time between successive samples in the status collector."""
    global _previous_cpu
    fields = Path("/proc/stat").read_text().splitlines()[0].split()
    if fields[0] != "cpu" or len(fields) < 9:
        _previous_cpu = None
        return None
    ticks = list(map(int, fields[1:9]))
    total, idle = sum(ticks), ticks[3] + ticks[4]
    old, _previous_cpu = _previous_cpu, (total, idle)
    if old and total > old[0] and 0 <= idle - old[1] <= total - old[0]:
        return round(100 * (1 - (idle - old[1]) / (total - old[0])), 1)
    return None


def wifi_level():
    """Show dBm only for an unambiguous single wireless interface."""
    try:
        lines = Path("/proc/net/wireless").read_text().splitlines()[2:]
        if len(lines) == 1:
            level = int(lines[0].split()[3].rstrip("."))
            if -127 <= level < 0:
                return level
    except (OSError, ValueError, IndexError):
        pass
    return None


_power_health = (None, None)


def pi_power_health(now=None, board=None):
    """Read documented firmware flags at most once per 30 seconds, not battery telemetry."""
    global _power_health
    now = time.monotonic() if now is None else now
    last, result = _power_health
    if last is None or not 0 <= now - last < 30:
        try:
            raw = subprocess.run(["vcgencmd", "get_throttled"], capture_output=True,
                                 text=True, timeout=.25, check=True).stdout.strip()
            match = re.fullmatch(r"throttled=0x([0-9a-fA-F]{1,8})", raw)
            flags = int(match[1], 16) if match else None
            result = None if flags is None else dict(undervoltage_now=bool(flags & 1),
                          undervoltage_occurred=bool(flags & (1 << 16)),
                          throttled_now=bool(flags & 4))
        except (OSError, subprocess.SubprocessError):
            result = None
        _power_health = (now, result)
    # Raspberry Pi documents that the Zero range has no input undervoltage detector.
    # A zero flag on those boards must not be treated as a supply-health measurement.
    if isinstance(board, str) and board.startswith("Raspberry Pi Zero"):
        result = dict(undervoltage_supported=False, undervoltage_now=None,
                      undervoltage_occurred=None,
                      throttled_now=result.get("throttled_now") if result else None)
    return reading(result, "Pi firmware get_throttled")


def system_readings():
    def safe(fn, source):
        try:
            return reading(fn(), source)
        except (OSError, ValueError, KeyError, IndexError, OverflowError):
            return reading(None, source)

    def memory(used=False):
        fields = dict(line.split(":", 1) for line in
                      Path("/proc/meminfo").read_text().splitlines() if ":" in line)
        available = int(fields["MemAvailable"].split()[0])
        if not used:
            return round(available / 1024)
        total = int(fields["MemTotal"].split()[0])
        if total > 0 and 0 <= available <= total:
            return round(100 * (1 - available / total), 1)
        return None

    def disk_used():
        disk = shutil.disk_usage("/")
        if disk.total > 0:
            return round(100 * disk.used / disk.total, 1)
        return None

    def temperature():
        for zone in sorted(Path("/sys/class/thermal").glob("thermal_zone*")):
            try:
                if (zone / "type").read_text().strip() in ("cpu-thermal", "cpu_thermal"):
                    return round(int((zone / "temp").read_text()) / 1000, 1)
            except (OSError, ValueError):
                continue
        return None

    return {
        "cpu_percent": safe(cpu_usage, "/proc/stat"),
        "memory_used_percent": safe(lambda: memory(True), "/proc/meminfo"),
        "disk_used_percent": safe(disk_used, "Linux root filesystem"),
        "temperature_c": safe(temperature, "Linux CPU thermal zone"),
        "memory_available_mib": safe(memory, "/proc/meminfo"),
        "load_1m": safe(lambda: round(os.getloadavg()[0], 2), "Linux load average"),
        "disk_available_gib": safe(lambda: round(shutil.disk_usage("/").free / 1024**3, 1),
                                   "Linux root filesystem"),
        "uptime_minutes": safe(lambda: int(float(Path("/proc/uptime").read_text().split()[0]) // 60),
                               "/proc/uptime"),
    }


def installed_bridge():
    try:
        name = Path(os.readlink("/opt/qft8/current")).name
        match = re.fullmatch(r"(\d+\.\d+(?:\.\d+)?)(-bridge)?", name)
        return match[1] if match else None
    except OSError:
        return None


def bridge_distribution():
    try:
        name = Path(os.readlink("/opt/qft8/current")).name
        match = re.fullmatch(r"\d+\.\d+(?:\.\d+)?(-bridge)?", name)
        return ("Dedicated bridge" if match[1] else "Full distribution") if match else None
    except OSError:
        return None


def optional(path, default=None):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return default


def document(path, default=None):
    try:
        return json.loads(optional(path, "null")) or default
    except ValueError:
        return default


def updates():
    try:
        os_name = platform.freedesktop_os_release()["PRETTY_NAME"]
    except (OSError, KeyError):
        os_name = "Linux"
    try:
        revision = (ROOT / "REVISION").read_text().strip()[:8]
    except OSError:
        revision = None
    try:
        data = json.loads(Path("/run/qft8-updates.json").read_text())
        for item in data.values():
            item.pop("target", None)
            pid = item.pop("pid", None)
            if pid and not Path(f"/proc/{pid}").exists():
                item.update(state="failed", message="Maintenance interrupted. Check again")
            if item["state"] == "ready" and time.monotonic() - item["checked"] > 900:
                item["state"] = "expired"
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        data = {}
    return dict(os_name=os_name, commit=revision, jobs=data,
                channel="beta" if optional("/var/lib/qft8-update-channel") == "beta" else "stable",
                previous=optional("/opt/qft8-appliance/previous/VERSION"),
                history=document("/var/lib/qft8-update-history", []),
                last=document("/var/lib/qft8-last-update"),
                enabled=Path("/run/qft8-updates.sock").is_socket(),
                reboot=Path("/run/reboot-required").exists())


def connection(interfaces, recovery):
    """Match a current address to its interface even with recovery paused."""
    candidates = []
    for item in interfaces:
        dev = item.get("ifname", "")
        if not dev or dev == "lo":
            continue
        for addr in item.get("addr_info", []):
            if addr.get("family") != "inet" or addr.get("scope") != "global":
                continue
            ip = addr.get("local", "")
            if not ip or ip.startswith("169.254."):
                continue
            wifi = dev.startswith(("wl", "wlan")) or Path("/sys/class/net", dev, "wireless").exists()
            candidates.append((not wifi, dev, ip))
    if not candidates:
        return {"mode": "Offline"}
    wired, dev, ip = min(candidates)
    result = dict(device=dev, address=ip)
    if wired:
        return dict(result, mode="Ethernet" if dev.startswith(("eth", "en")) else "LAN")
    details = command("iw", "dev", dev, "info") or ""
    props = dict(line.strip().split(" ", 1) for line in details.splitlines()
                 if line.lstrip().startswith(("type ", "ssid ")))
    ap = props.get("type") == "AP" or (
        not props.get("type") and recovery and recovery.get("mode") == "hotspot"
        and recovery.get("address") == ip)
    return dict(result, mode="Hotspot" if ap else "Wi-Fi",
                ssid=props.get("ssid") or ((recovery or {}).get("ssid") if ap else None))


_links = []
_loads = []


def recent_readings(link, power, now):
    mode = (link or {}).get("mode", "Unknown")
    if not _links or _links[0]["mode"] != mode:
        _links.insert(0, dict(mode=mode, at=int(time.time())))
        del _links[8:]
    if power.get("state") in ("autonomous", "not_configured"):
        _loads.clear()
    watts = (power.get("value") or {}).get("battery_power_w_estimate")
    if type(watts) in (float, int) and (not _loads or now - _loads[0][0] >= 60):
        _loads.insert(0, (now, round(abs(watts), 2), int(time.time()),
                              power["value"].get("direction", "unknown")))
        del _loads[10:]
    return dict(links=list(_links), load=[dict(watts=w, at=t, flow=flow) for _, w, t, flow in _loads])


_instruments = Instrumentation()


def collect():
    service = command("systemctl", "show", "qft8-bridge.service",
                      "--property=ActiveState", "--value")
    transport = observe(command)
    devices = radio_diagnostics.inventory()
    serial = [entry["node"] for entry in devices["serial"]]
    usb_audio = [{k: entry[k] for k in ("card", "capture", "playback")}
                 for entry in devices["audio"]]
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
            recovery = {k: record.get(k) for k in ("mode", "ssid", "address", "associated", "mdns", "manual")}
    except (OSError, ValueError, KeyError, TypeError):
        pass
    try:
        link = connection(json.loads(raw), recovery) if raw else None
    except (ValueError, TypeError, AttributeError):
        link = None
    telemetry = info.snapshot() if service == "active" else None

    def upstream(key):
        if telemetry is None:
            return reading(None, "qFT8", "unsupported")
        return reading(telemetry.get(key), "qFT8 API v1")

    hardware = inventory()
    preferences = power_settings.current()
    power = power_status(prefs=preferences)
    output = hardware_settings.report()
    face = paper.current()
    if face:
        face["diagnostics"] = output.get("face", {})
    return {
        "hostname": platform.node(),
        "recent": recent_readings(link, power, time.monotonic()),
        "schema": 1, "observed_at": time.time(),
        "appliance_version": (ROOT / "VERSION").read_text().strip(),
        "qft8_version": installed_bridge(),
        "qft8_distribution": bridge_distribution(),
        "updates": updates(),
        "bridge": {"process": reading(service, "systemd"),
                   "listener": upstream("listening"), "client": upstream("clients"),
                   "tcp_listener": reading(transport["listener"], f"Linux TCP port {transport.get('port')}; ownership unverified"),
                   "tcp_peers": reading(transport["peers"], "Established TCP peer addresses"),
                   "tcp_idle": reading(transport["idle"], "TCP listener without active connections"),
                   "tcp_connections": reading(transport["connections"], f"Linux established TCP port {transport.get('port')}; not qFT8 sessions")},
        "radio": {"serial_candidates": reading(serial, "Linux inventory"),
                  "cat": upstream("cat"), "model": upstream("model"), "frequency": upstream("frequency_hz"),
                  "band": upstream("band"), "mode": upstream("radio_mode")},
        "audio": {"usb_cards": reading(usb_audio, "Linux inventory"),
                  "input": upstream("input_open"), "output": upstream("output_open"),
                  "level": upstream("level_dbfs"), "silence": upstream("silent_s")},
        "activity": upstream("activity"), "last_decode": upstream("last_decode"),
        "radio_diagnostics": {"devices": devices,
                              "bridge_audio": radio_diagnostics.audio_status()},
        "wifi_dbm": reading(wifi_level(), "/proc/net/wireless"),
        "connection": reading(link, "Linux interface and iw"),
        "network": reading(addresses if raw else None, "Linux IP inventory"),
        "saved_networks": document("/run/qft8-recovery/networks.json", []),
        "network_timing": document("/var/lib/qft8-network-timing", [30, 300]),
        "network_trial": optional("/run/qft8-recovery/confirm"),
        "recovery": reading(recovery, "Independent network recovery"),
        "clock": reading(command("timedatectl", "show", "-p",
                                 "NTPSynchronized", "--value"), "systemd"),
        "system": {**system_readings(), "power_health": pi_power_health(board=hardware.get("board"))},
        "power": power,
        "display_settings": display_settings(),
        "paper": face,
        "identity": appliance_identity(),
        "hardware": hardware,
        "hardware_settings": hardware_settings.current(),
        "lighting": hardware_settings.lighting(),
        "light_request": document(str(hardware_settings.PATH.with_name("light-request.json")), {}),
        "power_settings": preferences,
        "display_output": output,
        "information_server": reading(telemetry, "qFT8 API v1"),
        "radio_instruments": _instruments.update(telemetry, time.monotonic()),
    }
