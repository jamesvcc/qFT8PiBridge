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
#  Purpose:     Format reviewed snapshot values for Radio Face.
#
# =============================================================================

"""Radio Complications. No radio, audio, network or display access.

Each row supplies the verbal label, compatible regions, accessible description,
example and formatter. The formatter declares its source via Snapshot and fixes
precision. All rows inherit the collector's current-only policy (12 s maximum),
the face's refresh opportunity and the same unavailable marker. No row polls.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from ipaddress import IPv4Address
from typing import Callable
from .instrumentation import compact

UNKNOWN = "—"
ALL = "ABCDEF"
WIDE = "ABC"
API = "Upstream API required"


def mapping(value):
    return value if isinstance(value, dict) else {}


def known(record):
    record = mapping(record)
    if record.get("state", "known") == "known":
        return record.get("value")


def number(value, low=-1e9, high=1e9):
    if type(value) in (int, float) and low <= value <= high:
        return value


def word(value):
    if isinstance(value, str) and value.isprintable():
        return value.strip()[:96] or None


def minutes(value):
    if number(value, 0) is not None:
        hours, mins = divmod(int(value), 60)
        return f"{hours}h {mins:02}m" if hours < 100 else f"{hours // 24} days"


def fmt(value, pattern, low=-1e9, high=1e9):
    if number(value, low, high) is not None:
        return pattern.format(value)


class Snapshot:
    def __init__(self, status):
        s = mapping(status)
        if s.get("availability") != "current":
            s = {}
        self.info = i = mapping(known(s.get("information_server")))
        self.instruments = mapping(s.get("radio_instruments"))
        n = i.get("clients")
        self.count = n if type(n) is int and 0 <= n < 10**15 else None
        self.radio = r = i if self.count == 1 and i.get("sharing") is True else {}
        self.tx = i.get("keyed") is True or r.get("activity") == "transmitting"
        self.encrypt = {"on": "Encrypted", "off": "Plain"}.get(word(i.get("encryption")))
        self.level = None if i.get("input_open") is False else number(r.get("level_dbfs"), -999, 0)
        self.link = mapping(known(s.get("connection")))
        self.dbm = number(known(s.get("wifi_dbm")), -127, -1) if self.link.get("mode") == "Wi-Fi" else None
        self.sync = known(s.get("clock"))
        self.stamp = number(s.get("observed_at"), 0, 2**34) if self.sync == "yes" else None
        self.power = mapping(known(s.get("power")))
        self.system = mapping(s.get("system"))
        identity = mapping(s.get("identity"))
        self.identity = identity if identity.get("state") == "known" else {}
        self.hostname = word(s.get("hostname"))
        self.demo = s is DEMO

    def rf(self, key, history=False):
        value = compact(self.instruments.get(key), history=history)
        return ("Last " if history else "TX ") + value if value is not None else None

    def clients(self):
        if self.count is not None:
            return "1 client" if self.count == 1 else f"{self.count} clients"

    def client(self):
        if self.count is not None:
            return self.clients() + " · " + (self.encrypt or "Encryption ?")

    def dial(self, prefix=None):
        hz = self.radio.get("frequency_hz")
        label = word(self.radio.get(prefix))
        if type(hz) is int and 0 < hz < 10**15:
            freq = f"{hz / 1e6:.6f}".rstrip("0").rstrip(".") + " MHz"
            return f"{label} · {freq}" if label else freq
        if label:
            return f"{label} · {UNKNOWN}"

    def activity(self):
        if self.tx:
            return "TX"
        if self.info.get("keyed") is False:
            return {"receiving": "RX", "decoding": "Decoding", "idle": "Idle"}.get(word(self.radio.get("activity")))

    def armed(self):
        if self.tx:
            return "TX"
        if self.radio.get("tx_armed") is True:
            return "Armed"
        if self.info.get("keyed") is False and self.radio.get("tx_armed") is False:
            return "Disarmed"

    def slot(self):
        if self.stamp is not None and self.radio.get("mode") == "FT8":
            return "Odd" if int(self.stamp // 15) % 2 else "Even"

    def audio(self):
        if self.radio.get("clipping") is True:
            return "Clipping"
        if self.info.get("input_open") is False:
            return "Closed"
        if self.level is not None and self.radio.get("clipping") is False:
            return "No clip"

    def address(self):
        address = word(self.link.get("address"))
        if address:
            try:
                return str(IPv4Address(address))
            except ValueError:
                return None

    def time(self, pattern, local=False):
        if self.stamp is not None:
            instant = datetime.fromtimestamp(self.stamp, timezone.utc)
            # Keep the demonstration independent of the host time zone.
            if local and not self.demo:
                instant = instant.astimezone()
            return instant.strftime(pattern)


@dataclass(frozen=True)
class Item:
    id: str
    name: str
    group: str
    slots: str
    description: str
    read: Callable | None
    blocked: str = ""

    def show(self, sample):
        result = self.read(sample) if self.read else None
        return UNKNOWN if result is None and self.id != "meter" else result


ITEMS = (
    Item("off", "Off", "Layout", ALL, "Leave this area clear.", lambda s: ""),
    Item("client", "Client and encryption", "Client", WIDE, "qFT8 sessions and bridge encryption.", Snapshot.client),
    Item("count", "Client count", "Client", WIDE, "Operating clients only.", Snapshot.clients),
    Item("connected", "Client connection", "Client", ALL, "Session reported by qFT8.",
         lambda s: None if s.count is None else "Connected" if s.count else "Offline"),
    Item("client_version", "Client version", "Client", WIDE, "Single connected app version.",
         lambda s: word(s.info.get("client_version")) if s.count == 1 else None),
    Item("client_device", "Client platform", "Client", WIDE, "Device type is not reported.", None, API),
    Item("encryption", "Encryption", "Client", ALL, "qFT8 link only. Console HTTP is plain.", lambda s: s.encrypt),
    Item("frequency", "Frequency", "Radio", WIDE, "Shared dial in MHz.", Snapshot.dial),
    Item("band", "Band", "Radio", ALL, "Band reported by the client.", lambda s: word(s.radio.get("band"))),
    Item("mode", "Operating mode", "Radio", ALL, "Digital mode from the client.", lambda s: word(s.radio.get("mode"))),
    Item("radio_mode", "Radio mode", "Radio", ALL, "Transceiver mode.", lambda s: word(s.radio.get("radio_mode"))),
    Item("band_dial", "Band and frequency", "Radio", WIDE, "Shared band and dial.", lambda s: s.dial("band")),
    Item("dial", "Mode and frequency", "Radio", WIDE, "Shared operating mode and dial.", lambda s: s.dial("mode")),
    Item("radio", "Connected radio", "Radio", WIDE, "Shared radio model.", lambda s: word(s.radio.get("model"))),
    Item("rf_power", "TX RF output", "RF", ALL, "Latest observed TX-only radio power in watts.", lambda s: s.rf("power_w")),
    Item("rf_swr", "TX SWR", "RF", ALL, "Latest observed SWR during TX.", lambda s: s.rf("swr")),
    Item("last_rf_power", "Last TX power", "RF", ALL, "Last valid TX sample observed within 120 seconds in the same session and dial.", lambda s: s.rf("power_w", True)),
    Item("last_rf_swr", "Last TX SWR", "RF", ALL, "Last valid TX SWR observed within 120 seconds in the same session and dial.", lambda s: s.rf("swr", True)),
    Item("radio_voltage", "Radio supply voltage", "RF", ALL, "The verified API does not expose radio supply voltage.", None, API),
    Item("radio_current", "Radio supply current", "RF", ALL, "The verified API does not expose radio supply current.", None, API),
    Item("radio_input_power", "Radio input power", "RF", ALL, "No contemporaneous supply measurements are exposed.", None, API),
    Item("cat", "CAT connection", "Radio", WIDE, "Client radio control status.",
         lambda s: "CAT connected" if s.radio.get("cat") == "ok" else word(s.radio.get("cat"))),
    Item("activity", "RX and TX", "Radio", ALL, "Last activity. Never an RF interlock.", Snapshot.activity),
    Item("armed", "TX status", "Radio", ALL, "Reported TX takes priority over arming.", Snapshot.armed),
    Item("permission", "TX permission", "Radio", ALL, "Arming cannot establish permission.", None, API),
    Item("slot", "FT8 slot", "Radio", ALL, "Pi clock parity when sampled. Not a TX timer.", Snapshot.slot),
    Item("decodes", "Decode count", "Radio", WIDE, "Messages decoded in the last slot.",
         lambda s: fmt(s.radio.get("slot_decodes"), "{:.0f} decoded", 0)),
    Item("meter", "Audio input meter", "Audio", "B", "Last sampled dBFS, not an interval peak.", lambda s: s.level),
    Item("level", "Audio level", "Audio", WIDE, "Latest input relative to digital full scale.",
         lambda s: fmt(s.level, "{:.1f} dBFS")),
    Item("peak", "Audio peak", "Audio", WIDE, "The bridge does not supply an interval peak.", None, API),
    Item("audio_status", "Audio status", "Audio", ALL, "Clipping only when qFT8 reports it.", Snapshot.audio),
    Item("device", "Audio device", "Audio", WIDE, "Input device reported by qFT8.",
         lambda s: word(s.info.get("input_device"))),
    Item("wifi", "Wi-Fi signal", "Network", ALL, "Single Wi-Fi interface in client mode.",
         lambda s: fmt(s.dbm, "{:.0f} dBm")),
    Item("bars", "Wi-Fi bars", "Network", ALL, "Four steps at −80, −70 and −60 dBm.",
         lambda s: f"{1 + sum(s.dbm >= n for n in (-80, -70, -60))}/4" if s.dbm is not None else None),
    Item("network", "Network mode", "Network", ALL, "Current connection type.", lambda s: word(s.link.get("mode"))),
    Item("ip", "IP address", "Network", WIDE, "Retained IPv4 address. Keep the screen private.", Snapshot.address),
    Item("hostname", "Hostname", "Network", WIDE, "Pi hostname.", lambda s: s.hostname),
    Item("ethernet", "Ethernet", "Network", ALL, "Only confirmed when the selected link is Ethernet.",
         lambda s: "Connected" if s.link.get("mode") == "Ethernet" else None),
    Item("utc", "UTC time", "Time", ALL, "UTC at the synchronised Pi sample.", lambda s: s.time("%H:%M UTC")),
    Item("local", "Local time", "Time", ALL, "Pi local time when synchronised.", lambda s: s.time("%H:%M", True)),
    Item("clock", "Clock synchronisation", "Time", ALL, "Pi synchronisation, separate from client time.",
         lambda s: {"yes": "In sync", "no": "No sync"}.get(word(s.sync))),
    Item("offset", "Client clock offset", "Time", WIDE, "Signed client offset in milliseconds.",
         lambda s: fmt(s.radio.get("offset_ms"), "{:+.0f} ms")),
    Item("date", "Date", "Time", ALL, "UTC date at the Pi sample.", lambda s: s.time("%d %b")),
    Item("battery", "Battery charge", "Pi battery", ALL, "UPS charge estimate.",
         lambda s: fmt(s.power.get("battery_percent"), "~{:.0f}%", 0, 100)),
    Item("runtime", "Estimated runtime", "Pi battery", WIDE, "UPS runtime estimate, excluding the radio.",
         lambda s: "~" + minutes(s.power["runtime_minutes"]) if number(s.power.get("runtime_minutes"), 0) is not None else None),
    Item("voltage", "Battery voltage", "Pi battery", ALL, "UPS bus voltage.",
         lambda s: fmt(s.power.get("bus_voltage_v"), "{:.2f} V", 0, 99)),
    Item("current", "Battery current", "Pi battery", WIDE, "Negative when discharging.",
         lambda s: fmt(s.power.get("battery_current_ma"), "{:+.0f} mA")),
    Item("power", "Battery power", "Pi battery", WIDE, "Estimated magnitude of the UPS battery flow.",
         lambda s: fmt(abs(n), "~{:.2f} W") if (n := number(s.power.get("battery_power_w_estimate"))) is not None else None),
    Item("charging", "Charging status", "Pi battery", WIDE, "Direction of UPS battery current.",
         lambda s: {"charging": "Charging", "discharging": "Discharging", "near_zero": "Steady"}.get(word(s.power.get("direction")))),
    Item("temperature", "CPU temperature", "System", ALL, "Pi thermal sensor.",
         lambda s: fmt(known(s.system.get("temperature_c")), "{:.0f}°C", -99, 199)),
    Item("cpu", "CPU utilisation", "System", ALL, "Pi CPU busy time between samples.",
         lambda s: fmt(known(s.system.get("cpu_percent")), "{:.0f}%", 0, 100)),
    Item("uptime", "System uptime", "System", WIDE, "Elapsed time since Pi boot.",
         lambda s: minutes(known(s.system.get("uptime_minutes")))),
    Item("callsign", "Operator callsign", "Station", WIDE, "Configured display callsign.",
         lambda s: word(s.identity.get("callsign"))),
    Item("station", "Station callsign", "Station", WIDE, "No independent station callsign.", None, "Unsupported"),
    Item("grid", "Grid locator", "Station", ALL, "No location in the reviewed snapshot.", None, "Unsupported"),
    Item("name", "Appliance name", "Station", WIDE, "Configured display name.",
         lambda s: word(s.identity.get("name"))),
)


# Bottom-row captions use a tighter width than the spoken picker labels.
CAPTIONS = {item.id: item.name for item in ITEMS}
CAPTIONS.update(connected="Client", mode="Mode", radio_mode="Rig mode",
                activity="Activity", armed="TX", audio_status="Audio",
                wifi="Wi-Fi", network="Link", clock="Pi clock", battery="Pi charge",
                voltage="Pi volts", temperature="CPU temp", cpu="CPU load",
                rf_power="RF power TX", rf_swr="SWR TX", last_rf_power="Last power", last_rf_swr="Last SWR")


def choices():
    return {item.id: item.slots for item in ITEMS if not item.blocked}


def values(status, selected=None):
    sample = Snapshot(status)
    return {item.id: item.show(sample) for item in ITEMS
            if not item.blocked and (selected is None or item.id in selected)}


def incompatible(status, item_id):
    return (mapping(mapping(status).get("power")).get("state") in
            ("autonomous", "not_configured", "disabled") and
            any(item.group == "Pi battery" and item.id == item_id for item in ITEMS))


def catalogue(status):
    live = values(status)
    ups = mapping(mapping(status).get("power")).get("state")
    rows = []
    for item in ITEMS:
        available = "Unavailable" if live.get(item.id) in (UNKNOWN, None) else "Available"
        if item.group == "Pi battery" and ups in ("not_configured", "disabled", "autonomous"):
            available = "No battery telemetry" if ups == "autonomous" else "UPS required"
        rows.append(dict(id=item.id, name=item.name, group=item.group, slots=item.slots,
                         description=item.description, example=EXAMPLES[item.id],
                         availability=item.blocked or available))
    return rows


def _known(value):
    return dict(state="known", value=value)


DEMO = dict(
    availability="current", observed_at=1797857100, clock=_known("yes"),
    bridge=dict(process=_known("active"), tcp_connections=_known(1)),
    radio=dict(serial_candidates=_known(["ttyACM0"])),
    identity=dict(state="known", callsign="M0ABC", name="Field Bridge"),
    information_server=_known(dict(
        health="ok", clients=1, listening=True, sharing=True, serial_open=True, encryption="on",
        client_version="3.48", keyed=False, tx_armed=False, mode="FT8", radio_mode="USB-D",
        frequency_hz=14074000, band="20 m", model="QMX+", cat="ok", activity="receiving",
        slot_decodes=24, level_dbfs=-42, clipping=False, input_device="QMX USB",
        input_open=True, offset_ms=12)),
    wifi_dbm=_known(-45), connection=_known(dict(mode="Wi-Fi", address="192.0.2.42")),
    hostname="qFT8-Field",
    power=_known(dict(battery_percent=78, runtime_minutes=134, bus_voltage_v=4.03,
                      battery_current_ma=-382, battery_power_w_estimate=-1.54, direction="discharging")),
    system=dict(temperature_c=_known(48), cpu_percent=_known(12), uptime_minutes=_known(202)))
_EXAMPLE = Snapshot(DEMO)
EXAMPLES = {item.id: str(item.show(_EXAMPLE)) for item in ITEMS}
EXAMPLES.update(meter="−42 dBFS", ethernet="Connected", off="Blank",
                rf_power="TX 4.8 W", rf_swr="TX 1.3:1", last_rf_power="Last 4.8 W", last_rf_swr="Last 1.3:1")
