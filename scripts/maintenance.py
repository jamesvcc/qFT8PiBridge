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
import struct
import subprocess
import sys
import tempfile
import time

if __package__:
    from . import install as host
    from src.qft8_appliance import info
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
    return host.latest_bridge()


CHANNEL = Path("/var/lib/qft8-update-channel")
LAST = Path("/var/lib/qft8-last-update")
CHANNELS = {"stable": ("main", "Current Release"), "beta": ("beta", "Beta Release")}


def channel():
    value = CHANNEL.read_text().strip() if CHANNEL.exists() else "stable"
    if value == "development":  # Legacy setting followed main.
        return "stable"
    if value not in CHANNELS:
        raise Refused("Unknown update channel")
    return value


def version_key(version):
    m = re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-(beta|rc)\.(0|[1-9][0-9]*))?", version)
    if not m:
        raise ValueError("Invalid version")
    return tuple(map(int, m.groups()[:3])) + ({"beta": 0, "rc": 1, None: 2}[m[4]], int(m[5] or 0))


def appliance_candidate(selected=None):
    branch, label = CHANNELS[channel() if selected is None else selected]
    revision = (host.APP / "current/REVISION").read_text().strip()
    ref = "refs/heads/" + branch
    result = command("git", "ls-remote", "--exit-code", "--heads", REPO, ref)
    match = re.fullmatch(r"([a-f0-9]{40})[ \t]+" + re.escape(ref), result)
    if not match or not re.fullmatch("[a-f0-9]{40}", revision):
        raise Refused("Revision unavailable")
    sha = match[1]
    return sha, label + " · " + sha[:8], sha != revision


def apt_plan():
    output = command(*APT, "-s", "upgrade")
    lines = sorted(row for row in output.splitlines() if row.startswith(("Inst ", "Conf ", "Remv ")))
    if any(row.startswith("Remv ") for row in lines):
        raise Refused("Package removal requires local maintenance")
    count = sum(line.startswith("Inst ") for line in lines)
    return hashlib.sha256("\n".join(lines).encode()).hexdigest(), count


def bridge_label(item):
    return item["version"] + " · Dedicated bridge"


def candidate(component):
    if component == "os":
        host.run("apt-get", "--error-on=any", "update")
        digest, count = apt_plan()
        return digest, f"{count} package" + ("" if count == 1 else "s"), bool(count)
    if component == "bridge":
        item = catalogue()
        return item["sha256"], bridge_label(item), host.bridge_upgrade(item, host.active_bridge())
    return appliance_candidate()


BRIDGE_UNIT = "qft8-bridge.service"


def require_idle(*, interrupt=False, recovery=False):
    """Only confirmed service interruptions accept a reporting RX client."""
    if __package__:
        from src.qft8_appliance.bridge_transport import SOCKETS, classify
        api = info
    else:
        from bridge_transport import SOCKETS, classify
        import info as api

    def sample():
        state = api.snapshot(maintenance=True)
        if not state:
            raise Refused("Check qFT8 telemetry locally. Inhibit RF before repair")
        connected = interrupt and state.get("maintenance_safe") is True and state.get("clients") == 1
        if not connected and state.get("maintenance_idle") is not True:
            if interrupt and state.get("clients"):
                raise Refused("Finish TX, disable arming and inhibit RF. If telemetry is limited, disconnect the client")
            raise Refused(api.maintenance_reason(state))
        raw = command(*SOCKETS)
        transport = classify(raw)
        if connected:
            # Do not ignore an extra half-open or unidentified connection.
            lines = [line for line in raw.splitlines() if line.split()]
            live = [line for line in lines if line.split()[0] in ("ESTAB", "ESTABLISHED")]
            rest = "\n".join(line for line in lines if line not in live)
            if len(live) != 1 or len(transport["peers"]) != 1 or not classify(rest)["idle"]:
                raise Refused("Client state changed. Check the station and retry")
            return live[0].split()[4]
        if not transport["idle"]:
            raise Refused("Disconnect bridge clients first")
        return None

    first = sample()
    if not host.bridge_listener(13502) or not host.bridge_listener() or (not recovery and not host.console_ready()):
        raise Refused("Check bridge and console health first")
    if sample() != first:
        raise Refused("Client changed. Check the station and retry")


