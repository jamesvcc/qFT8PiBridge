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
#  Purpose:     Stage, activate and verify the first appliance increment.
#
# =============================================================================

"""Root-only installer for a fresh Trixie appliance or this implementation."""

import argparse
import sys
import secrets
import fcntl
import hashlib
import json
import os
import pwd
import platform
import re
import shutil
import stat
import sys
import subprocess
import tarfile
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = Path("/opt/qft8-appliance")
UPSTREAM = Path("/opt/qft8")
ETC = Path("/etc/qft8-appliance")
UNITS = Path("/etc/systemd/system")
STATE = Path("/var/lib/qft8-appliance")
SERVICES = ("qft8-bridge.service", "qft8-appliance.service")
RECOVERY_UNITS = ("qft8-network.service", "qft8-network.timer")
BOOT_RECOVERY = "qft8-install-recovery.service"
SOURCES = ("scripts", "systemd", "VERSION", "src", "web", "assets/brand", "docs/manual", "LICENSE")
DEPS = ("qrencode", "ca-certificates", "pipewire", "pipewire-pulse", "wireplumber",
        "pulseaudio-utils", "alsa-utils", "iproute2", "avahi-daemon", "avahi-utils",
        "libasound2t64", "libx11-6", "libxext6", "libxi6", "libxrender1",
        "libxtst6", "libfreetype6", "fontconfig")


def run(*args):
    subprocess.run(args, check=True)


def output(*args):
    return subprocess.check_output(args, text=True).strip()


def sync_dir(directory):
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def clear(marker):
    marker.unlink()
    sync_dir(marker.parent)


def atomic_text(path, text, mode=0o600):
    stream = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    tmp = Path(stream.name)
    try:
        with stream:
            os.fchmod(stream.fileno(), mode)
            stream.write(text.encode())
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
        sync_dir(path.parent)
    finally:
        tmp.unlink(missing_ok=True)


def switch(link, target):
    tmp = link.with_name(link.name + ".next")
    tmp.unlink(missing_ok=True)
    try:
        tmp.symlink_to(target)
        os.replace(tmp, link)
        sync_dir(link.parent)
    finally:
        tmp.unlink(missing_ok=True)


def manifest(directory):
    result = {}
    for path in directory.rglob("*"):
        if path.is_symlink():
            raise RuntimeError("Unexpected link in appliance release.")
        if path.is_file():
            with path.open("rb") as stream:
                result[path.relative_to(directory)] = hashlib.file_digest(stream, "sha256").digest()
        elif not path.is_dir():
            raise RuntimeError("Unexpected file type.")
    return result


def preflight():
    if os.geteuid() != 0:
        raise RuntimeError("Use ./install.sh to request administrator access.")
    if platform.machine() != "aarch64":
        raise RuntimeError("This increment requires a 64-bit ARM OS.")
    os_release = Path("/etc/os-release").read_text()
    if not re.search(r'^VERSION_CODENAME="?trixie"?$', os_release, re.M):
        raise RuntimeError("Install Raspberry Pi OS Trixie 64-bit first.")
    model = Path("/proc/device-tree/model")
    if not model.exists() or "Raspberry Pi" not in model.read_text().rstrip("\0"):
        raise RuntimeError("This installer targets Raspberry Pi hardware.")
    board = model.read_text().rstrip("\0")
    if not re.search(r"Raspberry Pi (?:Zero 2 W|[345](?:[ A-Z]|$)|400|500|Compute Module [345])", board):
        raise RuntimeError("Board is outside the initial Zero 2 W and newer target matrix.")
    print("Board:", board, flush=True)
    if shutil.disk_usage("/").free < 1024**3:
        raise RuntimeError("At least 1 GiB free space is needed for staging.")


def ensure_user(name, home):
    try:
        output("id", "-u", name)
    except subprocess.CalledProcessError:
        run("useradd", "--system", "--user-group", "--create-home",
            "--home-dir", home, "--shell", "/usr/sbin/nologin", name)


