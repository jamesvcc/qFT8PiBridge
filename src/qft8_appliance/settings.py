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
#  Purpose:     Validate and transact restricted display preferences.
#
# =============================================================================

"""Local administrator boundary for presentation settings only."""

import argparse
import fcntl
import hashlib
import json
import os
import re
import stat
import subprocess
import tempfile
import time
from pathlib import Path

ENV = Path("/etc/qft8-display/display.env")
STATE = Path("/var/lib/qft8-appliance")
PAGES = ("auto", "overview", "radio", "network", "system", "power")
KEYS = {"DISPLAY_PAGE": "page", "DISPLAY_INTERVAL": "interval"}
DEFAULTS = {"page": "auto", "interval": 8}
SERVICE = "qft8-display.service"


def validate(page, interval):
    if page in ("join", "console"):
        page = "network"
    if page not in PAGES or type(interval) is not int or not 3 <= interval <= 60:
        raise ValueError("Select a supported page and a rotation interval of 3-60 seconds.")
    return {"page": page, "interval": interval}


def preferences(text):
    result = dict(DEFAULTS)
    seen = set()
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        match = re.fullmatch(r"([A-Z_][A-Z0-9_]*)=([A-Za-z0-9_./-]+)", line)
        if not match:
            raise ValueError("Unsupported display environment syntax; use local maintenance.")
        key, raw = match.groups()
        if key not in KEYS:
            continue
        if key in seen:
            raise ValueError("Duplicate display preference; resolve locally.")
        seen.add(key)
        result[KEYS[key]] = int(raw) if key == "DISPLAY_INTERVAL" else raw
    return validate(**result)


def revision(values):
    return hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()[:16]


def public_settings(path=ENV):
    try:
        if not path.is_file():
            return {"state": "not_configured"}
        values = preferences(path.read_text())
        return {"state": "known", **values, "revision": revision(values)}
    except (OSError, ValueError, UnicodeError):
        return {"state": "unavailable"}


def proposed(text, page, interval):
    values = validate(page, interval)
    preferences(text)
    result = [line for line in text.splitlines()
              if not any(line.startswith(key + "=") for key in KEYS)]
    result.extend(("DISPLAY_PAGE=" + values["page"],
                   "DISPLAY_INTERVAL=" + str(values["interval"])))
    return "\n".join(result) + "\n"


def secure_path(path, directory=False):
    info = path.lstat()
    expected = stat.S_ISDIR if directory else stat.S_ISREG
    if (not expected(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022
            or (not directory and info.st_nlink != 1)):
        raise ValueError("Unsafe administrator configuration path: " + str(path))
    return info


def atomic(path, text, mode):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        tmp = Path(stream.name)
        try:
            os.fchmod(stream.fileno(), mode)
            stream.write(text.encode())
            stream.flush()
            os.fsync(stream.fileno())
            os.replace(tmp, path)
            fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        finally:
            tmp.unlink(missing_ok=True)


def active():
    return subprocess.run(["systemctl", "is-active", "--quiet", SERVICE],
                          check=False, timeout=10).returncode == 0


def restart():
    subprocess.run(["systemctl", "restart", SERVICE], check=True, timeout=30)
    time.sleep(3)
    if not active():
        raise RuntimeError("Display did not remain active.")


def transaction(path, backup, old, new, mode, restart_fn=restart):
    atomic(backup, old, 0o600)
    try:
        atomic(path, new, mode)
        restart_fn()
    except (OSError, RuntimeError, subprocess.SubprocessError, KeyboardInterrupt):
        atomic(path, old, mode)
        try:
            restart_fn()
        except (OSError, RuntimeError, subprocess.SubprocessError, KeyboardInterrupt) as exc:
            raise RuntimeError("Previous settings restored on disk; display recovery needs local attention.") from exc
        raise RuntimeError("Display activation failed; previous settings restored.") from None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("show", "preview", "apply", "restore"))
    parser.add_argument("--page", choices=PAGES)
    parser.add_argument("--interval", type=int)
    parser.add_argument("--expect", help="Revision from show or preview")
    args = parser.parse_args()
    try:
        if args.action == "show":
            print(json.dumps(public_settings(), indent=2))
            return
        if args.action == "preview":
            old = ENV.read_text()
            values = validate(args.page, args.interval)
            print(json.dumps({"current": preferences(old), "proposed": values,
                              "revision": revision(preferences(old))}, indent=2))
            return
        if Path('/var/lib/qft8-display-preferences/preferences.json').exists():
            raise ValueError("Browser preferences take precedence; use the console to change or restore them.")
        if os.geteuid() != 0:
            raise ValueError("Apply and restore require a local administrator.")
        secure_path(ENV.parent, directory=True)
        secure_path(STATE, directory=True)
        lock = STATE / "install.lock"
        with lock.open("a") as stream:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
            info = secure_path(ENV)
            old = ENV.read_text()
            if not active():
                raise ValueError("Display service must be active; use local commissioning first.")
            if args.expect != revision(preferences(old)):
                raise ValueError("Settings changed or revision absent; preview again.")
            backup = STATE / "display-settings.previous"
            if args.action == "restore":
                secure_path(backup)
                new = backup.read_text()
                preferences(new)
                # Restore only the two managed fields; preserve newer hardware settings.
                new = proposed(old, **preferences(new))
            else:
                new = proposed(old, args.page, args.interval)
            transaction(ENV, backup, old, new, stat.S_IMODE(info.st_mode))
            print(json.dumps(public_settings(), indent=2))
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        raise SystemExit("Settings unchanged or recovery required: " + str(exc)) from None


if __name__ == "__main__":
    main()
