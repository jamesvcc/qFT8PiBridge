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
#  Purpose:     Measure optional UPS hardware without power control.
#
# =============================================================================

"""Opt-in UPS measurement probe. No shutdown or sensor configuration writes."""

import argparse
import json
import logging
import os
from pathlib import Path
import time


class WaveshareC:
    """INA219 with explicit shunt calibration; never assume the board revision."""

    def __init__(self, bus, address=0x43, shunt_ohms=None):
        if shunt_ohms is not None and shunt_ohms not in (.01, .1):
            raise ValueError("Select a verified 0.01 or 0.1 ohm shunt.")
        self.shunt_ohms = shunt_ohms
        self.bus = bus
        self.address = address

    def register(self, index):
        high, low = self.bus.read_i2c_block_data(self.address, index, 2)
        return high << 8 | low

    def sample(self):
        config = self.register(0)
        if config & 7 != 7:
            raise ValueError("INA219 is not in continuous shunt and bus measurement mode.")
        raw_shunt = self.register(1)
        raw_bus = self.register(2)
        if not raw_bus & 2:
            raise ValueError("INA219 conversion not ready.")
        if raw_bus & 1:
            raise ValueError("INA219 reports measurement overflow.")
        signed = raw_shunt if raw_shunt < 0x8000 else raw_shunt - 0x10000
        gain = (config >> 11) & 3
        if abs(signed) >= (4000 << gain):
            raise ValueError("INA219 shunt measurement reached its configured range.")
        voltage = (raw_bus >> 3) * .004
        if not 2.0 <= voltage <= 4.5:
            raise ValueError("Measured bus voltage is outside the expected single-cell range.")
        # Derive signed current from shunt voltage rather than relying on
        # the INA219 current register, which requires calibration writes.
        shunt_v = signed * .00001
        current_ma = (round(shunt_v / self.shunt_ohms * 1000, 1)
                      if self.shunt_ohms is not None else None)
        # Use a conservative raw threshold when resistance is not confirmed.
        threshold = .002 if self.shunt_ohms is None else self.shunt_ohms * .020
        direction = ("charging" if shunt_v > threshold else
                     "discharging" if shunt_v < -threshold else "near_zero")
        return {
            "backend": "waveshare-c",
            "bus_voltage_v": round(voltage, 3),
            "shunt_voltage_mv": round(shunt_v * 1000, 3),
            "battery_current_ma": current_ma,
            "battery_power_w_estimate": (round(voltage * current_ma / 1000, 3)
                                         if current_ma is not None else None),
            "shunt_ohms": self.shunt_ohms,
            "direction": direction,
            "configuration_hex": f"0x{config:04x}",
            "external_power": None,
            "battery_percent": None,
            "runtime_minutes": None,
        }


PROFILE = Path("/etc/qft8-power/profile.json")
SNAPSHOT = Path("/run/qft8-power/status.json")


def load_profile(path):
    data = json.loads(path.read_text())
    if set(data) != {"backend", "bus", "address", "shunt_ohms"}:
        raise ValueError("Invalid power profile fields.")
    if (data["backend"] != "waveshare-c" or type(data["bus"]) is not int
            or not 0 <= data["bus"] <= 255 or type(data["address"]) is not int
            or not 0x40 <= data["address"] <= 0x4f
            or (data["shunt_ohms"] is not None and data["shunt_ohms"] not in (.01, .1))):
        raise ValueError("Invalid power hardware profile.")
    return data


class Advisory:
    """Three consecutive discharging readings at/below the chosen threshold."""

    def __init__(self):
        self.count = 0

    def sample(self, reading, threshold):
        if (threshold is not None and reading is not None and
                reading.get("direction") == "discharging" and
                round(reading["bus_voltage_v"] * 1000) <= threshold):
            self.count = min(3, self.count + 1)
        else:
            self.count = 0
        return self.count >= 3


def resume(snapshot, identity, now):
    """Only a matching, recent checkpoint from this boot can resume discharge."""
    from .battery import BatteryTracker, event
    from .settings import revision
    tracker = BatteryTracker()
    try:
        record = json.loads(snapshot.read_text())
        previous = record.get("diagnostics", {}).get("last_reset")
        if isinstance(previous, dict) and all(isinstance(previous.get(k), str)
                                              for k in ("reason", "at")):
            tracker.last_reset = previous
        saved = record.get("checkpoint")
        if saved is None:
            return tracker
        if not identity or record["identity"] != identity:
            tracker.last_reset = event("configuration_changed")
        elif record["checksum"] != revision([identity, saved]):
            tracker.last_reset = event("invalid_checkpoint")
        else:
            tracker.restore(saved, now)
    except FileNotFoundError:
        return tracker
    except (OSError, KeyError, TypeError, ValueError, OverflowError, AttributeError):
        tracker.last_reset = event("invalid_checkpoint")
    return tracker


