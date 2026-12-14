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


def recover():
    pending = STATE / "pending.json"
    bridge = STATE / "bridge-pending.json"
    if not pending.exists() and not bridge.exists():
        return
    with (STATE / "install.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if bridge.exists():
            previous = Path(json.loads(bridge.read_text())["previous"])
            if previous.parent != Path("/opt/qft8/versions") or not (previous / "qFT8").is_file():
                raise RuntimeError("Previous qFT8 installation missing.")
            temporary = Path("/opt/qft8/current.boot-recovery")
            temporary.unlink(missing_ok=True)
            temporary.symlink_to(previous)
            os.replace(temporary, "/opt/qft8/current")
            bridge.unlink()
        if not pending.exists():
            return
        record = json.loads(pending.read_text())
        old = record.get("previous")
        if not old:
            raise RuntimeError("First installation interrupted. Rerun ./install.sh via SSH.")
        previous = Path(old)
        if previous.parent != APP / "releases" or not previous.is_dir():
            raise RuntimeError("Previous release missing. Keep network access and use local recovery.")
        link = APP / "current"
        temporary = APP / "current.boot-recovery"
        temporary.unlink(missing_ok=True)
        temporary.symlink_to(previous)
        os.replace(temporary, link)
        pending.unlink()
        print("Previous appliance software selected after interrupted activation.")


if __name__ == "__main__":
    recover()
