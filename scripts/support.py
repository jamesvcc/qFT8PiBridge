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
#  Purpose:     Collect a bounded, privacy-filtered support archive.
#
# =============================================================================

"""Only fixed sources. Never copy configuration, journal text or arbitrary files."""
import base64
import fcntl
import io
import json
import shutil
import os
import stat
import platform
import re
import subprocess
import time
import zipfile
from pathlib import Path

LOCK = Path("/run/qft8-support.lock")
STATUS = Path("/run/qft8-appliance/status.json")
UNITS = ("qft8-appliance", "qft8-bridge", "qft8-power", "qft8-display",
         "qft8-network", "qft8-radio-audio", "qft8-install-recovery", "qft8-updates@*",
         "NetworkManager", "avahi-daemon", "systemd-timesyncd", "pipewire", "wireplumber")
EVENTS = """failed error exception denied stopped starting started restart timeout unreachable
refused connected disconnected charging reset interruption unavailable invalid overflow throttled
undervoltage warning busy locked serial permission device usb audio capture playback pipewire
bridge client connection listening install maintenance update activated failed activation rollback
power display battery thermal memory oom clock sync dhcp wlan firmware i2c spi gpio voltage
alsa pulse underrun overrun network link carrier crash killed read write shutdown removed found
missing port radio cat stale file directory traceback assertion calibration low stuck degraded
collision conflict registering withdrawing multicast joining association associated dnsmasq dhcpdiscover dhcpoffer dhcprequest dhcpack deauthenticated authentication handshake encrypt corrupt pending recovery station hardware monitoring""".split()
ERRORS = ("OSError", "PermissionError", "ValueError", "KeyError", "TypeError", "ImportError",
          "RuntimeError", "TimeoutError", "ConnectionError", "FileNotFoundError", "IOException")


def run(*args):
    return subprocess.check_output(args, timeout=5, text=True, errors="replace",
                                   stderr=subprocess.DEVNULL).strip()


def events(*args):
    # Journal text can include credentials, radio traffic, coordinates and station names.
    # Retain a timeline of typed signals and source locations only.
    rows = run("journalctl", "--no-pager", "-q", "-n", "300", "-o", "json",
               "--output-fields=MESSAGE,PRIORITY,ERRNO", *args)
    result = []
    for line in rows.splitlines():
        entry = json.loads(line)
        msg = str(entry.get("MESSAGE", ""))[:8192]
        words = set(re.findall("[a-z]+", msg.lower()))
        flags = [w for w in EVENTS if w in words]
        for event in ("AP-ENABLED", "AP-DISABLED", "AP-STA-CONNECTED",
                      "AP-STA-DISCONNECTED", "AP-STA-POSSIBLE-PSK-MISMATCH"):
            if event in msg.split():
                flags.append(event)
        flags.extend(e for e in ERRORS if e in msg)
        frame = re.search(r'/(appliance|battery|power|network|server|display|maintenance|status|info|bridge|radio|install|settings)\.py", line (\d+)', msg)
        if not flags and not frame and int(entry.get("PRIORITY", 6)) > 4:
            continue
        result.append(dict(utc_us=int(entry["__REALTIME_TIMESTAMP"]),
                           priority=int(entry.get("PRIORITY", 6)),
                           errno=int(entry["ERRNO"]) if str(entry.get("ERRNO")).isdigit() else None,
                           signals=flags, location=frame.groups() if frame else None))
    return result


def select(obj, fields):
    return {k: obj[k] for k in fields.split() if k in obj and type(obj[k]) in (int,float,bool,str,type(None))}


