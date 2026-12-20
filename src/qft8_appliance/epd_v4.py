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
#  Purpose:     Drive an experimental monochrome V4 panel.
#
# =============================================================================

"""Only the explicitly commissioned Zero 2 W SPI0 CE0 configuration."""
import fcntl
import json
import time
from pathlib import Path

from . import hardware_settings, paper
from .settings import atomic

FLOOR = 180
DAILY = 86400
LAST = Path("/run/qft8-display/last-full.json")
RESET, DC, BUSY, POWER = 17, 25, 24, 18


def wait_idle(read, timeout=8):
    deadline = time.monotonic() + timeout
    while read():
        if time.monotonic() >= deadline:
            raise TimeoutError("Display busy")
        time.sleep(.05)


def packed(frame):
    from PIL import Image
    if frame.mode != "1" or frame.size != (250, 122):
        raise ValueError("Invalid panel geometry")
    padded = Image.new("1", (128, 250), 1)
    padded.paste(frame.transpose(Image.Transpose.ROTATE_90))
    return padded.tobytes()


def present(frame):
    """See Waveshare epd2in13_V4 full refresh command table."""
    import gpiod
    import spidev
    from gpiod.line import Direction, Value
    if not Path("/proc/device-tree/model").read_text().startswith("Raspberry Pi Zero 2 W"):
        raise RuntimeError("Unverified GPIO controller")
    outputs = gpiod.LineSettings(direction=Direction.OUTPUT)
    inputs = gpiod.LineSettings(direction=Direction.INPUT)
    with gpiod.request_lines("/dev/gpiochip0", consumer="qFT8 V4",
                             config={(RESET, DC, POWER): outputs, BUSY: inputs}) as pins:
        spi = spidev.SpiDev()

        def set_pin(pin, bit):
            pins.set_value(pin, Value.ACTIVE if bit else Value.INACTIVE)

        def command(op, data=()):
            set_pin(DC, False)
            spi.writebytes([op])
            if data:
                set_pin(DC, True)
                spi.writebytes(list(data))

        def busy():
            return pins.get_value(BUSY) == Value.ACTIVE

        try:
            spi.open(0, 0)
            spi.mode = 0
            spi.max_speed_hz = 4000000
            set_pin(POWER, True)
            for level, delay in ((1, .02), (0, .002), (1, .02)):
                set_pin(RESET, level)
                time.sleep(delay)
            wait_idle(busy)
            command(0x12)
            wait_idle(busy)
            for op, data in ((1, [249, 0, 0]), (17, [3]), (0x44, [0, 15]),
                             (0x45, [0, 0, 249, 0]), (0x4e, [0]), (0x4f, [0, 0]),
                             (0x3c, [5]), (0x21, [0, 128]), (0x18, [128])):
                command(op, data)
            wait_idle(busy)
            command(0x24, packed(frame))
            command(0x22, [0xf7])
            command(0x20)
            time.sleep(.1)
            if not busy():
                raise RuntimeError("No panel acknowledgement")
            wait_idle(busy)
            command(0x10, [1])
            time.sleep(2)
        finally:
            set_pin(POWER, False)
            spi.close()


class Schedule:
    def __init__(self, last=-DAILY):
        self.last = last
        self.previous = self.rev = self.page = None

    def pending(self, now, status, cfg):
        elapsed = now - self.last
        if elapsed < FLOOR:
            return
        changed = cfg["revision"] != self.rev
        page = cfg["page"] if changed else self.page
        if not changed and elapsed < DAILY:
            if cfg["rotate"]:
                if elapsed < cfg["minutes"] * 60:
                    return
                order = cfg["order"]
                page = order[(order.index(page)+1) % len(order)]
            elif elapsed < paper.PERIOD[cfg["profile"]]:
                return
        rows = paper.lines(status, cfg, page)
        if changed or elapsed >= DAILY or (page, rows) != self.previous:
            return page, rows

    def commit(self, now, model, revision):
        self.last, self.previous, self.rev, self.page = now, model, revision, model[0]


def elapsed_guard():
    """Keep a conservative guard through service restarts and boot."""
    try:
        marker = json.loads(LAST.read_text())
        if marker["boot"] == Path("/proc/sys/kernel/random/boot_id").read_text().strip():
            return min(time.monotonic(), float(marker["time"]))
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return time.monotonic()


def write_frame(frame):
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    atomic(LAST, json.dumps(dict(boot=boot, time=time.monotonic())), 0o600)
    try:
        present(frame)
    finally:
        atomic(LAST, json.dumps(dict(boot=boot, time=time.monotonic())), 0o600)


def serve(read):
    with LAST.with_name("panel.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run_panel(read)


def run_panel(read):
    schedule = Schedule(elapsed_guard())
    failed = False
    tested = None
    try:
        while True:
            state = "waiting"
            prefs = hardware_settings.current(writable=True)
            mode = prefs.get("mode")
            try:
                cfg = paper.current()
                if not cfg or prefs.get("state") != "known":
                    raise ValueError
                if mode == "configured":
                    now = time.monotonic()
                    status = read()
                    model = schedule.pending(now, status, cfg)
                    if model:
                        schedule.last = now
                        if cfg.get("test") and cfg["revision"] != tested and schedule.rev is not None:
                            write_frame(paper.test_frame(cfg["flip"]))
                            schedule.last = time.monotonic()
                            tested = cfg["revision"]
                        else:
                            write_frame(paper.render(*model, stamp=paper.stamp(status), flip=cfg["flip"]))
                            schedule.commit(time.monotonic(), model, cfg["revision"])
                        failed = False
                    if failed:
                        state = "fault"
                    elif schedule.rev == cfg["revision"]:
                        state = "active"
                    elif tested == cfg["revision"]:
                        state = "testing"
                else:
                    state = "paused"
            except (OSError, ValueError, RuntimeError, ImportError, TypeError, KeyError, AttributeError):
                state = "fault"
                failed = True
                schedule.last = time.monotonic()
                schedule.rev = None
            record = dict(monotonic=time.monotonic(), backend="epd-v4", state=state,
                          mode=mode, revision=schedule.rev, light="unsupported", buttons="missing")
            atomic(hardware_settings.REPORT, json.dumps(record), 0o644)
            time.sleep(5)
    except KeyboardInterrupt:
        if (schedule.rev and not failed and time.monotonic() - schedule.last >= FLOOR
                and hardware_settings.current(writable=True).get("mode") == "configured"):
            try:
                write_frame(paper.render("Display stopping", ("qFT8PiBridge", "Check station locally",
                                                                "Power state unknown"), flip=cfg["flip"]))
            except (OSError, ValueError, RuntimeError, ImportError, TypeError):
                pass
