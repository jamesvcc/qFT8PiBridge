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
#  Purpose:     Serve a small read-only console and shared snapshot.
#
# =============================================================================

import json
import os
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from pathlib import Path

from .status import ROOT, collect

FILES = {
    "/": ("web/index.html", "text/html; charset=utf-8"),
    "/app.js": ("web/app.js", "text/javascript; charset=utf-8"),
    "/style.css": ("web/style.css", "text/css; charset=utf-8"),
    "/tokens.css": ("assets/brand/tokens.css", "text/css; charset=utf-8"),
    "/icon.svg": ("assets/brand/icon.svg", "image/svg+xml"),
    "/manual": ("docs/manual/index.html", "text/html; charset=utf-8"),
}
snapshot = None
SNAPSHOT_PATH = Path("/run/qft8-appliance/status.json")


def write_snapshot(item):
    with tempfile.NamedTemporaryFile(dir=SNAPSHOT_PATH.parent, delete=False) as stream:
        temporary = Path(stream.name)
        os.fchmod(stream.fileno(), 0o644)
        stream.write(json.dumps({"monotonic": item[0], "status": item[1]}).encode())
    try:
        os.replace(temporary, SNAPSHOT_PATH)
    finally:
        temporary.unlink(missing_ok=True)


def poll():
    global snapshot
    while True:
        try:
            data = collect()
            snapshot = (time.monotonic(), data)
            write_snapshot(snapshot)
        except Exception as exc:
            print("Status collection failed:", type(exc).__name__, flush=True)
        time.sleep(3)


def current():
    item = snapshot
    if item is None or time.monotonic() - item[0] > 12:
        return {"schema": 1, "availability": "unavailable"}
    return dict(item[1], availability="current",
                age_seconds=round(time.monotonic() - item[0], 1))


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/api/status":
            self.send_data(json.dumps(current()).encode(), "application/json")
        elif self.path == "/health":
            data = current()
            self.send_data(json.dumps({"status": data["availability"]}).encode(),
                           "application/json",
                           200 if data["availability"] == "current" else 503)
        elif self.path in FILES:
            path, mime = FILES[self.path]
            self.send_data((ROOT / path).read_bytes(), mime)
        else:
            self.send_error(404)

    def send_data(self, data, mime, status=200):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; object-src 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(data)

    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def log_message(self, *_):
        pass


class LimitedServer(ThreadingHTTPServer):
    slots = threading.BoundedSemaphore(8)

    def process_request(self, request, address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, address)
        except BaseException:
            self.slots.release()
            raise

    def process_request_thread(self, request, address):
        try:
            super().process_request_thread(request, address)
        finally:
            self.slots.release()


if __name__ == "__main__":
    threading.Thread(target=poll, daemon=True).start()
    LimitedServer(("0.0.0.0", 8080), Handler).serve_forever()
