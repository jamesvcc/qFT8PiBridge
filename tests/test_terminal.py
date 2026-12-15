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

import asyncio
import importlib.util
from pathlib import Path
import ssl
import subprocess
import tempfile
import unittest
from unittest.mock import patch

available = all(importlib.util.find_spec(lib) for lib in ('aiohttp','asyncssh'))


@unittest.skipUnless(available, 'Install python3-aiohttp and python3-asyncssh')
class TerminalTest(unittest.IsolatedAsyncioTestCase):
    async def test_login_and_pty(self):
        import asyncssh
        from aiohttp import ClientSession, WSServerHandshakeError, web
        from terminal.server import application

        class Fixture(asyncssh.SSHServer):
            def begin_auth(self, user):
                return True

            def password_auth_supported(self):
                return True

            def validate_password(self, user, password):
                return (user, password) == ('operator', 'fixture')

        async def prompt(p):
            p.stdout.write('ready>')
            try:
                while True:
                    try:
                        line = await p.stdin.readline()
                    except asyncssh.TerminalSizeChanged as exc:
                        p.stdout.write(str(exc.width))
                        continue
                    if not line:
                        break
                    p.stdout.write('reply ' + line)
            finally:
                p.exit(0)

        key = asyncssh.generate_private_key('ssh-ed25519')
        listener = await asyncssh.create_server(Fixture, '127.0.0.1', 0,
            server_host_keys=[key], process_factory=prompt, line_editor=False)
        self.addCleanup(listener.close)
        original = asyncssh.connect

        def connect(host, **kw):
            self.assertEqual((host,kw['port']), ('127.0.0.1',22))
            kw['port'] = listener.get_port()
            return original(host, **kw)

        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        cert = Path(temp.name)/'cert'
        secret = cert.with_suffix('.key')
        subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes',
            '-subj','/CN=localhost','-addext','subjectAltName=IP:127.0.0.1',
            '-keyout',secret,'-out',cert], stderr=subprocess.DEVNULL, check=True)
        tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        tls.load_cert_chain(cert,secret)
        trust = ssl.create_default_context(cafile=str(cert))
        keys = b'127.0.0.1 ' + key.export_public_key()
        app = web.AppRunner(application('pi.local','operator',keys))
        await app.setup()
        self.addAsyncCleanup(app.cleanup)
        await web.TCPSite(app,'127.0.0.1',0,ssl_context=tls).start()
        url = 'https://127.0.0.1:%s/' % app.addresses[0][1]
        origin = 'https://pi.local:8443'
        async with ClientSession(headers={'Host':'pi.local:8443'}) as client:
            def login(source=origin):
                return client.ws_connect(url+'session',origin=source,ssl=trust)

            async with client.get(url,ssl=trust) as page:
                self.assertEqual(page.status,200)
                self.assertIn("frame-ancestors 'none'", page.headers['Content-Security-Policy'])
            with self.assertRaises(WSServerHandshakeError) as denied:
                await login('http://pi.local:8080')
            self.assertEqual(denied.exception.status,403)
            with patch.object(asyncssh,'connect',connect):
                async with login() as ws:
                    await ws.send_str('fixture')
                    self.assertEqual(await ws.receive_str(timeout=4),'ready')
                    self.assertEqual(await ws.receive_bytes(timeout=4),b'ready>')
                    with self.assertRaises(WSServerHandshakeError) as busy:
                        await login()
                    self.assertEqual(busy.exception.status,429)
                    await ws.send_str('100 35')
                    self.assertEqual(await ws.receive_bytes(timeout=4),b'100')
                    await ws.send_bytes(b'test\n')
                    self.assertIn(b'reply test',await ws.receive_bytes(timeout=4))
                await asyncio.sleep(.15)
                async with login() as ws:
                    await ws.send_str('wrong')
                    self.assertIsNone((await ws.receive(timeout=4)).extra or None)
                    self.assertTrue(ws.closed)
                with self.assertRaises(WSServerHandshakeError) as limited:
                    await login()
                self.assertEqual(limited.exception.status,429)
