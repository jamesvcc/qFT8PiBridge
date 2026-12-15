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

"""One private-network WebSocket to a pinned loopback SSH login."""
import asyncio
from pathlib import Path
import threading
import time

LOCK = threading.Lock()
RETRY = 0
CONFIG = Path('/etc/qft8-console-login')


async def session(reader, writer, headers, user, keys):
    import asyncssh
    from wsproto import WSConnection, ConnectionType, events
    global RETRY
    ws = WSConnection(ConnectionType.SERVER)
    ws.initiate_upgrade_connection(headers, '/terminal/session')
    if not isinstance(next(ws.events()), events.Request):
        return

    async def send(event):
        writer.write(ws.send(event))
        await writer.drain()

    async def messages():
        pieces = []
        size = 0
        while chunk := await reader.read(8192):
            ws.receive_data(chunk)
            for event in ws.events():
                if isinstance(event, events.CloseConnection):
                    return
                if isinstance(event, events.Ping):
                    await send(event.response())
                if isinstance(event, (events.BytesMessage, events.TextMessage)):
                    size += len(event.data)
                    if size > 65536 or len(pieces) >= 256:
                        return
                    pieces.append(event.data)
                    if event.message_finished:
                        data = event.data[:0].join(pieces)
                        size, pieces = 0, []
                        yield data
                        del data

    await send(events.AcceptConnection())
    incoming = messages()
    password = await asyncio.wait_for(anext(incoming), 12)
    if not isinstance(password, str) or not 1 <= len(password) <= 1024:
        return
    RETRY = time.monotonic() + 10
    async with asyncssh.connect('127.0.0.1', port=22, username=user,
            password=password, known_hosts=keys, config=None, client_keys=None,
            agent_path=None, preferred_auth='password', kbdint_auth=False,
            connect_timeout=12, login_timeout=10) as ssh:
        del password
        async with ssh.create_process(term_type='xterm-256color', encoding=None) as process:
            RETRY = 0
            await send(events.TextMessage(data='ready'))

            async def output():
                while chunk := await process.stdout.read(16384):
                    await send(events.BytesMessage(data=chunk))

            async def keyboard():
                while True:
                    data = await asyncio.wait_for(anext(incoming), 600)
                    if isinstance(data, bytes):
                        process.stdin.write(data)
                        await process.stdin.drain()
                    else:
                        cols, rows = map(int, data.split())
                        if not (2 <= cols <= 600 and 1 <= rows <= 300):
                            return
                        process.change_terminal_size(cols, rows)

            tasks = [asyncio.create_task(f()) for f in (keyboard, output)]
            try:
                await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED, timeout=7200)
            finally:
                for task in tasks:
                    task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)


def upgrade(handler):
    from .server import allowed_origin
    headers = handler.headers
    if (len(headers.get_all('Origin', [])) != 1 or headers.get('Transfer-Encoding')
            or headers.get('Content-Length') or not allowed_origin(headers['Host'],
                headers['Origin'], handler.connection.getsockname(), handler.client_address)):
        handler.send_error(403)
        return
    if time.monotonic() < RETRY or not LOCK.acquire(False):
        handler.send_error(429)
        return

    async def serve():
        reader, writer = await asyncio.open_connection(sock=handler.connection.dup())
        try:
            await session(reader, writer, [(k.encode(), v.encode()) for k,v in headers.items()],
                          (CONFIG/'user').read_text().strip(), str(CONFIG/'known_hosts'))
        finally:
            writer.close()

    try:
        handler.close_connection = True
        asyncio.run(serve())
    except Exception:
        # Protocol or SSH exceptions may contain untrusted input.
        pass
    finally:
        LOCK.release()
