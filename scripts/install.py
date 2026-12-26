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
import subprocess
import tarfile
import tempfile
import time
import urllib.error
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
DEPS = ("dbus-user-session", "python3-pil", "fonts-dejavu-core", "ca-certificates", "pipewire", "pipewire-pulse", "wireplumber",
        "pulseaudio-utils", "alsa-utils", "iproute2", "avahi-daemon", "avahi-utils",
        "libasound2t64")
# Full legacy distribution only; the headless JRE supplies its own dependencies.
FULL_DEPS = ("libx11-6", "libxext6", "libxi6", "libxrender1",
             "libxtst6", "libfreetype6", "fontconfig")


LOCAL_LIB = Path("/usr/local/lib")
LOG = Path("/var/log/qft8-install")
logging_enabled = False
current_stage = "Checking the station and preparing installation"


def log_event(message):
    if logging_enabled:
        with (LOG / "summary.log").open("a") as stream:
            stream.write(time.strftime("%Y-%m-%d %H:%M:%S ") + message + "\n")


def start_log():
    global logging_enabled
    LOG.mkdir(mode=0o755, exist_ok=True)
    if LOG.resolve() != LOG or LOG.stat().st_uid != 0 or LOG.stat().st_mode & 0o022:
        raise RuntimeError("Unsafe installation log directory.")
    for name, mode in (("summary.log", 0o644), ("details.log", 0o600)):
        path = LOG / name
        if path.is_symlink():
            raise RuntimeError("Unexpected installation log link.")
        if path.is_file():
            path.replace(LOG / (name + ".previous"))
        atomic_text(path, "", mode)
    logging_enabled = True
    log_event("Installation started · " + (ROOT / "VERSION").read_text().strip())


def progress(step, title):
    global current_stage
    current_stage = title
    log_event(title)
    print(f"  [{'━' * (step*2)}{'·' * (20-step*2)}] {step*10:3}%  {title}", flush=True)


def wait_packages(process, start, trace):
    while True:
        try:
            return process.wait(timeout=20)
        except subprocess.TimeoutExpired:
            elapsed = int(time.monotonic() - start)
            print(f"  Package operation · {elapsed}s elapsed · "
                  f"{os.fstat(trace.fileno()).st_size} bytes in details.log", flush=True)


def run(*args):
    if not logging_enabled:
        subprocess.run(args, check=True)
        return
    # The downloadable log contains only known command names, timings and outcomes.
    # Never record arguments, environment, audio cookies or interactive replies.
    tool = Path(args[0]).name
    start = time.monotonic()
    if tool == "systemctl" and len(args) > 1:
        action = " ".join(x for x in args[1:] if re.fullmatch(r"[a-zA-Z0-9@._-]+", x))
        log_event("systemctl " + action)
    else:
        log_event("Running " + tool)
    with (LOG / "details.log").open("ab") as trace:
        trace.write(("\n" + tool + "\n").encode())
        trace.flush()
        if tool == "apt-get":
            with subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=trace, stderr=trace,
                                  env=dict(os.environ, DEBIAN_FRONTEND="noninteractive")) as proc:
                result = subprocess.CompletedProcess(args, wait_packages(proc, start, trace))
        else:
            result = subprocess.run(args, stdin=subprocess.DEVNULL,
                                    stdout=trace if tool == "systemd-analyze" else subprocess.DEVNULL,
                                    stderr=trace, env=dict(os.environ, DEBIAN_FRONTEND="noninteractive"))
    log_event(f"{tool} · exit {result.returncode} · {time.monotonic()-start:.1f} s")
    result.check_returncode()
    if tool == "apt-get" and args[1] == "install":
        packages = [item for item in args[2:] if not item.startswith("-")]
        versions = output("dpkg-query", "-W", "-f=" + "${Package} ${Version} ${db:Status-Status}\n", *packages)
        for line in versions.splitlines():
            log_event(line)
        if len(versions.splitlines()) != len(packages) or not all(
                row.endswith(" installed") for row in versions.splitlines()):
            raise RuntimeError("Some packages are incomplete. Check the installation log.")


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


def check_link(link):
    # A missing or dangling selection is repairable. Preserve local files.
    if link.exists() and not link.is_symlink():
        raise RuntimeError(f"Expected a software link at {link}. Inspect it over SSH.")


def switch(link, target):
    check_link(link)
    tmp = link.with_name(link.name + ".next")
    check_link(tmp)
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
    if platform.machine() != "aarch64" or output("dpkg", "--print-architecture") != "arm64":
        raise RuntimeError("Use a 64-bit ARM kernel and arm64 operating system.")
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
    if releases.resolve() != releases:
        raise RuntimeError("Unexpected appliance release root.")
    if not releases.exists():
        releases.mkdir(parents=True, mode=0o755)
        releases.chmod(0o755)
    if not releases.is_dir():
        raise RuntimeError("Unexpected appliance release root.")
    with tempfile.TemporaryDirectory(dir=releases) as d:
        target = Path(d) / "release"
        target.mkdir(mode=0o755)
        # The isolated worker may inherit a stricter mask than the CLI.
        target.chmod(0o755)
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


