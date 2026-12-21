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
#  Purpose:     Drive the monochrome V4 panel.
#
# =============================================================================

"""Only the explicitly commissioned Zero 2 W SPI0 CE0 configuration."""
import fcntl
import json
import signal
from contextlib import ExitStack, contextmanager, suppress
import time
from pathlib import Path

from . import hardware_settings, paper
from .settings import atomic

FAULT_BACKOFF = 180
WRITE_GUARD = 5
MAX_PARTIALS = 5
IDLE = 45
SHUTDOWN = Path("/run/qft8-radio-face-shutdown")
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


def transfer(command, reset, busy, image, partial):
    """Waveshare epd2in13_V4.py init/displayPartBaseImage/displayPartial.

    Keep the vendor's full RAM window even for a partial waveform. A
    smaller SPI region has not been qualified. Reinitialise for every base.
    """
    reset(partial)
    wait_idle(busy)
    if partial:
        command(0x3c, [0x80])
    else:
        command(0x12)
        wait_idle(busy)
    for op, data in ((1, [249, 0, 0]), (17, [3]), (0x44, [0, 15]),
                     (0x45, [0, 0, 249, 0]), (0x4e, [0]), (0x4f, [0, 0])):
        command(op, data)
    if not partial:
        command(0x3c, [5])
        command(0x21, [0, 128])
        command(0x18, [128])
        wait_idle(busy)
    command(0x24, image)
    if not partial:
        command(0x26, image)
    command(0x22, [0xff if partial else 0xf7])
    command(0x20)
    deadline = time.monotonic() + .2
    while not busy():
        if time.monotonic() >= deadline:
            raise RuntimeError("No panel acknowledgement")
        time.sleep(.002)
    wait_idle(busy)


@contextmanager
def panel():
    """One bounded burst. Power loss invalidates the controller's base."""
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

        def reset(partial):
            sequence = ((0, .001), (1, .002)) if partial else ((1, .02), (0, .002), (1, .02))
            for level, delay in sequence:
                set_pin(RESET, level)
                time.sleep(delay)

        try:
            spi.open(0, 0)
            spi.mode = 0
            spi.max_speed_hz = 4000000
            set_pin(POWER, True)
            yield lambda data, part: transfer(command, reset, busy, data, part)
            if not busy():
                command(0x10, [1])
                time.sleep(2)
        finally:
            try:
                set_pin(POWER, False)
            finally:
                spi.close()


def boot_id():
    return Path("/proc/sys/kernel/random/boot_id").read_text().strip()


def elapsed_guard():
    """Keep a conservative guard through service restarts and boot."""
    try:
        marker = json.loads(LAST.read_text())
        if marker["boot"] == boot_id() and 0 <= marker["time"] <= time.monotonic():
            return marker["time"]
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return time.monotonic()


def mark():
    atomic(LAST, json.dumps(dict(boot=boot_id(), time=time.monotonic())), 0o600)


def shutting_down():
    try:
        return 0 <= time.monotonic() - float(SHUTDOWN.read_text()) <= 60
    except (OSError, ValueError):
        return False


