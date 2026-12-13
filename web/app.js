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
//  Purpose:     Render passive status without retaining stale healthy values.
//
// =============================================================================

const byId = id => document.getElementById(id);
for (const button of document.querySelectorAll('[data-view]')) {
  button.addEventListener('click', () => {
    for (const b of document.querySelectorAll('[data-view]')) b.removeAttribute('aria-current');
    button.setAttribute('aria-current', 'page');
    for (const name of ['overview', 'diagnostics']) byId(name).hidden = name !== button.dataset.view;
  });
}
function item(name, value, detail) {
  const card = document.createElement('div'); card.className = 'item';
  for (const [tag, text] of [['small', name], ['strong', value], ['small', detail]]) {
    const node = document.createElement(tag); node.textContent = text; card.append(node);
  }
  return card;
}
function render(s) {
  const cards = byId('cards'); cards.replaceChildren();
  if (s.availability !== 'current') {
    byId('headline').textContent = 'Information unavailable';
    byId('summary').textContent = 'Waiting for fresh appliance observations.';
    byId('details').textContent = 'No current information.';
    return;
  }
  const running = s.bridge.process.value === 'active';
  byId('headline').textContent = running ? 'Bridge process running' : 'Bridge needs attention';
  byId('summary').textContent = 'Connection, CAT and audio opening are not verified. Enhanced qFT8 information is unavailable.';
  const audio = s.audio.usb_cards.value || [];
  cards.append(item('Bridge process', s.bridge.process.value || 'Unknown', 'systemd; listener not verified'),
    item('USB serial', s.radio.serial_candidates.value.join(', ') || 'None detected', 'Linux candidates only'),
    item('USB audio', audio.length ? audio.map(c => c.card + ': ' + (c.capture ? 'capture ' : '') + (c.playback ? 'playback' : '')).join(', ') : 'None detected', 'Linux interfaces, not qFT8 audio state'),
    item('Network', s.network.value?.join(', ') || 'No address reported', s.recovery.value?.mode === 'hotspot' ? 'Maintenance hotspot: ' + s.recovery.value.ssid : 'Local IPv4 inventory'),
    item('UTC', s.clock.value === 'yes' ? 'OS synchronised' : 'Not verified', 'Not a measurement of radio timing'),
    item('Software', s.appliance_version + ' / qFT8 ' + s.qft8_version, 'Appliance / upstream'));
  if (s.power?.state && s.power.state !== 'not_configured') {
    const p = s.power.state === 'known' ? s.power.value : null;
    cards.append(item('UPS voltage', p ? p.bus_voltage_v.toFixed(3) + ' V' : 'Unavailable',
      p ? 'INA219 bus voltage; ' + p.direction.replace('_', ' ') : 'No fresh UPS sample'),
      item('Battery current', p?.battery_current_ma != null ? p.battery_current_ma + ' mA' : 'Unavailable',
      p?.shunt_ohms != null ? 'Configured shunt: ' + p.shunt_ohms + ' ohm' : 'Shunt calibration not confirmed'));
  }
  byId('details').textContent = JSON.stringify(s, null, 2);
}
let busy = false;
async function poll() {
  if (busy || document.hidden) return;
  busy = true;
  try {
    const r = await fetch('/api/status', {cache:'no-store', signal:AbortSignal.timeout(4000)});
    if (!r.ok) throw Error('status');
    render(await r.json());
  } catch { render({availability:'unavailable'}); }
  finally { busy = false; }
}
document.addEventListener('visibilitychange', () => { if (!document.hidden) { render({availability:'unavailable'}); poll(); } });
poll(); setInterval(poll, 3000);
