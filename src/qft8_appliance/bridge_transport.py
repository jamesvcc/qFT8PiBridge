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
#  Purpose:     Classify bridge sockets for safe maintenance.
#
# =============================================================================

"""Shared by the console and a separately installed, root-owned worker copy."""

import ipaddress

PORT = 13498


def endpoint():
    import json
    from pathlib import Path
    try:
        return json.loads(Path("/run/qft8-bridge-api.json").read_text())
    except FileNotFoundError:
        return dict(port=PORT, info_port=13502)


def sockets():
    return ("ss", "-H", "-Otane", "sport = :" + str(endpoint()["port"]))


CLOSING = {"FIN-WAIT-1", "FIN-WAIT-2", "CLOSING", "LAST-ACK"}


def peer_address(endpoint):
    """Return only the numeric address, including IPv4 mapped into IPv6."""
    host, _, port = endpoint.rpartition(":")
    if not port.isdecimal():
        return None
    try:
        address = ipaddress.ip_address(host.strip("[]").split("%", 1)[0])
    except ValueError:
        return None
    return str(getattr(address, "ipv4_mapped", None) or address)


def classify(raw):
    """Only ignore local teardown after the application released the socket."""
    listener, clients, peers, busy = False, 0, [], False
    for line in raw.splitlines():
        fields = line.split()
        if not fields:
            continue
        state = fields[0]
        if state == "LISTEN":
            listener = True
        elif state == "TIME-WAIT":
            continue
        elif state in CLOSING and "ino:0" in fields[5:]:
            # A half-close can still have a live file descriptor. A missing
            # inode field is not evidence that the application released it.
            continue
        else:
            busy = True
            if state in ("ESTAB", "ESTABLISHED"):
                clients += 1
                address = peer_address(fields[4]) if len(fields) >= 5 else None
                if address and address not in peers and len(peers) < 8:
                    peers.append(address)
    return dict(listener=listener, connections=clients, peers=peers,
                idle=listener and not busy, port=endpoint()["port"])