def stopped():
    """Require the service and both managed listeners to be down."""
    state = command("systemctl", "show", "-p", "ActiveState", "--value", BRIDGE_UNIT)
    return state in ("inactive", "failed") and command(
        "systemctl", "show", "-p", "MainPID", "--value", BRIDGE_UNIT) == "0" and not command(
        "ss", "-H", "-ltn", "( sport = :13498 or sport = :13502 )")


class Lifecycle:
    """Track the worker side of an accepted operation under the install lock.

    The offer (ready) and browser confirmation precede this state machine.
    Only verified restoration or a power handover can complete a stopped job.
    """
    transitions = {
        "preparing": {"quiescing"},
        "quiescing": {"stopping"},
        "stopping": {"maintaining"},
        "maintaining": {"restarting", "handover"},
        "restarting": {"verifying"},
        "verifying": {"completed"},
        "recovering": {"restarting"},
    }

    def __init__(self, report):
        self.state = "preparing"
        self.report = report

    def move(self, state):
        if state not in ("failed", "recovering") and state not in self.transitions.get(self.state, ()):
            raise Refused("Unexpected maintenance stage. Verify services over SSH")
        self.state = state
        try:
            self.report(state)
        except OSError:
            # Losing the status file must not strand a stopped bridge.
            print("Maintenance progress unavailable", flush=True)


def quiesce(progress=lambda stage: None, cycle=None, *, recovery=False, commissioning=False):
    # A systemd stop suppresses Restart=on-failure and closes the listener.
    # No atomic upstream session reservation exists. Physical inhibition is mandatory.
    if cycle:
        cycle.move("quiescing")
    progress("Checking TX and client state")
    if cycle:
        cycle.move("stopping")
    progress("Stopping bridge")
    # Leave no progress writes between the last sample and SIGINT.
    if commissioning:
        require_idle()
    elif recovery:
        require_idle(interrupt=True, recovery=True)
    else:
        require_idle(interrupt=True)
    try:
        command("systemctl", "stop", BRIDGE_UNIT)
        if not stopped():
            raise Refused("Bridge still active. Check the station over SSH")
        if cycle:
            cycle.move("maintaining")
    except (OSError, subprocess.SubprocessError) as exc:
        raise Refused("Cannot verify bridge stop. Check service status over SSH") from exc


def resume(cycle=None):
    try:
        if cycle:
            cycle.move("restarting")
        command("systemctl", "start", BRIDGE_UNIT)
        if cycle:
            cycle.move("verifying")
        host.verify()
    except Exception as exc:
        raise Refused("Bridge verification failed. Keep RF inhibited and check services over SSH") from exc


def stage_app(sha, branch="main"):
    if branch not in {name for name, _ in CHANNELS.values()}:
        raise Refused("Unknown appliance branch")
    with tempfile.TemporaryDirectory(dir=host.APP) as temp:
        source = Path(temp) / "checkout"
        command("git", "clone", "--depth=1", "--branch=" + branch, "--single-branch",
                "--no-tags", REPO, str(source))
        if command("git", "-C", str(source), "rev-parse", "HEAD") != sha:
            raise Refused("Revision changed. Check again")
        version = source / "VERSION"
        if version.is_symlink() or not version.is_file():
            raise Refused("Missing appliance version")
        key = version_key(version.read_text().strip())
        if branch == "main" and key[3] != 2:
            raise Refused("Release version mismatch")
        # Stage the verified commit as data. Never invoke a downloaded installer.
        infrastructure(source)
        return host.stage_release(source)


def infrastructure(source):
    digest = hashlib.sha256()
    for name in ("scripts/install.py", "scripts/maintenance.py", "scripts/support.py", "scripts/recover_install.py",
                 "src/qft8_appliance/network.py", "src/qft8_appliance/info.py", "src/qft8_appliance/bridge_transport.py", "systemd"):
        base = source / name
        for path in sorted(base.rglob("*")) if base.is_dir() else [base]:
            if path.is_symlink() or not path.resolve().is_relative_to(source.resolve()):
                raise Refused("Unexpected service file")
            if path.is_file():
                digest.update(str(path.relative_to(source)).encode() + b"\0")
                digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def restart(bridge, cycle=None):
    if not bridge:
        host.run("systemctl", "restart", "qft8-appliance.service")
    resume(cycle)
    if not bridge:
        for optional in ("qft8-power.service", "qft8-radio-audio.service"):
            if (host.UNITS / optional).exists():
                host.run("systemctl", "try-restart", optional)
    if not bridge and command("systemctl", "show", "-p", "ActiveState", "--value",
                              "qft8-display.service") == "active":
        host.run("systemctl", "try-restart", "qft8-display.service")


