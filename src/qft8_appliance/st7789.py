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
#  Purpose:     Drive an explicitly configured ST7789 SPI panel.
#
# =============================================================================

"""Optional panel backend. No implicit pin assignments or firmware edits."""

import json
import re
import struct
import time
from pathlib import Path


def profile(path):
    config = json.loads(Path(path).read_text())
    required = {"gpiochip", "dc", "reset", "backlight", "bus", "cs", "speed_hz",
                "width", "height", "ram_width", "ram_height", "x_offset",
                "y_offset", "rotation", "invert", "bgr"}
    if set(config) != required:
        raise ValueError("ST7789 profile must contain exactly the documented fields.")
    if not isinstance(config["gpiochip"], str) or not re.fullmatch(
            r"/dev/gpiochip\d+", config["gpiochip"]):
        raise ValueError("Select the actual GPIO chip device.")
    pins = [config[k] for k in ("dc", "reset", "backlight") if config[k] is not None]
    if config["dc"] is None or any(type(p) is not int or not 0 <= p < 64
                                   for p in pins) or len(pins) != len(set(pins)):
        raise ValueError("Select distinct GPIO line offsets from the actual panel wiring.")
    for key in ("bus", "cs", "speed_hz", "width", "height", "ram_width",
                "ram_height", "x_offset", "y_offset", "rotation"):
        if type(config[key]) is not int or config[key] < 0:
            raise ValueError("Invalid ST7789 integer: " + key)
    if not (128 <= config["width"] <= 320 and 128 <= config["height"] <= 320
            and config["ram_width"] <= 320 and config["ram_height"] <= 320
            and config["width"] + config["x_offset"] <= config["ram_width"]
            and config["height"] + config["y_offset"] <= config["ram_height"]):
        raise ValueError("Panel geometry exceeds controller RAM or renderer limits.")
    if not (100000 <= config["speed_hz"] <= 32000000):
        raise ValueError("Choose an SPI clock between 100 kHz and 32 MHz.")
    if config["rotation"] not in (0, 90, 180, 270):
        raise ValueError("Rotation must be 0, 90, 180 or 270.")
    if any(type(config[k]) is not bool for k in ("invert", "bgr")):
        raise ValueError("Invert and bgr must be booleans.")
    return config


def rgb565(rgb):
    if len(rgb) % 3:
        raise ValueError("RGB pixels must contain three channels.")
    data = bytearray(len(rgb) // 3 * 2)
    for i in range(0, len(rgb), 3):
        r, g, b = rgb[i:i + 3]
        value = ((r & 0xf8) << 8) | ((g & 0xfc) << 3) | (b >> 3)
        index = i // 3 * 2
        data[index:index + 2] = value.to_bytes(2, "big")
    return data


class ST7789Driver:
    def __init__(self, config):
        import gpiod
        import spidev
        from gpiod.line import Direction, Value

        self.config = config
        self.Value = Value
        self.lines = None
        self.spi = None
        self.width, self.height = config["width"], config["height"]
        if config["rotation"] in (90, 270):
            self.width, self.height = self.height, self.width
        try:
            pins = {config[k]: gpiod.LineSettings(
                direction=Direction.OUTPUT, output_value=Value.INACTIVE)
                for k in ("dc", "reset", "backlight") if config[k] is not None}
            self.lines = gpiod.request_lines(config["gpiochip"],
                                             consumer="qft8-status", config=pins)
            self.spi = spidev.SpiDev()
            self.spi.open(config["bus"], config["cs"])
            self.spi.max_speed_hz = config["speed_hz"]
            self.spi.mode = 0
            self.spi.bits_per_word = 8
            if config["reset"] is not None:
                self.set_pin("reset", True)
                time.sleep(.01)
                self.set_pin("reset", False)
                time.sleep(.02)
                self.set_pin("reset", True)
                time.sleep(.15)
            self.command(0x01)
            time.sleep(.15)
            self.command(0x11)
            time.sleep(.15)
            self.command(0x3a, b"\x55")
            self.command(0x36, bytes([8 if config["bgr"] else 0]))
            self.command(0x21 if config["invert"] else 0x20)
            self.command(0x13)
            self.command(0x29)
            time.sleep(.05)
        except BaseException:
            self.close()
            raise

    def set_pin(self, key, state):
        line = self.config[key]
        if line is not None and self.lines is not None:
            self.lines.set_value(line, self.Value.ACTIVE if state else self.Value.INACTIVE)

    def command(self, code, data=b""):
        self.set_pin("dc", False)
        self.spi.writebytes([code])
        if data:
            self.set_pin("dc", True)
            self.spi.writebytes2(data)

    @property
    def can_sleep(self):
        return self.config["backlight"] is not None

    def set_sleep(self, sleeping):
        if self.can_sleep:
            self.set_pin("backlight", not sleeping)

    def present(self, image):
        c = self.config
        frame = image.convert("RGB").rotate(c["rotation"], expand=True)
        if frame.size != (c["width"], c["height"]):
            raise ValueError("Unexpected panel frame geometry.")
        x, y = c["x_offset"], c["y_offset"]
        self.command(0x2a, struct.pack(">HH", x, x + c["width"] - 1))
        self.command(0x2b, struct.pack(">HH", y, y + c["height"] - 1))
        self.command(0x2c, rgb565(frame.tobytes()))
        self.set_pin("backlight", True)

    def close(self):
        try:
            if self.lines is not None:
                self.set_pin("backlight", False)
                self.lines.release()
        finally:
            if self.spi is not None:
                self.spi.close()
