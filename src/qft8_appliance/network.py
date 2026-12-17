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
import socket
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
    stream = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    temporary = Path(stream.name)
    try:
        with stream:
            os.fchmod(stream.fileno(), mode)
            stream.write(text.encode())
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        fd = os.open(path.parent, os.O_DIRECTORY | os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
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


def choose_password(label):
    from getpass import getpass
    print("Use 8–63 letters, digits or . ! @ # _ + ? = -")
    while True:
        secret = getpass(label + " password: ")
        if re.fullmatch(r"[A-Za-z0-9.!@#_+?=-]{8,63}", secret) and secret == getpass("Repeat password: "):
            return secret
        print("Invalid or mismatched password. Try again.")


def ssid_text(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ._+-]{0,31}", value):
        raise ValueError("Use a simple network name of up to 32 characters")
    return value.rstrip()


def profile_path(info):
    uid = str(uuid.UUID(info["uuid"]))
    return KEYFILES / ("qft8-recovery-" + uid + ".nmconnection")


HOTSPOT_SECURITY = ("key-mgmt=wpa-psk", "proto=rsn;", "pairwise=ccmp;", "group=ccmp;", "pmf=1")


def profile_text(info):
    return (
        "[connection]\nid=qft8-recovery-" + info["uuid"] +
        "\nuuid=" + info["uuid"] + "\ntype=wifi\ninterface-name=" +
        info["device"] + "\nautoconnect=false\n\n[wifi]\nmode=ap\nssid=" +
        info["ssid"] + "\nband=bg\n\n[wifi-security]\n" +
        "\n".join(HOTSPOT_SECURITY) + "\npsk-flags=0\npsk=" + info["password"] +
        "\n\n[ipv4]\nmethod=shared\naddress1=" +
        info["address"] + "/24\n\n[ipv6]\nmethod=disabled\n"
    )


def verify_hotspot_security(info):
    value = cmd("nmcli", "-g", "802-11-wireless-security.pmf",
                "connection", "show", "uuid", info["uuid"])
    if value.split(" ", 1)[0] != "1":
        raise RuntimeError("Hotspot PMF setting could not be verified.")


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
    verify_hotspot_security(info)


def rotate_password(password):
    if not re.fullmatch(r"[A-Za-z0-9.!@#_+?=-]{8,63}", password):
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
        if not addresses():
            raise RuntimeError("Home network unavailable.")
        path = profile_path(info)
        previous = path.read_text()
        updated = dict(info, password=password)
        try:
            write(path, profile_text(updated), 0o600)
            cmd("nmcli", "connection", "load", str(path))
            verify_profile(updated)
            write(CONFIG, json.dumps(updated) + "\n", 0o600)
        except BaseException:
            write(path, previous, 0o600)
            cmd("nmcli", "connection", "load", str(path))
            raise


def prepare_hotspot(default="qFT8-Station"):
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
                "ssid": ssid_text(input(f"Hotspot name [{default}]: ").strip() or default),
                "password": choose_password("Hotspot"),
                "address": choose_subnet(json.loads(cmd(
                    "ip", "-j", "route", "show", "table", "all")))}
        return info
    return None


def provision(prepared=None):
    if not CONFIG.exists():
        info = prepare_hotspot() if prepared is None else prepared
        if not info:
            return False
        write(CONFIG, json.dumps(info) + "\n", 0o600)
    info = json.loads(CONFIG.read_text())
    path = profile_path(info)
    desired = profile_text(info)
    previous = path.read_text() if path.exists() else None
    # NetworkManager can reformat the keyfile after a local edit. Preserve
    # unrelated fields and limit migration to the appliance security group.
    updated = desired
    if previous is not None:
        before, sep, section = previous.partition("[wifi-security]\n")
        if not sep or ("uuid=" + info["uuid"]) not in before.splitlines():
            raise RuntimeError("Unexpected recovery profile. Check its UUID and Wi-Fi security.")
        security, boundary, rest = section.partition("\n[")
        keys = {setting.partition("=")[0] for setting in HOTSPOT_SECURITY}
        lines = [line for line in security.split("\n")
                 if line.partition("=")[0].strip() not in keys]
        security = "\n".join([*HOTSPOT_SECURITY, *lines])
        updated = before + sep + security + boundary + rest
    try:
        if previous != updated:
            write(path, updated, 0o600)
        cmd("nmcli", "connection", "load", str(path))
        verify_profile(info)
    except BaseException:
        if previous is not None and previous != updated:
            write(path, previous, 0o600)
            cmd("nmcli", "connection", "load", str(path))
        raise
    return True


