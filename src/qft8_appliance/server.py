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
#  Purpose:     Serve the console, bounded preferences and shared snapshot.
#
# =============================================================================

import json
import base64
import io
import shutil
from . import paper
import subprocess
import ipaddress
import socket
import os
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from pathlib import Path

from .status import ROOT, collect
from . import qualification, browser_settings, identity, hardware_settings, power_settings

XTERM = Path("/usr/share/javascript/xterm")
FILES = {
    "/terminal/login": ("web/login.html", "text/html; charset=utf-8"),
    "/terminal.js": ("web/terminal.js", "text/javascript"),
    "/terminal.css": ("web/terminal.css", "text/css"),
    "/xterm.js": (XTERM/"xterm.js", "text/javascript"),
    "/fit.js": (XTERM/"addons/fit/xterm-addon-fit.js", "text/javascript"),
    "/xterm.css": (XTERM/"xterm.css", "text/css"),
    "/": ("web/index.html", "text/html; charset=utf-8"),
    "/app.js": ("web/app.js", "text/javascript; charset=utf-8"),
    "/style.css": ("web/style.css", "text/css; charset=utf-8"),
    "/tokens.css": ("assets/brand/tokens.css", "text/css; charset=utf-8"),
    "/icon.svg": ("assets/brand/icon.svg", "image/svg+xml"),
    "/licence": ("LICENSE", "text/plain; charset=utf-8"),
    **{"/"+name: ("docs/manual/"+name, "image/png")
       for name in ("instruments.png", "station-map.png", "panel-overview.png", "panel-radio.png",
                    "panel-network.png", "panel-system.png", "panel-power.png")},
    "/guide.js": ("docs/manual/guide.js", "text/javascript; charset=utf-8"),
    **{"/"+asset.name: ("docs/manual/"+asset.name, "image/png")
       for asset in (ROOT / "docs/manual").glob("*.png") if asset.is_file() and not asset.is_symlink()},
    "/guide.css": ("docs/manual/guide.css", "text/css; charset=utf-8"),
    **{"/"+name: ("docs/manual/"+name, "application/pdf" if name.endswith(".pdf") else "application/epub+zip")
       for name in ("qFT8PiBridge-manual-A4.pdf", "qFT8PiBridge-manual-Letter.pdf", "qFT8PiBridge-manual.epub")},
    "/manual": ("docs/manual/index.html", "text/html; charset=utf-8"),
}
REPORT_LOCK = threading.Lock()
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
            started = time.monotonic()
            data = collect()
            json.dumps(data, allow_nan=False)
            snapshot = (started, data)
        except Exception as exc:
            snapshot = None
            print("Status collection failed:", type(exc).__name__, flush=True)
        try:
            if snapshot is None:
                SNAPSHOT_PATH.unlink(missing_ok=True)
            else:
                write_snapshot(snapshot)
        except OSError as exc:
            print("Display snapshot failed:", type(exc).__name__, flush=True)
        time.sleep(3)


def current():
    item = snapshot
    age = time.monotonic() - item[0] if item else -1
    if not item or type(item[0]) not in (int, float) or not 0 <= age <= 12:
        return {"schema": 1, "availability": "unavailable"}
    return dict(item[1], availability="current",
                age_seconds=round(age, 1))


def allowed_origin(host, origin, local, peer):
    """Reject cross-site browser writes and arbitrary DNS-rebinding hostnames."""
    if not host or not origin or origin.lower() != "http://" + host.lower():
        return False
    return allowed_host(host, local, peer)


def allowed_host(host, local, peer):
    address, port = local[:2]
    name = socket.gethostname().lower().rstrip(".")
    hosts = {f"{address}:{port}", f"{name}:{port}", f"{name}.local:{port}"}
    if address == "127.0.0.1":
        hosts.add(f"localhost:{port}")
    if host.lower() not in hosts:
        return False
    try:
        ip = ipaddress.IPv4Address(peer[0])
        return any(ip in ipaddress.IPv4Network(net) for net in
                   ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16",
                    "169.254.0.0/16", "127.0.0.0/8"))
    except ValueError:
        return False