BRIDGE_JAVA = Path("/usr/lib/jvm/java-21-openjdk-arm64/bin/java")
BRIDGE_PACKAGE = "openjdk-21-jre-headless"
BRIDGE_LAUNCHER = """#!/bin/sh
# qFT8PiBridge compatibility launcher for the verified bridge-only JAR.
# Existing service drop-ins pass --bridge; the dedicated JAR rejects it.
if [ "${1:-}" = "--bridge" ]; then shift; fi
exec /usr/lib/jvm/java-21-openjdk-arm64/bin/java -jar "$(dirname -- "$0")/bridge.jar" "$@"
"""


def bridge_identity(name):
    """Keep legacy directories numeric and separate same-version bridge-only installations."""
    match = re.fullmatch(r"(\d+\.\d+(?:\.\d+)?)(-bridge)?", name)
    if not match:
        raise RuntimeError("Unknown qFT8 installation.")
    return match[1], "bridge" if match[2] else "full"


def profile_requires_351(text):
    """Inspect only the managed profile; do not log credentials."""
    rows = [line for line in text.splitlines() if line.startswith("BRIDGE_OPTIONS=")]
    if not rows:
        return False
    if len(rows) != 1 or not rows[0].startswith("BRIDGE_OPTIONS='") or not rows[0].endswith("'"):
        raise RuntimeError("Invalid managed bridge profile.")
    profile = json.loads(rows[0][16:-1])
    if not isinstance(profile, dict):
        raise RuntimeError("Invalid managed bridge profile.")
    return bool(profile.get("sdr_serial"))


def bridge_version_key(version):
    return tuple(map(int, version.split(".")))


def active_bridge():
    current = UPSTREAM / "current"
    dest = current.resolve(strict=True)
    if not current.is_symlink() or dest.parent != UPSTREAM / "versions":
        raise RuntimeError("Unknown qFT8 installation.")
    return bridge_identity(dest.name)


def bridge_upgrade(release, installed):
    version, variant = installed
    candidate = bridge_version_key(release["version"])
    previous = bridge_version_key(version)
    return candidate > previous or (candidate == previous and variant == "full"
                                    and release["variant"] == "bridge")


def latest_bridge(full=False):
    release = github_json("lquesada/qFT8/releases/latest")
    match = re.fullmatch(r"v(\d+\.\d+(?:\.\d+)?)", release.get("tag_name", ""))
    if not match or release.get("draft") or release.get("prerelease"):
        raise RuntimeError("No stable qFT8 release was found.")
    version = match[1]
    minimum = (3, 47) if full else (3, 49)
    if bridge_version_key(version) < minimum:
        raise RuntimeError("No eligible qFT8 release was found.")
    variant = "full" if full else "bridge"
    package = f"qFT8-v{version}-" + ("linux-arm64.tar.gz" if full else "bridge.jar")
    assets = [a for a in release["assets"] if a["name"] == package and a["state"] == "uploaded"]
    if len(assets) != 1 or not re.fullmatch("sha256:[a-f0-9]{64}", assets[0].get("digest") or ""):
        raise RuntimeError("Official qFT8 package or SHA-256 unavailable. Try again later.")
    return {"version": version, "sha256": assets[0]["digest"][7:], "variant": variant}


def configure_buttons(panel, consent=None):
    """Only enable the reference wiring on explicit local confirmation."""
    env = panel.read_text()
    if re.search(r"^\s*DISPLAY_INPUT_PROFILE\s*=", env, re.M):
        return
    buttons = panel.with_name("buttons.json")
    if consent is None:
        consent = ask_buttons(buttons)
    if not consent:
        return
    if not buttons.exists():
        atomic_text(buttons, (ROOT / "docs/display/buttons.example.json").read_text(), 0o644)
    from qft8_appliance.display_input import input_profile
    input_profile(buttons)
    atomic_text(panel, env.rstrip() + "\nDISPLAY_INPUT_PROFILE=" + str(buttons) + "\n",
                stat.S_IMODE(panel.stat().st_mode))


def ask_buttons(buttons):
    question = ("Enable existing buttons.json wiring" if buttons.exists() else
                "Two active-low buttons wired to gpiochip0 GPIO 23 and 24")
    return input(question + " [y/N]? ").strip().lower() in ("yes", "y")


def bridge_default(host):
    return (host if host.lower().startswith("qft8-") or host.lower() == "qft8"
            else "qFT8-" + host)[:64]


MINI_PROFILE = ROOT / "docs/display/mini-pitft-240.json"