def decision(info, observed, force=False, wait_elapsed=True, active=None):
    if observed is None:
        return "unknown"
    if active == info.get("uuid") and active is not None and (info["device"], info["address"]) in observed:
        return "hotspot"
    if active is not None and active == info.get("uuid"):
        return "unavailable"
    if observed and not force:
        return "lan"
    if not force and not wait_elapsed:
        return "waiting"
    return "activate"


def hotspot_health(info):
    """Report association count only. Never retain station identifiers."""
    try:
        rows = cmd("iw", "dev", info["device"], "station", "dump").splitlines()
        return sum(row.startswith("Station ") for row in rows)
    except (OSError, subprocess.SubprocessError):
        return None


def refresh_name(mode, previous):
    """Re-announce on LAN return. Limit repairs to one per continuous failure."""
    if mode != "lan":
        return "idle"
    try:
        if previous in ("hotspot", "waiting", "unavailable", None):
            cmd("systemctl", "--no-block", "restart", "avahi-daemon.service", timeout=3)
            return "refreshing"
        name = socket.gethostname().split(".")[0] + ".local"
        result = cmd("avahi-resolve-host-name", "-4", "--", name, timeout=4)
        if result.split()[-1:] and result.split()[-1] in {ip for _, ip in addresses()}:
            return "resolved"
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return "unresolved"


def name_status(mode):
    try:
        old = json.loads((RUNTIME / "status.json").read_text())
    except (OSError, ValueError):
        old = {}
    previous = old.get("mode") if isinstance(old, dict) else None
    result = refresh_name(mode, previous)
    if (result == "unresolved" and previous == "lan"
            and old.get("mdns") not in ("unresolved", "refreshing")):
        return refresh_name(mode, None)
    return result


TIMING = Path("/var/lib/qft8-network-timing")
FALLBACK = (30, 60, 120, 300, 600)
RETRY = (0, 300, 600, 900, 1800)


def timing():
    try:
        pair = json.loads(TIMING.read_text())
        if (isinstance(pair, list) and len(pair) == 2 and all(type(v) is int for v in pair)
                and pair[0] in FALLBACK and pair[1] in RETRY):
            return pair
    except (OSError, ValueError):
        pass
    return [30, 300]


def publish(mode, info):
    RUNTIME.mkdir(mode=0o755, exist_ok=True)
    RUNTIME.chmod(0o755)
    write(RUNTIME / "status.json", json.dumps({
        "manual": MARKER.exists() or (ETC / "field-mode").exists(),
        "mdns": name_status(mode),
        "associated": hotspot_health(info) if mode == "hotspot" else None,
        "mode": mode, "ssid": info["ssid"], "address": info["address"],
        "monotonic": time.monotonic(),
    }) + "\n", 0o644)


def active_uuid(device):
    active = cmd("nmcli", "-t", "-f", "UUID,DEVICE", "connection", "show", "--active")
    return next((line.partition(":")[0] for line in active.splitlines()
                 if line.partition(":")[2] == device), None)


SAVED = ETC / "saved-networks.json"
TRIAL = RUNTIME / "trial"
ACCEPT = RUNTIME / "confirmed"


def saved_networks():
    return json.loads(SAVED.read_text()) if SAVED.exists() else {}


def expose_networks():
    RUNTIME.mkdir(mode=0o755, exist_ok=True)
    path = RUNTIME / "networks.json"
    value = json.dumps(sorted(saved_networks()))
    if not path.exists() or path.read_text() != value:
        write(path, value, 0o644)


def activate(info, uid):
    cmd("nmcli", "--wait", "25", "connection", "up", "uuid", uid,
        "ifname", info["device"], timeout=32)
    if uid == info["uuid"] and (info["device"], info["address"]) not in addresses():
        raise RuntimeError("Hotspot address unavailable")
    if active_uuid(info["device"]) != uid:
        raise RuntimeError("Connection did not activate")


def home_profile(info):
    """Use a remembered station or an autoconnect infrastructure profile."""
    remembered = ETC / "last-home"
    preferred = remembered.read_text().strip() if remembered.exists() else ""
    rows = cmd("nmcli", "-t", "-f", "UUID,TYPE,AUTOCONNECT", "connection", "show")
    candidates = []
    for row in rows.splitlines():
        uid, kind, auto = row.split(":")
        if (kind in ("wifi", "802-11-wireless") and uid != info["uuid"]
                and (auto == "yes" or uid == preferred)):
            candidates.append(uid)
    for uid in sorted(candidates, key=lambda item: item != preferred):
        if cmd("nmcli", "-g", "802-11-wireless.mode", "connection", "show",
               "uuid", uid) in ("infrastructure", "", "--"):
            return uid
    raise RuntimeError("No saved home Wi-Fi")