def recovery_module():
    if __package__:
        from . import recover_install
    else:
        import recover_install
    return recover_install


def service_plan(old, target):
    """Only replace known installed files, including commissioned optional units."""
    changes = {}
    for path, relative in recovery_module().service_files().items():
        if path.is_symlink() or path.resolve() != path:
            raise Refused("Unsafe installed service path")
        if not path.exists():
            if relative.startswith(("systemd/qft8-power.", "systemd/qft8-display.",
                                    "systemd/qft8-radio-audio.")):
                continue
            raise Refused("Missing service file: " + path.name)
        before, after = old / relative, target / relative
        if (before.resolve() != before or after.resolve() != after or
                not before.is_file() or not after.is_file()):
            raise Refused("Incomplete service bundle")
        current = path.read_text()
        if current == after.read_text():
            continue
        if current != before.read_text():
            raise Refused("Local changes preserved: " + path.name)
        changes[path] = (current, after.read_text(), 0o600 if path.parent.name == "qft8-updates" else 0o644)
    digest = host.STATE / "infrastructure.sha256"
    if digest.is_symlink():
        raise Refused("Invalid service manifest")
    new = infrastructure(target)
    if new != digest.read_text():
        changes[digest] = (digest.read_text(), new, 0o600)
    return changes


def apply_services(changes):
    for path, (previous, content, mode) in changes.items():
        if path.is_symlink() or path.read_text() != previous:
            raise Refused("Service changed during activation")
        host.atomic_text(path, content, mode)
    if changes:
        host.run("systemctl", "daemon-reload")
        units = [str(p) for p in changes if p.suffix in (".service", ".timer", ".socket")]
        if units:
            host.run("systemd-analyze", "verify", *units)


def activate(bridge, target, progress=lambda stage: None, cycle=None, *, package=None):
    root = host.UPSTREAM if bridge else host.APP
    current = root / "current"
    old = current.resolve(strict=True)
    expected = root / ("versions" if bridge else "releases")
    if (old.parent != expected or target.parent != expected or target.resolve() != target
            or (package is None and not target.is_dir()) or not current.is_symlink()):
        raise Refused("Unrecognised installation")
    pending = host.STATE / ("bridge-pending.json" if bridge else "pending.json")
    # Earlier appliance revisions assume numeric/full-package directories. Do
    # not silently install one over a dedicated bridge, including Rollback.
    if not bridge and (host.UPSTREAM / "current").is_symlink():
        if host.active_bridge()[1] == "bridge" and "BRIDGE_LAUNCHER" not in (
                target / "scripts/install.py").read_text():
            raise Refused("Restore the full bridge over SSH before returning to an older appliance. See Update and recovery.")
    changes = {} if bridge else service_plan(old, target)
    record = {"previous": str(old), "target": str(target)}
    if changes:
        record["services"] = {str(p): values[0] for p, values in changes.items()}
    quiesce(progress, cycle)
    try:
        if package is not None:
            # Staging can install the headless runtime through APT.
            progress("Downloading and staging")
            staged = host.stage_upstream(package["version"], package["sha256"], package["variant"])
            if staged != target or target.resolve() != target or not target.is_dir():
                raise Refused("Unexpected staged bridge location")
        progress("Applying maintenance")
        host.atomic_text(pending, json.dumps(record))
        apply_services(changes)
        host.switch(current, target)
        progress("Restarting and verifying services")
        restart(bridge, cycle)
        if not bridge:
            host.verify_revision((target / "REVISION").read_text().strip())
            host.switch(root / "previous", old)
    except Exception:
        try:
            if cycle:
                cycle.move("recovering")
            # A failed status write must not prevent recovery.
            try:
                progress("Recovering previous version")
            except OSError:
                pass
            # Never interrupt a reconnected transmitter during rollback.
            if not stopped():
                quiesce(recovery=True)
            if changes:
                recovery_module().restore_services(record)
            host.switch(current, old)
            restart(bridge, cycle)
        except Exception as exc:
            raise Refused("Recovery needs SSH. Check services") from exc
        host.clear(pending)
        raise Refused("Update failed. Previous version restored")
    host.clear(pending)


