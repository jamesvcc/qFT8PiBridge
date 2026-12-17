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
#  Purpose:     Restore the last appliance release before service startup.
#
# =============================================================================

"""Recover an interrupted software activation without network dependencies."""

import fcntl
import json
import subprocess
import tempfile
import os
from pathlib import Path

APP = Path("/opt/qft8-appliance")
STATE = Path("/var/lib/qft8-appliance")


UPSTREAM = Path("/opt/qft8")


def validate(value, parent, marker):
    if not isinstance(value, str):
        raise RuntimeError("Incomplete recovery record.")
    target = Path(value)
    entry = target / marker
    if (target.parent != parent or not target.is_dir() or target.resolve() != target
            or not entry.is_file() or entry.resolve() != entry):
        raise RuntimeError("Previous software missing or unsafe. Retain SSH access.")
    return target


def sync(directory):
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def check_selection(link):
    temporary = link.with_name(link.name + ".boot-recovery")
    for path in (link, temporary):
        if path.exists() and not path.is_symlink():
            raise RuntimeError("Expected a software link. Inspect over SSH.")
    return temporary


def restore(link, previous):
    temporary = check_selection(link)
    temporary.unlink(missing_ok=True)
    try:
        temporary.symlink_to(previous)
        os.replace(temporary, link)
        sync(link.parent)
    finally:
        temporary.unlink(missing_ok=True)


def service_files():
    """A fixed, local map. A release and an HTTP request cannot choose paths."""
    lib = Path("/usr/local/lib")
    worker = lib / "qft8-updates"
    units = Path("/etc/systemd/system")
    files = {worker / name: "scripts/" + name for name in
             ("install.py", "maintenance.py", "support.py", "recover_install.py")}
    for name in ("info.py", "bridge_transport.py", "network.py"):
        files[worker / ("hotspot.py" if name == "network.py" else name)] = "src/qft8_appliance/" + name
    files[lib / "qft8-install-recovery.py"] = "scripts/recover_install.py"
    files[lib / "qft8-network-recovery.py"] = "src/qft8_appliance/network.py"
    for name in ("qft8-appliance.service", "qft8-bridge.service", "qft8-network.service",
                 "qft8-network.timer", "qft8-install-recovery.service", "qft8-updates.socket",
                 "qft8-updates@.service", "qft8-power.service", "qft8-radio-audio.service",
                 "qft8-display.service", "qft8-appliance.service.d/preferences.conf",
                 "qft8-display.service.d/management.conf", "qft8-power.service.d/management.conf"):
        files[units / name] = "systemd/" + name
    return files


def restore_services(record):
    # The journal is root-only. Reject arbitrary destinations even on recovery.
    backup = record.get("services", {})
    allowed = set(service_files()) | {STATE / "infrastructure.sha256"}
    if not isinstance(backup, dict) or any(Path(k) not in allowed or not isinstance(v, str)
                                           for k, v in backup.items()):
        raise RuntimeError("Invalid service backup")
    for name, content in backup.items():
        path = Path(name)
        if path.resolve() != path:
            raise RuntimeError("Unsafe service destination")
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
            os.fchmod(tmp.fileno(), 0o600 if path.parent.name == "qft8-updates" or
                      path.parent == STATE else 0o644)
            tmp.write(content.encode())
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(tmp.name, path)
        sync(path.parent)
    if backup:
        subprocess.run(["systemctl", "daemon-reload"], check=True, timeout=30)


def recover():
    pending = STATE / "pending.json"
    bridge = STATE / "bridge-pending.json"
    if not pending.exists() and not bridge.exists():
        return
    with (STATE / "install.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        changes = []
        appliance = {}
        if pending.exists():
            record = json.loads(pending.read_text())
            if not isinstance(record, dict) or not record.get("previous"):
                raise RuntimeError("Installation incomplete. Rerun ./install.sh via SSH.")
            appliance = record
            changes.append((APP / "current", validate(record["previous"], APP / "releases", "REVISION")))
            if "bridge_previous" in record:
                if bridge.exists():
                    raise RuntimeError("Conflicting recovery records. Inspect via SSH.")
                changes.append((UPSTREAM / "current", validate(
                    record["bridge_previous"], UPSTREAM / "versions", "qFT8")))
        if bridge.exists():
            record = json.loads(bridge.read_text())
            if not isinstance(record, dict):
                raise RuntimeError("Invalid bridge recovery record.")
            changes.append((UPSTREAM / "current", validate(
                record.get("previous"), UPSTREAM / "versions", "qFT8")))
        # Validate both destinations first. A retry can safely repeat either rename.
        for link, _ in changes:
            check_selection(link)
        restore_services(appliance)
        for link, previous in changes:
            restore(link, previous)
        for marker in (bridge, pending):
            marker.unlink(missing_ok=True)
        sync(STATE)
        print("Previous software selected after interrupted activation.")


if __name__ == "__main__":
    recover()