def stage_release(source=None):
    source = source or ROOT
    releases = APP / "releases"
    releases.mkdir(parents=True, exist_ok=True, mode=0o755)
    if releases.resolve() != releases:
        raise RuntimeError("Unexpected appliance release root.")
    with tempfile.TemporaryDirectory(dir=releases) as d:
        target = Path(d) / "release"
        target.mkdir(mode=0o755)
        git = ("git", "-c", "safe.directory=" + str(source), "-C", str(source))
        run(*git, "diff", "--quiet", "HEAD", "--")
        names = subprocess.check_output((*git, "ls-files", "-z")).decode().split("\0")
        for name in names:
            if not any(name == prefix or name.startswith(prefix + "/")
                       for prefix in SOURCES):
                continue
            src, dest = source / name, target / name
            if src.is_symlink() or not src.is_file() or source not in src.resolve().parents:
                raise RuntimeError("Unsafe source path: " + name)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
        commit = output(*git, "rev-parse", "HEAD")
        (target / "REVISION").write_text(commit + "\n")
        digest = hashlib.sha256()
        for path in sorted(target.rglob("*")):
            if path.is_file():
                digest.update(str(path.relative_to(target)).encode() + b"\0")
                with path.open("rb") as stream:
                    digest.update(hashlib.file_digest(stream, "sha256").digest())
                path.chmod(0o644)
            elif path.is_dir():
                path.chmod(0o755)
        version = (target / "VERSION").read_text().strip()
        if not re.fullmatch(r"\d+\.\d+\.\d+(?:-[a-z0-9.]+)?", version):
            raise RuntimeError("Invalid appliance version.")
        final = releases / (version + "-" + digest.hexdigest()[:12])
        if final.is_symlink():
            raise RuntimeError("Unexpected release link.")
        if not final.exists():
            os.rename(target, final)
            sync_dir(releases)
        elif manifest(target) != manifest(final):
            raise RuntimeError("Staged release is damaged; local repair required.")
        return final


def prepare_upstream_permissions(dest):
    """Keep upstream code root-owned, readable/executable by the bridge group."""
    if dest.is_symlink() or not dest.is_dir():
        raise RuntimeError("Invalid upstream package directory.")
    for path in [dest, *dest.rglob("*")]:
        if path.is_symlink():
            if not path.resolve().is_relative_to(dest.resolve()):
                raise RuntimeError("Upstream package contains an external link.")
            continue
        mode = path.stat().st_mode
        if not (stat.S_ISDIR(mode) or stat.S_ISREG(mode)):
            raise RuntimeError("Unexpected upstream package file type.")
        shutil.chown(path, user="root", group="qft8-bridge")
        path.chmod(0o750 if stat.S_ISDIR(mode) or mode & 0o111 else 0o640)
    launcher = dest / "qFT8"
    for flag in ("-r", "-x"):
        try:
            run("runuser", "-u", "qft8-bridge", "--", "test", flag, str(launcher))
        except subprocess.CalledProcessError as exc:
            raise RuntimeError("Bridge account cannot access upstream launcher: " +
                               str(launcher) + " (" + flag + ")") from exc


