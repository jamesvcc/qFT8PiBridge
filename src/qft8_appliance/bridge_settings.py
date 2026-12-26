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

import json
from pathlib import Path
from . import bridge, bridge_options as opts



def available():
    return Path("/opt/qft8/current").resolve().name in ("3.50-bridge", "3.51-bridge")


def supports_sdr_serial():
    return Path("/opt/qft8/current").resolve().name == "3.51-bridge"


def credential_version():
    try:
        return (bridge.ENV.parent / "bridge-password.env").stat().st_mtime_ns
    except FileNotFoundError:
        return None


def describe(text, previous_text):
    values = bridge.parse_env(text)
    previous = bridge.parse_env(previous_text) if previous_text else None
    advanced = available()
    if advanced:
        values.setdefault("options", opts.DEFAULTS)
        if previous:
            previous.setdefault("options", opts.DEFAULTS)
    options = values.get("options", {})
    args = opts.arguments(options, "[hidden]", values["tx_volume"])
    return dict(values, revision=bridge.revision([values, previous, bridge.ENV.stat().st_mtime_ns, credential_version()]),
                schema=bridge.PROFILE_SCHEMA, advanced=advanced, sdr_serial_supported=supports_sdr_serial(),
                defaults=opts.DEFAULTS if advanced else {}, receivers=opts.RECEIVERS if advanced else [], arguments=args,
                previous=previous, can_restore=bool(previous and text != previous_text))


def sensitive(c):
    return (c["outside"] or not c["encryption"] or c["access"] != "device"
            or (c["mode"] == "sdr" and c["bias_tee"]))


def profile(request, require_idle, *, apply_profile=None):
    """Run under the installation lock. Never return a key, even during restore."""
    env = bridge.ENV
    backup = bridge.STATE / "bridge-settings.previous"
    bridge.secure_path(env.parent, directory=True)
    bridge.secure_path(bridge.STATE, directory=True)
    bridge.secure_path(env)
    old = env.read_text()
    prior = None
    if backup.is_file():
        try:
            bridge.secure_path(backup)
            bridge.parse_env(backup.read_text())
            prior = backup.read_text()
        except (OSError, ValueError):
            pass
    current = describe(old, prior)
    if request == {"action": "read"}:
        return current
    bridge.require_settled_installation()
    action = request.get("action")
    keys = {"action", "revision", "confirmed"}
    if "risk" in request:
        keys.add("risk")
    if action == "apply":
        keys.update(("name", "tx_volume"))
        if "options" in request:
            keys.add("options")
            if "key" in request:
                keys.add("key")
    if action not in ("apply", "restore") or set(request) != keys or request["confirmed"] is not True:
        raise ValueError("Confirm with RF inhibited and all clients disconnected.")
    if request["revision"] != current["revision"]:
        raise ValueError("Settings changed. Reopen Bridge Configuration.")
    if action == "restore":
        if not prior:
            raise ValueError("No valid previous bridge settings.")
        new = prior
    else:
        options = request.get("options")
        if "options" in request:
            if not current["advanced"]:
                raise ValueError("Requires dedicated bridge 3.50 or 3.51.")
            options = opts.validate(options)
        new = bridge.proposed(old, request["name"], request["tx_volume"], options,
                              key=request.get("key"))
    target = bridge.parse_env(new)
    if new == old:
        raise ValueError("These settings are already installed.")
    cfg = target.get("options", opts.DEFAULTS)
    if "options" in target and not current["advanced"]:
        raise ValueError("Check the installed launcher and bridge version.")
    if cfg["sdr_serial"] and not supports_sdr_serial():
        raise ValueError("Receiver serial selection requires dedicated bridge 3.51.")
    if cfg["access"] == "anywhere" and not target.get("has_key"):
        raise ValueError("Anywhere access requires an information key.")
    if sensitive(cfg) and request.get("risk") is not True:
        raise ValueError("Confirm the network, encryption and antenna power risks.")
    if apply_profile is None:
        require_idle()
        bridge.activate(old, new, env, backup)
    else:
        apply_profile(old, new, env, backup, bridge.atomic)
    return describe(new, old)