def wifi(action, name, password, reply, check_idle):
    """Caller holds the install lock. Only console-owned profiles are editable."""
    info = json.loads(CONFIG.read_text())
    saved = saved_networks()
    previous = active_uuid(info["device"])
    if MARKER.exists() or TRIAL.exists():
        raise RuntimeError("Network changes paused")
    physical = action == "button"
    if physical:
        if previous == info["uuid"]:
            action = "home"
        elif previous and addresses():
            action = "hotspot"
        else:
            raise RuntimeError("Wait for Wi-Fi")
    if action not in ("hotspot", "home"):
        name = ssid_text(name)
    if action == "rename":
        if previous == info["uuid"] or not addresses():
            raise RuntimeError("Reconnect at home first")
        path = profile_path(info)
        old = path.read_text()
        try:
            info["ssid"] = name
            write(path, profile_text(info), 0o600)
            cmd("nmcli", "connection", "load", str(path))
            verify_profile(info)
            write(CONFIG, json.dumps(info), 0o600)
        except Exception:
            write(path, old, 0o600)
            cmd("nmcli", "connection", "load", str(path))
            raise
        publish("lan", info)
    elif action == "save":
        if not isinstance(password, str) or not re.fullmatch(r"[ -~]{8,63}", password) or password.strip() != password:
            raise ValueError("Invalid key")
        uid = saved.get(name) or str(uuid.uuid4())
        if uid == previous:
            raise RuntimeError("Disconnect from that network before editing")
        path = KEYFILES / ("qft8-wifi-" + uid + ".nmconnection")
        old = path.read_text() if path.exists() else None
        key = password.replace(chr(92), chr(92)*2)
        profile = (f"[connection]\nid=qft8-wifi-{uid}\nuuid={uid}\ntype=wifi\n"
                   f"interface-name={info['device']}\nautoconnect=false\n"
                   f"[wifi]\nmode=infrastructure\nssid={name}\n"
                   f"[wifi-security]\nkey-mgmt=wpa-psk\npsk={key}\n"
                   "[ipv4]\nmethod=auto\n[ipv6]\nmethod=auto\n")
        try:
            write(path, profile, 0o600)
            cmd("nmcli", "connection", "load", str(path))
            saved[name] = uid
            write(SAVED, json.dumps(saved), 0o600)
        except Exception:
            if old is not None:
                write(path, old, 0o600)
                cmd("nmcli", "connection", "load", str(path))
            else:
                path.unlink(missing_ok=True)
                cmd("nmcli", "connection", "reload")
            raise
        expose_networks()
    elif action == "forget":
        uid = saved[name]
        if uid == previous:
            raise RuntimeError("Network in use")
        cmd("nmcli", "connection", "delete", "uuid", uid)
        del saved[name]
        write(SAVED, json.dumps(saved), 0o600)
        expose_networks()
    else:
        uid = (info["uuid"] if action == "hotspot" else
               home_profile(info) if action == "home" else saved[name])
        if uid == previous:
            raise RuntimeError("Already connected")
        expose_networks()
        fallback = previous or info["uuid"]
        ACCEPT.unlink(missing_ok=True)
        token = uuid.uuid4().hex
        write(TRIAL, json.dumps({"previous": fallback, "token": token, "target": uid}), 0o600)
        try:
            reply({"revision": token[:16], "switching": True})
            time.sleep(2)
            try:
                check_idle()
            except Exception:
                # No interface change yet. Reconnecting even to the previous
                # profile here would interrupt the newly active client.
                TRIAL.unlink(missing_ok=True)
                return
            if action == "hotspot" and previous:
                write(ETC / "last-home", previous, 0o600)
            activate(info, uid)
            if action == "home" and not any(dev == info["device"] and ":" not in ip for dev, ip in addresses()):
                raise RuntimeError("No home address")
            publish("hotspot" if uid == info["uuid"] else "lan", info)
            if physical:
                remember_selection(info, uid)
                TRIAL.unlink(missing_ok=True)
                return
            write(RUNTIME / "confirm", token, 0o644)
            for _ in range(120):
                if ACCEPT.exists() and ACCEPT.read_text() == token:
                    if action == "join":
                        cmd("nmcli", "connection", "modify", "uuid", uid, "connection.autoconnect", "yes")
                    remember_selection(info, uid)
                    TRIAL.unlink(missing_ok=True)
                    return
                time.sleep(1)
        except Exception:
            pass
        finally:
            (RUNTIME / "confirm").unlink(missing_ok=True)
        restore_network(info)
        return
    reply({"revision": uuid.uuid4().hex[:16]})


