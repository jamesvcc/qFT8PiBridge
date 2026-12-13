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
import time


class WaveshareC:
    """INA219 at the documented Waveshare HAT (C) shunt of 0.1 ohm."""

    def __init__(self, bus, address=0x43):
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
        current_ma = round(shunt_v / .1 * 1000, 1)
        direction = ("charging" if current_ma > 20 else
                     "discharging" if current_ma < -20 else "near_zero")
        return {
            "backend": "waveshare-c",
            "bus_voltage_v": round(voltage, 3),
            "shunt_voltage_mv": round(shunt_v * 1000, 3),
            "battery_current_ma": current_ma,
            "battery_power_w_estimate": round(voltage * current_ma / 1000, 3),
            "direction": direction,
            "configuration_hex": f"0x{config:04x}",
            "external_power": None,
            "battery_percent": None,
            "runtime_minutes": None,
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", choices=("waveshare-c",), required=True)
    parser.add_argument("--bus", type=int, required=True)
    parser.add_argument("--address", type=lambda text: int(text, 0), required=True)
    parser.add_argument("--samples", type=int, default=5)
    args = parser.parse_args()
    if not 0 <= args.bus <= 255 or not 0x40 <= args.address <= 0x4f:
        parser.error("Select the explicit INA219 bus and 7-bit address.")
    if not 1 <= args.samples <= 60:
        parser.error("Select between 1 and 60 samples.")
    try:
        from smbus import SMBus
        bus = SMBus(args.bus)
        try:
            driver = WaveshareC(bus, args.address)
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
