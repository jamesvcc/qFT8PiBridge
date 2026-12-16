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
#  Purpose:     Translate optional physical inputs into display actions.
#
# =============================================================================

"""Optional GPIO input adapter and hardware-independent gesture handling."""

import json
import re
from pathlib import Path

ACTIONS = ("previous", "next", "pause", "sleep", "overview", "none", "network")


def input_profile(path):
    config = json.loads(Path(path).read_text())
    if set(config) != {"gpiochip", "a", "b", "active_low", "actions"}:
        raise ValueError("Input profile fields do not match the documented schema.")
    if not isinstance(config["gpiochip"], str) or not re.fullmatch(
            r"/dev/gpiochip\d+", config["gpiochip"]):
        raise ValueError("Invalid input GPIO chip.")
    pins = (config["a"], config["b"])
    if any(type(p) is not int or not 0 <= p < 64 for p in pins) or pins[0] == pins[1]:
        raise ValueError("Two distinct GPIO input offsets are required.")
    if type(config["active_low"]) is not bool:
        raise ValueError("active_low must be a boolean.")
    actions = config["actions"]
    if set(actions) != {"a_short", "b_short", "a_long", "b_long", "both"} or any(
            action not in ACTIONS or (action == "network" and key.endswith("_short"))
            for key, action in actions.items()):
        raise ValueError("Invalid display input actions.")
    return config


class Gestures:
    """Debounce and recognise one action per press or two-button chord."""

    def __init__(self, actions, debounce=.05, long_press=1.0):
        self.actions = actions
        self.debounce = debounce
        self.long_press = long_press
        self.raw = self.stable = (False, False)
        self.changed = 0
        self.started = None
        self.chord = False
        self.fired = False
        self.button = None

    def update(self, pressed, now):
        pressed = tuple(pressed)
        if pressed != self.raw:
            self.raw, self.changed = pressed, now
        if now - self.changed >= self.debounce and self.stable != self.raw:
            old, self.stable = self.stable, self.raw
            if any(self.stable) and not any(old):
                self.started, self.chord, self.fired = now, False, False
                self.button = "a" if self.stable[0] else "b"
            if all(self.stable) and not self.chord:
                self.started = now
                self.chord = True
            if self.chord and any(self.stable) and not all(self.stable):
                # A partial release cancels the chord until both inputs are up.
                self.fired = True
            if not any(self.stable) and self.started is not None:
                result = None
                if not self.fired:
                    key = "both" if self.chord else self.button + (
                        "_long" if now - self.started >= self.long_press else "_short")
                    # A chord requires a deliberate hold, not simultaneous taps.
                    if not self.chord or now - self.started >= self.long_press:
                        result = self.actions[key]
                        if result == "network":
                            result = None  # Only fire while physically held.
                self.started = None
                return result
        # Fire a held gesture without waiting for release; do not repeat it.
        if self.started is not None and not self.fired and self.raw == self.stable and now - self.started >= self.long_press:
            if all(self.stable) or (any(self.stable) and not self.chord):
                self.fired = True
                return self.actions["both" if self.chord else self.button + "_long"]
        return None


class GPIOButtons:
    def __init__(self, config):
        import gpiod
        from gpiod.line import Bias, Direction, Value

        self.value = Value
        self.pins = (config["a"], config["b"])
        self.gestures = Gestures(config["actions"])
        settings = gpiod.LineSettings(
            direction=Direction.INPUT, active_low=config["active_low"],
            bias=Bias.PULL_UP if config["active_low"] else Bias.PULL_DOWN)
        self.lines = gpiod.request_lines(config["gpiochip"], consumer="qft8-buttons",
                                         config={self.pins: settings})

    def poll(self, now):
        states = self.lines.get_values(list(self.pins))
        return self.gestures.update([v == self.value.ACTIVE for v in states], now)

    def close(self):
        self.lines.release()


class Navigation:
    def __init__(self, pages, requested, interval, now):
        self.pages = pages
        self.index = pages.index(requested) if requested in pages else 0
        self.paused = requested != "auto"
        self.sleeping = False
        self.interval = interval
        self.changed = now

    @property
    def page(self):
        return self.pages[self.index]

    def tick(self, now):
        if not self.paused and not self.sleeping and now - self.changed >= self.interval:
            self.index = (self.index + 1) % len(self.pages)
            self.changed = now

    def act(self, action, now, can_sleep):
        if not action or action == "none":
            return
        if self.sleeping:
            self.sleeping = False
        elif action == "sleep" and can_sleep:
            self.sleeping = True
        elif action == "pause":
            self.paused = not self.paused
        elif action == "overview":
            self.index = 0
        elif action in ("previous", "next"):
            self.index = (self.index + (1 if action == "next" else -1)) % len(self.pages)
        self.changed = now