def install(component, review, progress=lambda stage: None, cycle=None):
    progress("Checking station")
    host.preflight()
    require_idle(interrupt=True)
    if component == "os":
        if apt_plan()[0] != review["target"]:
            raise Refused("Package list changed. Check again")
        quiesce(progress, cycle)
        try:
            progress("Applying packages")
            host.run(*APT, "-y", "-o", "Dpkg::Options::=--force-confold", "upgrade")
        finally:
            resume(cycle)
        progress("Verified services")
        return
    progress("Verifying offer")
    if component == "bridge":
        item = catalogue()
        if not host.bridge_upgrade(item, host.active_bridge()):
            raise Refused("Check the installed qFT8 version again")
        if item["sha256"] != review["target"] or bridge_label(item) != review["label"]:
            raise Refused("Upstream release changed. Check again")
        folder = item["version"] + ("-bridge" if item["variant"] == "bridge" else "")
        target = host.UPSTREAM / "versions" / folder
        activate(True, target, progress, cycle, package=item)
        return
    else:
        selected = channel()
        if appliance_candidate(selected) != (review["target"], review["label"], True):
            raise Refused("Release changed. Check again")
        progress("Downloading and staging")
        target = stage_app(review["target"], CHANNELS[selected][0])
    progress("Activating and checking services")
    activate(False, target, progress, cycle)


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
    if current.parent != host.UPSTREAM / "versions" or host.bridge_version_key(host.bridge_identity(current.name)[0]) < (3, 47):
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
                    raise Refused("Interrupted installation. Use Recover appliance in Update")
                bridge_password(request["password"])
    except Refused:
        raise
    except BlockingIOError:
        raise Refused("Maintenance already running") from None
    except Exception:
        raise Refused("Password change failed. Check the station and try again") from None


def hotspot_module():
    if __package__:
        from src.qft8_appliance import network
        return network
    import hotspot
    return hotspot


def control(request, reply, cycle=None):
    action = request.get("command")
    fields = {"timing": {"values", "previous"}, "channel": {"value"}, "rename": {"name"}, "save": {"name", "password"},
              "join": {"name"}, "forget": {"name"}, "hotspot": set(), "rollback": set(),
              "restart": set(), "reboot": set(), "shutdown": set(), "clock": {"epoch"}}
    if action not in fields or set(request) != {"action","command","confirmed"} | fields[action] or request["confirmed"] is not True:
        raise Refused("Invalid station request")
    if action == "timing":
        net = hotspot_module()
        pair = request["values"]
        if (not isinstance(pair, list) or len(pair) != 2 or any(type(v) is not int for v in pair)
                or pair[0] not in net.FALLBACK or pair[1] not in net.RETRY):
            raise Refused("Invalid recovery intervals")
        if request["previous"] != net.timing():
            raise Refused("Recovery settings changed. Refresh first")
        host.atomic_text(net.TIMING, json.dumps(pair), 0o644)
    elif action == "channel":
        if request["value"] not in CHANNELS:
            raise Refused("Invalid channel")
        host.atomic_text(CHANNEL, request["value"], 0o644)
        data = read_status()
        data.pop("appliance", None)
        publish(data)
    elif action in ("rename", "save", "forget", "join", "hotspot"):
        if action in ("join", "hotspot"):
            require_idle()
        hotspot_module().wifi(action, request.get("name"), request.get("password"), reply, require_idle)
        return
    else:
        if action == "restart":
            quiesce(cycle=cycle)
            resume(cycle)
        elif action == "rollback":
            root = host.APP
            target = (root / "previous").resolve(strict=True)
            if target.parent != root / "releases" or target == (root / "current").resolve() or not (target/"REVISION").exists():
                raise Refused("No previous version available")
            activate(False, target, cycle=cycle)
            data = read_status()
            data.pop("appliance", None)
            publish(data)
        elif action == "clock":
            require_idle()
            stamp = request["epoch"]
            if type(stamp) is not int or not 1767225600 <= stamp <= 4102444800:
                raise Refused("Check device time")
            if command("timedatectl", "show", "-p", "NTPSynchronized", "--value") == "yes":
                raise Refused("Clock is already synchronised")
            host.run("date", "--set=@" + str(stamp))
        else:
            quiesce(cycle=cycle)
            try:
                command("systemctl", "--no-block", "poweroff" if action == "shutdown" else "reboot")
            except Exception:
                resume(cycle)
                raise
    reply({"revision": secrets.token_hex(8)})