class Schedule:
    """Single writer, no frame queue. Re-read the latest snapshot on eligibility."""

    def __init__(self, last=-WRITE_GUARD):
        self.last = last
        self.dial = self.link = None
        self.next_due = self.burst = 0
        self.previous = self.rev = self.writer = self.tested = None
        self.disconnect_sample = self.identity = None
        self.resources = ExitStack()
        self.failed = False
        self.face = dict(state="Starting", refreshed=None, full=None, recovered=None,
                         partials=0, skipped=0, errors=0, wakes=0, bytes=0,
                         changed_bytes=0, duration_ms=0)

    def sleep(self):
        self.writer = None
        self.resources.close()

    def defer(self, reason, due=None):
        self.face["reason"] = reason
        self.face["next_check"] = (None if due is None else
                                   int(time.time() + max(0, due - time.monotonic()) + .999))

    def fault(self, problem=None):
        self.failed = True
        self.face["errors"] += 1
        self.last = time.monotonic()
        self.next_due = self.last + FAULT_BACKOFF
        self.defer("Retry after display fault", self.next_due)
        self.face["error_kind"] = type(problem).__name__ if problem else "Unknown"
        with suppress(OSError, RuntimeError):
            self.sleep()

    def write(self, image, state, interval):
        started = time.monotonic()
        partial = self.writer is not None
        mark()
        try:
            if not partial:
                self.writer = self.resources.enter_context(panel())
                self.face["wakes"] += 1
            self.writer(image, partial)
            self.burst = self.burst + 1 if partial else 0
            if state not in paper.ACTIVE_FACES or self.burst >= MAX_PARTIALS or interval >= IDLE:
                self.sleep()
        finally:
            mark()
        self.last = time.monotonic()
        stamp = int(time.time())
        if partial:
            self.face["partials"] += 1
        else:
            self.face["full"] = stamp
        if self.failed:
            self.face["recovered"] = stamp
        self.failed = False
        changed = (len(image) if self.previous is None else
                   sum(a != b for a, b in zip(image, self.previous)))
        self.face.update(refreshed=stamp, state=state, changed_bytes=changed,
                         duration_ms=round((self.last - started) * 1000))
        self.face["bytes"] += len(image) * (1 if partial else 2)
        self.previous = image

    def tick(self, status, cfg):
        now = time.monotonic()
        if self.failed and now < self.next_due:
            self.defer("Retry after display fault", self.next_due)
            return "fault"
        state = "Shutting down" if shutting_down() else paper.state(status)
        rev = cfg["revision"]
        if (cfg.get("test") and self.rev is not None and rev != self.tested
                and state in ("Standby", *paper.ACTIVE_FACES)):
            state = "Testing"
        if self.writer and now - self.last >= IDLE:
            self.sleep()
        # Confirm both connections are absent using two separate collector
        # snapshots. A second read of the same cache is not confirmation.
        sample = status.get("observed_at")
        if state == "Standby" and self.face["state"] in paper.ACTIVE_FACES and sample is not None:
            if self.disconnect_sample is None:
                self.disconnect_sample = sample
            if sample == self.disconnect_sample:
                self.defer("Confirming disconnect")
                return "waiting"
        else:
            self.disconnect_sample = None
        identity = status.get("identity") or {}
        label = identity.get("callsign") or identity.get("name")
        # Respect the same single-client sharing rules as the visible dial.
        dial = paper.complications.Snapshot(status).dial("mode") if state == "Operating" else None
        link = paper.radio_link(status) if state in paper.ACTIVE_FACES else None
        event = (state != self.face["state"] or rev != self.rev or label != self.identity
                 or dial != self.dial or link != self.link)
        if not event and not self.failed:
            if state == "Standby":
                self.defer("Waiting for radio or client")
                return "active"
            if now < self.next_due:
                return "active"
        # Sleeping invalidates controller RAM, not the selected cadence.
        # The sixth changed frame reloads both planes instead of waiting 180 s.
        if now < self.last + WRITE_GUARD:
            self.defer("Panel settling", self.last + WRITE_GUARD)
            return "waiting"
        frame = (paper.test_frame(cfg["flip"]) if state == "Testing"
                 else paper.render(status, cfg, state))
        image = packed(frame)
        changed = self.failed or image != self.previous
        if changed:
            self.write(image, state, cfg["interval"])
        else:
            self.face["skipped"] += 1
            self.face["state"] = state
        self.rev = rev
        self.identity = label
        self.dial = dial
        self.link = link
        if cfg.get("test"):
            self.tested = rev
        # Count from the start of the operation so SPI latency does not
        # accumulate. The independent guard always runs from completion.
        interval = cfg["interval"]
        delay = interval
        if interval == 15:
            delay = 15 - ((time.time() - 1) % 15)
            if delay < WRITE_GUARD:
                delay += 15
            self.next_due = time.monotonic() + delay
        else:
            self.next_due = max(now + interval, self.last + WRITE_GUARD)
        if state == "Standby":
            self.defer("Waiting for radio or client")
        else:
            self.defer("Scheduled check" if changed else "Image unchanged", self.next_due)
        return "testing" if state == "Testing" else "active"


def serve(read):
    with LAST.with_name("panel.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run_panel(read)


ERRORS = (OSError, ValueError, RuntimeError, ImportError, TypeError, KeyError, AttributeError)


def run_panel(read):
    schedule = Schedule(elapsed_guard())
    stopping = False

    def stop(*_):
        nonlocal stopping
        stopping = True

    previous = signal.signal(signal.SIGTERM, stop)
    try:
        previous_mode = None
        while not stopping:
            mode = None
            try:
                if schedule.failed and time.monotonic() < schedule.next_due:
                    # Keep reporting without repeatedly touching a failing device.
                    state = "fault"
                    mode = previous_mode
                else:
                    prefs = hardware_settings.current(writable=True)
                    mode = prefs.get("mode")
                    cfg = paper.current()
                    if not cfg or prefs.get("state") != "known":
                        raise ValueError
                    if mode == "configured":
                        state = schedule.tick(read(), cfg)
                    else:
                        schedule.sleep()
                        state = "paused"
                        schedule.defer("Display paused")
            except ERRORS as exc:
                schedule.fault(exc)
                state = "fault"
            previous_mode = mode
            record = dict(monotonic=time.monotonic(), backend="epd-v4", state=state,
                          mode=mode, revision=schedule.rev, light="unsupported", buttons="missing",
                          face=schedule.face)
            atomic(hardware_settings.REPORT, json.dumps(record), 0o644)
            if not stopping:
                time.sleep(min(2, max(.25, schedule.next_due - time.monotonic()))
                           if schedule.next_due > time.monotonic() else 2)
    except KeyboardInterrupt:
        pass
    finally:
        # Service restart and host shutdown both send SIGTERM. Only the
        # authorised worker can request a shutdown image. Never wait out a guard.
        with suppress(*ERRORS):
            if shutting_down() and hardware_settings.current(writable=True).get("mode") == "configured":
                schedule.tick(read(), paper.current())
        with suppress(*ERRORS):
            schedule.sleep()
        signal.signal(signal.SIGTERM, previous)
