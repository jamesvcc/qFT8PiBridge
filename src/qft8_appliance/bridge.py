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
#  Purpose:     Observe bridge transport and validate bridge configuration.
#
# =============================================================================

"""Passive transport evidence and local-only maintenance of the pinned bridge."""

import argparse
import fcntl
import ipaddress
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

# Standalone invocation with python -I uses only the installed, root-owned code.
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from qft8_appliance.settings import atomic, secure_path, revision
else:
    from .settings import atomic, secure_path, revision

PORT = 13498
SERVICE = "qft8-bridge.service"
ENV = Path("/etc/qft8-appliance/bridge.env")
STATE = Path("/var/lib/qft8-appliance")


def run_output(*args):
    return subprocess.check_output(args, text=True, timeout=5).strip()


def peer_address(endpoint):
    """Return only the numeric address, including IPv4 mapped into IPv6."""
    host, _, port = endpoint.rpartition(":")
    if not port.isdecimal():
        return None
    try:
        address = ipaddress.ip_address(host.strip("[]").split("%", 1)[0])
    except ValueError:
        return None
    return str(getattr(address, "ipv4_mapped", None) or address)


def observe(command):
    """Use one socket snapshot for the count, peers and maintenance decision."""
    unknown = dict(listener=None, connections=None, peers=None, idle=None, port=PORT)
    try:
        raw = command("ss", "-H", "-tan", "sport = :" + str(PORT))
    except (OSError, ValueError, subprocess.SubprocessError):
        return unknown
    if raw is None:
        return unknown
    listener, clients, peers, busy = False, 0, [], False
    for line in raw.splitlines():
        fields = line.split()
        if not fields:
            continue
        state = fields[0]
        if state == "LISTEN":
            listener = True
        elif state != "TIME-WAIT":
            busy = True
            if state in ("ESTAB", "ESTABLISHED"):
                clients += 1
                address = peer_address(fields[4]) if len(fields) >= 5 else None
                if address and address not in peers and len(peers) < 8:
                    peers.append(address)
    return dict(listener=listener, connections=clients, peers=peers,
                idle=listener and not busy, port=PORT)


def validate(name, tx_volume):
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9 ._-]{1,64}", name) or not name.strip():
        raise ValueError("Bridge name must use 1-64 simple characters.")
    if type(tx_volume) is not int or not 1 <= tx_volume <= 100:
        raise ValueError("TX audio level must be an integer from 1 to 100.")
    return {"name": name, "tx_volume": tx_volume}


def parse_env(text):
    values = {}
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        match = re.fullmatch(r'([A-Z_][A-Z0-9_]*)=(?:"([A-Za-z0-9 ._:/-]+)"|([A-Za-z0-9._:/-]+))', line)
        if not match or match[1] in values:
            raise ValueError("Unsupported bridge environment; use local maintenance.")
        values[match[1]] = match[2] if match[2] is not None else match[3]
    if set(values) != {"BRIDGE_NAME", "TX_VOLUME", "XDG_RUNTIME_DIR", "PULSE_SERVER"}:
        raise ValueError("Unexpected bridge environment fields; use local maintenance.")
    if not re.fullmatch(r"/run/user/[0-9]+", values["XDG_RUNTIME_DIR"]) or values["PULSE_SERVER"] != "unix:" + values["XDG_RUNTIME_DIR"] + "/pulse/native":
        raise ValueError("Unexpected bridge audio environment.")
    return validate(values["BRIDGE_NAME"], int(values["TX_VOLUME"]))


def proposed(old, name, tx_volume):
    parse_env(old)
    new = validate(name, tx_volume)
    lines = [line for line in old.splitlines()
             if not line.startswith(("BRIDGE_NAME=", "TX_VOLUME="))]
    lines.extend(('BRIDGE_NAME="' + new["name"] + '"', "TX_VOLUME=" + str(new["tx_volume"])))
    return "\n".join(lines) + "\n"


def owned_listener():
    group = run_output("systemctl", "show", SERVICE, "-p", "ControlGroup", "--value")
    if not group.startswith("/") or group == "/" or ".." in Path(group).parts:
        return False
    base = Path("/sys/fs/cgroup") / group.lstrip("/")
    pids = set()
    for path in [base / "cgroup.procs", *base.rglob("*/cgroup.procs")]:
        pids.update(path.read_text().split())
    raw = run_output("ss", "-H", "-ltnp", "sport = :" + str(PORT))
    lines = raw.splitlines()
    return bool(lines) and all(set(re.findall(r"pid=(\d+)", line)) & pids for line in lines)


def idle_transport():
    if not owned_listener():
        return False
    raw = run_output("ss", "-H", "-tan", "sport = :" + str(PORT))
    return bool(raw) and all(line.split()[0] in ("LISTEN", "TIME-WAIT") for line in raw.splitlines())


def restart_and_verify():
    subprocess.run(["systemctl", "restart", SERVICE], check=True, timeout=45)
    for _ in range(20):
        try:
            if run_output("systemctl", "is-active", SERVICE) == "active" and owned_listener():
                time.sleep(2)
                if run_output("systemctl", "is-active", SERVICE) == "active" and owned_listener():
                    return
        except (OSError, subprocess.SubprocessError):
            pass
        time.sleep(1)
    raise RuntimeError("Bridge listener did not become healthy.")


def activate(old, new, env=ENV, backup=STATE / "bridge-settings.previous", restart=restart_and_verify):
    atomic(backup, old, 0o600)
    try:
        atomic(env, new, 0o600)
        restart()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, KeyboardInterrupt):
        atomic(env, old, 0o600)
        try:
            restart()
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, KeyboardInterrupt) as exc:
            raise RuntimeError("Previous file restored; bridge requires local recovery.") from exc
        raise RuntimeError("Activation failed; previous settings restored.") from None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("show", "apply", "restore", "restart"))
    parser.add_argument("--name")
    parser.add_argument("--tx-volume", type=int)
    parser.add_argument("--expect")
    args = parser.parse_args()
    try:
        if os.geteuid() != 0:
            raise ValueError("Use local administrator access.")
        secure_path(ENV.parent, directory=True)
        secure_path(STATE, directory=True)
        with (STATE / "install.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            secure_path(ENV)
            old = ENV.read_text()
            values = parse_env(old)
            rev = revision(values)
            if args.action == "show":
                print(json.dumps({**values, "revision": rev}, indent=2))
                return
            if args.expect != rev:
                raise ValueError("Configuration revision missing or changed; run show again.")
            if args.action == "restore":
                backup = STATE / "bridge-settings.previous"
                secure_path(backup)
                new = proposed(old, **parse_env(backup.read_text()))
            elif args.action == "apply":
                new = proposed(old, args.name, args.tx_volume)
            else:
                new = old
            if not sys.stdin.isatty():
                raise ValueError("Interactive local maintenance required.")
            print("Current:", values, "\nProposed:", parse_env(new))
            print("Physically inhibit RF transmission, disable TX and disconnect all qFT8 clients.")
            if input("Confirm station is idle (type yes): ").strip() != "yes":
                raise ValueError("Cancelled; no changes made.")
            if not idle_transport():
                raise ValueError("Bridge TCP listener ownership or absence of active connections not established.")
            if args.action == "restart":
                restart_and_verify()
            else:
                activate(old, new)
            print("Bridge listener verified. CAT, audio and RF readiness remain unverified.")
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        raise SystemExit("Bridge maintenance: " + str(exc)) from None


if __name__ == "__main__":
    main()
