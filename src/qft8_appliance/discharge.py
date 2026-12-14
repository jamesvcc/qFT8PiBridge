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
#  Purpose:     Keep a bounded discharge report in the UPS runtime directory.
#
# =============================================================================

"""One local CSV per confirmed session, independent of the console being open."""

import csv
from datetime import datetime, timezone
import io
import json
import logging
import os
from pathlib import Path
import stat
import tempfile

REPORT = Path("/run/qft8-power/discharge.csv")
LIMIT = 4 * 1024 * 1024
FIELDS = ("bus_voltage_v", "battery_current_ma", "battery_power_w_estimate", "direction",
          "battery_percent", "average_draw_ma", "runtime_minutes", "estimate_confidence",
          "capacity_mah", "shunt_ohms", "sampling_interval", "low_voltage_warning")
HEADER = (",".join(("utc", "elapsed_s", "event", "state", "discharge_mah",
                   "unmeasured_s", *FIELDS)) + "\r\n").encode("ascii")


def download(path):
    """Read only complete rows, even when a new observation arrives mid-download."""
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > LIMIT:
            raise ValueError("Invalid report file")
        data = stream.read(info.st_size)
    if not data.startswith(HEADER) or data.rfind(b"\n") < len(HEADER):
        raise ValueError("Incomplete report")
    return data[:data.rfind(b"\n") + 1]


class DischargeReport:
    def __init__(self, snapshot):
        self.path = snapshot.with_name(REPORT.name)
        self.started = None
        self.state = None
        self.last_interruption = None
        self.used = self.missing = None
        try:
            saved = json.loads(snapshot.read_text()).get("report")
            if saved and self.path.is_file():
                self.state = saved["state"]
                if self.state in ("recording", "full", "error") and saved.get("start") is not None:
                    self.started = float(saved["start"])
                    if self.state == "recording":
                        self.used = float(saved["used"])
                        self.missing = float(saved["missing"])
        except (OSError, TypeError, ValueError, KeyError, AttributeError):
            self.started = self.state = None

    def observe(self, tracker, record, now):
        """Report failures must never interrupt the live monitor."""
        active = tracker.used_mah is not None
        if self.state in ("full", "error") and self.started is not None:
            if not active:
                self.started = None
        elif active or self.started is not None:
            try:
                self.write_sample(tracker, record, now, active)
            except (OSError, ValueError, csv.Error) as exc:
                logging.warning("Discharge report stopped (%s)", type(exc).__name__)
                self.state = "error"
        if self.state:
            record["report"] = dict(state=self.state, start=self.started,
                                    used=self.used, missing=self.missing)

    def write_sample(self, tracker, record, now, active):
        first = self.started is None
        reading = record.get("value") or {}
        interruption = tracker.last_interruption
        change = ""
        if first:
            self.started = now
            change = "resumed" if tracker.uncertain else "start"
        elif not active:
            change = (tracker.last_reset or {}).get("reason", "ended")
        elif interruption and interruption != self.last_interruption:
            change = interruption["reason"]
        self.last_interruption = interruption
        if active:
            self.used = round(tracker.used_mah, 3)
            self.missing = round(tracker.missing, 2)
        row = io.StringIO()
        csv.writer(row).writerow([
            datetime.now(timezone.utc).isoformat(timespec="seconds"),
            round(max(0, now - self.started), 2), change,
            reading.get("estimate_state", record["state"]), self.used, self.missing,
            *(reading.get(key) for key in FIELDS)])
        data = row.getvalue().encode("ascii")
        if first:
            with tempfile.NamedTemporaryFile(dir=self.path.parent, delete=False) as stream:
                tmp = Path(stream.name)
            try:
                tmp.write_bytes(HEADER + data)
                os.replace(tmp, self.path)
            finally:
                tmp.unlink(missing_ok=True)
        else:
            fd = os.open(self.path, os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW | os.O_NONBLOCK)
            with os.fdopen(fd, "ab") as stream:
                size = os.fstat(fd).st_size
                if size + len(data) > LIMIT:
                    self.state = "full"
                    return
                stream.write(data)
        self.state = "recording" if active else "complete"
        if not active:
            self.started = None