def monitor(profile_path=PROFILE, snapshot=SNAPSHOT):
    from . import power_settings
    from .battery import BatteryTracker
    from .settings import revision
    config = load_profile(profile_path)
    managed = os.environ.get("POWER_MANAGED") == "1"
    advisory = Advisory()
    try:
        boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    except OSError:
        boot = None
    tracker = None
    previous_identity = None
    logged = {}
    inactive = False
    while True:
        prefs = power_settings.current(writable=True) if managed else {
            **power_settings.DEFAULT, "state": "known", "revision": None}
        # No battery samples, I²C import or status writes for non-sensor profiles.
        # An existing commissioned service remains dormant to allow switching back.
        if prefs["state"] == "known" and power_settings.selected_profile(prefs, True) != "waveshare-c":
            if not inactive:
                snapshot.unlink(missing_ok=True)
                tracker = None
                previous_identity = None
                advisory = Advisory()
                inactive = True
            time.sleep(8)
            continue
        inactive = False
        rev = prefs.get("revision")
        identity = revision([1, boot, config, prefs]) if boot else None
        if tracker is None:
            tracker = resume(snapshot, identity, time.monotonic())
        elif previous_identity != (identity, rev):
            advisory = Advisory()
            tracker.reset("settings_changed" if prefs["state"] == "known" else "settings_unavailable")
            tracker = BatteryTracker(last_reset=tracker.last_reset)
        previous_identity = (identity, rev)
        record = {"monotonic": time.monotonic(), "state": "unavailable",
                  "value": None, "revision": rev}
        interval = 3
        try:
            if prefs["state"] != "known":
                raise ValueError("UPS preferences unavailable.")
            interval = prefs["interval"]
            if prefs["mode"] == "disabled":
                advisory.sample(None, None)
                record["state"] = "disabled"
            else:
                shunt = (config["shunt_ohms"] if prefs["shunt"] == "profile" else
                         None if prefs["shunt"] == "unknown" else float(prefs["shunt"]))
                from smbus import SMBus
                bus = SMBus(config["bus"])
                try:
                    sample = WaveshareC(bus, config["address"], shunt).sample()
                finally:
                    bus.close()
                sample["capacity_mah"] = 1000  # Waveshare UPS HAT (C)
                sample["warning_mv"] = prefs["warning_mv"]
                sample["low_voltage_warning"] = advisory.sample(sample, prefs["warning_mv"])
                sample["sampling_interval"] = interval
                tracker.update(sample, time.monotonic())
                record.update(state="known", value=sample)
        except (OSError, ValueError) as exc:
            advisory.sample(None, None)
            tracker.interrupt(time.monotonic())
            record["error"] = str(exc)
        record["diagnostics"] = tracker.diagnostics()
        for key in ("last_reset", "last_interruption"):
            detail = record["diagnostics"][key]
            if detail and detail != logged.get(key):
                logging.warning("UPS %s at %s (%s)", key, detail["at"], detail["reason"])
            logged[key] = detail
        saved = tracker.checkpoint()
        if saved is not None and identity:
            record.update(checkpoint=saved, identity=identity, checksum=revision([identity, saved]))
        record["monotonic"] = time.monotonic()
        tmp = snapshot.with_suffix(".tmp")
        tmp.write_text(json.dumps(record))
        os.replace(tmp, snapshot)
        time.sleep(interval)


def power_status(profile_path=PROFILE, snapshot=SNAPSHOT, now=None, prefs=None):
    from . import power_settings
    commissioned = profile_path.is_file()
    prefs = power_settings.current(writable=True, commissioned=commissioned) if prefs is None else prefs
    source = "Independent UPS monitor"
    if prefs.get("state") != "known":
        return {"state": "unavailable", "value": None, "source": "UPS preferences"}
    hardware = power_settings.describe(prefs, commissioned)
    base = {"value": None, "source": source, "hardware": hardware,
            "revision": prefs.get("revision")}
    if hardware["kind"] == "autonomous":
        return {**base, "state": "autonomous", "source": "Operator configuration"}
    if hardware["kind"] == "external":
        return {**base, "state": "not_configured", "source": "Operator configuration"}
    if not commissioned:
        return {**base, "state": "unavailable"}
    if prefs.get("mode") == "disabled":
        return {**base, "state": "disabled"}
    try:
        record = json.loads(snapshot.read_text())
        if type(record["monotonic"]) not in (int, float):
            raise ValueError("Invalid sample clock")
        json.dumps(record, allow_nan=False)
        age = (time.monotonic() if now is None else now) - record["monotonic"]
        # A previous hardware selection's sample must never become live again.
        if prefs.get("can_restore") and record.get("revision") != prefs.get("revision"):
            raise ValueError("Settings changed")
        if 0 <= age <= 12:
            if record["state"] == "known" and isinstance(record["value"], dict):
                return {**base, "state": "known", "value": record["value"],
                        "revision": record.get("revision")}
            if record["state"] in ("disabled", "unavailable"):
                return {**base, "state": record["state"],
                        "diagnostics": record.get("diagnostics"), "revision": record.get("revision")}
    except (OSError, ValueError, KeyError, TypeError, RecursionError, OverflowError):
        pass
    return {**base, "state": "unavailable"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--monitor", action="store_true")
    parser.add_argument("--backend", choices=("waveshare-c",))
    parser.add_argument("--bus", type=int)
    parser.add_argument("--address", type=lambda text: int(text, 0))
    parser.add_argument("--shunt-ohms", type=float, choices=(.01, .1))
    parser.add_argument("--samples", type=int, default=5)
    args = parser.parse_args()
    if args.monitor:
        try:
            monitor()
        except (ImportError, OSError, ValueError) as exc:
            raise SystemExit("UPS monitor unavailable: " + str(exc)) from None
        return
    if args.backend is None or args.bus is None or args.address is None:
        parser.error("Explicit backend, bus and address required.")
    if not 0 <= args.bus <= 255 or not 0x40 <= args.address <= 0x4f:
        parser.error("Select the explicit INA219 bus and 7-bit address.")
    if not 1 <= args.samples <= 60:
        parser.error("Select between 1 and 60 samples.")
    try:
        from smbus import SMBus
        bus = SMBus(args.bus)
        try:
            driver = WaveshareC(bus, args.address, args.shunt_ohms)
            for index in range(args.samples):
                print(json.dumps(driver.sample()), flush=True)
                if index + 1 < args.samples:
                    time.sleep(2)
        finally:
            bus.close()
    except (ImportError, OSError, ValueError) as exc:
        raise SystemExit("UPS measurement unavailable: " + str(exc)) from None


if __name__ == "__main__":
    main()
