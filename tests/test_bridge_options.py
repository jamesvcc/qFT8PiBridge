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
#  Purpose:     Audit documented bridge capabilities and detect option drift.
#
# =============================================================================

"""Cross-check the dedicated bridge review table without running the radio."""

import json
import re
import sys
import unittest
import tempfile
from unittest.mock import patch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from qft8_appliance import bridge, bridge_settings, bridge_options as opts, bridge_transport, info


def inventory():
    source = ROOT / "docs/architecture/BRIDGE_OPTIONS.md"
    rows = re.findall(r"^\| `(--[a-z0-9-]+)[^`]*` \| ([a-z-]+) \|", source.read_text(), re.M)
    if not rows or len(rows) != len(dict(rows)):
        raise ValueError("Empty or duplicate option inventory.")
    return dict(rows)


def compare(help_text):
    observed = set(re.findall(r"(?<![\w-])--[a-zA-Z0-9][a-zA-Z0-9_-]*", help_text))
    if not observed:
        raise ValueError("No long options detected.")
    table = inventory()
    expected = {flag for flag, kind in table.items() if kind != "wrapper"}
    return {"target": "3.49–3.51 dedicated", "policy": table, "added": sorted(observed - expected),
            "absent_from_help": sorted(expected - observed)}


class CapabilityTests(unittest.TestCase):
    def test_profile_coverage(self):
        table = inventory()
        schema = bridge.PROFILE_SCHEMA
        self.assertEqual({arg for arg, kind in table.items() if kind == "editable"},
                         {schema[key]["option"] for key in ("name", "tx_volume")})
        self.assertEqual(table["--password"], "credential")
        self.assertEqual(table["--allow-outside-lan"], "confirmed")
        self.assertEqual(table["--from-anywhere"], "alias")
        self.assertEqual(schema["version"], 1)
        unit = (ROOT / "systemd/qft8-bridge.service").read_text()
        for key in ("name", "tx_volume"):
            self.assertIn(schema[key]["option"] + " ", unit)

    def test_supplied_350_inventory(self):
        flags = """--tx-volume --password --show-password --new-password --port --bind --name
        --no-discovery --no-encryption --allow-outside-lan --from-anywhere --local-only
        --max-tx-seconds --serial-port --only --sdr --info-port --info-access --info-key
        --info-https --list-devices --version --help"""
        observed = compare(flags)
        self.assertEqual(observed["added"], [])
        self.assertEqual(observed["absent_from_help"], [])
        self.assertEqual(len(flags.split()), 23)

    def test_radio_arguments(self):
        self.assertEqual(opts.arguments({}, "Field A", 35),
                         ["--name","Field A","--tx-volume","35","--info-port","13502","--info-access","device"])
        cfg = dict(port=14000, bind="localhost", max_tx=45, discovery=False,
                   outside=True, encryption=False, info_port=14001, access="local", https=True,
                   only=["USB Audio CODEC", "16d0:0afd"], serial=["/dev/ttyS0", "/dev/ttyAMA0"])
        self.assertEqual(opts.arguments(cfg, "A", 10), [
            "--name", "A", "--tx-volume", "10", "--port", "14000", "--bind", "localhost",
            "--no-discovery", "--no-encryption", "--allow-outside-lan", "--max-tx-seconds", "45",
            "--serial-port", "/dev/ttyS0", "--serial-port", "/dev/ttyAMA0",
            "--only", "USB Audio CODEC", "--only", "16d0:0afd", "--info-port", "14001",
            "--info-access", "local", "--info-https"])

    def test_sdr_catalogue_and_all_modifiers(self):
        receivers = """rtl-net kiwi hpsdr1 airspy-net remote-host hpsdr2 tci-iq netsdr flex-rx
            rtp-iq web-audio web-wide app-server rtl-usb airspyhf-usb airspy-usb hackrf-usb
            hydrasdr-usb r8600-usb sdrplay pluto soundcard-iq""".split()
        self.assertEqual(opts.RECEIVERS, receivers)
        for receiver in receivers:
            cfg = dict(mode="sdr", receiver=receiver, only=["QMX"], gain="auto", ppm="-2",
                       rate="48000", hf_direct=True, centre="14074", swap=True, input="USB CODEC",
                       dial="14074000", bias_tee=True, host="host.test", sdr_port="1234")
            args = opts.arguments(cfg, "N", 50)
            self.assertNotIn("--only", args)
            self.assertEqual(args[args.index("--sdr")+1], receiver +
                ":host.test:1234,gain=auto,ppm=-2,rate=48000,hf-direct,centre=14074,swap,input=USB CODEC,dial=14074000,bias-tee")

    def test_351_sdr_serial(self):
        cfg=dict(mode="sdr", receiver="rtl-usb", sdr_serial="FIXTURE01")
        args=opts.arguments(cfg, "N", 50)
        self.assertEqual(args[args.index("--sdr")+1], "rtl-usb,serial=FIXTURE01")
        for serial in ("--help", "x,swap", "a b", "x"*65):
            with self.assertRaises(ValueError):
                opts.validate({**cfg, "sdr_serial":serial})
        with self.assertRaises(ValueError):
            opts.validate({**cfg, "receiver":"rtl-net"})

    def test_validation(self):
        for data in [dict(port=8080), dict(bind="not-an-address"), dict(port=13502),
                     dict(info_port=True), dict(discovery=0), dict(max_tx=0), dict(only="a"),
                     dict(serial=["/dev/mem"]), dict(only=["--help"]), dict(only=["a","a"]),
                     dict(only=["USB\nPATH=/tmp"]), dict(host="x,bias-tee"), dict(receiver="help"),
                     dict(input="a,swap"), dict(sdr_port="1"), dict(gain="nan"), dict(rate="-2"),
                     dict(centre="1.2"), dict(args="--help"), dict(access="public")]:
            with self.subTest(data=data), self.assertRaises(ValueError):
                opts.validate(data)

    def test_profile_roundtrip(self):
        original = ('BRIDGE_NAME="Field"\nTX_VOLUME=100\nXDG_RUNTIME_DIR=/run/user/999\n'
                    'PULSE_SERVER=unix:/run/user/999/pulse/native\n')
        with tempfile.TemporaryDirectory() as folder, patch.object(bridge_settings, "available", return_value=True), \
                patch.object(bridge, "secure_path"), patch.multiple(bridge, STATE=Path(folder), ENV=Path(folder)/"bridge.env"):
            bridge.ENV.write_text(original)
            def cycle(old, new, env, backup, atomic):
                atomic(backup, old, 0o600)
                atomic(env, new, 0o600)
            def run(**request):
                return bridge_settings.profile(request, self.fail, apply_profile=cycle)
            read = run(action="read")
            change = dict(action="apply", name="Field", tx_volume=100, confirmed=True,
                          revision=read["revision"], options=dict(access="anywhere", https=True, only=["USB CODEC"]))
            with self.assertRaisesRegex(ValueError, "key"):
                run(**change)
            change.update(key="synthetic-test-key")
            with self.assertRaisesRegex(ValueError, "risks"):
                run(**change)
            saved = run(**change, risk=True)
            self.assertEqual(saved, run(action="read"))
            self.assertNotIn(change["key"], json.dumps(saved))
            self.assertTrue(saved["has_key"])
            self.assertEqual(saved["options"]["only"], ["USB CODEC"])
            self.assertIn("BRIDGE_OPTIONS='", bridge.ENV.read_text())
            with self.assertRaises(ValueError):
                run(**change, risk=True)
            restored = run(action="restore", revision=saved["revision"], confirmed=True)
            self.assertNotIn(change["key"], json.dumps(restored))
            self.assertEqual(bridge.ENV.read_text(), original)
            with self.assertRaises(ValueError):
                run(action="restore", revision=restored["revision"], confirmed=True)

    def test_endpoint_credentials_and_ports(self):
        api = dict(port=15000, info_port=15001, key="fake-key")
        with patch.object(info, "endpoint", return_value=api), patch.object(
                bridge_transport, "endpoint", return_value=api), patch.object(info.http.client, "HTTPConnection") as conn:
            self.assertEqual(bridge_transport.sockets()[-1], "sport = :15000")
            conn.return_value.getresponse.return_value.status = 403
            self.assertIsNone(info.fetch("/status"))
            conn.assert_called_once_with("127.0.0.1", 15001, timeout=.6)
            conn.return_value.request.assert_called_once_with("GET", "/status", headers={
                "Connection":"close", "Authorization":"Bearer fake-key"})
            api["https"] = True
            self.assertIsNone(info.fetch("/status"))
            self.assertEqual(conn.call_count, 1)

    def test_drift(self):
        sample = " ".join(key for key in inventory() if key != "--bridge")
        self.assertEqual(compare(sample)["added"], [])
        changed = compare(sample.replace("--name", "--renamed"))
        self.assertEqual(changed["added"], ["--renamed"])
        self.assertEqual(changed["absent_from_help"], ["--name"])
        with self.assertRaises(ValueError):
            compare("no flags")

    def test_profile_limits(self):
        old = ('BRIDGE_NAME="Field"\nTX_VOLUME=100\nXDG_RUNTIME_DIR=/run/user/999\n'
               'PULSE_SERVER=unix:/run/user/999/pulse/native\n')
        for name, level in (("a", 1), ("b" * 64, 100)):
            saved = bridge.proposed(old, name, level)
            self.assertEqual(bridge.parse_env(saved), {"name": name, "tx_volume": level})
        for name, level in (("a" * 65, 1), ("--show-password", 10), (" -x", 1),
                            ("Field", 0), ("Field", 101), ("Field", True), ("Field", 3.2)):
            with self.assertRaises(ValueError):
                bridge.proposed(old, name, level)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(2)
    try:
        with Path(sys.argv[1]).open(encoding="utf-8") as stream:
            sample = stream.read(65537)
        if len(sample) > 65536:
            raise ValueError("Oversized input.")
        result = compare(sample)
    except (OSError, ValueError):
        print("Cannot read a valid help capture.", file=sys.stderr)
        raise SystemExit(2)
    print(json.dumps(result, indent=2))
    raise SystemExit(int(bool(result["added"] or result["absent_from_help"])))
