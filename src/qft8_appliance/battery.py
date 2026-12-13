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
#  Purpose:     Track UPS discharge and recent power measurements.
#
# =============================================================================

"""Session estimates for a single-cell UPS. This module has no hardware access."""

from collections import deque
from datetime import datetime, timezone
import math
import uuid


CHARGE_SECONDS = 15
MAX_GAP = 15
MAX_MISSING = 30


def event(reason):
    return {"reason": reason, "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}


class Trend:
    """Retain window averages and mark breaks between observations."""

    def __init__(self, span, window):
        self.span = span
        self.window = window
        self.points = deque(maxlen=span // window)
        self.bucket = []
        self.break_before = False

    def interrupt(self):
        self.bucket.clear()
        self.break_before = True

    def sample(self, now, voltage, watts):
        if self.bucket and now - self.bucket[0][0] >= self.window:
            count = len(self.bucket)
            mean_voltage = sum(v for _, v, _ in self.bucket) / count
            mean_power = None
            if all(w is not None for _, _, w in self.bucket):
                mean_power = round(sum(w for _, _, w in self.bucket) / count, 3)
            self.points.append((self.bucket[0][0], round(mean_voltage, 3),
                                mean_power, self.break_before))
            self.bucket.clear()
            self.break_before = False
        self.bucket.append((now, voltage, watts))
        while self.points and now - self.points[0][0] > self.span:
            self.points.popleft()
        result = [{"age_s": round(now - stamp, 1), "voltage_v": v, "power_w": w,
                   "break_before": gap} for stamp, v, w, gap in self.points]
        result.append({"age_s": 0, "voltage_v": voltage, "power_w": watts,
                       "break_before": self.break_before})
        return result


class BatteryTracker:
    def __init__(self, last_reset=None):
        self.history = Trend(900, 15)
        self.long_history = Trend(14400, 120)
        self.previous_time = None
        self.discharge = deque(maxlen=32)
        self.last_reset = last_reset
        self.last_interruption = None
        self.interrupted = False
        self.charging_since = None
        self.reference = None
        self.used_mah = None
        self.missing = 0.0
        self.uncertain = False

    def reset(self, reason):
        if self.used_mah is not None:
            self.last_reset = event(reason)
        self.used_mah = None
        self.reference = None
        self.discharge.clear()
        self.charging_since = None
        self.uncertain = False
        self.missing = 0.0

    def interrupt(self, now, reason="read_error"):
        """An unavailable sample never counts as time charging or discharging."""
        if not self.interrupted:
            self.last_interruption = event(reason)
            self.history.interrupt()
            self.long_history.interrupt()
        self.interrupted = True
        self.reference = None
        self.discharge.clear()
        self.charging_since = None
        if self.previous_time is not None and now - self.previous_time > MAX_GAP:
            self.reset("measurement_gap")

    def diagnostics(self):
        return {"last_reset": self.last_reset, "last_interruption": self.last_interruption,
                "unmeasured_seconds": round(self.missing, 1)}

    def checkpoint(self):
        # Never persist a pending full-charge request, rolling load or charging timer.
        if self.used_mah is None:
            return None
        return {"used": self.used_mah, "sample": self.previous_time, "missing": self.missing}

    def restore(self, saved, now):
        used, stamp, missing = saved["used"], saved["sample"], saved["missing"]
        if (not all(type(x) in (float, int) and math.isfinite(x) for x in (used, stamp, missing))
                or not 0 <= used <= 1e9 or not 0 <= stamp <= now or not 0 <= missing <= MAX_MISSING):
            raise ValueError("Invalid discharge checkpoint")
        self.used_mah, self.previous_time, self.missing = used, stamp, missing
        self.interrupt(now, "monitor_restart")

    def update(self, reading, now, request=None):
        """Attach estimates to a fresh sample, using monotonic seconds."""
        previous = self.previous_time
        elapsed = 0 if previous is None else now - previous
        if previous is not None and elapsed <= 0:
            self.reset("clock_change")
            self.history = Trend(900, 15)
            self.long_history = Trend(14400, 120)
        elif elapsed > 1.5 * reading["sampling_interval"] or self.interrupted:
            self.interrupt(now, "sample_delay")
            if self.used_mah is not None:
                self.missing += elapsed
                self.uncertain = True
                if self.missing > MAX_MISSING:
                    self.reset("repeated_gaps")
            elapsed = 0
        self.interrupted = False
        self.previous_time = now
        voltage = reading["bus_voltage_v"]
        watts = reading["battery_power_w_estimate"]
        reading.update(battery_percent=None, runtime_minutes=None, discharge_mah=None,
                       average_draw_ma=None, full_reference=None, estimate_confidence=None,
                       history=self.history.sample(now, voltage, watts),
                       history_4h=self.long_history.sample(now, voltage, watts))
        reading["estimate_state"] = self.estimate(reading, now, elapsed, request)
        reading.update(self.diagnostics())

    def estimate(self, reading, now, elapsed, request):
        voltage = reading["bus_voltage_v"]
        current = reading["battery_current_ma"]
        capacity = reading["capacity_mah"]
        direction = reading["direction"]
        if current is None or capacity is None:
            self.reset("setup")
            return "setup"
        if reading["low_voltage_warning"]:
            self.reset("low_voltage")
            return "low"
        if direction == "charging":
            self.reference = None
            self.discharge.clear()
            if self.used_mah is None:
                return "charging"
            if self.charging_since is None:
                self.charging_since = now
            if now - self.charging_since >= CHARGE_SECONDS:
                self.reset("sustained_charge")
                return "charging"
            # Never credit unverified charging current to the battery.
            self.uncertain = True
            return "checking_charge"
        if self.charging_since is not None:
            self.last_interruption = event("charge_pulse")
            self.charging_since = None

        if self.used_mah is None:
            if not 4.0 <= voltage <= 4.25:
                self.reference = None
                return "awaiting_charge"
            if self.reference is None:
                self.reference = uuid.uuid4().hex
            if request != self.reference:
                reading["full_reference"] = self.reference
                return "confirm"
            self.used_mah = 0.0
            self.reference = None
            self.last_interruption = None
        elif direction == "discharging":
            self.used_mah += -current * elapsed / 3600

        remaining = max(0, capacity - self.used_mah)
        reading.update(discharge_mah=round(self.used_mah, 2),
                       battery_percent=round(100 * remaining / capacity),
                       estimate_confidence="low")
        if direction != "discharging":
            self.discharge.clear()
            return "idle"

        self.discharge.append((now, self.used_mah, -current))
        while len(self.discharge) > 1 and self.discharge[1][0] <= now - 60:
            self.discharge.popleft()
        start, used, _ = self.discharge[0]
        interval = now - start
        if interval < 30:
            return "sampling"
        draw = (self.used_mah - used) * 3600 / interval
        reading.update(average_draw_ma=round(draw, 1), runtime_minutes=int(remaining * 60 / draw))
        # Confidence describes the recent load projection, never cell calibration.
        if not self.uncertain:
            variation = max(abs(load - draw) for _, _, load in self.discharge) / draw
            if interval >= 60 and variation <= .10:
                reading["estimate_confidence"] = "high"
            elif interval >= 45 and variation <= .25:
                reading["estimate_confidence"] = "medium"
        return "tracking"
