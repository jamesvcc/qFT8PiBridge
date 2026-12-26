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
#  Purpose:     Check hardware report privacy and cache integrity.
#
# =============================================================================

import hashlib
import http.client
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import threading
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.qft8_appliance import qualification as q, server
from scripts import install


class HardwareTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def test_private_report_with_unrecognised_device(self):
        sysfs, dev, proc = [self.root/name for name in ("sys", "dev", "proc")]
        usb = sysfs/"bus/usb/devices/1-1"
        usb.mkdir(parents=True)
        dev.mkdir()
        (dev/"ttyACM0").touch()
        (proc/"device-tree").mkdir(parents=True)
        (proc/"device-tree/model").write_bytes(b"Raspberry Pi Zero 2 W Rev 1.0\0")
        secret = "never-include-this"
        for key,value in dict(idVendor="ABCD",idProduct="0123",serial=secret,product=secret).items():
            (usb/key).write_text(value)
        (sysfs/"class/tty/ttyACM0").mkdir(parents=True)
        (sysfs/"class/tty/ttyACM0/device").symlink_to(usb)
        hw = q.inventory(sysfs, dev, proc)
        self.assertEqual(hw["usb_ids"], ["abcd:0123"])
        self.assertEqual(hw["serial_usb_ids"], ["abcd:0123"])
        self.assertIn("Zero 2 W",hw["board"])
        status = dict(schema=1,identity=dict(callsign=secret),saved_networks=[secret],
                      network_trial=secret,qft8_version=secret,hardware=dict(hostname=secret),
                      information_server=dict(state="known",value=dict(clients=1,sharing=False,
                        serial_open=True,health=secret,client_version=secret,frequency_hz=21074000)),
                      power=dict(state="known",value=dict(bus_voltage_v=float("nan"))))
        with patch.object(q,"inventory",return_value=hw):
            data = q.report("missing", [status])
        with zipfile.ZipFile(io.BytesIO(q.archive(data))) as z:
            self.assertEqual(set(z.namelist()), {"Read-me.txt","hardware.json"})
            for name in z.namelist():
                self.assertNotIn(secret.encode(),z.read(name))
                self.assertNotIn(b"21074000",z.read(name))
            self.assertIn(b"Bridge-only",z.read("Read-me.txt"))
            self.assertIsNone(json.loads(z.read("hardware.json"))["samples"][0]["bus_voltage_v"])

    def test_stale_or_invalid_local_snapshot(self):
        source = self.root/"status"
        for stamp in (True, 2, 24, float("nan"), "old"):
            source.write_text(json.dumps(dict(monotonic=stamp,status=dict(schema=1))))
            with patch.object(q.time,"monotonic",return_value=20):
                self.assertEqual(q.current(source),{})
        self.assertEqual(q.current(self.root/"absent"),{})
        self.assertIsNone(q.sample(dict(information_server=dict(state="unavailable",value=dict(clients=0))))["clients"])

    def test_cli_does_not_overwrite_or_require_install(self):
        output = self.root/"test.zip"
        args = [sys.executable, "-I", str(Path(q.__file__)), "--output", str(output)]
        def run(*extra):
            return subprocess.run([*args,*extra], cwd=self.root, capture_output=True, timeout=10)
        self.assertNotEqual(run("--samples","121").returncode,0)
        self.assertNotEqual(run("--interval","0").returncode,0)
        self.assertFalse(output.exists())
        self.assertEqual(run().returncode,0)
        self.assertEqual(output.stat().st_mode & 0o777, 0o600)
        original = output.read_bytes()
        self.assertNotEqual(run().returncode,0)
        self.assertEqual(output.read_bytes(),original)

    def test_web_route_uses_no_worker(self):
        with server.LimitedServer(("127.0.0.1",0), server.Handler) as httpd, patch.object(
                server.browser_settings, "enabled", return_value=True), patch.object(server,"worker") as worker:
            thread = threading.Thread(target=httpd.serve_forever)
            thread.start()
            host = "127.0.0.1:" + str(httpd.server_port)
            try:
                for payload,origin,expected in [({"case":"audio"},host,200),({"case":"test"},host,400),
                        ({"case":"audio","notes":"private"},host,400),({"case":"cat"},"external.invalid",403)]:
                    client = http.client.HTTPConnection(host, timeout=5)
                    try:
                        client.request("POST","/api/hardware-check",json.dumps(payload),
                                       {"Content-Type":"application/json","Origin":"http://"+origin})
                        response = client.getresponse()
                        self.assertEqual(response.status,expected)
                        body = response.read()
                        if expected == 200:
                            self.assertIn("hardware.zip",response.getheader("Content-Disposition"))
                            with zipfile.ZipFile(io.BytesIO(body)) as archive:
                                self.assertEqual(json.loads(archive.read("hardware.json"))["case"],"audio")
                    finally:
                        client.close()
            finally:
                httpd.shutdown()
                thread.join()
            worker.assert_not_called()

    def test_recheck_extracted_tree_and_migrate_old_cache(self):
        raw = io.BytesIO()
        with tarfile.open(fileobj=raw,mode="w:gz") as tar:
            member = tarfile.TarInfo("app/qFT8")
            member.mode = 0o755
            member.size = 4
            tar.addfile(member,io.BytesIO(b"test"))
        blob = raw.getvalue()
        checksum = hashlib.sha256(blob).hexdigest()
        with patch.object(install,"UPSTREAM",self.root),patch.object(install,"prepare_upstream_permissions"), \
                patch.object(install.urllib.request,"urlopen",side_effect=lambda *a,**kw:io.BytesIO(blob)) as get:
            dest = install.stage_upstream("3.47",checksum,"full")
            install.stage_upstream("3.47",checksum,"full")
            self.assertEqual(get.call_count,1)
            next(dest.parent.glob(".*.tree")).unlink()
            install.stage_upstream("3.47",checksum,"full")
            self.assertEqual(get.call_count,2)
            (dest/"qFT8").write_bytes(b"changed")
            with self.assertRaisesRegex(RuntimeError,"verified package"):
                install.stage_upstream("3.47",checksum,"full")
            self.assertEqual((dest/"qFT8").read_bytes(),b"changed")