def github_json(path):
    request = urllib.request.Request("https://api.github.com/repos/" + path,
                                     headers={"User-Agent": "qFT8PiBridge", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read(4 * 1024 * 1024))


def latest_bridge():
    release = github_json("lquesada/qFT8/releases/latest")
    match = re.fullmatch(r"v(\d+\.\d+(?:\.\d+)?)", release.get("tag_name", ""))
    if not match or release.get("draft") or release.get("prerelease"):
        raise RuntimeError("No stable qFT8 release was found.")
    version = match[1]
    if tuple(map(int, version.split("."))) < (3, 47):
        raise RuntimeError("qFT8 3.47 or later is required.")
    package = f"qFT8-v{version}-linux-arm64.tar.gz"
    assets = [a for a in release["assets"] if a["name"] == package and a["state"] == "uploaded"]
    if len(assets) != 1 or not re.fullmatch("sha256:[a-f0-9]{64}", assets[0].get("digest") or ""):
        raise RuntimeError("Latest official ARM64 archive or SHA-256 unavailable. Try again later.")
    return {"version": version, "sha256": assets[0]["digest"][7:]}


def configure_buttons(panel):
    """Only enable the reference wiring on explicit local confirmation."""
    env = panel.read_text()
    if re.search(r"^\s*DISPLAY_INPUT_PROFILE\s*=", env, re.M):
        return
    buttons = panel.with_name("buttons.json")
    if not buttons.exists():
        if input("Two active-low buttons wired to gpiochip0 GPIO 23 and 24 [y/N]? ").strip().lower() not in ("yes", "y"):
            return
        atomic_text(buttons, (ROOT / "docs/display/buttons.example.json").read_text(), 0o644)
    elif input("Enable existing buttons.json wiring [y/N]? ").strip().lower() not in ("yes", "y"):
        return
    from qft8_appliance.display_input import input_profile
    input_profile(buttons)
    atomic_text(panel, env.rstrip() + "\nDISPLAY_INPUT_PROFILE=" + str(buttons) + "\n",
                stat.S_IMODE(panel.stat().st_mode))


def options(first):
    sys.path.insert(0, str(ROOT / "src"))
    from qft8_appliance import network, identity
    if not (ETC / "bridge-password.env").exists():
        secret = network.choose_password("Bridge")
        atomic_text(ETC / "bridge-password.env", 'QFT8_BRIDGE_PASSWORD="' + secret + '"\n')
    directory = UNITS / "qft8-bridge.service.d"
    directory.mkdir(exist_ok=True)
    override = directory / "90-console-password.conf"
    if override.exists() and override.read_text() != "[Service]\nEnvironmentFile=/etc/qft8-appliance/bridge-password.env\n":
        raise RuntimeError("Custom bridge password override. Review locally before installing.")
    atomic_text(override,
                "[Service]\nEnvironmentFile=/etc/qft8-appliance/bridge-password.env\n", 0o644)
    # Preserve an operator's existing information-server override.
    if not any("--info-port" in f.read_text() for f in directory.glob("*.conf")):
        if any("ExecStart=" in f.read_text() for f in directory.glob("*.conf")):
            raise RuntimeError("Custom bridge command. Add device-only status on port 13502 first.")
        atomic_text(directory / "50-local-info.conf", "[Service]\nExecStart=\nExecStart=/opt/qft8/current/qFT8 "
                    "--bridge --name ${BRIDGE_NAME} --tx-volume ${TX_VOLUME} --info-port 13502 --info-access device\n", 0o644)
    if first and not identity.PATH.exists():
        call = input("Station callsign (optional): ").strip().upper()
        values = identity.validate(identity.default()["name"], call)
        identity.PATH.parent.mkdir(mode=0o700, exist_ok=True)
        shutil.chown(identity.PATH.parent, user="qft8-appliance", group="qft8-appliance")
        if call:
            atomic_text(identity.PATH, json.dumps(dict(current=values, previous=identity.default(),
                                                        revision=secrets.token_hex(8))))
            shutil.chown(identity.PATH, user="qft8-appliance", group="qft8-appliance")
    profile = Path("/etc/qft8-power/profile.json")
    panel = Path("/etc/qft8-display/display.env")
    if not profile.exists() and input("Use Waveshare UPS HAT (C) with R010 shunt [y/N]? ").lower() in ("y", "yes"):
        if not Path("/dev/i2c-1").exists():
            raise RuntimeError("Enable I2C using raspi-config and rerun the installer.")
        profile.parent.mkdir(exist_ok=True)
        atomic_text(profile, json.dumps(dict(backend="waveshare-c", bus=1, address=67, shunt_ohms=.01)), 0o644)
    if not panel.exists() and not (UNITS / "qft8-display.service").exists():
        display = input("Screen [none/image/st7789/hdmi] (none): ").lower().strip() or "none"
        if display not in ("none", "st7789", "image", "hdmi"):
            raise ValueError("Unknown display")
        if display == "st7789" and not panel.with_name("panel.json").exists():
            raise RuntimeError("Install the panel wiring profile first. See the Screen chapter.")
        if display != "none":
            panel.parent.mkdir(exist_ok=True)
            atomic_text(panel, "DISPLAY_BACKEND=" + display + "\n", 0o644)
    selected = ["qft8-radio-audio"]
    if profile.exists():
        run("apt-get", "install", "-y", "python3-smbus")
        selected.append("qft8-power")
    if panel.exists() or (UNITS / "qft8-display.service").exists():
        run("apt-get", "install", "-y", "python3-pil", "fonts-dejavu-core", "librsvg2-bin",
            "python3-spidev", "python3-libgpiod", "python3-pygame")
        selected.append("qft8-display")
        if panel.exists() and "st7789" in panel.read_text():
            run("usermod", "-aG", "spi,gpio", "qft8-appliance")
            configure_buttons(panel)
    files = [name + ".service" for name in selected] + ["qft8-appliance.service.d/preferences.conf"]
    files.extend(name + ".service.d/management.conf" for name in selected if name != "qft8-radio-audio")
    for name in files:
        path = UNITS / name
        if not path.exists():
            path.parent.mkdir(exist_ok=True)
            atomic_text(path, (ROOT / "systemd" / name).read_text(), 0o644)
    return selected


def obtain_upstream():
    current = UPSTREAM / "current"
    if current.is_symlink():
        dest = current.resolve()
        if dest.parent != UPSTREAM / "versions" or not re.fullmatch(r"\d+\.\d+(?:\.\d+)?", dest.name):
            raise RuntimeError("Unknown upstream installation.")
        if not (dest / "qFT8").is_file():
            raise RuntimeError("Existing upstream launcher is missing.")
        prepare_upstream_permissions(dest)
        return
    release = latest_bridge()
    switch(current, stage_upstream(release["version"], release["sha256"]))


def upstream_digest(root):
    """Fingerprint the extracted code, relative links and executable bits."""
    digest = hashlib.sha256()
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            if not path.resolve(strict=True).is_relative_to(root):
                raise RuntimeError("Unsafe upstream link.")
            kind = ["link", os.readlink(path)]
        elif path.is_file():
            with path.open("rb") as stream:
                kind = ["file", bool(path.stat().st_mode & 0o111),
                        hashlib.file_digest(stream, "sha256").hexdigest()]
        elif path.is_dir():
            kind = ["directory"]
        else:
            raise RuntimeError("Unsupported upstream file.")
        digest.update(json.dumps([str(path.relative_to(root)), kind]).encode() + b"\n")
    return digest.hexdigest()


def stage_upstream(version, checksum):
    if not re.fullmatch(r"\d+\.\d+(?:\.\d+)?", version) or not re.fullmatch(r"[a-f0-9]{64}", checksum):
        raise ValueError("Invalid upstream release.")
    package = f"qFT8-v{version}-linux-arm64.tar.gz"
    url = f"https://github.com/lquesada/qFT8/releases/download/v{version}/{package}"
    versions = UPSTREAM / "versions"
    versions.mkdir(parents=True, exist_ok=True)
    dest = versions / version
    if versions.resolve() != versions or dest.is_symlink():
        raise RuntimeError("Unexpected upstream link.")
    receipt = versions / ("." + version + "-" + checksum + ".tree")
    if receipt.is_symlink():
        raise RuntimeError("Unexpected upstream receipt link.")
    if not dest.exists() or not receipt.is_file():
        # Older installations have only an archive checksum. Re-establish
        # the reference from verified bytes, never from the installed copy.
        with tempfile.TemporaryDirectory(dir=versions) as d:
            tmp = Path(d)
            archive = tmp / package
            print(f"Downloading official qFT8 {version} from upstream.", flush=True)
            with urllib.request.urlopen(url, timeout=60) as response, archive.open("wb") as out:
                total = 0
                while chunk := response.read(65536):
                    total += len(chunk)
                    if total > 512 * 1024**2:
                        raise RuntimeError("Upstream archive exceeds staging limit.")
                    out.write(chunk)
            with archive.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != checksum:
                    raise RuntimeError("Upstream archive SHA-256 does not match.")
            extract = tmp / "extract"
            extract.mkdir()
            with tarfile.open(archive, "r:gz") as tar:
                remaining = min(1024**3, shutil.disk_usage(versions).free - 256*1024**2)
                for index, member in enumerate(tar):
                    remaining -= member.size
                    if remaining < 0 or index >= 50000:
                        raise RuntimeError("Archive exceeds available staging space.")
                    tar.extract(member, extract, filter="data")
            candidates = [p for p in extract.glob("*/qFT8") if p.is_file()]
            if len(candidates) != 1:
                raise RuntimeError("Unexpected upstream archive layout.")
            if not os.access(candidates[0], os.X_OK):
                raise RuntimeError("Upstream launcher is not executable.")
            package_root = candidates[0].parent
            if package_root.is_symlink() or candidates[0].is_symlink():
                raise RuntimeError("Invalid upstream launcher.")
            with (package_root / ".archive-sha256").open("x") as marker:
                marker.write(checksum)
            expected = upstream_digest(package_root)
            if not dest.exists():
                os.rename(package_root, dest)
                sync_dir(versions)
            atomic_text(receipt, expected)
    if upstream_digest(dest) != receipt.read_text():
        raise RuntimeError("Installed qFT8 files differ from the verified package. Retain the card for local repair.")
    if not (dest / "qFT8").is_file():
        raise RuntimeError("Incomplete upstream package.")
    if (dest / ".archive-sha256").is_symlink() or (dest / ".archive-sha256").read_text() != checksum:
        raise RuntimeError("Cached qFT8 package differs from the approved build.")
    prepare_upstream_permissions(dest)
    return dest



def setup_audio():
    ensure_user("qft8-bridge", "/var/lib/qft8-bridge")
    ensure_user("qft8-appliance", "/var/lib/qft8-appliance-user")
    Path("/var/lib/qft8-bridge").chmod(0o700)
    run("usermod", "-aG", "audio,dialout", "qft8-bridge")
    uid = output("id", "-u", "qft8-bridge")
    run("loginctl", "enable-linger", "qft8-bridge")
    run("systemctl", "start", "user@" + uid + ".service")
    prefix = ("runuser", "-u", "qft8-bridge", "--", "env",
              "XDG_RUNTIME_DIR=/run/user/" + uid,
              "DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/" + uid + "/bus")
    run(*prefix, "systemctl", "--user", "enable", "--now",
        "pipewire.socket", "pipewire-pulse.socket", "wireplumber.service")
    for _ in range(15):
        try:
            run(*prefix, "pactl", "info")
            return uid
        except subprocess.CalledProcessError:
            time.sleep(2)
    raise RuntimeError("Bridge user cannot reach its PulseAudio-compatible server.")


def bridge_listener(port=13498):
    group = output("systemctl", "show", "qft8-bridge.service", "-p", "ControlGroup", "--value")
    if not group.startswith("/") or group == "/" or ".." in Path(group).parts:
        return False
    base = Path("/sys/fs/cgroup") / group.lstrip("/")
    pids = set()
    for path in [base / "cgroup.procs", *base.glob("*/cgroup.procs")]:
        if path.is_file():
            pids.update(path.read_text().split())
    listeners = output("ss", "-H", "-ltnp", "sport = :" + str(port))
    return bool(listeners.strip()) and all(
        set(re.findall(r"pid=(\d+)", line)) & pids for line in listeners.splitlines())


def console_ready():
    try:
        with urllib.request.urlopen("http://127.0.0.1:8080/health", timeout=2) as response:
            data = json.load(response)
        return isinstance(data, dict) and data.get("status") == "current"
    except (OSError, ValueError):
        return False


def verify_revision(expected=None):
    active = APP / "current"
    revision = (active / "REVISION").read_text().strip()
    version = (active / "VERSION").read_text().strip()
    if not re.fullmatch("[0-9a-f]{40}", revision) or not version or (
            expected is not None and expected != revision):
        raise RuntimeError("Unexpected active appliance revision. Check the local installation.")
    with urllib.request.urlopen("http://127.0.0.1:8080/health", timeout=2) as response:
        data = json.load(response)
    if (not isinstance(data, dict) or data.get("status") != "current"
            or data.get("revision") != revision or data.get("version") != version):
        raise RuntimeError("Running appliance differs from active release. Check services over SSH.")
    print("Verified appliance", version, revision)


def verify():
    for _ in range(30):
        try:
            if console_ready() and bridge_listener() and all(output("systemctl", "is-active", s) == "active"
                               for s in SERVICES):
                time.sleep(3)
                if console_ready() and bridge_listener() and all(output("systemctl", "is-active", s) == "active"
                       for s in SERVICES):
                    return
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
        time.sleep(2)
    details = []
    for service in SERVICES:
        try:
            details.append(service + ": " + output(
                "systemctl", "show", service, "-p", "ActiveState",
                "-p", "SubState", "-p", "Result", "-p", "ExecMainStatus",
                "-p", "NRestarts").replace("\n", ", "))
        except subprocess.SubprocessError:
            details.append(service + ": state unavailable")
    try:
        details.append("Service-owned TCP listener: " + str(bridge_listener()))
    except (OSError, subprocess.SubprocessError):
        details.append("Service-owned TCP listener: unknown")
    try:
        with urllib.request.urlopen("http://127.0.0.1:8080/health", timeout=2) as r:
            details.append("Console health: " + str(json.load(r).get("status")))
    except (OSError, ValueError):
        details.append("Console health: unavailable")
    raise RuntimeError("Service verification failed before rollback:\n" +
                       "\n".join(details))


def recover_pending():
    pending = STATE / "pending.json"
    if not pending.exists():
        return
    record = json.loads(pending.read_text())
    if not isinstance(record, dict) or "previous" not in record:
        raise RuntimeError("Invalid recovery record.")
    old = record["previous"]
    if old is not None:
        if __package__:
            from .recover_install import validate, restore_services
        else:
            from recover_install import validate, restore_services
        restore_services(record)
        previous = validate(old, APP / "releases", "REVISION")
        if "bridge_previous" in record:
            bridge = validate(record["bridge_previous"], UPSTREAM / "versions", "qFT8")
            switch(UPSTREAM / "current", bridge)
        switch(APP / "current", previous)
        run("systemctl", "restart", *SERVICES)
        for _ in range(15):
            if console_ready():
                break
            time.sleep(2)
        else:
            raise RuntimeError("Previous release restored but console unavailable. Retaining rollback record.")
    else:
        run("systemctl", "disable", "--now", *SERVICES)
        (APP / "current").unlink(missing_ok=True)
    clear(pending)


def install_maintenance():
    import maintenance
    Path("/run/qft8-updates.json").unlink(missing_ok=True)
    directory = Path("/usr/local/lib/qft8-updates")
    directory.mkdir(parents=True, exist_ok=True, mode=0o755)
    atomic_text(directory / "info.py", (ROOT / "src/qft8_appliance/info.py").read_text(), 0o600)
    policy = ROOT / "src/qft8_appliance/bridge_transport.py"
    atomic_text(directory / policy.name, policy.read_text(), 0o600)
    atomic_text(directory / "hotspot.py", (ROOT / "src/qft8_appliance/network.py").read_text(), 0o600)
    for name in ("install.py", "maintenance.py", "support.py", "recover_install.py"):
        atomic_text(directory / name, (ROOT / "scripts" / name).read_text(), 0o600)
    units = ("qft8-updates.socket", "qft8-updates@.service")
    for name in units:
        atomic_text(UNITS / name, (ROOT / "systemd" / name).read_text(), 0o644)
    run("systemctl", "daemon-reload")
    run("systemctl", "enable", "--now", units[0])
    atomic_text(STATE / "infrastructure.sha256", maintenance.infrastructure(ROOT))


def check_station():
    current = UPSTREAM / "current"
    if not current.is_symlink():
        if current.exists() or (APP / "current").is_symlink():
            raise RuntimeError("Unrecognised bridge installation. Inspect over SSH.")
        return
    # The offline repair path requires an explicitly stopped bridge.
    state = subprocess.run(["systemctl", "is-active", "qft8-bridge.service"],
                           capture_output=True, text=True, timeout=5)
    from qft8_appliance import info
    from qft8_appliance.bridge_transport import SOCKETS, classify
    if state.returncode == 3 and state.stdout.strip() == "inactive" and not output(*SOCKETS):
        return
    version = (UPSTREAM / "current").resolve(strict=True).name
    if not re.fullmatch(r"\d+\.\d+(?:\.\d+)?", version):
        raise RuntimeError("Unknown qFT8 installation.")
    if tuple(map(int, version.split("."))) >= (3, 47):
        if not bridge_listener(13502):
            raise RuntimeError("qFT8 information listener unavailable. Check the bridge service.")
        reading = info.snapshot()
        if (reading or {}).get("maintenance_idle") is not True:
            raise RuntimeError(info.maintenance_reason(reading))
    if not bridge_listener() or not classify(output(*SOCKETS))["idle"]:
        raise RuntimeError("Disconnect clients and check bridge ownership.")


def check_unit(target, source):
    if target.is_symlink() or target.parent.resolve() != target.parent:
        raise RuntimeError("Unsafe service path: " + target.name)
    if not target.exists():
        return
    existing = target.read_bytes()
    if existing == source.read_bytes():
        return
    # RC4 used SIGINT without the Java exit status mapping. Match exact bytes.
    if target.name == "qft8-bridge.service" and hashlib.sha256(existing).hexdigest() == (
            "2f88479e6607c63d963e3b8c20b7d242d7aa5afbe0f44a0538cfcdaa17a49d5b"):
        return
    raise RuntimeError("Local changes to " + target.name + ". Original preserved.")


def busy_reason():
    if Path("/run/qft8-recovery/confirm").exists():
        return "Network trial active. Choose Keep connection in Station or wait for rollback."
    try:
        jobs = json.loads(Path("/run/qft8-updates.json").read_text())
        for name in ("os", "bridge", "appliance"):
            state = jobs.get(name, {}).get("state")
            if state in ("checking", "installing"):
                return f"{name} update is {state}. Check Update for progress."
    except (OSError, AttributeError, ValueError):
        pass
    return "Station maintenance is busy. Wait for the current task to finish and retry."


def install():
    sys.path.insert(0, str(ROOT / "src"))
    preflight()
    os.umask(0o022)
    if not os.isatty(0):
        raise RuntimeError("Run interactively via SSH; operator confirmation is required.")
    for path in (APP, UPSTREAM, ETC, STATE):
        path.mkdir(parents=True, exist_ok=True)
    ETC.chmod(0o700)
    STATE.chmod(0o700)
    lock = (STATE / "install.lock").open("w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise RuntimeError(busy_reason()) from None
    print("This enables password, Wi-Fi, restart and shutdown controls on the trusted LAN.")
    print("This enables confirmed OS, qFT8 and appliance updates for anyone on the trusted LAN.")
    print("Disable TX, disconnect operating clients and retain SSH access.")
    if input("Confirm station is idle (type yes): ").strip() != "yes":
        raise RuntimeError("No changes made to running services.")
    if (STATE / "bridge-pending.json").exists():
        raise RuntimeError("Interrupted qFT8 activation. Reboot with TX disabled to restore the prior version.")
    check_station()
    recover_pending()
    current = APP / "current"
    old = str(current.resolve()) if current.is_symlink() else None
    for service in (*SERVICES, *RECOVERY_UNITS, BOOT_RECOVERY,
                    "qft8-updates.socket", "qft8-updates@.service"):
        target = UNITS / service
        check_unit(target, ROOT / "systemd" / service)
    config = ETC / "bridge.env"
    first = not config.exists()
    release = latest_bridge()
    print("Latest stable qFT8:", release["version"])
    if first:
        print("Upstream qFT8 licence: https://github.com/lquesada/qFT8/blob/v" + release["version"] + "/LICENSE")
        if input("Accept upstream terms for your use (type yes): ").strip() != "yes":
            raise RuntimeError("Upstream licence not accepted.")
        name = input("Bridge name [qFT8-" + platform.node() + "]: ").strip()
        name = name or "qFT8-" + platform.node()
        if not re.fullmatch(r"[A-Za-z0-9 ._-]{1,64}", name):
            raise RuntimeError("Bridge name must use 1–64 simple characters.")
        volume = input("qFT8 TX audio level 1–100 (check your radio manual): ").strip()
        if not volume.isdecimal() or not 1 <= int(volume) <= 100:
            raise RuntimeError("Enter an explicit TX audio level from 1 to 100.")
    target = stage_release()
    check_station()
    run("apt-get", "update")
    check_station()
    run("apt-get", "install", "--no-remove", "-y", *DEPS)
    if shutil.which("nmcli"):
        run("apt-get", "install", "--no-remove", "-y", "dnsmasq-base", "iw")
    check_station()
    print("Terminal uses unencrypted HTTP. Use only on an isolated network.")
    login = Path("/etc/qft8-console-login")
    hostkey = Path("/etc/ssh/ssh_host_ed25519_key.pub")
    account = os.environ.get("SUDO_USER", "")
    if hostkey.exists() and account and 1000 <= pwd.getpwnam(account).pw_uid < 65534:
        run("apt-get", "install", "--no-remove", "-y", "python3-asyncssh", "python3-wsproto", "libjs-xterm")
        login.mkdir(mode=0o755, exist_ok=True)
        if not (login / "user").exists():
            atomic_text(login / "user", account, 0o644)
        if not (login / "known_hosts").exists():
            atomic_text(login / "known_hosts", "127.0.0.1 " + hostkey.read_text(), 0o644)
    else:
        print("Terminal unavailable. Check SSH host key and installer account.")
    uid = setup_audio()
    before = (UPSTREAM / "current").resolve() if (UPSTREAM / "current").is_symlink() else None
    if before:
        obtain_upstream()
    if before and tuple(map(int, before.name.split("."))) > tuple(map(int, release["version"].split("."))):
        raise RuntimeError("Installed qFT8 is newer than the latest stable release. Refusing downgrade.")
    bridge_target = stage_upstream(release["version"], release["sha256"])
    optional = options(first)
    if first:
        atomic_text(config, 'BRIDGE_NAME="' + name + '"\nTX_VOLUME=' +
                    volume + "\nXDG_RUNTIME_DIR=/run/user/" + uid +
                    "\nPULSE_SERVER=unix:/run/user/" + uid + "/pulse/native\n")
    for service in (*SERVICES, *RECOVERY_UNITS, BOOT_RECOVERY):
        atomic_text(UNITS / service, (ROOT / "systemd" / service).read_text(), 0o644)
    boot_helper = Path("/usr/local/lib/qft8-install-recovery.py")
    boot_helper.parent.mkdir(parents=True, exist_ok=True)
    atomic_text(boot_helper, (ROOT / "scripts/recover_install.py").read_text(), 0o644)
    run("systemctl", "daemon-reload")
    run("systemd-analyze", "verify", *(str(UNITS / s) for s in (*SERVICES, *RECOVERY_UNITS, BOOT_RECOVERY)))
    recovery = Path("/usr/local/lib/qft8-network-recovery.py")
    recovery.parent.mkdir(parents=True, exist_ok=True)
    atomic_text(recovery, (ROOT / "src/qft8_appliance/network.py").read_text(), 0o644)
    run("systemctl", "enable", "--now", "avahi-daemon.service")
    run("/usr/bin/python3", str(recovery), "--provision")
    if (ETC / "recovery.json").exists():
        run("systemctl", "enable", "--now", "qft8-network.timer")
        run("systemctl", "is-active", "qft8-network.timer")
    run("systemctl", "start", BOOT_RECOVERY)
    pending = STATE / "pending.json"
    check_station()
    record = {"previous": old, "target": str(target)}
    if old and before:
        record["bridge_previous"] = str(before)
    atomic_text(pending, json.dumps(record))
    try:
        switch(UPSTREAM / "current", bridge_target)
        switch(current, target)
        run("systemctl", "enable", *SERVICES)
        run("systemctl", "reset-failed", *SERVICES)
        run("systemctl", "restart", "qft8-bridge.service")
        run("systemctl", "restart", "qft8-appliance.service")
        verify()
        verify_revision(output("git", "-c", "safe.directory=" + str(ROOT), "-C", str(ROOT),
                               "rev-parse", "HEAD"))
    except BaseException:
        recover_pending()
        raise
    clear(pending)
    install_maintenance()
    for service in optional:
        run("systemctl", "enable", service + ".service")
        run("systemctl", "restart", service + ".service")
    print("Software services running; no reboot required.")
    print("Console: http://" + platform.node() + ".local:8080/ (or Pi IPv4 address)")
    print("A service-owned TCP listener was observed; bridge protocol, CAT and audio require commissioning.")
    print("Existing network untouched.")
    if (ETC / "recovery.json").exists():
        info = json.loads((ETC / "recovery.json").read_text())
        print("Recovery hotspot:", info["ssid"], "at", info["address"])
        print("Change the hotspot password in Settings.")
    else:
        print("Automatic hotspot recovery unavailable; retain local or wired access.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Check OS and board only")
    mode.add_argument("--verify", action="store_true", help="Check services, listener and active revision")
    args = parser.parse_args()
    try:
        if args.check:
            preflight()
        elif args.verify:
            preflight()
            verify()
            verify_revision()
            print("Software services and service-owned listener verified. Radio commissioning is separate.")
        else:
            install()
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        raise SystemExit("Installation stopped: " + str(exc)) from None
