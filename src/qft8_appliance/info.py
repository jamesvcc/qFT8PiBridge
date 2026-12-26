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
#  Purpose:     Read local qFT8 bridge telemetry without control access.
#
# =============================================================================

"""Local qFT8 API v1. Only the selected fields can reach the LAN console."""

from collections import deque
import http.client
import json
import math
import time

if __package__:
    from .bridge_transport import endpoint
else:
    from bridge_transport import endpoint

LIMIT = 65536
THROTTLE_WAIT = 1.1
THROTTLE_ATTEMPTS = 3


class RateLimited(Exception):
    """The upstream HTTP server explicitly refused a read with 429."""


def unique_fields(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Duplicate status field")
    return data


def fetch(path, *, report_throttle=False):
    api = endpoint()
    port = api["info_port"]
    headers = {"Connection": "close"}
    if api.get("key"):
        headers["Authorization"] = "Bearer " + api["key"]
    if api.get("https"):
        import ssl
        if not api.get("certificate"):
            return None
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.check_hostname = False
        context.load_verify_locations(cadata=api["certificate"])
        connection = http.client.HTTPSConnection("127.0.0.1", port, timeout=2, context=context)
    else:
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=.6)
    try:
        if api.get("https"):
            connection.connect()
            if connection.sock.getpeercert(binary_form=True) != ssl.PEM_cert_to_DER_cert(api["certificate"]):
                return None
        connection.request("GET", path, headers=headers)
        response = connection.getresponse()
        if response.status == 429 and report_throttle:
            raise RateLimited()
        if response.status != 200:
            return None
        data = response.read(LIMIT + 1)
        if len(data) > LIMIT:
            return None
        document = json.loads(data, object_pairs_hook=unique_fields)
        json.dumps(document, allow_nan=False)
        if not isinstance(document, dict):
            return None
        stamp = document.get("time_utc")
        if type(stamp) is int and abs(time.time()*1000 - stamp) <= 15000:
            return document
    except (OSError, http.client.HTTPException, ValueError, RecursionError, OverflowError):
        pass
    finally:
        connection.close()
    return None


def select(doc):
    if (not isinstance(doc, dict) or type(doc.get("api_version")) is not int
            or doc["api_version"] != 1 or doc.get("app") != "qFT8"
            or doc.get("served_by") != "bridge"):
        return None

    def field(path, kind=str):
        value = doc
        for part in path.split("."):
            if not isinstance(value, dict):
                return None
            value = value.get(part)
        if kind is float:
            if type(value) in (int, float) and -1e15 < value < 1e15 and math.isfinite(value):
                return value
        elif kind is str:
            if isinstance(value, str) and value.isprintable():
                return value[:96]
        elif type(value) is kind and (kind is bool or 0 <= value < 10**15):
            return value
        return None

    if field("bridge.role") != "server" or field("bridge.port", int) != endpoint()["port"]:
        return None
    clients = field("bridge.clients_connected", int)
    connected = clients == 1
    sharing = field("bridge.client_pushes_status", bool) if connected else None
    data = {
        "version": field("app_version"), "listening": field("bridge.listening", bool),
        "clients": clients, "encryption": field("bridge.encryption"),
        "client_version": field("bridge.client_app_version") if connected else None,
        "sharing": sharing, "serial_open": field("radio.port_open", bool),
        "serial_rx": field("radio.last_serial_rx_utc", int),
        "keyed": field("radio.keyed", bool),
        "audio_error": bool(field("audio.input.error") or field("audio.output.error")),
        "input_open": field("audio.input.open", bool),
        "output_open": field("audio.output.open", bool),
        "sample_rate": field("audio.input.sample_rate", int),
        "input_device": field("audio.input.device"), "output_device": field("audio.output.device"),
    }
    if sharing:
        for key, path, kind in (
            ("model", "radio.model", str), ("cat", "radio.cat.state", str),
            ("frequency_hz", "radio.frequency_hz", int), ("band", "radio.band", str),
            ("radio_mode", "radio.radio_mode", str), ("mode", "activity.mode", str),
            ("activity", "activity.state", str), ("tx_armed", "activity.tx_armed", bool),
            ("level_dbfs", "audio.input.level_dbfs", float), ("silent_s", "audio.input.silent_s", float),
            ("clock_synced", "clock.synced", bool), ("clipping", "audio.input.clipping", bool), ("offset_ms", "clock.offset_ms", float),
            ("last_decode", "activity.last_decode_utc", int),
            ("slot_decodes", "activity.decodes_last_slot", int),
            ("recent_decodes", "activity.decodes_last_10min", int),
        ):
            data[key] = field(path, kind)
        # The API timestamp describes the snapshot, not the radio sample.
        # Keep session evidence to prevent cross-radio/reconnect history.
        data["client_since"] = field("bridge.client_connected_since_utc", int)
        data["snapshot_utc"] = field("time_utc", int)
        radio = doc.get("radio")
        data["rf_samples"] = {}
        if isinstance(radio, dict):
            for key in ("power_w", "swr"):
                if key not in radio or radio[key] is None:
                    data["rf_samples"][key] = {"state": "unavailable"}
                else:
                    n = field("radio." + key, float)
                    data["rf_samples"][key] = (
                        {"state": "reported", "value": n}
                        if n is not None and n >= (1 if key == "swr" else 0)
                        else {"state": "invalid"})
    return data


