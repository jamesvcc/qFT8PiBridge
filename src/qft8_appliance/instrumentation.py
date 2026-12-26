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
#  Purpose:     Track read-only radio instrumentation in the shared collector.
#
# =============================================================================

"""Bounded session-local RF samples; never poll CAT, audio or the bridge here."""
import math

RF = {"power_w": ("RF output", "W"), "swr": ("SWR", "ratio")}
SUPPLY = {"voltage_v": ("Radio supply", "V"), "current_a": ("Radio current", "A"),
          "input_power_w": ("Radio input power", "W")}
MAX_HISTORY_S = 120


def record(key, state, capability="unknown", value=None, age=None):
    label, unit = (RF | SUPPLY)[key]
    return dict(label=label, unit=unit, state=state, capability=capability,
                value=value, observed_age_s=age,
                source="qFT8 API v1" if key in RF else "Not exposed by verified API v1",
                kind="radio-reported" if key in RF else None)


class Instrumentation:
    """One collector, at most two retained readings, no disk history.

    A fresh snapshot proves when a value was observed, not when CAT sampled it.
    Retain only values observed in an explicitly transmitting, identified session.
    Clear on connection, identity, dial, mode, CAT or health uncertainty.
    """
    def __init__(self):
        self.session = None
        self.last = {}

    def update(self, data, now):
        d = data or {}
        session = (d.get("client_since"), d.get("model"), d.get("frequency_hz"),
                   d.get("mode"), d.get("radio_mode"), d.get("version"), d.get("client_version"))
        valid = (type(d.get("clients")) is int and d["clients"] == 1
                 and d.get("sharing") is True and d.get("serial_open") is True
                 and d.get("cat") == "ok" and d.get("health") == "ok"
                 and d.get("sdr_receiver") is None
                 and type(session[0]) is int and session[0] > 0
                 and isinstance(session[1], str) and bool(session[1])
                 and type(session[2]) is int and session[2] > 0
                 and type(d.get("snapshot_utc")) is int
                 and d["snapshot_utc"] >= session[0]
                 and all(isinstance(x, str) and x for x in session[3:]))
        tx = valid and d.get("keyed") is True and d.get("activity") == "transmitting"
        rx = valid and d.get("keyed") is False and d.get("activity") in ("receiving", "decoding", "idle")
        if not (tx or rx) or session != self.session:
            self.last.clear()
        self.session = session if tx or rx else None
        results = {}
        for key in RF:
            previous = self.last.get(key)
            capability = "supported" if previous else "unknown"
            sample = (d.get("rf_samples") or {}).get(key, {})
            if tx:
                value = sample.get("value")
                if (sample.get("state") == "reported" and type(value) in (int, float)
                        and math.isfinite(value) and (1 if key == "swr" else 0) <= value < 1e15):
                    stamp = d["snapshot_utc"]
                    # Repeated reads of the same upstream snapshot must not renew age.
                    if previous is None or previous[2] != stamp:
                        previous = self.last[key] = (value, now, stamp)
                    age = now - previous[1]
                    results[key] = (record(key, "tx_sample", "supported", previous[0], int(age))
                                    if 0 <= age <= 12 else record(key, "stale", "supported"))
                else:
                    results[key] = record(key, "invalid" if sample.get("state") == "invalid" else "unavailable",
                                          capability)
            elif rx and previous:
                age = now - previous[1]
                if 0 <= age <= MAX_HISTORY_S:
                    results[key] = record(key, "last_tx", capability, previous[0], int(age))
                else:
                    results[key] = record(key, "stale", capability)
            else:
                results[key] = record(key, "tx_only" if rx else "unknown", capability)
        results.update({key: record(key, "not_exposed", "unsupported") for key in SUPPLY})
        return results


def compact(reading, *, history=False):
    """Shared compact display text; the state label must not be omitted."""
    if not isinstance(reading, dict):
        return None
    expected = "last_tx" if history else "tx_sample"
    if reading.get("state") != expected:
        return None
    value = reading.get("value")
    if type(value) not in (int, float) or not math.isfinite(value):
        return None
    suffix = " W" if reading.get("unit") == "W" else ":1"
    return f"{value:.2f}".rstrip("0").rstrip(".") + suffix
