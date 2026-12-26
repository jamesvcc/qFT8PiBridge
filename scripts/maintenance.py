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


def require_idle(*, interrupt=False, recovery=False, operator_update=False):
    """An operator order is scoped to a reviewed appliance installation."""
    if operator_update and (not interrupt or recovery):
        raise Refused("Operator order unavailable for this action")
    if __package__:
        from src.qft8_appliance.bridge_transport import endpoint, sockets, classify
        api = info
    else:
        from bridge_transport import endpoint, sockets, classify
        import info as api

    def sample():
        state = api.snapshot(maintenance=True)
        if not state:
            raise Refused("Check qFT8 telemetry locally. Inhibit RF before repair")
        if operator_update and (state.get("operator_update") is not True
                                or state.get("keyed") is not False or state.get("tx_armed") is True
                                or state.get("activity") == "transmitting" or state.get("health") != "ok"):
            raise Refused("Cannot stop safely. Check bridge health, TX and arming. Keep RF inhibited")
        connected = (interrupt and state.get("clients") == 1 and
                     (operator_update or state.get("maintenance_safe") is True))
        if not connected and state.get("maintenance_idle") is not True:
            if interrupt and state.get("clients"):
                raise Refused("Finish TX, disable arming and inhibit RF. If telemetry is limited, disconnect the client")
            raise Refused(api.maintenance_reason(state))
        raw = command(*sockets())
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

    started = time.monotonic() if operator_update else None
    first = sample()
    if not host.bridge_listener(endpoint()["info_port"]) or not host.bridge_listener() or (not recovery and not host.console_ready()):
        raise Refused("Check bridge and console health first")
    # A reconnect may change the peer between samples. Each sample must
    # independently match its socket evidence, including the final one.
    if sample() != first and not operator_update:
        raise Refused("Client changed. Check the station and retry")
    if operator_update and time.monotonic() - started > 6:
        raise Refused("Station checks took too long. Check the connection and retry")


def stopped():
    """Require the service and both managed listeners to be down."""
    state = command("systemctl", "show", "-p", "ActiveState", "--value", BRIDGE_UNIT)
    return state in ("inactive", "failed") and command(
        "systemctl", "show", "-p", "MainPID", "--value", BRIDGE_UNIT) == "0" and not command(
        "ss", "-H", "-ltn", "( sport = :{} or sport = :{} )".format(
            host.api_module().endpoint()["port"], host.api_module().endpoint()["info_port"]))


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

    def __init__(self, report, *, operator_update=False):
        self.operator_update = operator_update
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
    elif cycle and cycle.operator_update:
        require_idle(interrupt=True, operator_update=True)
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
                 "src/qft8_appliance/network.py", "src/qft8_appliance/info.py", "src/qft8_appliance/bridge_transport.py", "src/qft8_appliance/bridge_options.py", "systemd"):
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


PREFERENCES = Path("/var/lib/qft8-display-preferences")