def display_snapshot(data):
    """Export controller observations without the panel image or station identity."""
    output = data.get("display_output") or {}
    result = select(output, "mode backend state buttons")
    if result.get("backend") != "epd-v4":
        return result
    paper = data.get("paper") or {}
    face = output.get("face") or {}
    if not isinstance(face, dict) or not isinstance(paper, dict):
        return result
    record = {}
    fields = ("refreshed full recovered partials skipped errors wakes bytes "
              "duration_ms changed_bytes next_check")
    for key in fields.split():
        value = face.get(key)
        if type(value) is int and 0 <= value < 2**53:
            record[key] = value
    allowed = {
        "state": ("Starting", "Operating", "Radio only", "Standby", "Connection unavailable",
                  "Bridge unavailable", "Updating", "Shutting down", "Testing", "Low battery"),
        "reason": ("Scheduled check", "Image unchanged", "Panel settling", "Waiting for radio or client",
                   "Confirming disconnect", "Retry after display fault", "Display paused"),
        "error_kind": ("OSError", "RuntimeError", "PermissionError", "ValueError", "KeyError",
                       "TimeoutError", "TypeError", "ImportError", "ModuleNotFoundError",
                       "FileNotFoundError", "AttributeError", "BlockingIOError", "Unknown"),
    }
    for key, choices in allowed.items():
        if face.get(key) in choices:
            record[key] = face[key]
    if type(paper.get("interval")) is int:
        record["interval"] = paper["interval"]
    record["applied"] = bool(paper.get("revision") and output.get("revision") == paper["revision"]
                             and output.get("state") == "active")
    result["face"] = record
    return result


def snapshot(data):
    def value(name):
        return (data.get(name) or {}).get("value") or {}
    info = select(value("information_server"), "maintenance_idle listening clients sharing serial_open serial_rx keyed input_open output_open sample_rate audio_error clock_synced last_decode "
                  "frequency_hz level_dbfs silent_s clipping offset_ms slot_decodes recent_decodes tx_armed")
    version = value("information_server").get("client_version")
    if isinstance(version, str) and re.fullmatch(r"\d{1,3}\.\d{1,3}(?:\.\d{1,3})?",version):
        info["client_version"] = version
    for k in ("activity", "cat", "health"):
        v = value("information_server").get(k)
        if v in ("ok", "error", "receiving", "transmitting", "idle", "fault", "degraded"):
            info[k] = v
    radio = data.get("radio_diagnostics") or {}
    dev = radio.get("devices") or {}
    usb = {}
    for group in ("audio","serial"):
        usb[group] = [dict(select(entry, "capture playback"),
                           **select(entry.get("usb") or {}, "vendor_id product_id")) for entry in (dev.get(group) or [])]
    audio = radio.get("bridge_audio") or {}
    hw = data.get("hardware") or {}
    updates = data.get("updates") or {}
    return dict(version=select(data, "appliance_version qft8_version qft8_distribution observed_at"),
                system={k: v.get("value") for k,v in data.get("system", {}).items()
                        if isinstance(v,dict) and type(v.get("value")) in (int,float)},
                board=select(hw, "board kernel architecture"), usb=usb, session=info,
                audio={k:[select(e,"null monitor usb state") for e in (audio.get(k) or [])] for k in ("sources","sinks")},
                bridge={k: data.get("bridge",{}).get(k,{}).get("value") for k in
                        ("tcp_connections","tcp_idle","tcp_listener","process")},
                power=select(value("power"), "backend bus_voltage_v shunt_voltage_mv battery_current_ma "
                             "battery_percent runtime_minutes sampling_interval average_draw_ma estimate_state "
                             "low_voltage_warning warning_mv shunt_ohms capacity_mah unmeasured_seconds"),
                ups_state=data.get("power", {}).get("state"),
                ups_profile=dict(select(data.get("power", {}).get("hardware", {}),
                    "profile kind manufacturer model hardware_revision battery_type nominal_capacity_mah "
                    "identity_source detection physical_qualification locally_commissioned"),
                    capabilities=select(data.get("power", {}).get("hardware", {}).get("capabilities", {}),
                        "battery_voltage battery_current battery_power charge_estimate charging_status "
                        "runtime_estimate external_power nominal_capacity software_power_control")),
                pi_power_health=dict(select(data.get("system", {}).get("power_health", {}), "state source"),
                    flags=select(data.get("system", {}).get("power_health", {}).get("value") or {},
                                 "undervoltage_supported undervoltage_now undervoltage_occurred throttled_now")),
                display=display_snapshot(data),
                settings={key:select(data.get(key) or {}, fields) for key, fields in (
                    ("hardware_settings", "state mode rotation width height origin grid"),
                    ("display_settings", "state page interval"),
                    ("power_settings", "state mode shunt interval warning_mv profile nominal_capacity_mah"),
                    ("bridge_settings", "state tx_volume"))},
                network=select(value("recovery"),"mode associated mdns"), wifi_dbm=value("wifi_dbm") or None,
                synced=value("clock") or None, software=select(updates, "os_name commit channel reboot enabled"),
                jobs={k:select(v,"state checked") for k,v in (updates.get("jobs") or {}).items() if k in ("os","appliance","bridge")})


