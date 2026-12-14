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
#  Purpose:     Manage confirmed appliance maintenance requests.
#
# =============================================================================

"""One socket-activated job. No browser-supplied paths, packages or commands."""

import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import socket
import subprocess
import sys
import tempfile
import time

if __package__:
    from . import install as host
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import install as host

REPO = "https://github.com/jamesvcc/qFT8PiBridge.git"
APT = ["apt-get", "--no-remove", "--with-new-pkgs"]
COMPONENTS = ("os", "bridge", "appliance")
STATUS = Path("/run/qft8-updates.json")
TTL = 900


class Refused(Exception):
    """A short message suitable for the console."""


def read_status():
    try:
        return json.loads(STATUS.read_text())
    except FileNotFoundError:
        return {}


def publish(data):
    host.atomic_text(STATUS, json.dumps(data), 0o644)


def command(*args):
    return subprocess.check_output(args, text=True, timeout=180).strip()


def catalogue():
    data = json.loads((host.APP / "current/src/qft8_appliance/upstream.json").read_text())
    if not re.fullmatch(r"\d+\.\d+(?:\.\d+)?", data["version"]) or not re.fullmatch(
            r"[a-f0-9]{64}", data["sha256"]):
        raise Refused("Invalid qFT8 catalogue")
    return data


def apt_plan():
    output = command(*APT, "-s", "upgrade")
    lines = sorted(row for row in output.splitlines() if row.startswith(("Inst ", "Conf ", "Remv ")))
    if any(row.startswith("Remv ") for row in lines):
        raise Refused("Package removal requires local maintenance")
    count = sum(line.startswith("Inst ") for line in lines)
    return hashlib.sha256("\n".join(lines).encode()).hexdigest(), count


def candidate(component):
    if component == "os":
        host.run("apt-get", "--error-on=any", "update")
        digest, count = apt_plan()
        return digest, f"{count} package" + ("" if count == 1 else "s"), bool(count)
    if component == "bridge":
        item = catalogue()
        version = item["version"]
        current = (host.UPSTREAM / "current").resolve(strict=True).name
        newer = tuple(map(int, version.split("."))) > tuple(map(int, current.split(".")))
        return item["sha256"], version, newer
    sha = command("git", "ls-remote", "--exit-code", REPO, "refs/heads/main").split()[0]
    if not re.fullmatch("[a-f0-9]{40}", sha):
        raise Refused("Main revision unavailable")
    current = (host.APP / "current/REVISION").read_text().strip()
    return sha, "main · " + sha[:8], sha != current


def require_idle():
    if __package__:
        from src.qft8_appliance.bridge_transport import SOCKETS, classify
    else:
        # This copy is installed next to the worker by the local installer.
        from bridge_transport import SOCKETS, classify
    if not classify(command(*SOCKETS))["idle"]:
        raise Refused("Disconnect bridge clients first")
    if not host.bridge_listener() or not host.console_ready():
        raise Refused("Check bridge and console health first")


def stage_app(sha):
    with tempfile.TemporaryDirectory(dir=host.APP) as temp:
        source = Path(temp) / "checkout"
        command("git", "clone", "--depth=1", "--branch=main", "--single-branch",
                "--no-tags", REPO, str(source))
        if command("git", "-C", str(source), "rev-parse", "HEAD") != sha:
            raise Refused("Main changed. Check again")
        # Never execute a downloaded installer, privileged helper or unit.
        if infrastructure(source) != (host.STATE / "infrastructure.sha256").read_text():
            raise Refused("Service changes require a local install")
        return host.stage_release(source)


def infrastructure(source):
    digest = hashlib.sha256()
    for name in ("scripts/install.py", "scripts/maintenance.py", "scripts/recover_install.py",
                 "src/qft8_appliance/network.py", "src/qft8_appliance/bridge_transport.py", "systemd"):
        base = source / name
        for path in sorted(base.rglob("*")) if base.is_dir() else [base]:
            if path.is_symlink() or not path.resolve().is_relative_to(source.resolve()):
                raise Refused("Unexpected service file")
            if path.is_file():
                digest.update(str(path.relative_to(source)).encode() + b"\0")
                digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def restart(bridge):
    unit = "qft8-bridge.service" if bridge else "qft8-appliance.service"
    host.run("systemctl", "restart", unit)
    host.verify()
    if not bridge and command("systemctl", "show", "-p", "ActiveState", "--value",
                              "qft8-display.service") == "active":
        host.run("systemctl", "try-restart", "qft8-display.service")


def activate(bridge, target):
    root = host.UPSTREAM if bridge else host.APP
    current = root / "current"
    old = current.resolve(strict=True)
    if old.parent != root / ("versions" if bridge else "releases"):
        raise Refused("Unrecognised installation")
    pending = host.STATE / ("bridge-pending.json" if bridge else "pending.json")
    require_idle()
    host.atomic_text(pending, json.dumps({"previous": str(old), "target": str(target)}))
    try:
        host.switch(current, target)
        restart(bridge)
    except Exception:
        host.switch(current, old)
        try:
            restart(bridge)
        except Exception as exc:
            raise Refused("Recovery needs SSH. Check services") from exc
        pending.unlink()
        raise Refused("Update failed. Previous version restored")
    pending.unlink()