def record_result(key, label, state):
    path = LAST.with_name("qft8-update-history")
    try:
        history = json.loads(path.read_text()) if path.is_file() else []
        entry = dict(component=key, label=label, state=state, at=int(time.time()))
        host.atomic_text(path, json.dumps([entry, *history[:9]]), 0o644)
    except (OSError, TypeError, ValueError):
        print("Update history unavailable", flush=True)


def apply_profile(old, new, env, backup, atomic):
    """Apply commissioned values only while the managed bridge is stopped."""
    cycle = Lifecycle(lambda phase: print("Bridge settings", phase, flush=True))
    try:
        quiesce(cycle=cycle, commissioning=True)
        try:
            atomic(backup, old, 0o600)
            atomic(env, new, 0o600)
            resume(cycle)
        except Exception as exc:
            cycle.move("recovering")
            try:
                # Verification can fail after a client has reconnected.
                if not stopped():
                    quiesce(commissioning=True)
                atomic(env, old, 0o600)
                resume(cycle)
            except Exception as failure:
                raise Refused("Keep RF inhibited. Check bridge settings and services over SSH") from failure
            raise Refused("Could not apply settings. Previous settings restored") from exc
        cycle.move("completed")
    except Exception:
        cycle.move("failed")
        record_result("control", "bridge settings", "failed")
        raise
    record_result("control", "bridge settings", "verified")


