// =============================================================================
//  qFT8PiBridge
//  Raspberry Pi Appliance for qFT8 Bridge
// =============================================================================
//
//  Copyright (C) 2026 James Currie-Cathey (G5JCC)
//
//  SPDX-License-Identifier: GPL-3.0-or-later
//
//  This program is free software: you can redistribute it and/or modify
//  it under the terms of the GNU General Public License as published by
//  the Free Software Foundation, either version 3 of the License, or
//  (at your option) any later version.
//
//  This program is distributed in the hope that it will be useful,
//  but WITHOUT ANY WARRANTY; without even the implied warranty of
//  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
//
//  See the LICENSE file for the full licence terms.
//
//  Project:     https://github.com/jamesvcc/qFT8PiBridge
//  Author:      James Currie-Cathey (G5JCC)
//  Maintainer:  James Currie-Cathey (G5JCC)
//
//  Purpose:     Support the isolated Pi terminal.
//
// =============================================================================

'use strict';
const get = id => document.getElementById(id);
let socket, terminal, observer;
get('host').textContent = location.hostname;
get('connect').disabled = typeof Terminal === 'undefined' || typeof FitAddon === 'undefined';

function closeSession(message) {
  const old = socket;
  socket = null;
  old?.close();
  observer?.disconnect();
  terminal?.dispose();
  terminal = null;
  get('screen').replaceChildren();
  get('session').hidden = true;
  get('login').hidden = false;
  get('connect').disabled = typeof Terminal === 'undefined' || typeof FitAddon === 'undefined';
  get('password').value = '';
  get('state').textContent = message;
  get('password').focus();
}

function openScreen(ws) {
  get('login').hidden = true;
  get('session').hidden = false;
  get('state').textContent = 'Connected';
  const fit = new FitAddon.FitAddon();
  terminal = new Terminal({screenReaderMode:true, scrollback:1000,
    theme:{background:'#0b2035',foreground:'#f4f7fa',cursor:'#59d5cd'}});
  terminal.loadAddon(fit);
  terminal.open(get('screen'));
  const encoder = new TextEncoder();
  terminal.onData(text => {
    const bytes = encoder.encode(text);
    for (let i=0; i<bytes.length; i+=16384) ws.send(bytes.subarray(i,i+16384));
  });
  let previous = '';
  observer = new ResizeObserver(() => {
    if (socket !== ws || ws.readyState !== WebSocket.OPEN) return;
    fit.fit();
    const size = terminal.cols+' '+terminal.rows;
    if (size !== previous) ws.send(size);
    previous = size;
  });
  observer.observe(get('screen'));
  terminal.focus();
}

get('login').onsubmit = event => {
  event.preventDefault();
  if (socket) return;
  get('connect').disabled = true;
  get('state').textContent = 'Connecting…';
  const ws = new WebSocket('ws://'+location.host+'/terminal/session');
  socket = ws;
  ws.binaryType = 'arraybuffer';
  ws.onopen = () => {
    if (socket !== ws) return;
    ws.send(get('password').value);
    get('password').value = '';
  };
  ws.onmessage = event => {
    if (socket !== ws) return;
    if (event.data === 'ready') openScreen(ws);
    else if (terminal) terminal.write(new Uint8Array(event.data));
  };
  ws.onclose = () => {
    if (socket === ws) closeSession(terminal ? 'Disconnected' : 'Unable to connect · Wait 10 seconds and retry');
  };
};
get('clear').onclick = () => { terminal.clear(); terminal.focus(); };
get('disconnect').onclick = () => closeSession('Disconnected');
window.addEventListener('pagehide', () => closeSession('Signed out'));

for (const [id,key] of [['esc',27],['interrupt',3],['tab-key',9]]) {
  get(id).onclick = () => {
    if (socket?.readyState === WebSocket.OPEN && terminal) {
      socket.send(Uint8Array.of(key));
      terminal.focus();
    }
  };
}