def install(component, review):
    host.preflight()
    require_idle()
    if component == "os":
        if apt_plan()[0] != review["target"]:
            raise Refused("Package list changed. Check again")
        require_idle()
        host.run(*APT, "-y", "-o", "Dpkg::Options::=--force-confold", "upgrade")
        host.verify()
        return
    if component == "bridge":
        item = catalogue()
        if not candidate(component)[2]:
            raise Refused("Check the installed qFT8 version again")
        if item["sha256"] != review["target"] or item["version"] != review["label"]:
            raise Refused("Catalogue changed. Check again")
        target = host.stage_upstream(item["version"], item["sha256"])
    else:
        target = stage_app(review["target"])
    activate(component == "bridge", target)


def validate(request, data, now):
    if not isinstance(request, dict) or request.get("component") not in COMPONENTS:
        raise Refused("Invalid component")
    item = data.get(request["component"], {})
    if request == {"component": request["component"], "action": "check"}:
        if now - item.get("checked", -60) < 30:
            raise Refused("Wait 30 seconds before checking again")
        return
    if (set(request) != {"component", "action", "revision", "confirmed"}
            or request["action"] != "install" or request["confirmed"] is not True
            or item.get("state") != "ready" or request["revision"] != item["revision"]
            or not 0 <= now - item["checked"] <= TTL):
        raise Refused("Check again before installing")


def bridge_password(secret):
    current = (host.UPSTREAM / "current").resolve()
    if current != host.UPSTREAM / "versions" / "3.47":
        raise Refused("Install qFT8 3.47 first")
    require_idle()
    folder = host.UNITS / "qft8-bridge.service.d"
    folder.mkdir(mode=0o755, exist_ok=True)
    override = folder / "90-console-password.conf"
    env = host.ETC / "bridge-password.env"
    directive = f"[Service]\nEnvironmentFile={env}\n"
    if override.exists() and override.read_text() != directive:
        raise Refused("Custom bridge configuration in use")
    previous = env.read_text() if env.exists() else None
    installed = override.exists()

    def reload_bridge():
        host.run("systemctl", "daemon-reload")
        host.run("systemctl", "restart", "qft8-bridge.service")
        host.verify()

    try:
        host.atomic_text(env, 'QFT8_BRIDGE_PASSWORD="' + secret + '"\n', 0o600)
        if not installed:
            host.atomic_text(override, directive, 0o644)
        reload_bridge()
    except Exception:
        try:
            if not installed:
                override.unlink(missing_ok=True)
            if previous is None:
                env.unlink(missing_ok=True)
            else:
                host.atomic_text(env, previous, 0o600)
            reload_bridge()
        except Exception:
            raise Refused("Bridge recovery failed. Check the Pi locally") from None
        raise Refused("Bridge change failed. Previous settings restored") from None


def set_password(request):
    if (set(request) != {"action", "target", "password"}
            or request["target"] not in ("hotspot", "bridge")
            or not isinstance(request["password"], str)
            or not re.fullmatch(r"[A-Za-z0-9.!@#_+?=-]{8,63}", request["password"])):
        raise Refused("Use 8–63 characters from the allowed list")
    try:
        if request["target"] == "hotspot":
            if __package__:
                from src.qft8_appliance import network as hotspot
            else:
                import hotspot
            # The network helper takes the same installer lock and checks the active profile.
            hotspot.rotate_password(request["password"])
        else:
            with (host.STATE / "install.lock").open("a") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                if any((host.STATE / name).exists() for name in ("pending.json", "bridge-pending.json")):
                    raise Refused("Finish local recovery first")
                bridge_password(request["password"])
    except Refused:
        raise
    except BlockingIOError:
        raise Refused("Maintenance already running") from None
    except Exception:
        raise Refused("Password change failed. Check the station and try again") from None


def process(request, reply):
    if isinstance(request, dict) and request.get("action") == "password":
        set_password(request)
        reply({"revision": secrets.token_hex(8)})
        return
    with (host.STATE / "install.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Refused("Maintenance already running")
        if any((host.STATE / name).exists() for name in ("pending.json", "bridge-pending.json")):
            raise Refused("Finish local recovery first")
        data = read_status()
        now = time.monotonic()
        validate(request, data, now)
        key = request["component"]
        review = data.get(key)
        checking = request["action"] == "check"
        # Holding the installer lock proves there is no previous job running.
        for entry in data.values():
            if entry.get("state") in ("checking", "installing"):
                entry.update(state="failed", message="Interrupted. Check again")
        job = dict(state="checking" if checking else "installing",
                   revision=secrets.token_hex(8), checked=now, pid=os.getpid())
        data[key] = job
        publish(data)
        try:
            reply({"revision": job["revision"]})
            if checking:
                target, label, available = candidate(key)
                job.update(target=target, label=label, state="ready" if available else "current",
                           checked=time.monotonic())
            else:
                install(key, review)
                job.update(state="installed", label=review["label"])
        except Refused as exc:
            job.update(state="failed", message=str(exc))
        except Exception as exc:
            print("Maintenance failed", key, type(exc).__name__, str(exc), flush=True)
            job.update(state="failed", message="Check network and service logs" if checking
                       else "Install failed. Check services over SSH")
        job.pop("pid", None)
        publish(data)


def main():
    with socket.socket(fileno=os.dup(0)) as peer:
        with open(os.devnull, "rb") as null:
            os.dup2(null.fileno(), 0)
        peer.settimeout(3)

        def reply(data):
            peer.sendall(json.dumps(data).encode() + b"\n")
            peer.shutdown(socket.SHUT_WR)

        try:
            packet = peer.makefile("rb").readline(513)
            if len(packet) > 512 or not packet.endswith(b"\n"):
                raise Refused("Invalid request")
            process(json.loads(packet), reply)
        except Refused as exc:
            reply({"error": str(exc)})


if __name__ == "__main__":
    main()