def choose_screen(path):
    from qft8_appliance.st7789 import profile
    print("Choose your display")
    print("  1  No display")
    print("  2  240 × 240 SPI · Mini PiTFT on Zero 2 W")
    print("  3  HDMI")
    print("  4  Custom ST7789 · existing panel.json")
    print("  5  Virtual image")
    print("  6  Waveshare 2.13 V4 B&W · Zero 2 W · SPI0 CE0 only")
    choice = input("Screen [1]: ").strip().lower() or "1"
    display = {"1": "none", "2": "mini", "3": "hdmi", "4": "st7789", "5": "image", "6": "epd-v4"}.get(choice, choice)
    if display == "epd-v4":
        if not Path("/proc/device-tree/model").read_text().startswith("Raspberry Pi Zero 2 W"):
            raise RuntimeError("V4 requires the reviewed Zero 2 W pin layout.")
        if not all(Path(node).is_char_device() for node in ("/dev/spidev0.0", "/dev/gpiochip0")):
            raise RuntimeError("Check GPIO and enable SPI locally. Reboot if required and retry.")
        print("Check the rear V4 marking, black and white panel and free BCM 8, 10, 11, 17, 18, 24, 25.")
        if input("Panel verified, TFT and buttons removed with power off? Type V4: ").strip() != "V4":
            raise RuntimeError("Display setup cancelled.")
    if display in ("none", "image", "hdmi", "epd-v4"):
        return {"display": display}
    if display == "st7789":
        if not path.is_file() or path.is_symlink():
            raise RuntimeError("Install the panel wiring profile first. See the Screen chapter.")
        profile(path)
        return {"display": display}
    if display != "mini":
        raise ValueError("Unknown display")
    if not Path("/proc/device-tree/model").read_text().startswith("Raspberry Pi Zero 2 W"):
        raise RuntimeError("Use a custom panel profile on this board.")
    if path.parent.is_symlink() or path.exists() or path.is_symlink():
        raise RuntimeError("Existing panel.json preserved. Review it and choose 4 for custom wiring.")
    profile(MINI_PROFILE)
    print("Mini PiTFT · ST7789 · SPI0 CE0 · DC GPIO25 · backlight GPIO22 · no reset line")
    print("4 MHz · 180 degrees · row 80. Buttons are optional.")
    if input("Confirm this wiring and enable SPI if needed [y/N]? ").strip().lower() not in ("y", "yes"):
        raise RuntimeError("Display setup cancelled. Check the wiring before retrying.")
    return {"display": "st7789", "mini": True}


def prepare_mini_spi():
    device = Path("/dev/spidev0.0")
    if not Path("/dev/gpiochip0").is_char_device():
        raise RuntimeError("GPIO chip 0 unavailable. Check the board and wiring.")
    if not device.is_char_device():
        if not shutil.which("raspi-config"):
            raise RuntimeError("Install raspi-config and enable SPI before retrying.")
        run("raspi-config", "nonint", "do_spi", "0")
        for _ in range(20):
            if device.is_char_device():
                return
            time.sleep(0.1)
        raise RuntimeError("SPI0 CE0 unavailable. Reboot and rerun ./install.sh. Check SPI if this persists.")


def write_mini_profile(path):
    if path.parent.is_symlink() or path.exists() or path.is_symlink():
        raise RuntimeError("Cannot safely create panel.json. Existing files preserved.")
    atomic_text(path, MINI_PROFILE.read_text(), 0o644)


def collect_options(first):
    from qft8_appliance import network, identity
    result = {}
    if not (ETC / "bridge-password.env").exists():
        result["secret"] = network.choose_password("Bridge")
    if first and not identity.PATH.exists():
        call = input("Station callsign (optional): ").strip().upper()
        identity.validate(identity.default()["name"], call)
        result["call"] = call
    if not Path("/etc/qft8-power/profile.json").exists():
        result["ups"] = input("Use Waveshare UPS HAT (C) with R010 shunt [y/N]? ").lower() in ("y", "yes")
        if result["ups"] and not Path("/dev/i2c-1").exists():
            raise RuntimeError("Enable I2C using raspi-config and rerun the installer.")
    panel = Path("/etc/qft8-display/display.env")
    if not panel.exists() and not (UNITS / "qft8-display.service").exists():
        result.update(choose_screen(panel.with_name("panel.json")))
    env = panel.read_text() if panel.exists() else result.get("display", "")
    if "st7789" in env and "DISPLAY_INPUT_PROFILE" not in env:
        buttons = panel.with_name("buttons.json")
        result["buttons"] = ask_buttons(buttons)
        if result.get("mini") and result["buttons"] and buttons.exists():
            from qft8_appliance.display_input import input_profile
            keys = input_profile(buttons)
            if keys["gpiochip"] == "/dev/gpiochip0" and {keys["a"], keys["b"]} & {7, 8, 9, 10, 11, 22, 25}:
                raise RuntimeError("Button wiring conflicts with the Mini PiTFT. Review buttons.json.")
    result["hotspot"] = network.prepare_hotspot(bridge_default(platform.node())[:32]) or False
    return result


def display_packages(backend):
    common = ("python3-pil", "fonts-dejavu-core", "librsvg2-bin",
              "python3-spidev", "python3-libgpiod")
    return common if backend == "epd-v4" else (*common, "python3-pygame")


def configure_launcher(source):
    directory = UNITS / "qft8-bridge.service.d"
    managed = directory / "50-local-info.conf"
    helper = LOCAL_LIB / "qft8-bridge-options.py"
    legacy = ("[Service]\nExecStart=\nExecStart=/opt/qft8/current/qFT8 --bridge --name "
              "${BRIDGE_NAME} --tx-volume ${TX_VOLUME} --info-port 13502 --info-access device\n")
    cmd = f"/usr/bin/python3 -I -B {helper}"
    directive = (f"[Service]\nExecStartPre=+{cmd} publish\nExecStart=\nExecStart={cmd}\n"
                 f"ExecStartPost=+{cmd} pin\n")
    if (managed.exists() and managed.read_text() not in (legacy, directive)) or any(
            "ExecStart=" in f.read_text() for f in directory.glob("*.conf") if f != managed):
        raise RuntimeError("Review custom bridge command locally before installing.")
    helper.parent.mkdir(parents=True, exist_ok=True)
    atomic_text(helper, (source / "src/qft8_appliance/bridge_options.py").read_text(), 0o644)
    atomic_text(managed, directive, 0o644)