def restore_network(info):
    if TRIAL.exists():
        previous = json.loads(TRIAL.read_text())["previous"]
        try:
            activate(info, previous)
        except (RuntimeError, OSError, subprocess.SubprocessError):
            previous = info["uuid"]
            activate(info, previous)
        TRIAL.unlink(missing_ok=True)
        (RUNTIME / "confirm").unlink(missing_ok=True)
        publish("hotspot" if previous == info["uuid"] else "lan", info)


def remember_selection(info, uid):
    # A deliberate field choice survives restart. Automatic fallback never sets it.
    choice = ETC / "field-mode"
    if uid == info["uuid"]:
        write(choice, "manual", 0o600)
    else:
        write(ETC / "last-home", uid, 0o600)
        choice.unlink(missing_ok=True)


def retry_home(info):
    """Probe a saved home profile only on an unattended automatic fallback."""
    stamp = RUNTIME / "home-retry"
    now = time.monotonic()
    delay = timing()[1]
    if not delay:
        return
    if not stamp.exists() or not 0 <= now - float(stamp.read_text()) < delay:
        first = not stamp.exists()
        write(stamp, str(now), 0o600)
        if first or hotspot_health(info) != 0:
            return
        try:
            import sys
            sys.path.insert(0, "/usr/local/lib/qft8-updates")
            import maintenance
            uid = home_profile(info)
            maintenance.require_idle()
            if hotspot_health(info) != 0 or active_uuid(info["device"]) != info["uuid"]:
                return
        except Exception:
            return
        try:
            activate(info, uid)
            if not any(dev == info["device"] and ":" not in ip for dev, ip in addresses()):
                raise RuntimeError("No LAN address")
        except (OSError, RuntimeError, subprocess.SubprocessError):
            activate(info, info["uuid"])
            return
        stamp.unlink(missing_ok=True)
        return True


def recover():
    if not CONFIG.exists():
        return
    with LOCK.open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        info = json.loads(CONFIG.read_text())
        restore_network(info)
        expose_networks()
        stamp = RUNTIME / "offline-since"
        try:
            if cmd("nmcli", "-t", "-f", "RUNNING", "general") != "running":
                stamp.unlink(missing_ok=True)
                publish("unavailable", info)
                return
            observed = addresses()
            # Observe the OS for at least 60 seconds at boot. During a
            # subsequent outage require two observations 30s apart.
            force = MARKER.exists() or (ETC / "field-mode").exists()
            if observed:
                stamp.unlink(missing_ok=True)
            elif not stamp.exists():
                RUNTIME.mkdir(mode=0o755, exist_ok=True)
                write(stamp, str(time.monotonic()), 0o600)
            elapsed = False
            if stamp.exists():
                try:
                    duration = time.monotonic() - float(stamp.read_text())
                except ValueError:
                    duration = -1
                if not 0 <= duration < float("inf"):
                    write(stamp, str(time.monotonic()), 0o600)
                else:
                    elapsed = duration >= timing()[0]
            mode = decision(info, observed, force, elapsed, active_uuid(info["device"]))
            if mode == "lan":
                uid = active_uuid(info["device"])
                previous = ETC / "last-home"
                if (uid and uid != info["uuid"] and any(dev == info["device"] for dev, _ in observed)
                        and (not previous.exists() or previous.read_text().strip() != uid)):
                    write(previous, uid, 0o600)
            if mode != "hotspot":
                (RUNTIME / "home-retry").unlink(missing_ok=True)
            elif not force and retry_home(info):
                mode = "lan"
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
                      help="Choose a new password while on the home LAN")
    args = parser.parse_args()
    if args.rotate_password:
        try:
            rotate_password(choose_password("Hotspot"))
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
            raise SystemExit("Recovery password change stopped: " + str(exc)) from None
    elif args.provision:
        print("Recovery profile provisioned" if provision() else
              "Recovery unavailable: no supported NetworkManager Wi-Fi adapter")
    else:
        recover()