def process(request, reply):
    if request == {"action": "support"}:
        if __package__:
            from .support import bundle
        else:
            from support import bundle
        reply({"archive": bundle()})
        return
    if isinstance(request, dict) and request.get("action") == "confirm-network":
        net = hotspot_module()
        trial = json.loads(net.TRIAL.read_text())
        token = (net.RUNTIME / "confirm").read_text()
        if request.get("token") != token or token != trial["token"] or net.active_uuid(json.loads(net.CONFIG.read_text())["device"]) != trial["target"]:
            raise Refused("Network trial expired")
        net.write(net.ACCEPT, token, 0o600)
        reply({"revision": token[:16]})
        return
    if isinstance(request, dict) and request.get("action") == "password":
        set_password(request)
        reply({"revision": secrets.token_hex(8)})
        return
    with (host.STATE / "install.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Refused("Maintenance busy: " + host.busy_reason())
        if isinstance(request, dict) and request.get("action") == "bridge-profile":
            if set(request) != {"action", "settings"} or not isinstance(request["settings"], dict):
                raise Refused("Invalid settings")
            if __package__:
                from src.qft8_appliance.bridge_settings import profile
            else:
                sys.path.insert(0, str(host.APP / "current" / "src"))
                from qft8_appliance.bridge_settings import profile
            try:
                result = profile(request["settings"], require_idle, apply_profile=apply_profile)
            except (ValueError, RuntimeError) as exc:
                raise Refused(str(exc)) from None
            reply(result)
            return
        if request == {"action": "recover", "component": "appliance", "confirmed": True}:
            if (host.STATE / "bridge-pending.json").exists() or not (host.STATE / "pending.json").exists():
                raise Refused("No recoverable appliance update")
            record = json.loads((host.STATE / "pending.json").read_text())
            if not record.get("previous") or "bridge_previous" in record:
                raise Refused("This installation needs local recovery")
            require_idle()
            reply({"revision": secrets.token_hex(8)})
            host.recover_pending()
            return
        if any((host.STATE / name).exists() for name in ("pending.json", "bridge-pending.json")):
            if (host.STATE / "bridge-pending.json").exists():
                raise Refused("Bridge recovery required before maintenance")
            raise Refused("Interrupted installation. Use Recover appliance in Update")
        if request == {"action": "button-network"}:
            require_idle()
            hotspot_module().wifi("button", None, None, reply, require_idle)
            return
        if isinstance(request, dict) and request.get("action") == "control":
            action = request.get("command")
            if action not in ("restart", "reboot", "shutdown", "rollback"):
                control(request, reply)
                return
            # Do not mark an action failed just because the browser left.
            replies = []
            cycle = Lifecycle(lambda phase: print("Maintenance", action, phase, flush=True))
            try:
                control(request, replies.append, cycle)
                cycle.move("handover" if action in ("reboot", "shutdown") else "completed")
            except Exception:
                cycle.move("failed")
                record_result("control", action, "failed")
                raise
            record_result("control", action, "requested" if action in ("reboot", "shutdown") else "verified")
            reply(replies[0])
            return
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
                def progress(stage):
                    job["stage"] = stage
                    publish(data)
                def phase(state):
                    job["phase"] = state
                    publish(data)
                cycle = Lifecycle(phase)
                try:
                    install(key, review, progress, cycle)
                    cycle.move("completed")
                except Exception:
                    cycle.move("failed")
                    raise
                job.update(state="installed", label=review["label"])
                host.atomic_text(LAST, json.dumps(dict(component=key, label=review["label"],
                                                       at=int(time.time()))), 0o644)
        except Refused as exc:
            job.update(state="failed", message=str(exc))
        except Exception as exc:
            print("Maintenance failed", key, type(exc).__name__, flush=True)
            job.update(state="failed", message="Check network and service logs" if checking
                       else "Install failed. Check services over SSH")
        if not checking:
            record_result(key, review["label"], job["state"])
        if checking and key == "appliance":
            target = job.get("target")
            if isinstance(target, str) and re.fullmatch("[a-f0-9]{40}", target):
                job["offered_commit"] = target[:8]
        job.pop("pid", None)
        publish(data)


def active_wifi(net, device):
    """No saved-network selector. Bind credentials to a live wireless interface."""
    if not re.fullmatch(r"[a-zA-Z0-9_.-]{1,15}", device):
        raise Refused("No wireless interface")
    uid = net.active_uuid(device)
    if not uid or not re.fullmatch("[a-fA-F0-9-]{36}", uid):
        raise Refused("Wi-Fi disconnected")

    def field(key, secret=False):
        flags = ["--show-secrets"] if secret else []
        raw = subprocess.check_output(["nmcli", *flags, "-e", "no", "-g", key,
                                       "connection", "show", "uuid", uid],
                                      text=True, timeout=2).removesuffix("\n")
        if not raw.isprintable() and raw:
            raise Refused("Unsupported Wi-Fi profile")
        return raw

    mode = field("802-11-wireless.mode")
    if mode not in ("infrastructure", "ap", "", "--"):
        raise Refused("Unsupported Wi-Fi mode")
    ssid = field("802-11-wireless.ssid")
    security = field("802-11-wireless-security.key-mgmt")
    if security in ("wpa-psk", "sae"):
        password = field("802-11-wireless-security.psk", True)
        if not password or password == "--":
            raise Refused("Key unavailable")
        kind = "SAE" if security == "sae" else "WPA"
    elif security in ("", "--"):
        kind, password = "nopass", ""
    else:
        raise Refused("Use the network provider's sign-in")
    ip = next((ip for dev, ip in net.addresses() if dev == device and ":" not in ip), None)
    if not ssid or not ip or net.active_uuid(device) != uid:
        raise Refused("Network changed")
    return dict(ssid=ssid, password=password, address=ip, kind=kind)


def display_credentials(peer, device=None):
    """Deliver only the live recovery profile to the system display process."""
    pid, _, _ = struct.unpack("3i", peer.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
    if pid <= 0 or str(pid) != command("systemctl", "show", "-p", "MainPID",
                                        "--value", "qft8-display.service").strip():
        raise Refused("Physical display required")
    net = hotspot_module()
    if device is not None:
        return active_wifi(net, device)
    profile = json.loads(net.CONFIG.read_text())
    if net.active_uuid(profile["device"]) != profile["uuid"]:
        raise Refused("Hotspot inactive")
    net.verify_profile(profile)
    return {key: profile[key] for key in ("ssid", "password", "address")}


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
            request = json.loads(packet)
            if (isinstance(request, dict) and set(request) == {"action", "device"}
                    and request["action"] == "display-wifi" and isinstance(request["device"], str)):
                reply(display_credentials(peer, request["device"]))
            elif request == {"action": "display-hotspot"}:
                reply(display_credentials(peer))
            else:
                process(request, reply)
        except Refused as exc:
            reply({"error": str(exc)})
        except Exception:
            reply({"error": "Action failed. Check the station connection and settings."})


if __name__ == "__main__":
    main()
