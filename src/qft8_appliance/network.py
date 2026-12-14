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
#  Purpose:     Provide independent, conservative Wi-Fi recovery.
#
# =============================================================================

"""Root recovery helper; no bridge, display or console dependencies."""

import argparse
import fcntl
import ipaddress
import json
import os
import re
import secrets
import subprocess
import tempfile
import time
import uuid
from pathlib import Path

ETC = Path("/etc/qft8-appliance")
CONFIG = ETC / "recovery.json"
KEYFILES = Path("/etc/NetworkManager/system-connections")
MARKER = Path("/boot/firmware/qft8-force-hotspot")
RUNTIME = Path("/run/qft8-recovery")
LOCK = Path("/var/lib/qft8-appliance/install.lock")


def cmd(*args, timeout=8):
    return subprocess.check_output(args, text=True, timeout=timeout).strip()


def write(path, text, mode):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        os.fchmod(stream.fileno(), mode)
        stream.write(text.encode())
        stream.flush()
        os.fsync(stream.fileno())
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def addresses():
    result = json.loads(cmd("ip", "-j", "address", "show", "up"))
    valid = []
    for item in result:
        if item["ifname"] == "lo":
            continue
        for entry in item.get("addr_info", []):
            if entry.get("family") not in ("inet", "inet6") or entry.get("scope") != "global":
                continue
            address = ipaddress.ip_address(entry["local"])
            if not (address.is_link_local or address.is_loopback or
                    address.is_unspecified or address.is_multicast):
                valid.append((item["ifname"], str(address)))
    return valid


def choose_subnet(routes):
    used = []
    for route in routes:
        dst = route.get("dst", "default")
        if dst == "default":
            continue
        try:
            net = ipaddress.ip_network(dst, strict=False)
        except ValueError:
            continue
        if net.version == 4:
            used.append(net)
    for third in (50, 51, 52, 53, 54, 55, 56, 57, 58, 59):
        network = ipaddress.ip_network(f"192.168.{third}.0/24")
        if not any(network.overlaps(net) for net in used):
            return str(network[1])
    raise RuntimeError("No free recovery subnet in the reserved candidate range.")


PASSWORD_ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"


def new_password():
    return "".join(secrets.choice(PASSWORD_ALPHABET) for _ in range(12))


def profile_path(info):
    uid = str(uuid.UUID(info["uuid"]))
    return KEYFILES / ("qft8-recovery-" + uid + ".nmconnection")


def profile_text(info):
    return (
        "[connection]\nid=qft8-recovery-" + info["uuid"] +
        "\nuuid=" + info["uuid"] + "\ntype=wifi\ninterface-name=" +
        info["device"] + "\nautoconnect=false\n\n[wifi]\nmode=ap\nssid=" +
        info["ssid"] + "\nband=bg\n\n[wifi-security]\nkey-mgmt=wpa-psk\n"
        "proto=rsn;\npmf=2\npsk-flags=0\npsk=" + info["password"] +
        "\n\n[ipv4]\nmethod=shared\naddress1=" +
        info["address"] + "/24\n\n[ipv6]\nmethod=disabled\n"
    )


def verify_profile(info):
    if cmd("nmcli", "-g", "connection.uuid", "connection", "show",
           "uuid", info["uuid"]) != info["uuid"]:
        raise RuntimeError("Recovery profile could not be loaded.")
    # Read the loaded secret privately, never print it or include it in errors.
    actual = cmd("nmcli", "--show-secrets", "-g",
                 "802-11-wireless-security.psk", "connection", "show",
                 "uuid", info["uuid"])
    if not secrets.compare_digest(actual, info["password"]):
        raise RuntimeError("Recovery password differs from the loaded NetworkManager profile.")


def rotate_password(password=None):
    if password is not None and not re.fullmatch(r"[A-Za-z0-9.!@#_+?=-]{8,63}", password):
        raise ValueError("Invalid hotspot password")
    if os.geteuid() != 0:
        raise RuntimeError("Run with sudo from the home LAN or local console.")
    with LOCK.open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if MARKER.exists():
            raise RuntimeError("Remove the force-hotspot marker and return to the home LAN first.")
        info = json.loads(CONFIG.read_text())
        if active_uuid(info["device"]) == info["uuid"]:
            raise RuntimeError("Recovery hotspot is active; return to the home LAN first.")
        if password is not None and not addresses():
            raise RuntimeError("Home network unavailable.")
        path = profile_path(info)
        previous = path.read_text()
        updated = dict(info, password=password or new_password())
        try:
            write(path, profile_text(updated), 0o600)
            cmd("nmcli", "connection", "load", str(path))
            verify_profile(updated)
            write(CONFIG, json.dumps(updated) + "\n", 0o600)
        except BaseException:
            write(path, previous, 0o600)
            cmd("nmcli", "connection", "load", str(path))
            raise
        if password is not None:
            return
        print("Recovery password changed and verified against NetworkManager.")
        print("SSID:", updated["ssid"])
        print(f"View the new password in a private terminal with sudo cat {CONFIG}")
        print("Existing network connections were not restarted.")


