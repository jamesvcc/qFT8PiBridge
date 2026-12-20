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
#  Purpose:     Verify bridge-only and client-supplied status readings.
#
# =============================================================================

import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from qft8_appliance import display, info, status


def fixture():
    return dict(api_version=1, app="qFT8", app_version="3.47", served_by="bridge",
                station=dict(callsign="private"), bridge=dict(
                    role="server", port=13498, listening=True, encryption="on",
                    clients_connected=1, client_app_version="3.47", client_pushes_status=True),
                radio=dict(model="QRP Labs QMX", port_open=True, keyed=False,
                           frequency_hz=21074000, band="15m", radio_mode="USB-D", cat=dict(state="ok")),
                audio=dict(input=dict(open=True, sample_rate=48000, level_dbfs=-77.8,
                                      clipping=False, silent_s=0), output=dict(open=True)),
                clock=dict(offset_ms=2), activity=dict(mode="FT8", state="receiving",
                    tx_armed=False, decodes_last_slot=14, decodes_last_10min=14,
                    qso=dict(partner="private")))


class InfoTests(unittest.TestCase):
    def test_operator_order_checks_unshared_activity(self):
        doc = fixture()
        doc["bridge"]["client_pushes_status"] = False
        doc["faults"] = [dict(component="bridge", code="LINK_LOST", active=False)] * 10
        for arm, state, allowed in [(None, None, True), (False, "receiving", True),
                                    (True, None, False), (None, "transmitting", False),
                                    (0, "idle", False), (False, "unexpected", False)]:
            doc["activity"] = dict(tx_armed=arm, state=state)
            with patch.object(info, "fetch", side_effect=[doc, {"state":"ok"}]):
                result = info.snapshot()
                self.assertIs(result["operator_update"], allowed)
                self.assertFalse(result["maintenance_safe"])
                self.assertFalse(result["maintenance_idle"])
        doc["activity"] = dict(tx_armed=None, state=None)
        for keyed in (True, None, 0):
            doc["radio"]["keyed"] = keyed
            with patch.object(info, "fetch", side_effect=[doc, {"state":"ok"}]):
                self.assertFalse(info.snapshot()["operator_update"])

    def test_lost_link_requires_positive_recovery(self):
        doc = fixture()
        doc["bridge"]["clients_connected"] = 0
        doc["activity"] = {"tx_armed": None, "state": None}
        event = dict(component="bridge", code="LINK_LOST", active=True,
                     first_utc=123, message="private")
        doc["faults"] = [dict(component="audio", code="OTHER", active=False), event]
        for active, health, idle in [(True, "fault", False), (True, "ok", False),
                                     (False, "fault", False), (False, "ok", True)]:
            event["active"] = active
            with patch.object(info, "fetch", side_effect=[doc, {"state": health}]):
                data = info.snapshot()
            self.assertIs(data["maintenance_idle"], idle)
            self.assertNotIn("private", json.dumps(data))
            self.assertEqual(data["faults"][0]["active"], active)
            self.assertEqual(data["maintenance_reason"] is None, idle)
        self.assertIn("unavailable", info.maintenance_reason(None))

    def test_maintenance_checks_the_whole_fault_list(self):
        doc = fixture()
        doc["bridge"]["clients_connected"] = 0
        doc["activity"] = dict(tx_armed=None, state=None)
        event = dict(component="bridge", code="LINK_LOST", active=True, message="private")
        recovered = [dict(event, active=False, first_utc=i) for i in range(24)]
        for faults, idle in (([event, *recovered], False), (recovered, True),
                             ([event] + [{}] * 24, False), ([dict(event, active=0)], False),
                             ([dict(event, component=None)], False), (None, False),
                             ({"active": False}, False)):
            with self.subTest(faults=faults), patch.object(
                    info, "fetch", side_effect=[dict(doc, faults=faults), {"state": "ok"}]):
                data = info.snapshot()
                self.assertIs(data["maintenance_idle"], idle)
                self.assertLessEqual(len(data["faults"]), 16)
                self.assertNotIn("private", json.dumps(data))
                if isinstance(faults, list) and faults[0] is event:
                    self.assertIs(data["faults"][0]["active"], True)
                    self.assertIn("link lost", data["maintenance_reason"])

    def test_malformed_rows_block_work_without_hiding_valid_history(self):
        doc = fixture()
        doc["bridge"]["clients_connected"] = 0
        doc["activity"] = dict(tx_armed=None, state=None)
        recovered = dict(component="bridge", code="LINK_LOST", active=False)
        other = dict(component="audio", code="OTHER", active=False, message="private")
        for bad in (None, {}, 0, [], dict(other, code=42, active=True),
                    dict(other, code=" LINK_LOST"), dict(other, code=""),
                    dict(other, component=None), dict(other, active="false")):
            with self.subTest(row=bad), patch.object(
                    info, "fetch", side_effect=[dict(doc, faults=[bad, recovered]), {"state": "ok"}]):
                data = info.snapshot()
                self.assertFalse(data["maintenance_idle"])
                self.assertEqual(data["faults"], [dict(code="LINK_LOST", active=False)])
                self.assertNotIn("private", json.dumps(data))
        for body in (doc, dict(doc, faults=[]), dict(doc, faults=[other])):
            with patch.object(info, "fetch", side_effect=[body, {"state": "ok"}]):
                data = info.snapshot()
                self.assertTrue(data["maintenance_idle"])
                self.assertEqual(data["faults"], [])

    def test_interruptible_is_distinct_from_commissioning_idle(self):
        for field, name, value, allowed in [
                ("activity", "state", "receiving", True), ("activity", "state", "idle", True),
                ("activity", "state", "decoding", True), ("activity", "state", "transmitting", False),
                ("activity", "state", None, False), ("activity", "tx_armed", True, False),
                ("activity", "tx_armed", None, False), ("activity", "tx_armed", 0, False),
                ("radio", "keyed", True, False), ("radio", "keyed", None, False),
                ("bridge", "client_pushes_status", False, False),
                ("bridge", "clients_connected", 2, False)]:
            doc = fixture()
            doc[field][name] = value
            with self.subTest(name=name, value=value), patch.object(
                    info, "fetch", side_effect=[doc, {"state": "ok"}]):
                result = info.snapshot()
                self.assertIs(result["maintenance_safe"], allowed)
                self.assertFalse(result["maintenance_idle"])
        for health in ("degraded", "fault", None):
            with patch.object(info, "fetch", side_effect=[fixture(), {"state": health}]):
                self.assertFalse(info.snapshot()["maintenance_safe"])

    def test_full_and_bridge_only(self):
        doc = fixture()
        with patch.object(info, "fetch", side_effect=[doc, {"state":"ok"}]):
            live = info.snapshot()
        self.assertEqual(live["health"], "ok")
        self.assertEqual(live["slot_decodes"], 14)
        self.assertEqual(live["offset_ms"], 2)
        self.assertFalse(live["tx_armed"])
        self.assertNotIn("private", json.dumps(live))
        sample = dict(availability="current", information_server=status.reading(live, "fixture"))
        self.assertIn("21.074", display.page_rows(sample, "radio")[0])
        doc["bridge"].update(client_app_version=None, client_pushes_status=False)
        limited = info.select(doc)
        self.assertTrue(limited["input_open"] and limited["output_open"] and limited["serial_open"])
        self.assertFalse(limited["sharing"])
        self.assertNotIn("frequency_hz", limited)
        sample["information_server"]["value"] = limited
        self.assertEqual(display.page_rows(sample, "radio")[2], "Bridge only")
        doc["bridge"].update(clients_connected=0, client_pushes_status=True)
        self.assertIsNone(info.select(doc)["sharing"])

    def test_bad_or_absent_data(self):
        for wrong in [dict(served_by="app"), dict(api_version=2), dict(api_version=True),
                      dict(bridge=None), dict(app="other")]:
            self.assertIsNone(info.select({**fixture(), **wrong}))
        doc = fixture()
        doc["audio"]["input"].update(open="true", level_dbfs=float("nan"))
        self.assertIsNone(info.select(doc)["level_dbfs"])
        self.assertIsNone(info.select(doc)["input_open"])
        with patch.object(info, "fetch", return_value=None):
            self.assertIsNone(info.snapshot())

    def test_local_get_only(self):
        with patch.object(info.http.client, "HTTPConnection") as http, patch.object(info.time, "time", return_value=100):
            connection = http.return_value
            response = connection.getresponse.return_value
            response.status = 200
            response.read.return_value = b'{"time_utc":100000}'
            self.assertEqual(info.fetch("/status"), {"time_utc":100000})
            http.assert_called_once_with("127.0.0.1", 13502, timeout=.6)
            connection.request.assert_called_once_with("GET", "/status", headers={"Connection":"close"})
            for data in (b'{"time_utc":79000}', b'{"time_utc":140000}', b"[]", b"bad",
                         b'{"time_utc":100000}' + b" "*info.LIMIT):
                response.read.return_value = data
                self.assertIsNone(info.fetch("/status"))
            response.status = 302
            self.assertIsNone(info.fetch("/status"))
            connection.request.side_effect = TimeoutError()
            self.assertIsNone(info.fetch("/health"))

    def test_explicit_throttle_detection(self):
        with patch.object(info.http.client, "HTTPConnection") as http:
            connection = http.return_value
            connection.getresponse.return_value.status = 429
            self.assertIsNone(info.fetch("/health"))
            with self.assertRaises(info.RateLimited):
                info.fetch("/health", report_throttle=True)
            connection.getresponse.return_value.status = 503
            self.assertIsNone(info.fetch("/health", report_throttle=True))

    def test_maintenance_retries_complete_fresh_snapshot_after_429(self):
        idle = fixture()
        idle["bridge"]["clients_connected"] = 0
        idle["activity"] = dict(tx_armed=None, state=None)
        # Sixth rapid GET can be /health: discard that partial snapshot.
        for first in ([info.RateLimited()], [idle, info.RateLimited()]):
            with self.subTest(first=first), patch.object(info, "fetch",
                    side_effect=[*first, idle, {"state": "ok"}]) as fetch, \
                    patch.object(info.time, "sleep") as sleep:
                self.assertTrue(info.snapshot(maintenance=True)["maintenance_idle"])
                self.assertEqual([call.args[0] for call in fetch.call_args_list[-2:]],
                                 ["/status", "/health"])
                sleep.assert_called_once_with(info.THROTTLE_WAIT)

    def test_throttle_never_accepts_cached_or_unsafe_evidence(self):
        idle = fixture()
        idle["bridge"]["clients_connected"] = 0
        idle["activity"] = dict(tx_armed=None, state=None)
        active = fixture()
        # No backoff through observed clients, keyed TX, active fault,
        # or malformed upstream status; even a later good response is irrelevant.
        for unsafe in (active, {**idle, "radio": {"keyed": True}},
                       {**idle, "faults": [{"component": "bridge", "code": "LINK_LOST", "active": True}]},
                       {**idle, "activity": {}}):
            with self.subTest(unsafe=unsafe), patch.object(info, "fetch",
                    side_effect=[unsafe, info.RateLimited(), idle, {"state": "ok"}]) as fetch, \
                    patch.object(info.time, "sleep") as sleep:
                self.assertFalse(info.snapshot(maintenance=True)["maintenance_idle"])
                self.assertEqual(fetch.call_count, 2)
                sleep.assert_not_called()
        # A client appearing during the wait must prevent approval.
        with patch.object(info, "fetch", side_effect=[idle, info.RateLimited(), active, {"state": "ok"}]), \
                patch.object(info.time, "sleep"):
            self.assertFalse(info.snapshot(maintenance=True)["maintenance_idle"])
        with patch.object(info, "fetch", side_effect=[info.RateLimited()] * info.THROTTLE_ATTEMPTS), \
                patch.object(info.time, "sleep") as sleep:
            result = info.snapshot(maintenance=True)
            self.assertFalse(result["maintenance_idle"])
            self.assertIn("throttled", info.maintenance_reason(result))
            self.assertEqual(sleep.call_count, info.THROTTLE_ATTEMPTS - 1)
        for report in (None, {"state": "fault"}, {"state": "degraded"}):
            with patch.object(info, "fetch", side_effect=[idle, report]), \
                    patch.object(info.time, "sleep") as sleep:
                self.assertFalse(info.snapshot(maintenance=True)["maintenance_idle"])
                sleep.assert_not_called()

    def test_independent_of_tcp_checks(self):
        with patch.object(status, "command", return_value="active"), \
                patch.object(status, "observe", return_value=dict(listener=True, peers=[], connections=0, idle=True)), \
                patch.object(info, "snapshot", return_value=info.select(fixture())):
            sample = status.collect()
        self.assertEqual(sample["radio"]["frequency"]["value"], 21074000)
        self.assertEqual(sample["audio"]["level"]["value"], -77.8)
        self.assertEqual(sample["bridge"]["client"]["value"], 1)
        self.assertTrue(sample["bridge"]["tcp_idle"]["value"])