def options(first, answers):
    sys.path.insert(0, str(ROOT / "src"))
    from qft8_appliance import network, identity
    if not (ETC / "bridge-password.env").exists():
        secret = answers["secret"]
        atomic_text(ETC / "bridge-password.env", 'QFT8_BRIDGE_PASSWORD="' + secret + '"\n')
    directory = UNITS / "qft8-bridge.service.d"
    directory.mkdir(exist_ok=True)
    override = directory / "90-console-password.conf"
    if override.exists() and override.read_text() != "[Service]\nEnvironmentFile=/etc/qft8-appliance/bridge-password.env\n":
        raise RuntimeError("Custom bridge password override. Review locally before installing.")
    atomic_text(override,
                "[Service]\nEnvironmentFile=/etc/qft8-appliance/bridge-password.env\n", 0o644)
    configure_launcher(ROOT)
    if first and not identity.PATH.exists():
        call = answers.get("call", "")
        values = identity.validate(identity.default()["name"], call)
        identity.PATH.parent.mkdir(mode=0o700, exist_ok=True)
        shutil.chown(identity.PATH.parent, user="qft8-appliance", group="qft8-appliance")
        if call:
            atomic_text(identity.PATH, json.dumps(dict(current=values, previous=identity.default(),
                                                        revision=secrets.token_hex(8))))
            shutil.chown(identity.PATH, user="qft8-appliance", group="qft8-appliance")
    profile = Path("/etc/qft8-power/profile.json")
    panel = Path("/etc/qft8-display/display.env")
    if not profile.exists() and answers.get("ups"):
        if not Path("/dev/i2c-1").exists():
            raise RuntimeError("Enable I2C using raspi-config and rerun the installer.")
        profile.parent.mkdir(exist_ok=True)
        atomic_text(profile, json.dumps(dict(backend="waveshare-c", bus=1, address=67, shunt_ohms=.01)), 0o644)
    if not panel.exists() and not (UNITS / "qft8-display.service").exists():
        display = answers.get("display", "none")
        if display not in ("none", "st7789", "image", "hdmi", "epd-v4"):
            raise ValueError("Unknown display")
        if answers.get("mini"):
            panel.parent.mkdir(exist_ok=True)
            write_mini_profile(panel.with_name("panel.json"))
        if display == "st7789" and not panel.with_name("panel.json").exists():
            raise RuntimeError("Install the panel wiring profile first. See the Screen chapter.")
        if display != "none":
            panel.parent.mkdir(exist_ok=True)
            atomic_text(panel, "DISPLAY_BACKEND=" + display + "\n", 0o644)
    selected = ["qft8-radio-audio"]
    if profile.exists():
        run("apt-get", "install", "--no-remove", "-y", "python3-smbus")
        selected.append("qft8-power")
    if panel.exists() or (UNITS / "qft8-display.service").exists():
        backend = panel.read_text().strip() if panel.exists() else ""
        run("apt-get", "install", "--no-remove", "-y",
            *display_packages(backend.removeprefix("DISPLAY_BACKEND=")))
        selected.append("qft8-display")
        if panel.exists() and "DISPLAY_BACKEND=hdmi" in panel.read_text():
            run("apt-get", "install", "--no-remove", "-y", "libsdl2-2.0-0", "libdrm2",
                "libgbm1", "libegl1", "libegl-mesa0", "libgl1-mesa-dri")
            run("/usr/bin/python3", "-c", "import pygame, PIL, ctypes; ctypes.CDLL('libdrm.so.2'); ctypes.CDLL('libgbm.so.1')")
            log_event("HDMI · SDL KMSDRM selected · monitor check required")
        if panel.exists() and "DISPLAY_BACKEND=epd-v4" in panel.read_text():
            run("usermod", "-aG", "spi,gpio", "qft8-appliance")
        if panel.exists() and "st7789" in panel.read_text():
            run("usermod", "-aG", "spi,gpio", "qft8-appliance")
            configure_buttons(panel, answers.get("buttons", False))
    files = [name + ".service" for name in selected] + ["qft8-appliance.service.d/preferences.conf"]
    files.extend(name + ".service.d/management.conf" for name in selected if name != "qft8-radio-audio")
    for name in files:
        path = UNITS / name
        if name == "qft8-display.service.d/management.conf" and path.exists():
            check_unit_path = path.resolve()
            if check_unit_path != path:
                raise RuntimeError("Unsafe display configuration path.")
            if hashlib.sha256(path.read_bytes()).hexdigest() == "9ce8375b398f49fb91235db06b697f1c29c286f9591f4b8fe0e7febc661cf238":
                atomic_text(path, (ROOT / "systemd" / name).read_text(), 0o644)
        if not path.exists():
            path.parent.mkdir(exist_ok=True)
            atomic_text(path, (ROOT / "systemd" / name).read_text(), 0o644)
    return selected


def obtain_upstream():
    current = UPSTREAM / "current"
    if current.is_symlink():
        dest = current.resolve()
        if dest.parent != UPSTREAM / "versions":
            raise RuntimeError("Unknown upstream installation.")
        bridge_identity(dest.name)
        if not (dest / "qFT8").is_file():
            raise RuntimeError("Existing upstream launcher is missing.")
        prepare_upstream_permissions(dest)
        return
    release = latest_bridge()
    switch(current, stage_upstream(release["version"], release["sha256"], release["variant"]))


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


