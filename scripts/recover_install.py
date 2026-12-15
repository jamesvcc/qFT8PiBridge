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


def restore(link, previous):
    temporary = link.with_name(link.name + ".boot-recovery")
    temporary.unlink(missing_ok=True)
    try:
        temporary.symlink_to(previous)
        os.replace(temporary, link)
        sync(link.parent)
    finally:
        temporary.unlink(missing_ok=True)


def recover():
    pending = STATE / "pending.json"
    bridge = STATE / "bridge-pending.json"
    if not pending.exists() and not bridge.exists():
        return
    with (STATE / "install.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        changes = []
        if pending.exists():
            record = json.loads(pending.read_text())
            if not isinstance(record, dict) or not record.get("previous"):
                raise RuntimeError("Installation incomplete. Rerun ./install.sh via SSH.")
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
        for link, previous in changes:
            restore(link, previous)
        for marker in (bridge, pending):
            marker.unlink(missing_ok=True)
        sync(STATE)
        print("Previous software selected after interrupted activation.")


if __name__ == "__main__":
    recover()
