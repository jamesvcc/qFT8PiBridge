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
#  Purpose:     Support the isolated Pi terminal.
#
# =============================================================================

"""One authenticated PTY, independent of the appliance HTTP service."""
import asyncio
import ipaddress
import os
from pathlib import Path
import ssl
import time

import asyncssh
from aiohttp import web, WSMsgType

ROOT = Path(__file__).resolve().parent
XTERM = Path('/usr/share/javascript/xterm')
FILES = {'/': ROOT/'index.html', '/terminal.css': ROOT/'terminal.css',
         '/terminal.js': ROOT/'terminal.js', '/xterm.js': XTERM/'xterm.js',
         '/xterm.css': XTERM/'xterm.css', '/fit.js': XTERM/'addons/fit/xterm-addon-fit.js'}
NETWORKS = tuple(map(ipaddress.ip_network, ('10.0.0.0/8', '172.16.0.0/12',
                                            '192.168.0.0/16', '127.0.0.0/8')))


async def relay(ws, process):
    async def output():
        while chunk := await process.stdout.read(16384):
            await ws.send_bytes(chunk)

    async def keyboard():
        while True:
            msg = await ws.receive(timeout=600)
            if msg.type == WSMsgType.BINARY:
                process.stdin.write(msg.data)
                await process.stdin.drain()
            elif msg.type == WSMsgType.TEXT:
                cols, rows = map(int, msg.data.split())
                if not (2 <= cols <= 600 and 1 <= rows <= 300):
                    return
                process.change_terminal_size(cols, rows)
            else:
                return

    tasks = [asyncio.create_task(f()) for f in (keyboard, output)]
    try:
        await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED, timeout=7200)
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


def application(host, user, keys):
    origin = 'https://' + host + ':8443'
    busy = False
    retry = 0

    @web.middleware
    async def guard(request, handler):
        if (not request.secure or request.host.lower() != host + ':8443'
                or not any(ipaddress.ip_address(request.remote) in net for net in NETWORKS)
                or request.query_string or request.method != 'GET'):
            raise web.HTTPForbidden()
        return await handler(request)

    async def assets(request):
        path = FILES.get(request.path)
        if path is None:
            raise web.HTTPNotFound()
        return web.Response(body=path.read_bytes(), content_type={
            '.html': 'text/html', '.js': 'application/javascript', '.css': 'text/css'
        }[path.suffix], headers={
            'Cache-Control': 'no-store', 'Referrer-Policy': 'no-referrer',
            'X-Content-Type-Options': 'nosniff', 'X-Frame-Options': 'DENY',
            'Content-Security-Policy': "default-src 'none'; script-src 'self'; "
            "style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; "
            "base-uri 'none'; form-action 'none'; connect-src wss://" + host + ':8443'
        })

    async def shell(request):
        nonlocal busy, retry
        if request.headers.getall('Origin', []) != [origin]:
            raise web.HTTPForbidden()
        if busy or time.monotonic() < retry:
            raise web.HTTPTooManyRequests()
        busy = True
        ws = web.WebSocketResponse(compress=False, heartbeat=25, max_msg_size=65536)
        try:
            await ws.prepare(request)
            first = await ws.receive(timeout=12)
            if first.type != WSMsgType.TEXT or not 1 <= len(first.data) <= 1024:
                return ws
            retry = time.monotonic() + 10
            async with asyncssh.connect(
                '127.0.0.1', port=22, username=user, password=first.data,
                known_hosts=keys, config=None, client_keys=None, agent_path=None,
                preferred_auth='password', kbdint_auth=False, connect_timeout=12,
                login_timeout=10, keepalive_interval=30
            ) as ssh:
                del first
                async with ssh.create_process(term_type='xterm-256color', encoding=None) as process:
                    retry = 0
                    await ws.send_str('ready')
                    await relay(ws, process)
        except (asyncssh.Error, OSError, ValueError, asyncio.TimeoutError):
            pass
        finally:
            busy = False
            if ws.prepared:
                await ws.close()
        return ws

    app = web.Application(middlewares=[guard])
    app.router.add_get('/session', shell)
    app.router.add_get('/{path:.*}', assets)
    return app


if __name__ == '__main__':
    credentials = Path(os.environ['CREDENTIALS_DIRECTORY'])
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.minimum_version = ssl.TLSVersion.TLSv1_2
    tls.load_cert_chain(credentials/'chain', credentials/'key')
    config = Path('/etc/qft8-terminal')
    host, user = (config/'account').read_text().split()
    web.run_app(application(host, user, str(config/'known_hosts')), host='0.0.0.0',
                port=8443, ssl_context=tls, access_log=None, shutdown_timeout=5)