def fault_history(doc):
    """Return bounded public history and whether the link evidence permits work."""
    rows = doc.get("faults", [])
    if not isinstance(rows, list):
        return [], False
    recent = deque(maxlen=16)
    last_active = None
    valid = True
    # Apply the display cap only after checking the entire size-limited reply.
    for row in rows:
        if (not isinstance(row, dict) or type(row.get("active")) is not bool
                or any(not isinstance(row.get(key), str) or not row[key].strip()
                       or not row[key].isprintable() or row[key] != row[key].strip()
                       for key in ("code", "component"))):
            valid = False
            continue
        if row["code"] != "LINK_LOST":
            continue
        if row["component"] != "bridge":
            valid = False
            continue
        event = {"code": "LINK_LOST", "active": row["active"]}
        for key in ("first_utc", "last_utc", "recovered_utc"):
            stamp = row.get(key)
            if type(stamp) is int and 0 <= stamp < 10**15:
                event[key] = stamp
        recent.append(event)
        if event["active"]:
            last_active = event
    if last_active is not None and not any(event["active"] for event in recent):
        # Keep the reason visible even if later recovered events filled the list.
        recent[0] = last_active
    return list(recent), valid and last_active is None


def maintenance_reason(data):
    if not data:
        return "qFT8 status unavailable"
    if data.get("keyed") is True or data.get("tx_armed") is True:
        return "Stop transmitting and disable TX"
    if data.get("clients"):
        return "Disconnect the qFT8 client"
    if any(row["active"] for row in data.get("faults", [])):
        if data.get("client_closed"):
            return "Client closed the connection. Reconnect and use Disconnect"
        return "Client link lost. Reconnect, then disconnect normally"
    if data.get("rate_limited") is True:
        return "qFT8 information requests throttled. Check again."
    if data.get("health") != "ok":
        return "qFT8 health " + (data.get("health") or "unavailable")
    if data.get("listening") is not True:
        return "Bridge listener unavailable"
    return "Cannot confirm idle station. Check activity and TX state"


def snapshot(*, maintenance=False):
    """Ordinary telemetry stays non-retrying; maintenance retries explicit 429 only."""
    if not maintenance:
        return _snapshot(fetch)
    for attempt in range(THROTTLE_ATTEMPTS):
        try:
            return _snapshot(lambda path: fetch(path, report_throttle=True))
        except RateLimited:
            if attempt + 1 < THROTTLE_ATTEMPTS:
                time.sleep(THROTTLE_WAIT)
    return {"maintenance_idle": False, "health": None, "rate_limited": True,
            "maintenance_reason": "qFT8 information requests throttled. Check again."}


def _snapshot(read):
    started = time.monotonic()
    doc = read("/status")
    data = select(doc)
    if data is not None:
        api = endpoint()
        if api.get("mode") == "sdr":
            data["sdr_receiver"] = api["receiver"]
        data["faults"], link_clear = fault_history(doc)
        activity = doc.get("activity")
        # Do not retry past a status observation that is unsafe or incomplete.
        status_idle = (
            link_clear
            and data["clients"] == 0 and data["listening"] is True
            and data["keyed"] is False
            and isinstance(activity, dict) and "tx_armed" in activity
            and (activity["tx_armed"] is None or activity["tx_armed"] is False)
            and "state" in activity and activity["state"] in (None, "idle")
        )
        # A single sharing client may be interrupted only after an explicit
        # confirmation. Never reuse this permission for TX commissioning.
        receiving = (
            link_clear and data["clients"] == 1 and data["listening"] is True
            and data["keyed"] is False and data["sharing"] is True
            and data.get("tx_armed") is False
            and data.get("activity") in ("idle", "receiving", "decoding")
        )
        try:
            report = read("/health") or {}
        except RateLimited:
            if status_idle:
                raise
            report = {}
        health = report.get("state")
        # Classify the exact observed upstream string without publishing free text.
        data["client_closed"] = (health == "fault" and report.get("reason") ==
                                 "the link to the client was lost: the client closed the connection")
        if time.monotonic() - started > 3:
            return None
        data["health"] = health if health in ("ok", "degraded", "fault") else None
        data["maintenance_idle"] = status_idle and data["health"] == "ok"
        data["maintenance_safe"] = (status_idle or receiving) and data["health"] == "ok"
        # Inspect raw activity even when sharing is off and select() omits it.
        # The operator may confirm missing client-only fields for one update.
        # This flag is never proof of station idle or physical RF inhibition.
        limited = (
            link_clear and data["clients"] == 1 and data["listening"] is True
            and data["keyed"] is False and data["health"] == "ok"
            and isinstance(activity, dict)
            and (activity.get("tx_armed") is False or activity.get("tx_armed") is None)
            and activity.get("state") in (None, "idle", "receiving", "decoding")
        )
        data["operator_update"] = data["maintenance_idle"] or limited
        data["maintenance_reason"] = None if data["maintenance_idle"] else maintenance_reason(data)
    return data