def maintenance(payload):
    if not isinstance(payload, dict) or payload.get("component") not in ("os", "bridge", "appliance"):
        raise ValueError("Invalid component")
    if payload.get("action") not in ("check", "install", "recover"):
        raise ValueError("Invalid action")
    return worker(payload, 4)


def password(payload):
    if (not isinstance(payload, dict) or set(payload) != {"target", "password"}
            or payload["target"] not in ("hotspot", "bridge")
            or not isinstance(payload["password"], str)):
        raise ValueError("Invalid password request")
    return worker(dict(payload, action="password"), 210)


def worker(payload, timeout):
    request = json.dumps(payload, separators=(",", ":")).encode() + b"\n"
    if len(request) > (16384 if payload.get("action") == "bridge-profile" else 512):
        raise ValueError("Invalid update request")
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(timeout)
        client.connect("/run/qft8-updates.sock")
        client.sendall(request)
        result = json.loads(client.makefile("rb").readline(4194304 if payload.get("action") == "support" else 65536 if payload.get("action") == "bridge-profile" else 1024))
    if "error" in result:
        raise browser_settings.Conflict(result["error"])
    return result


def station_control(payload):
    if not isinstance(payload, dict) or payload.get("action") not in ("control","confirm-network"):
        raise ValueError
    return worker(payload, 200)


