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
import uuid


class BatteryTracker:
    def __init__(self):
        self.history = deque(maxlen=61)
        self.bucket = []
        self.previous_time = None
        self.discharge = deque(maxlen=32)
        self.reset_reference()

    def reset_reference(self):
        self.reference = None
        self.used_mah = None
        self.discharge.clear()

    def update(self, reading, now, request=None):
        """Attach estimates to a fresh sample, using monotonic seconds."""
        previous = self.previous_time
        if previous is not None and not 0 < now - previous <= min(
                12, reading["sampling_interval"] * 2):
            self.reset_reference()
            self.history.clear()
            self.bucket.clear()
        self.previous_time = now

        voltage = reading["bus_voltage_v"]
        current = reading["battery_current_ma"]
        capacity = reading["capacity_mah"]
        direction = reading["direction"]
        self.add_history(reading, now)
        reading.update(battery_percent=None, runtime_minutes=None,
                       discharge_mah=None, average_draw_ma=None,
                       full_reference=None, estimate_confidence=None)

        if current is None or capacity is None:
            self.reset_reference()
            reading["estimate_state"] = "setup"
            return
        if direction == "charging" or reading["low_voltage_warning"]:
            self.reset_reference()
            reading["estimate_state"] = "charging" if direction == "charging" else "low"
            return

        # A high voltage only permits a user confirmation. It never sets full.
        if self.used_mah is None:
            if not 4.0 <= voltage <= 4.25:
                self.reference = None
                reading["estimate_state"] = "awaiting_charge"
                return
            if self.reference is None:
                self.reference = uuid.uuid4().hex
            if request != self.reference:
                reading.update(estimate_state="confirm", full_reference=self.reference)
                return
            self.used_mah = 0.0
            self.reference = None
        elif direction == "discharging":
            self.used_mah += -current * (now - previous) / 3600

        remaining = max(0, capacity - self.used_mah)
        reading.update(discharge_mah=round(self.used_mah, 2),
                       battery_percent=round(100 * remaining / capacity),
                       estimate_confidence="low")
        if direction != "discharging":
            self.discharge.clear()
            reading["estimate_state"] = "idle"
            return

        # Differences of integrated mAh give a time-weighted rolling load.
        self.discharge.append((now, self.used_mah))
        while len(self.discharge) > 1 and self.discharge[1][0] <= now - 60:
            self.discharge.popleft()
        start, used = self.discharge[0]
        elapsed = now - start
        if elapsed < 30:
            reading["estimate_state"] = "sampling"
            return
        draw = (self.used_mah - used) * 3600 / elapsed
        reading.update(estimate_state="tracking", average_draw_ma=round(draw, 1),
                       runtime_minutes=int(remaining * 60 / draw))

    def add_history(self, reading, now):
        # Average each window so periodic loads are not sampled at a single phase.
        voltage = reading["bus_voltage_v"]
        watts = reading["battery_power_w_estimate"]
        if self.bucket and now - self.bucket[0][0] >= 15:
            count = len(self.bucket)
            mean_voltage = sum(v for _, v, _ in self.bucket) / count
            mean_power = None
            if all(w is not None for _, _, w in self.bucket):
                mean_power = round(sum(w for _, _, w in self.bucket) / count, 3)
            self.history.append((self.bucket[0][0], round(mean_voltage, 3), mean_power))
            self.bucket.clear()
        self.bucket.append((now, voltage, watts))
        while self.history and self.history[0][0] < now - 900:
            self.history.popleft()
        reading["history"] = [
            {"age_s": round(now - stamp, 1), "voltage_v": v, "power_w": w}
            for stamp, v, w in self.history
        ]
        reading["history"].append({"age_s": 0, "voltage_v": voltage, "power_w": watts})
