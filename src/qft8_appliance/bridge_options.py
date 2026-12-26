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
#  Purpose:     Validate and launch the dedicated bridge profile.
#
# =============================================================================


"""Shared, shell-free bridge arguments. Installed separately for boot recovery."""
import ipaddress
import json
import os
from pathlib import Path
import re
import sys

RECEIVERS = ("rtl-net kiwi hpsdr1 airspy-net remote-host hpsdr2 tci-iq netsdr flex-rx "
             "rtp-iq web-audio web-wide app-server rtl-usb airspyhf-usb airspy-usb "
             "hackrf-usb hydrasdr-usb r8600-usb sdrplay pluto soundcard-iq").split()
DEFAULTS = dict(port=13498, bind="", discovery=True, encryption=True, outside=False,
                max_tx=600, serial=[], only=[], mode="radio", receiver="rtl-usb", host="",
                sdr_port="", gain="", ppm="", rate="", hf_direct=False, centre="",
                swap=False, input="", dial="", bias_tee=False, sdr_serial="", info_port=13502,
                access="device", https=False)
ACTIONS = {"help": ["--help"], "version": ["--version"], "receivers": ["--sdr", "help"],
           "devices": ["--list-devices"]}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def validate(data):
    check(isinstance(data, dict) and data.keys() <= DEFAULTS.keys(), "Unknown bridge setting.")
    cfg = {**DEFAULTS, **data}
    for name, value in cfg.items():
        check(type(value) is type(DEFAULTS[name]), "Invalid setting type for " + name)
    for key in ("port", "info_port"):
        check(1024 <= cfg[key] <= 65535 and cfg[key] not in (8080, 13499),
              "Choose unprivileged ports other than 8080 and 13499.")
    check(cfg["port"] != cfg["info_port"], "Choose separate bridge and information ports.")
    check(1 <= cfg["max_tx"] <= 86400, "Use 1–86400 seconds for the TX limit.")
    check(cfg["access"] in ("device", "local", "anywhere"), "Invalid API scope.")
    check(cfg["mode"] in ("radio", "sdr") and cfg["receiver"] in RECEIVERS, "Choose a receiver.")
    if cfg["bind"] not in ("", "localhost"):
        check(re.fullmatch(r"[a-fA-F0-9.:]+", cfg["bind"]), "Use a local IP or localhost.")
        try:
            ipaddress.ip_address(cfg["bind"])
        except ValueError:
            raise ValueError("Invalid bind address.") from None
    for key in ("only", "serial"):
        rows = cfg[key]
        check(len(rows) <= 32 and all(isinstance(x, str) for x in rows)
              and len(set(rows)) == len(rows), "Use up to 32 distinct entries per list.")
        for item in rows:
            rule = (r"/dev/(?:tty(?:USB|ACM|AMA|S)[0-9]+|serial[0-9]+|serial/by-(?:id|path)/[a-zA-Z0-9_:+.-]+)"
                    if key == "serial" else r"[A-Za-z0-9_./][A-Za-z0-9_./: ()+&-]{0,159}")
            check(re.fullmatch(rule, item) and item == item.strip() and ".." not in item,
                  "Check serial paths and device filters.")
    check(re.fullmatch(r"(?:[a-zA-Z0-9][a-zA-Z0-9.-]{0,252})?", cfg["host"]), "Use a host name or IPv4 address.")
    port = cfg["sdr_port"]
    check(not port or (cfg["host"] and re.fullmatch("[0-9]{1,5}", port)
                       and 1 <= int(port) <= 65535), "A receiver port needs a host and port 1–65535.")
    for key in ("gain", "ppm", "rate", "centre", "dial"):
        val = cfg[key]
        if not val or (key == "gain" and val == "auto"):
            continue
        rule = r"-?[0-9]{1,10}(?:[.][0-9]{1,6})?" if key in ("gain", "ppm") else r"[0-9]{1,12}"
        check(re.fullmatch(rule, val), "Check numeric SDR field " + key)
    check(re.fullmatch(r"[a-zA-Z0-9 ._:/()+&-]{0,128}", cfg["input"]), "Invalid receiver input.")
    check(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", cfg["sdr_serial"]) or not cfg["sdr_serial"],
          "Use a receiver serial number of up to 64 letters, digits, dots, underscores or hyphens.")
    check(not cfg["sdr_serial"] or cfg["receiver"] in ("rtl-usb", "airspy-usb", "airspyhf-usb"),
          "Serial selection is available for RTL or Airspy USB receivers only.")
    return cfg