def unique_fields(pairs):
    values = dict(pairs)
    if len(values) != len(pairs):
        raise ValueError("Duplicate field")
    return values


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path not in ("/api/installation-log", "/api/control", "/api/hardware-check", "/api/support", "/api/paper-preview", "/api/settings/paper", "/api/settings/display", "/api/settings/identity", "/api/settings/light", "/api/settings/hardware", "/api/settings/power", "/api/settings/bridge", "/api/settings/password", "/api/updates"):
            self.send_error(501)
            return
        if self.path != "/api/updates" and not browser_settings.enabled():
            self.send_error(403)
            return
        if (len(self.headers.get_all("Host", [])) != 1
                or len(self.headers.get_all("Origin", [])) != 1
                or not allowed_origin(self.headers.get("Host"), self.headers.get("Origin"),
                                      self.connection.getsockname(), self.client_address)):
            self.send_error(403)
            return
        if (self.headers.get_all("Content-Type") != ["application/json"]
                or "Transfer-Encoding" in self.headers
                or len(self.headers.get_all("Content-Length", [])) != 1):
            self.send_error(415)
            return
        try:
            size = self.headers["Content-Length"]
            if not size.isascii() or not size.isdecimal():
                raise ValueError("Invalid length")
            length = int(size)
            if not 0 < length <= (15872 if self.path == "/api/settings/bridge" else 512):
                self.send_error(413)
                return
            raw = self.rfile.read(length)
            if len(raw) != length:
                raise ValueError("Incomplete body")
            payload = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields)
            if not isinstance(payload, dict):
                raise ValueError("Expected object")
            json.dumps(payload, allow_nan=False)
            if self.path == "/api/paper-preview":
                if not REPORT_LOCK.acquire(blocking=False):
                    self.send_error(429)
                    return
                try:
                    frame = paper.preview(current(), payload)
                    output = io.BytesIO()
                    frame.save(output, format="PNG")
                    self.send_data(output.getvalue(), "image/png")
                except (ImportError, OSError):
                    self.send_error(503)
                finally:
                    REPORT_LOCK.release()
                return
            if self.path == "/api/hardware-check":
                if set(payload) != {"case"} or payload["case"] not in qualification.CASES:
                    raise ValueError
                if not REPORT_LOCK.acquire(blocking=False):
                    self.send_error(429)
                    return
                try:
                    data = qualification.report(payload["case"], [current()])
                    blob = qualification.archive(data)
                finally:
                    REPORT_LOCK.release()
                self.send_data(blob, "application/zip")
                return
            if self.path == "/api/settings/bridge" and not browser_settings.enabled():
                raise ValueError("Bridge settings unavailable")
            if self.path == "/api/installation-log":
                if payload != {"download": True}:
                    raise ValueError
                path = Path("/var/log/qft8-install/summary.log")
                with path.open("rb") as stream:
                    self.send_data(stream.read(65536), "text/plain")
                return
            if self.path == "/api/support":
                if set(payload) != {"collect"} or payload["collect"] is not True:
                    raise ValueError
                data = worker({"action":"support"}, 60)
                self.send_data(base64.b64decode(data["archive"],validate=True), "application/zip")
                return
                return
            result = {"/api/control": station_control, "/api/updates": maintenance,
                      "/api/settings/password": password,
                      "/api/settings/identity": identity.change,
                      "/api/settings/display": browser_settings.change,
                      "/api/settings/paper": paper.change,
                      "/api/settings/light": hardware_settings.change_light,
                      "/api/settings/hardware": hardware_settings.change,
                      "/api/settings/power": power_settings.change,
                      "/api/settings/bridge": lambda data: worker(
                          {"action": "bridge-profile", "settings": data}, 180)}[self.path](payload)
        except browser_settings.Conflict as exc:
            self.send_data(json.dumps({"error": str(exc)}).encode(), "application/json", 409)
            return
        except browser_settings.TooSoon as exc:
            self.send_data(json.dumps({"error": str(exc)}).encode(), "application/json", 429)
            return
        except (ValueError, TypeError, KeyError, UnicodeError, RecursionError):
            self.send_data(b'{"error":"Invalid settings or unavailable configuration"}',
                           "application/json", 400)
            return
        except (OSError, subprocess.SubprocessError):
            self.send_data(b'{"error":"Settings could not be saved"}', "application/json", 503)
            return
        # A network confirmation revision can contain part of a trial token.
        print("Request accepted:", self.path, flush=True)
        self.send_data(json.dumps(result).encode(), "application/json")

    def do_GET(self):
        if (len(self.headers.get_all("Host", [])) != 1
                or not allowed_host(self.headers["Host"], self.connection.getsockname(), self.client_address)):
            self.send_error(403)
            return
        if self.path == "/terminal/session":
            from .terminal import upgrade
            upgrade(self)
            return
        if self.path == "/api/status":
            self.send_data(json.dumps(current()).encode(), "application/json")
        elif self.path == "/api/paper-catalogue":
            self.send_data(json.dumps(paper.complications.catalogue(current())).encode(), "application/json")
        elif self.path == "/health":
            data = current()
            self.send_data(json.dumps({"status": data["availability"],
                                       "version": data.get("appliance_version"),
                                       "revision": (ROOT / "REVISION").read_text().strip()
                                       if (ROOT / "REVISION").is_file() else None}).encode(),
                           "application/json",
                           200 if data["availability"] == "current" else 503)
        elif self.path in FILES:
            path, mime = FILES[self.path]
            try:
                stream = (ROOT / path).open("rb")
            except OSError:
                self.send_error(404)
                return
            with stream:
                self.headers_for(os.fstat(stream.fileno()).st_size, mime, 200)
                try:
                    shutil.copyfileobj(stream, self.wfile, length=65536)
                except (ConnectionError, TimeoutError):
                    # Navigation or a cancelled download closes the socket.
                    return
        else:
            self.send_error(404)

    def send_data(self, data, mime, status=200):
        self.headers_for(len(data), mime, status)
        self.wfile.write(data)

    def headers_for(self, length, mime, status):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        if self.path == "/api/installation-log" and mime == "text/plain":
            self.send_header("Content-Disposition", 'attachment; filename="qFT8-install.log"')
        if mime == "application/zip":
            name = "hardware" if self.path == "/api/hardware-check" else "support"
            self.send_header("Content-Disposition", f'attachment; filename="qFT8-{name}.zip"')
        self.send_header("Content-Length", str(length))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        if self.path == "/terminal/login":
            self.send_header("Content-Security-Policy",
                "default-src 'self'; style-src 'self' 'unsafe-inline'; base-uri 'none'; "
                "form-action 'none'; frame-ancestors 'self'; object-src 'none'")
            self.end_headers()
            return
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; img-src 'self' blob:; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
        self.end_headers()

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