def bundle():
    with LOCK.open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        output = io.BytesIO()
        failures = {}
        started = time.monotonic()
        with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
            def add(name, fn):
                try:
                    if time.monotonic()-started > 42:
                        raise TimeoutError
                    data = fn()
                    archive.writestr(name+".json", json.dumps(data, indent=2))
                except Exception as exc:
                    failures[name] = type(exc).__name__

            def status():
                with os.fdopen(os.open(STATUS, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)) as file:
                    if not stat.S_ISREG(os.fstat(file.fileno()).st_mode):
                        raise ValueError
                    record = json.loads(file.read(262144))
                return dict(age_seconds=round(time.monotonic()-record["monotonic"],1),
                            data=snapshot(record["status"]))

            add("station",status)
            add("systemd",lambda: run("systemctl","show","--no-pager",
                "-p","Id,ActiveState,SubState,Result,NRestarts,ExecMainStatus,ActiveEnterTimestampMonotonic,MemoryCurrent",
                *[u+".service" for u in UNITS if "*" not in u], "qft8-updates.socket","qft8-network.timer").splitlines())
            add("clock",lambda: run("timedatectl","show","-p","NTPSynchronized,NTP,CanNTP").splitlines())
            add("throttling",lambda: run("vcgencmd","get_throttled"))
            packages = {"pipewire","pipewire-pulse","wireplumber","network-manager","python3","python3-pil",
                        "python3-smbus","python3-spidev","python3-libgpiod","python3-pygame","dnsmasq-base"}
            add("packages",lambda: [row for row in run("dpkg-query","-W").splitlines()
                                    if row.split()[0].split(":")[0] in packages])
            add("storage",lambda: dict(free_bytes=shutil.disk_usage("/").free,
                                       load=Path("/proc/loadavg").read_text().split()[:3]))
            add("devices",lambda: {pattern:len(list(Path("/dev").glob(pattern))) for pattern in
                ("ttyUSB*", "ttyACM*", "serial/by-id/*", "snd/pcm*c", "snd/pcm*p",
                 "spidev*", "i2c-*", "gpiochip*", "fb*", "dri/card*")})
            add("usb",lambda: [dict(vendor=(p/"idVendor").read_text().strip(),
                                    product=(p/"idProduct").read_text().strip(),
                                    speed=(p/"speed").read_text().strip())
                               for p in Path("/sys/bus/usb/devices").glob("*") if (p/"idVendor").exists()])
            add("links",lambda: [dict(type="wifi" if (p/"wireless").exists() else "other",
                state=(p/"operstate").read_text().strip(),
                errors={key:int((p/"statistics"/key).read_text()) for key in
                        ("rx_errors","tx_errors","rx_dropped","tx_dropped")})
                for p in Path("/sys/class/net").glob("*")])
            add("memory",lambda: Path("/proc/meminfo").read_text().splitlines())
            for unit in UNITS:
                add("journal/"+unit.replace("@*",""), lambda: events("-b", "-u", unit+".service")
                    if unit not in ("pipewire","wireplumber") else events("-b","--user-unit="+unit+".service"))
            add("journal/wireless",lambda: events("-b","-u","wpa_supplicant.service"))
            add("journal/leases",lambda: events("-b","-t","dnsmasq-dhcp"))
            add("journal/audio-server",lambda: events("-b","--user-unit=pipewire-pulse.service"))
            add("journal/usb",lambda: events("-k","-b","--grep=usb|ttyACM|ttyUSB|snd|voltage|throttl"))
            add("journal/kernel",lambda: events("-k","-b","-p","warning"))
            add("journal/previous-boot",lambda: events("-b","-1","-p","warning","-u","qft8-*.service"))
            archive.writestr("manifest.json",json.dumps(dict(format=1,collected_utc=int(time.time()),
                uptime_s=int(time.monotonic()),kernel=platform.release(),missing=failures,
                policy="Up to 300 events per source. Empty lists mean no retained matches. Raw journal text omitted."),indent=2))
            archive.writestr("README.txt","Include the time, expected result and what happened. Review before sharing. "
                             "No upload is performed. Journal timestamps are microseconds since Unix epoch.")
        return base64.b64encode(output.getvalue()).decode("ascii")