def ensure_bridge_runtime(index_ready=False):
    """Install only the reviewed headless runtime, before touching running links."""
    if not BRIDGE_JAVA.is_file():
        if not index_ready:
            run("apt-get", "update", "--error-on=any")
        run("apt-get", "install", "--no-remove", "-y", BRIDGE_PACKAGE)
    if not BRIDGE_JAVA.is_file():
        raise RuntimeError("OpenJDK 21 headless runtime unavailable.")


def stage_upstream(version, checksum, variant="bridge", *, index_ready=False):
    if not re.fullmatch(r"\d+\.\d+(?:\.\d+)?", version) or not re.fullmatch(r"[a-f0-9]{64}", checksum):
        raise ValueError("Invalid upstream release.")
    if variant == "full":
        return stage_full_upstream(version, checksum)
    if variant != "bridge":
        raise ValueError("Unknown upstream distribution.")
    package = f"qFT8-v{version}-bridge.jar"
    url = f"https://github.com/lquesada/qFT8/releases/download/v{version}/{package}"
    versions = UPSTREAM / "versions"
    versions.mkdir(parents=True, exist_ok=True)
    dest = versions / (version + "-bridge")
    receipt = versions / ("." + dest.name + "-" + checksum + ".tree")
    if versions.resolve() != versions or dest.is_symlink() or receipt.is_symlink():
        raise RuntimeError("Unexpected upstream link.")
    if not dest.exists() or not receipt.is_file():
        with tempfile.TemporaryDirectory(dir=versions) as folder:
            root = Path(folder) / "package"
            root.mkdir()
            jar = root / "bridge.jar"
            print(f"Downloading official qFT8 {version} dedicated bridge.", flush=True)
            with urllib.request.urlopen(url, timeout=60) as response, jar.open("xb") as stream:
                total = 0
                while chunk := response.read(65536):
                    total += len(chunk)
                    if total > 32 * 1024**2:
                        raise RuntimeError("Upstream JAR exceeds staging limit.")
                    stream.write(chunk)
            with jar.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != checksum:
                    raise RuntimeError("Upstream JAR SHA-256 does not match.")
            launcher = root / "qFT8"
            launcher.write_text(BRIDGE_LAUNCHER)
            launcher.chmod(0o750)
            expected = upstream_digest(root)
            if not dest.exists():
                os.rename(root, dest)
                sync_dir(versions)
            # Establish receipts from verified bytes, not from an existing cache.
            atomic_text(receipt, expected)
    if upstream_digest(dest) != receipt.read_text():
        raise RuntimeError("Installed dedicated bridge differs from verified package.")
    if (dest / "bridge.jar").is_symlink() or (dest / "qFT8").is_symlink():
        raise RuntimeError("Unexpected dedicated bridge link.")
    with (dest / "bridge.jar").open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != checksum:
            raise RuntimeError("Cached bridge JAR SHA-256 does not match.")
    if (dest / "qFT8").read_text() != BRIDGE_LAUNCHER:
        raise RuntimeError("Dedicated bridge launcher differs from expected launcher.")
    ensure_bridge_runtime(index_ready=index_ready)
    prepare_upstream_permissions(dest)
    # This option exits without starting a server or touching the radio.
    reported = subprocess.check_output(["runuser", "-u", "qft8-bridge", "--",
                                        str(dest / "qFT8"), "--version"],
                                       text=True, timeout=20).strip()
    if reported != "qFT8 bridge " + version:
        raise RuntimeError("Dedicated bridge reports an unexpected version.")
    return dest


def stage_full_upstream(version, checksum):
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


def api_module():
    if __package__:
        from src.qft8_appliance import info
    elif (ROOT / "src/qft8_appliance").is_dir():
        sys.path.insert(0, str(ROOT / "src"))
        from qft8_appliance import info
    else:
        import info
    return info


def bridge_listener(port=None):
    port = port or api_module().endpoint()["port"]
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


def verify_bridge_runtime():
    """Confirm the dedicated process actually serves the expected API and version."""
    version, variant = active_bridge()
    if variant != "bridge":
        return True
    if not bridge_listener(api_module().endpoint()["info_port"]):
        return False
    doc = api_module().fetch("/status")
    if not isinstance(doc, dict) or not isinstance(doc.get("bridge"), dict):
        return False
    return (type(doc.get("api_version")) is int and doc["api_version"] == 1
            and doc.get("app") == "qFT8" and doc.get("served_by") == "bridge"
            and doc.get("app_version") == version and doc["bridge"].get("role") == "server"
            and doc["bridge"].get("port") == api_module().endpoint()["port"] and doc["bridge"].get("listening") is True
            and type(doc.get("time_utc")) is int
            and abs(time.time()*1000-doc["time_utc"]) <= 15000)


def verify():
    for _ in range(30):
        try:
            if console_ready() and bridge_listener() and verify_bridge_runtime() and all(output("systemctl", "is-active", s) == "active"
                               for s in SERVICES):
                time.sleep(3)
                if console_ready() and bridge_listener() and verify_bridge_runtime() and all(output("systemctl", "is-active", s) == "active"
                       for s in SERVICES):
                    return
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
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