def spec(c):
    value = c["receiver"]
    for field in ("host", "sdr_port"):
        if c[field]:
            value += ":" + c[field]
    for field in ("gain", "ppm", "rate", "hf_direct", "centre", "swap", "input", "dial", "bias_tee"):
        if c[field]:
            value += "," + field.replace("_", "-")
            if type(c[field]) is str:
                value += "=" + c[field]
    if c["sdr_serial"]:
        value += ",serial=" + c["sdr_serial"]
    return value


def arguments(options, name, volume):
    c = validate(options)
    args = ["--name", name, "--tx-volume", str(volume)]
    if c["port"] != 13498:
        args.extend(["--port", str(c["port"])])
    if c["bind"]:
        args.extend(["--bind", c["bind"]])
    if not c["discovery"]:
        args.append("--no-discovery")
    if not c["encryption"]:
        args.append("--no-encryption")
    if c["outside"]:
        args.append("--allow-outside-lan")
    if c["max_tx"] != 600:
        args.extend(["--max-tx-seconds", str(c["max_tx"])])
    if c["mode"] == "sdr":
        args.extend(["--sdr", spec(c)])
    else:
        for key, flag in (("serial", "--serial-port"), ("only", "--only")):
            for item in c[key]:
                args.extend([flag, item])
    args.extend(["--info-port", str(c["info_port"]), "--info-access", c["access"]])
    if c["https"]:
        args.append("--info-https")
    return args


def pin(c):
    """Pin the certificate from the service-owned listener at startup."""
    if not c["https"]:
        return
    import ssl
    import subprocess
    import time
    port = c["info_port"]
    pid = int(os.environ["MAINPID"])

    def owned():
        lines = subprocess.check_output(
            ["/usr/bin/ss", "-H", "-ltnp", "sport = :" + str(port)],
            timeout=3, text=True).splitlines()
        return lines and all(f"pid={pid}," in line for line in lines)

    for _ in range(45):
        if owned():
            try:
                pem = ssl.get_server_certificate(("127.0.0.1", port), timeout=2)
                check(owned(), "Information listener changed.")
                publish(c, pem)
                return
            except OSError:
                pass
        time.sleep(1)
    raise RuntimeError("No bridge certificate.")


def publish(c, certificate=""):
    """Root pre-start. Only the collector group can read the loopback credential."""
    import grp
    import tempfile
    endpoint = {k: c[k] for k in ("port", "info_port", "https", "mode", "receiver")}
    endpoint["certificate"] = certificate
    endpoint["key"] = os.environ.get("QFT8_INFO_KEY", "")
    check(c["access"] != "anywhere" or len(endpoint["key"]) >= 8, "Missing information key.")
    with tempfile.NamedTemporaryFile(dir="/run", delete=False) as stream:
        try:
            stream.write(json.dumps(endpoint).encode())
            stream.flush()
            os.fchown(stream.fileno(), 0, grp.getgrnam("qft8-appliance").gr_gid)
            os.fchmod(stream.fileno(), 0o640)
            os.replace(stream.name, "/run/qft8-bridge-api.json")
        finally:
            Path(stream.name).unlink(missing_ok=True)


if __name__ == "__main__":
    profile = validate(json.loads(os.environ.pop("BRIDGE_OPTIONS", "{}")))
    if profile["sdr_serial"] and Path("/opt/qft8/current").resolve().name != "3.51-bridge":
        raise SystemExit("Receiver serial selection requires reviewed dedicated bridge 3.51.")
    if sys.argv[1:] == ["publish"]:
        publish(profile)
    elif sys.argv[1:] == ["pin"]:
        pin(profile)
    elif not sys.argv[1:]:
        executable = "/opt/qft8/current/qFT8"
        argv = arguments(profile, os.environ["BRIDGE_NAME"], os.environ["TX_VOLUME"])
        os.execv(executable, [executable, "--bridge", *argv])
    else:
        raise SystemExit(2)