def require_compatible_preferences(target):
    """Refuse known incompatible downgrade formats before interrupting a station.

    The target is a verified local software tree. Shared preferences are advisory
    user-owned data; never rewrite them as root or expose their contents.
    A local backup/card restoration remains necessary across old schema boundaries.
    """
    version = version_key((target / "VERSION").read_text().strip())
    checks = (("paper.json", "1.1.0-beta.5", "Radio Face"),
              ("power.json", "1.1.0-beta.11", "UPS"))
    for name, earliest, label in checks:
        if version >= version_key(earliest):
            continue
        try:
            record = host.bounded_local_json(PREFERENCES / name)
        except FileNotFoundError:
            continue
        except (OSError, ValueError, TypeError, RecursionError):
            raise Refused(label + " preferences unavailable. Use local recovery.") from None
        if not isinstance(record, dict):
            raise Refused(label + " preferences unavailable. Use local recovery.")
        if name == "paper.json":
            values = record.get("values")
            compatible = isinstance(values, dict) and set(values) == set(
                "page profile order rotate minutes network name callsign battery frequency flip".split())
        else:
            keys = {"mode", "shunt", "capacity_mah", "interval", "warning_mv"}
            compatible = all(isinstance(record.get(key), dict) and set(record[key]) == keys
                             for key in ("current", "previous"))
        if not compatible:
            raise Refused(label + " preferences require a matching backup and hardware before downgrade. "
                          "Use local recovery; no changes made.")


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
    config = host.ETC / "bridge.env"
    if config.exists() and "BRIDGE_OPTIONS=" in config.read_text():
        if bridge and target.name not in ("3.50-bridge", "3.51-bridge"):
            raise Refused("Reset extended options before changing bridge version")
        if not bridge and not (target / "src/qft8_appliance/bridge_options.py").is_file():
            raise Refused("Reset extended options before returning to an older appliance")
    if config.exists() and host.profile_requires_351(config.read_text()):
        if bridge and target.name != "3.51-bridge":
            raise Refused("Clear SDR serial selection before changing bridge version")
        if not bridge and 'sdr_serial' not in (target / "src/qft8_appliance/bridge_options.py").read_text():
            raise Refused("Clear SDR serial selection before returning to an older appliance")
    if not bridge:
        require_compatible_preferences(target)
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
    if cycle and cycle.operator_update:
        if component != "appliance":
            raise Refused("Operator order requires an appliance update")
        require_idle(interrupt=True, operator_update=True)
    else:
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
    fields = {"component", "action", "revision", "confirmed"}
    if "rf_inhibited" in request:
        if request["component"] != "appliance" or request["rf_inhibited"] is not True:
            raise Refused("Confirm physical RF inhibition for the appliance update")
        fields.add("rf_inhibited")
    if (set(request) != fields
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
            # Best-effort presentation hint only. Never gate or delay poweroff on the panel.
            marker = Path("/run/qft8-radio-face-shutdown")
            if action == "shutdown":
                try:
                    host.atomic_text(marker, str(time.monotonic()), 0o644)
                except OSError:
                    pass
            try:
                command("systemctl", "--no-block", "poweroff" if action == "shutdown" else "reboot")
            except Exception:
                try:
                    marker.unlink(missing_ok=True)
                except OSError:
                    pass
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
            if "BRIDGE_OPTIONS=" in new:
                # Beta 8 OTA workers can update existing scripts but cannot install
                # a new drop-in. Migrate the known unit only at confirmed stop.
                host.configure_launcher(host.APP / "current")
                host.run("systemctl", "daemon-reload")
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


def inspect_bridge(settings, module):
    """Run fixed queries as the bridge account without inherited credentials."""
    options = module.opts
    task = settings.get("action")
    if task not in options.ACTIONS or not module.available():
        raise Refused("Requires dedicated bridge 3.50 or 3.51 and the managed launcher.")
    current = module.profile({"action": "read"}, require_idle)
    if settings.get("confirmed") is not True or settings != dict(action=task, revision=current["revision"], confirmed=True):
        raise Refused("Reopen Bridge Configuration and confirm the inspection.")
    module.bridge.require_settled_installation()
    args = list(options.ACTIONS[task])
    devices = task == "devices"
    if devices:
        cfg = current["options"]
        for field, flag in (("only", "--only"), ("serial", "--serial-port")):
            for value in cfg[field]:
                args.extend([flag, value])
        quiesce(commissioning=True)
    try:
        import pwd
        uid = pwd.getpwnam("qft8-bridge").pw_uid
        with tempfile.TemporaryDirectory() as home:
            os.chown(home, uid, -1)
            run = subprocess.run(["/usr/sbin/runuser", "-u", "qft8-bridge", "--",
                                  "/usr/bin/env", "-i", "HOME=" + home,
                                  "XDG_RUNTIME_DIR=/run/user/" + str(uid),
                                  str(host.BRIDGE_JAVA), "-Duser.home=" + home,
                                  "-jar", "/opt/qft8/current/bridge.jar", *args],
                                 cwd=home, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                 stderr=subprocess.DEVNULL, timeout=20, check=True)
            lines = run.stdout[:8192].decode(errors="replace").splitlines()
            return {"output": "\n".join(line for line in lines if line.isprintable()
                                         and "password" not in line.lower() and home not in line)}
    finally:
        if devices:
            resume()


def credential_action(settings, module):
    """Explicit one-shot HTTP exception for the managed bridge password only."""
    current = module.profile({"action": "read"}, require_idle)
    action = settings["action"]
    if (settings != dict(action=action, revision=current["revision"], confirmed=True, risk=True)
            or settings["confirmed"] is not True or settings["risk"] is not True):
        raise Refused("Refresh and confirm password access on this private network.")
    module.bridge.require_settled_installation()
    if action == "new-password":
        bridge_password(secrets.token_urlsafe(18))
        return {"output": "Managed password replaced. Reopen settings to reveal it privately."}
    path = host.ETC / "bridge-password.env"
    module.bridge.secure_path(path)
    match = re.fullmatch(r'QFT8_BRIDGE_PASSWORD="([A-Za-z0-9.!@#_+?=-]{8,63})"', path.read_text().strip())
    if not match:
        raise Refused("No recognised managed password.")
    return {"secret": match[1]}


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
                from src.qft8_appliance import bridge_settings
            else:
                sys.path.insert(0, str(host.APP / "current" / "src"))
                from qft8_appliance import bridge_settings
            try:
                settings = request["settings"]
                if settings.get("action") in ("devices", "receivers", "help", "version"):
                    result = inspect_bridge(settings, bridge_settings)
                elif settings.get("action") in ("show-password", "new-password"):
                    result = credential_action(settings, bridge_settings)
                else:
                    result = bridge_settings.profile(settings, require_idle, apply_profile=apply_profile)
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
                cycle = Lifecycle(phase, operator_update=request.get("rf_inhibited") is True)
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


def main():
    with socket.socket(fileno=os.dup(0)) as peer:
        with open(os.devnull, "rb") as null:
            os.dup2(null.fileno(), 0)
        peer.settimeout(3)

        def reply(data):
            peer.sendall(json.dumps(data).encode() + b"\n")
            peer.shutdown(socket.SHUT_WR)

        try:
            packet = peer.makefile("rb").readline(16385)
            if len(packet) > 16384 or not packet.endswith(b"\n"):
                raise Refused("Invalid request")
            request = json.loads(packet)
            if len(packet) > 512 and request.get("action") != "bridge-profile":
                raise Refused("Invalid request")
            process(request, reply)
        except Refused as exc:
            reply({"error": str(exc)})
        except Exception:
            reply({"error": "Action failed. Check the station connection and settings."})


if __name__ == "__main__":
    main()
