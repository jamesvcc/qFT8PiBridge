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
#  Purpose:     Apply and restore confirmed bridge settings.
#
# =============================================================================

"""Manage installed bridge settings inside the maintenance worker."""

from . import bridge


def profile(request, require_idle):
    """Called only under the privileged worker's installation lock."""
    env = bridge.ENV
    backup = bridge.STATE / "bridge-settings.previous"
    bridge.secure_path(env.parent, directory=True)
    bridge.secure_path(bridge.STATE, directory=True)
    bridge.secure_path(env)
    old = env.read_text()
    values = bridge.parse_env(old)
    rev = bridge.revision(values)
    if request == {"action": "read"}:
        return dict(values, revision=rev, can_restore=backup.is_file())
    bridge.require_settled_installation()
    action = request.get("action")
    keys = {"action", "revision", "confirmed"}
    if action == "apply":
        keys.update(("name", "tx_volume"))
    if action not in ("apply", "restore") or set(request) != keys or request["confirmed"] is not True:
        raise ValueError("Confirm with RF inhibited and all clients disconnected.")
    if request["revision"] != rev:
        raise ValueError("Settings changed. Reopen Bridge settings.")
    if action == "restore":
        if not backup.is_file():
            raise ValueError("No previous bridge settings.")
        bridge.secure_path(backup)
        target = bridge.parse_env(backup.read_text())
    else:
        target = bridge.validate(request["name"], request["tx_volume"])
    new = bridge.proposed(old, **target)
    if target == values:
        raise ValueError("These settings are already installed.")
    require_idle()
    bridge.activate(old, new, env, backup)
    return dict(target, revision=bridge.revision(target), can_restore=True)