def bounded_local_json(path, limit=8192):
    """Read an advisory local record without following links or blocking on a FIFO."""
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    parent = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fd = os.open(path.name, flags, dir_fd=parent)
        with os.fdopen(fd, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise ValueError("Invalid local record")
            data = stream.read(limit + 1)
        if len(data) > limit:
            raise ValueError("Local record too large")
        return json.loads(data)
    finally:
        os.close(parent)


DISPLAY_REPORT = Path("/run/qft8-display/hardware.json")
OPTIONAL_SERVICES = ("qft8-radio-audio", "qft8-power", "qft8-display")


def optional_service_report(service, *, since=None, now=None):
    """Do not confuse an active process with operational accessory hardware."""
    if service not in OPTIONAL_SERVICES:
        raise ValueError("Unknown optional service")
    try:
        state = subprocess.check_output(
            ["systemctl", "show", "-p", "ActiveState", "--value", service + ".service"],
            text=True, timeout=5).strip()
    except (OSError, subprocess.SubprocessError):
        return "service state unavailable", False
    if state != "active":
        return (state if state in ("activating", "inactive", "failed", "deactivating")
                else "service state unavailable"), False
    if service != "qft8-display":
        return "service active; check actual readings in the console", True
    try:
        report = bounded_local_json(DISPLAY_REPORT)
        stamp = report["monotonic"]
        age = (time.monotonic() if now is None else now) - stamp
        if (type(stamp) not in (int, float) or not 0 <= age <= 12
                or (since is not None and stamp < since)):
            raise ValueError("Stale display report")
        result = report["state"]
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        return "service active; awaiting fresh display report", True
    if result in ("fault", "fallback"):
        return "service active; display reports " + result + "; check hardware", False
    if result in ("waiting", "paused", "testing", "active"):
        return "service active; display reports " + result + "; inspect the output", True
    return "service active; display state unavailable", True


def report_optional_services(services, *, start=False):
    """Keep core service verification separate; inspect every selected accessory."""
    failures = []
    for service in services:
        if service not in OPTIONAL_SERVICES:
            raise ValueError("Unknown optional service")
        since = None
        try:
            if start:
                run("systemctl", "enable", service + ".service")
                since = time.monotonic()
                run("systemctl", "restart", service + ".service")
            message, healthy = optional_service_report(service, since=since)
        except (OSError, subprocess.SubprocessError):
            message, healthy = "could not start; check service logs", False
        line = service + " · " + message
        print(line, flush=True)
        log_event(line)
        if not healthy:
            failures.append(service)
    return failures


def recover_pending():
    pending = STATE / "pending.json"
    if not pending.exists():
        return
    record = json.loads(pending.read_text())
    if not isinstance(record, dict) or "previous" not in record:
        raise RuntimeError("Invalid recovery record.")
    old = record["previous"]
    check_link(APP / "current")
    if "bridge_previous" in record or record.get("fresh_bridge") is True:
        check_link(UPSTREAM / "current")
    previous = None
    if old is not None or record.get("bridge_previous") is not None:
        if __package__:
            from .recover_install import validate, restore_services
        else:
            from recover_install import validate, restore_services
        previous = validate(old, APP / "releases", "REVISION") if old is not None else None
        bridge = None
        if "bridge_previous" in record:
            bridge = validate(record["bridge_previous"], UPSTREAM / "versions", "qFT8")
        restore_services(record)
        if bridge:
            switch(UPSTREAM / "current", bridge)
    if previous is not None:
        switch(APP / "current", previous)
        run("systemctl", "restart", *SERVICES)
        try:
            verify()
            verify_revision((previous / "REVISION").read_text().strip())
        except (RuntimeError, OSError, ValueError, subprocess.SubprocessError) as exc:
            raise RuntimeError("Previous software selected but verification failed. "
                               "Retaining rollback record. Check services via SSH.") from exc
    else:
        run("systemctl", "disable", "--now", *SERVICES)
        (APP / "current").unlink(missing_ok=True)
        sync_dir(APP)
        # Only a journal from a known fresh installation owns both links.
        if record.get("fresh_bridge") is True and "bridge_previous" not in record:
            (UPSTREAM / "current").unlink(missing_ok=True)
            sync_dir(UPSTREAM)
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
    from qft8_appliance.bridge_transport import endpoint, sockets, classify
    if state.returncode == 3 and state.stdout.strip() == "inactive" and not output(*sockets()):
        return
    version, _ = active_bridge()
    if bridge_version_key(version) >= (3, 47):
        if not bridge_listener(api_module().endpoint()["info_port"]):
            raise RuntimeError("qFT8 information listener unavailable. Check the bridge service.")
        reading = info.snapshot(maintenance=True)
        if (reading or {}).get("maintenance_idle") is not True:
            raise RuntimeError(info.maintenance_reason(reading))
    if not bridge_listener() or not classify(output(*sockets()))["idle"]:
        raise RuntimeError("Disconnect clients and check bridge ownership.")


def check_unit(target, source):
    if target.is_symlink() or target.parent.resolve() != target.parent:
        raise RuntimeError("Unsafe service path: " + target.name)
    if not target.exists():
        return
    existing = target.read_bytes()
    if existing == source.read_bytes():
        return
    # A legacy unit used SIGINT without the Java exit status mapping. Match exact bytes.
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


def activate_links(bridge_target, target):
    """Validate actual ExecStart paths inside the pending rollback transaction."""
    check_link(APP / "current")
    switch(UPSTREAM / "current", bridge_target)
    switch(APP / "current", target)
    progress(7, "Validating installed services")
    run("systemd-analyze", "verify", *(str(UNITS / s) for s in (*SERVICES, *RECOVERY_UNITS, BOOT_RECOVERY)))


def install(full_bridge=False):
    sys.path.insert(0, str(ROOT / "src"))
    preflight()
    os.umask(0o022)
    if not os.isatty(0):
        raise RuntimeError("Run interactively via SSH; operator confirmation is required.")
    for path in (APP, UPSTREAM, ETC, STATE):
        path.mkdir(parents=True, exist_ok=True)
    ETC.chmod(0o700)
    STATE.chmod(0o700)
    with (STATE / "install.lock").open("w") as lock:
        install_locked(lock, full_bridge)


def install_locked(lock, full_bridge=False):
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise RuntimeError(busy_reason()) from None
    print("This enables password, Wi-Fi, restart and shutdown controls on the trusted LAN.")
    print("This enables confirmed OS, qFT8 and appliance updates for anyone on the trusted LAN.")
    print("Physically inhibit RF, disable TX, disconnect operating clients and retain SSH access.")
    if input("Confirm station is idle (type yes): ").strip() != "yes":
        raise RuntimeError("No changes made to running services.")
    if (STATE / "bridge-pending.json").exists():
        raise RuntimeError("Interrupted qFT8 activation. Reboot with TX disabled to restore the prior version.")
    start_log()
    check_station()
    recover_pending()
    current = APP / "current"
    check_link(current)
    old = str(current.resolve()) if current.is_symlink() else None
    for service in (*SERVICES, *RECOVERY_UNITS, BOOT_RECOVERY,
                    "qft8-updates.socket", "qft8-updates@.service"):
        target = UNITS / service
        check_unit(target, ROOT / "systemd" / service)
    config = ETC / "bridge.env"
    first = not config.exists()
    release = latest_bridge(full=full_bridge)
    if (not first and "BRIDGE_OPTIONS=" in config.read_text()
            and (release["version"], release["variant"]) not in (("3.50", "bridge"), ("3.51", "bridge"))):
        raise RuntimeError("Reset extended options before changing bridge version.")
    if (not first and profile_requires_351(config.read_text())
            and (release["version"], release["variant"]) != ("3.51", "bridge")):
        raise RuntimeError("Clear SDR serial selection before changing bridge version.")
    print("Latest stable qFT8:", release["version"], release["variant"])
    if first:
        print("Upstream qFT8 licence: https://github.com/lquesada/qFT8/blob/v" + release["version"] + "/LICENSE")
        if input("Accept upstream terms for your use (type yes): ").strip() != "yes":
            raise RuntimeError("Upstream licence not accepted.")
        default = bridge_default(platform.node())
        name = input(f"Bridge name [{default}]: ").strip() or default
        if name.startswith("-") or not re.fullmatch(r"[A-Za-z0-9 ._-]{1,64}", name):
            raise RuntimeError("Use 1–64 simple characters without a leading hyphen.")
        volume = input("qFT8 TX audio level 1–100 (check your radio manual): ").strip()
        if not volume.isdecimal() or not 1 <= int(volume) <= 100:
            raise RuntimeError("Enter an explicit TX audio level from 1 to 100.")
    log_event("New configuration" if first else "Existing configuration")
    log_event("Revision " + output("git", "-c", "safe.directory=" + str(ROOT), "-C", str(ROOT), "rev-parse", "HEAD"))
    answers = collect_options(first)
    if answers.get("mini"):
        prepare_mini_spi()
    from qft8_appliance import network
    print("Choices recorded. Keep this session open. Progress follows installation stages.")
    progress(1, "Preparing appliance files")
    target = stage_release()
    check_station()
    progress(2, "Installing system packages")
    run("apt-get", "update", "--error-on=any")
    check_station()
    run("apt-get", "install", "--no-remove", "-y", *DEPS,
        *(FULL_DEPS if full_bridge else ()))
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
    progress(3, "Preparing audio and service accounts")
    uid = setup_audio()
    before = (UPSTREAM / "current").resolve() if (UPSTREAM / "current").is_symlink() else None
    if before:
        obtain_upstream()
    if before and bridge_version_key(bridge_identity(before.name)[0]) > bridge_version_key(release["version"]):
        raise RuntimeError("Installed qFT8 is newer than the latest stable release. Refusing downgrade.")
    progress(4, "Checking qFT8 " + release["version"])
    bridge_target = stage_upstream(release["version"], release["sha256"], release["variant"], index_ready=True)
    progress(5, "Configuring hardware")
    optional = options(first, answers)
    if first:
        atomic_text(config, 'BRIDGE_NAME="' + name + '"\nTX_VOLUME=' +
                    volume + "\nXDG_RUNTIME_DIR=/run/user/" + uid +
                    "\nPULSE_SERVER=unix:/run/user/" + uid + "/pulse/native\n")
    for service in (*SERVICES, *RECOVERY_UNITS, BOOT_RECOVERY):
        atomic_text(UNITS / service, (ROOT / "systemd" / service).read_text(), 0o644)
    boot_helper = LOCAL_LIB / "qft8-install-recovery.py"
    boot_helper.parent.mkdir(parents=True, exist_ok=True)
    atomic_text(boot_helper, (ROOT / "scripts/recover_install.py").read_text(), 0o644)
    run("systemctl", "daemon-reload")
    progress(6, "Preparing network recovery")
    recovery = LOCAL_LIB / "qft8-network-recovery.py"
    recovery.parent.mkdir(parents=True, exist_ok=True)
    atomic_text(recovery, (ROOT / "src/qft8_appliance/network.py").read_text(), 0o644)
    run("systemctl", "enable", "--now", "avahi-daemon.service")
    network.provision(answers["hotspot"])
    if (ETC / "recovery.json").exists():
        run("systemctl", "enable", "--now", "qft8-network.timer")
        run("systemctl", "is-active", "qft8-network.timer")
    run("systemctl", "start", BOOT_RECOVERY)
    pending = STATE / "pending.json"
    check_station()
    record = {"previous": old, "target": str(target)}
    if before:
        record["bridge_previous"] = str(before)
    elif not old:
        record["fresh_bridge"] = True
    atomic_text(pending, json.dumps(record))
    try:
        activate_links(bridge_target, target)
        progress(8, "Starting the bridge and console")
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
    progress(9, "Enabling maintenance and optional services")
    install_maintenance()
    failures = report_optional_services(optional, start=True)
    if failures:
        raise RuntimeError("Core software verified; optional services need attention: " +
                           ", ".join(failures) + ". Keep SSH access and check service logs.")
    progress(10, "Core installation complete · accessory checks follow")
    if "qft8-display" in optional and answers.get("display") == "epd-v4":
        print("V4 e-paper · Allow five seconds before the first write, plus panel time.")
        print("Check with cat /run/qft8-display/hardware.json · waiting is normal during startup.")
    print("Software services running; no reboot required.")
    print("Installation log: Station → Support or /var/log/qft8-install/summary.log")
    print("Console: http://" + platform.node() + ".local:8080/")
    for address in local_addresses():
        print("Local address: http://" + address + ":8080/")
    print("A service-owned TCP listener was observed; bridge protocol, CAT and audio require commissioning.")
    print("Existing home network profiles preserved.")
    if (ETC / "recovery.json").exists():
        info = json.loads((ETC / "recovery.json").read_text())
        print("Recovery hotspot:", info["ssid"], "at", info["address"])
        print("Change the hotspot password in Settings.")
    else:
        print("Automatic hotspot recovery unavailable; retain local or wired access.")


def local_addresses():
    """Show interface addresses locally only. Discovery must not fail installation."""
    import ipaddress
    try:
        raw = subprocess.check_output(
            ["ip", "-j", "-4", "address", "show", "up", "scope", "global"],
            text=True, timeout=3, stderr=subprocess.DEVNULL)
        addresses = (ipaddress.IPv4Address(item["local"]) for iface in json.loads(raw)
                     for item in iface["addr_info"])
        networks = [ipaddress.IPv4Network(n) for n in ("10.0.0.0/8",
                                                       "172.16.0.0/12", "192.168.0.0/16")]
        return sorted({str(a) for a in addresses if any(a in n for n in networks)})
    except (OSError, subprocess.SubprocessError, KeyError, ValueError, TypeError):
        return []


def failure_reason(exc):
    if isinstance(exc, subprocess.CalledProcessError):
        tool = Path(exc.cmd[0]).name
        hints = {
            "apt-get": "Check Internet access, package conflicts and sudo dpkg --audit before retrying.",
            "git": "Check that your checkout is clean with git status. Preserve any local edits.",
            "systemctl": "Retain SSH access and inspect systemctl --failed before retrying.",
            "systemd-analyze": "Inspect service definitions in the private log before retrying.",
        }
        return f"{tool} failed (exit {exc.returncode}). " + hints.get(tool, "Check the private log.")
    if isinstance(exc, (KeyboardInterrupt, EOFError)):
        return "Session interrupted. Keep TX disabled and check the installation before retrying."
    if isinstance(exc, urllib.error.URLError):
        return "Download failed. Check the Pi clock, Internet connection and GitHub availability."
    return str(exc)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Check OS and board only")
    mode.add_argument("--verify", action="store_true", help="Check services, listener and active revision")
    mode.add_argument("--full-bridge", action="store_true", help="Restore the full qFT8 distribution before returning to Main")
    args = parser.parse_args()
    try:
        if args.check:
            preflight()
        elif args.verify:
            preflight()
            verify()
            verify_revision()
            print("Core software services and service-owned listener verified. Radio commissioning is separate.")
            report_optional_services([name for name in OPTIONAL_SERVICES
                                      if (UNITS / (name + ".service")).exists()])
        else:
            install(full_bridge=args.full_bridge)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError,
            EOFError, KeyboardInterrupt, tarfile.TarError) as exc:
        if logging_enabled:
            try:
                log_event("Stopped · " + type(exc).__name__)
            except OSError:
                print("Could not update the installation log. Check free space.", file=sys.stderr)
            print("Stage: " + current_stage, file=sys.stderr)
            print("Installation details: /var/log/qft8-install/details.log", file=sys.stderr)
        raise SystemExit("Installation stopped: " + failure_reason(exc)) from None