def provision():
    if not CONFIG.exists():
        try:
            if cmd("nmcli", "-t", "-f", "RUNNING", "general") != "running":
                return False
            devices = cmd("nmcli", "-t", "-f", "DEVICE,TYPE", "device", "status")
            wifi = []
            for line in devices.splitlines():
                name, sep, kind = line.partition(":")
                if sep and kind == "wifi" and re.fullmatch(r"[A-Za-z0-9_.-]{1,15}", name):
                    if cmd("nmcli", "-g", "WIFI-PROPERTIES.AP",
                           "device", "show", name) == "yes":
                        wifi.append(name)
            if not wifi:
                return False
        except (OSError, subprocess.SubprocessError):
            return False
        # Keep the existing NetworkManager profiles completely untouched.
        uid = str(uuid.uuid4())
        info = {"uuid": uid, "device": wifi[0],
                "ssid": "qFT8-Station-" + uid[:4].upper(),
                "password": new_password(),
                "address": choose_subnet(json.loads(cmd(
                    "ip", "-j", "route", "show", "table", "all")))}
        write(CONFIG, json.dumps(info) + "\n", 0o600)
    info = json.loads(CONFIG.read_text())
    path = profile_path(info)
    if not path.exists():
        write(path, profile_text(info), 0o600)
    cmd("nmcli", "connection", "load", str(path))
    verify_profile(info)
    return True


def decision(info, observed, force=False, wait_elapsed=True, active=None):
    if observed is None:
        return "unknown"
    if active == info.get("uuid") and active is not None and (info["device"], info["address"]) in observed:
        return "hotspot"
    if observed and not force:
        return "lan"
    if not force and not wait_elapsed:
        return "waiting"
    return "activate"


def publish(mode, info):
    RUNTIME.mkdir(mode=0o755, exist_ok=True)
    RUNTIME.chmod(0o755)
    write(RUNTIME / "status.json", json.dumps({
        "mode": mode, "ssid": info["ssid"], "address": info["address"],
        "monotonic": time.monotonic(),
    }) + "\n", 0o644)


def active_uuid(device):
    active = cmd("nmcli", "-t", "-f", "UUID,DEVICE", "connection", "show", "--active")
    return next((line.partition(":")[0] for line in active.splitlines()
                 if line.partition(":")[2] == device), None)


def recover():
    if not CONFIG.exists():
        return
    with LOCK.open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        info = json.loads(CONFIG.read_text())
        stamp = RUNTIME / "offline-since"
        try:
            if cmd("nmcli", "-t", "-f", "RUNNING", "general") != "running":
                stamp.unlink(missing_ok=True)
                publish("unavailable", info)
                return
            observed = addresses()
            # Observe the OS for at least 60 seconds at boot. During a
            # subsequent outage require two observations 30s apart.
            force = MARKER.exists()
            if observed:
                stamp.unlink(missing_ok=True)
            elif not stamp.exists():
                RUNTIME.mkdir(mode=0o755, exist_ok=True)
                write(stamp, str(time.monotonic()), 0o600)
            elapsed = stamp.exists() and time.monotonic() - float(stamp.read_text()) >= 30
            mode = decision(info, observed, force, elapsed, active_uuid(info["device"]))
            if mode != "activate":
                publish(mode, info)
                return
            # Never preempt a healthy LAN unless explicitly forced via boot marker.
            # A pending NM connection may still be acquiring an address.
            if not force:
                device_state = cmd("nmcli", "-g", "GENERAL.STATE",
                                   "device", "show", info["device"])
                match = re.match(r"(\d+)", device_state)
                if not match or 40 <= int(match[1]) <= 90:
                    publish("waiting", info)
                    return
                if addresses():
                    publish("lan", info)
                    return
            cmd("nmcli", "--wait", "25", "connection", "up", "uuid", info["uuid"],
                "ifname", info["device"], timeout=32)
            result = decision(info, addresses(), force, active=active_uuid(info["device"]))
            publish("hotspot" if result == "hotspot" else "unavailable", info)
        except (OSError, ValueError, KeyError, subprocess.SubprocessError):
            stamp.unlink(missing_ok=True)
            publish("unavailable", info)
            raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--provision", action="store_true")
    mode.add_argument("--rotate-password", action="store_true",
                      help="Generate a new password while on the home LAN")
    args = parser.parse_args()
    if args.rotate_password:
        try:
            rotate_password()
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
            raise SystemExit("Recovery password change stopped: " + str(exc)) from None
    elif args.provision:
        print("Recovery profile provisioned" if provision() else
              "Recovery unavailable: no supported NetworkManager Wi-Fi adapter")
    else:
        recover()
