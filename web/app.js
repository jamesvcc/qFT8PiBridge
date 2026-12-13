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
    for (const name of ['overview', 'bridge', 'power', 'system', 'hardware', 'settings', 'diagnostics']) byId(name).hidden = name !== button.dataset.view;
  });
}
function item(name, value, detail) {
  const card = document.createElement('div'); card.className = 'item';
  for (const [tag, text] of [['small', name], ['strong', value], ['small', detail]]) {
    const node = document.createElement(tag); node.textContent = text; card.append(node);
  }
  return card;
}
const numeric = (v, digits, unit) => typeof v === 'number' && Number.isFinite(v)
  ? v.toFixed(digits) + unit : 'Unavailable';
const direction = p => ({charging:'Charging', discharging:'Discharging', near_zero:'Near-zero current'}[p?.direction] || 'Unavailable');
const known = r => r?.state === 'known' ? r.value : null;

let fullReference = null;
const estimateMessages = {
  setup: 'Set battery capacity and confirm the shunt resistance in UPS preferences.',
  checking_charge: 'Checking for sustained charging. The estimate resets once readings confirm at least 15 seconds of charging.',
  low: 'Low voltage. The monitor has cleared the estimate. Shutdown is manual.',
  awaiting_charge: 'Start requires a reading between 4.00 and 4.25 V. Wait until you have confirmed a full charge.',
  confirm: 'Only start if you have independently confirmed full charge. Voltage alone cannot confirm it.',
  idle: 'An estimate is active. Runtime will appear after 30 seconds of discharge.',
  sampling: 'Estimate started. Measuring the load. Allow 30 seconds of continuous discharge.',
  tracking: 'An estimate is already running. Runtime uses up to one minute of recent discharge.'
};

const eventReasons = {
  measurement_gap: 'More than 15 seconds without a valid sample',
  repeated_gaps: 'More than 30 seconds missed across the session',
  clock_change: 'Measurement clock changed',
  setup: 'Capacity or current calibration unavailable',
  low_voltage: 'Low-voltage advisory',
  sustained_charge: 'Charging for at least 15 seconds',
  settings_changed: 'UPS preferences changed',
  settings_unavailable: 'UPS preferences unavailable',
  configuration_changed: 'Boot or UPS configuration changed',
  invalid_checkpoint: 'Saved estimate could not be verified',
  read_error: 'Measurement unavailable',
  monitor_restart: 'Monitor restarted',
  sample_delay: 'Delayed sample',
  charge_pulse: 'Brief charging reading'
};

function renderEvents(data) {
  const panel = byId('battery-events');
  panel.hidden = !data?.last_reset && !data?.last_interruption && !data?.unmeasured_seconds;
  const describe = (label, event) => event
    ? label + ' · ' + (eventReasons[event.reason] || 'Unknown reason') + ' · '
      + new Date(event.at).toLocaleString('en-GB', {timeZoneName:'short'})
    : '';
  byId('battery-reset').textContent = describe('Last reset', data?.last_reset);
  byId('battery-interruption').textContent = describe('Last interruption', data?.last_interruption);
  byId('battery-missed').textContent = data?.unmeasured_seconds
    ? numeric(data.unmeasured_seconds, 1, ' s') + ' excluded from this estimate. Remaining charge may be overstated.'
    : '';
}

const confidence = p => ({low:'Low', medium:'Medium', high:'High'}[p?.estimate_confidence]);

let pendingFull = null;
const unsavedPower = 'Apply your UPS preferences or reload to discard them before starting.';

function fullChargeReason(s, p) {
  if (s.availability !== 'current') return 'Waiting for a live UPS reading.';
  if (!s.power || s.power.state === 'not_configured') return 'Set up the UPS monitor to use battery estimates.';
  if (s.power.state === 'disabled') return 'Resume monitoring in UPS preferences.';
  if (!p) return 'Waiting for a live UPS reading.';
  if (p.low_voltage_warning || p.estimate_state === 'low') return estimateMessages.low;
  if (p.estimate_state === 'checking_charge') return estimateMessages.checking_charge;
  if (p.direction === 'charging' || p.estimate_state === 'charging') {
    const rate = p.battery_current_ma > 0 ? ' at ' + numeric(p.battery_current_ma, 0, ' mA') : '';
    return 'Charging' + rate + '. Wait for charging to finish.';
  }
  if (powerBusy) return 'Saving UPS preferences…';
  if (powerDirty) return unsavedPower;
  if (p.estimate_state !== 'confirm') return estimateMessages[p.estimate_state] || 'Estimate unavailable.';
  if (!powerRevision) return 'Waiting for UPS preferences.';
  if (!powerWritable) return 'Browser changes are disabled for UPS preferences.';
  if (powerRevision !== s.power.revision) return 'Waiting for the monitor to apply your UPS preferences.';
  if (!p.full_reference) return 'Waiting for a fresh full-charge reading.';
  if (pendingFull?.reference === p.full_reference && performance.now() < pendingFull.until)
    return 'Waiting for the next UPS sample…';
  return null;
}

function renderBattery(s, p) {
  const reason = fullChargeReason(s, p);
  fullReference = reason ? null : p.full_reference;
  byId('battery-full').disabled = !fullReference;
  byId('battery-stats').hidden = p?.battery_percent == null;
  byId('battery-charge').textContent = numeric(p?.battery_percent, 0, '%');
  byId('battery-time').textContent = numeric(p?.runtime_minutes, 0, ' min');
  byId('battery-used').textContent = numeric(p?.discharge_mah, 1, ' mAh');
  byId('battery-draw').textContent = numeric(p?.average_draw_ma, 0, ' mA');
  let message = reason || estimateMessages.confirm;
  if (confidence(p)) message += ' ' + confidence(p) + ' confidence in recent load. Usable capacity can vary.';
  const state = byId('battery-state');
  if (state.textContent !== message) state.textContent = message;
  if (!fullReference) byId('battery-result').textContent = '';
}

function drawTrend(id, points, field, unit) {
  const canvas = byId(id + '-trend');
  const range = byId(id + '-range');
  const values = points.map(point => point[field]);
  canvas.hidden = !values.every(Number.isFinite);
  if (canvas.hidden) {
    range.textContent = 'Confirm shunt calibration to see power.';
    return;
  }
  const low = Math.min(...values), high = Math.max(...values);
  range.textContent = 'Min ' + numeric(low, 3, unit) + ' · Max ' + numeric(high, 3, unit)
    + ' · Latest ' + numeric(values.at(-1), 3, unit);
  const ctx = canvas.getContext('2d');
  const theme = getComputedStyle(canvas);
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  const y = value => high === low ? 75 : 138 - 126 * (value - low) / (high - low);
  ctx.strokeStyle = theme.getPropertyValue('--theme-border');
  ctx.lineWidth = 2;
  if (low < 0 && high > 0) {
    ctx.beginPath();
    ctx.moveTo(0, y(0));
    ctx.lineTo(canvas.width, y(0));
    ctx.stroke();
  }
  ctx.beginPath();
  ctx.lineWidth = 5;
  ctx.lineJoin = 'round';
  ctx.strokeStyle = theme.getPropertyValue(field === 'voltage_v' ? '--theme-accent' : '--theme-link');
  points.forEach((point, i) => {
    const x = canvas.width * (1 - point.age_s / points[0].age_s);
    if (!i || point.break_before) ctx.moveTo(x, y(values[i]));
    else ctx.lineTo(x, y(values[i]));
  });
  ctx.stroke();
}

let recentPower = null;
byId('trend-window').addEventListener('change', () => renderTrends(recentPower));

function renderTrends(p) {
  recentPower = p;
  const selector = byId('trend-window');
  const longReady = p?.history_4h?.length >= 2;
  selector.options[1].disabled = !longReady;
  const points = longReady && selector.value === 'long' ? p.history_4h : p?.history;
  const panel = byId('power-trends');
  panel.hidden = !Array.isArray(points) || points.length < 2 || !points[0].age_s;
  if (panel.hidden) return;
  drawTrend('voltage', points, 'voltage_v', ' V');
  drawTrend('watt', points, 'power_w', ' W');
  if (!longReady && selector.value === 'long') selector.value = 'recent';
  const seconds = Math.round(points[0].age_s);
  const span = seconds < 60 ? seconds + ' s' : Math.round(seconds / 60) + ' min';
  byId('trend-period').textContent = 'Last ' + span + ' · Interval averages followed by the latest reading. Negative power means discharge.';
}

function renderPower(s) {
  const p = s.availability === 'current' ? known(s.power) : null;
  renderBattery(s, p);
  renderEvents(s.availability === 'current' ? p || s.power?.diagnostics : null);
  renderTrends(p);
  const cards = byId('power-cards'); cards.replaceChildren();
  const summary = byId('power-summary');
  if (s.availability !== 'current') { summary.textContent = 'Information unavailable'; return; }
  if (!s.power || s.power.state === 'not_configured') {
    summary.textContent = 'No UPS monitor configured. The appliance supports standard power supplies.'; return;
  }
  if (s.power.state === 'disabled') { summary.textContent = 'UPS monitoring paused; power delivery unchanged.'; return; }
  summary.textContent = p ? direction(p) + ' · Live UPS measurements' : 'UPS configured; current measurements unavailable.';
  if (p?.low_voltage_warning) summary.textContent += ' · Low voltage advisory';
  cards.append(
    item('Bus voltage', numeric(p?.bus_voltage_v, 3, ' V'), 'INA219 bus-node measurement'),
    item('Battery current', numeric(p?.battery_current_ma, 1, ' mA'), 'Signed current; requires confirmed shunt'),
    item('Battery power', numeric(p?.battery_power_w_estimate, 3, ' W'), 'Calculated, not independently measured'),
    item('Shunt voltage', numeric(p?.shunt_voltage_mv, 2, ' mV'), 'Raw signed sensor measurement'),
    item('Shunt resistance', numeric(p?.shunt_ohms, 2, ' Ω'), p?.shunt_ohms != null ? 'Configured hardware value' : 'Calibration required'),
    item('Capacity', numeric(p?.capacity_mah, 0, ' mAh'), 'Starting value for estimates'),
    item('Low-voltage advisory', p?.low_voltage_warning ? 'Warning' : p?.warning_mv != null ? 'Not triggered' : 'Disabled / unavailable', 'Advisory only; no power control'),
    item('External supply', 'Not verified', 'Current direction alone cannot prove external power'),
    item('Shutdown protection', 'Disabled', 'No automatic power-off policy implemented'));
}

function renderSystem(s) {
  const cards = byId('system-cards'); cards.replaceChildren();
  const summary = byId('system-summary');
  if (s.availability !== 'current') { summary.textContent = 'Information unavailable'; return; }
  summary.textContent = 'Current Linux host readings';
  const fields = [
    ['CPU temperature','temperature_c',1,' °C','CPU thermal zone'],
    ['Available RAM','memory_available_mib',0,' MiB','Linux MemAvailable'],
    ['Load average','load_1m',2,'','One-minute load'],
    ['Available disk','disk_available_gib',1,' GiB','Root filesystem'],
    ['Uptime','uptime_minutes',0,' min','Since host boot']];
  for (const [name,key,digits,unit,detail] of fields)
    cards.append(item(name, numeric(known(s.system?.[key]),digits,unit),detail));
}
let settingsRevision = null, settingsDirty = false, settingsWritable = false;
let settingsBusy = false, settingsCanRestore = false, pending = null;
const pages = ['auto','overview','radio','network','system','power'];
function buttons() {
  byId('settings-apply').disabled = !pending || !settingsWritable || settingsBusy;
  byId('settings-restore').disabled = !settingsCanRestore || !settingsWritable || settingsBusy;
}
for (const id of ['display-page','display-interval'])
  byId(id).addEventListener('input', () => {
    settingsDirty = true; pending = null; buttons();
    byId('settings-command').textContent = '';
    byId('settings-result').textContent = '';
  });
function renderSettings(s) {
  if (settingsBusy) return;
  const cfg = s.availability === 'current' ? s.display_settings : null;
  const valid = cfg?.state === 'known' && /^[0-9a-f]{16}$/.test(cfg.revision)
    && pages.includes(cfg.page) && Number.isInteger(cfg.interval) && cfg.interval >= 3 && cfg.interval <= 60;
  for (const id of ['display-page','display-interval','settings-preview']) byId(id).disabled = !valid;
  settingsWritable = valid && cfg.browser_write === true;
  settingsCanRestore = valid && cfg.can_restore === true;
  if (!valid) {
    settingsRevision = null; settingsDirty = false; pending = null; buttons();
    byId('settings-command').textContent = '';
    byId('settings-result').textContent = '';
    byId('settings-summary').textContent = cfg?.state === 'not_configured'
      ? 'No local display preference file configured.' : 'Current settings unavailable.';
    return;
  }
  byId('settings-summary').textContent = 'Current: ' + cfg.page + ' · ' + cfg.interval + ' seconds'
    + (settingsWritable ? '' : ' · Browser changes not enabled');
  if (settingsRevision !== cfg.revision || !settingsDirty) {
    byId('display-page').value = cfg.page;
    byId('display-interval').value = cfg.interval;
    if (settingsRevision !== cfg.revision) {
      settingsDirty = false; pending = null;
      byId('settings-command').textContent = '';
      byId('settings-result').textContent = '';
    }
  }
  settingsRevision = cfg.revision;
  buttons();
}
byId('display-form').addEventListener('submit', event => {
  event.preventDefault();
  const page = byId('display-page').value, interval = Number(byId('display-interval').value);
  if (!settingsRevision || !pages.includes(page) || !Number.isInteger(interval) || interval < 3 || interval > 60) return;
  pending = {action:'apply', revision:settingsRevision, page, interval};
  byId('settings-result').textContent = 'Proposed: ' + page + ' · ' + interval + ' seconds.';
  if (!settingsWritable)
    byId('settings-command').textContent = 'Browser changes not enabled; see the settings guide.';
  buttons();
});
async function saveSettings(payload) {
  if (settingsBusy || !settingsWritable || !payload) return;
  settingsBusy = true; buttons();
  let message, cfg;
  try {
    const r = await fetch('/api/settings/display', {method:'POST',
      headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload),
      signal:AbortSignal.timeout(5000)});
    if (!r.ok) throw Error(r.status === 409 ? 'Settings changed; refresh and try again.' : 'Could not save settings.');
    cfg = await r.json();
    message = 'Preferences saved. A running display will pick them up on its next status refresh.';
    pending = null; settingsDirty = false;
  } catch (e) { message = e.message; }
  finally {
    settingsBusy = false;
    if (cfg) renderSettings({availability:'current',display_settings:cfg});
    buttons();
    byId('settings-result').textContent = message;
  }
}
byId('settings-apply').addEventListener('click', () => saveSettings(pending));
byId('settings-restore').addEventListener('click', () => {
  if (settingsCanRestore && confirm('Restore the previous display preferences?'))
    saveSettings({action:'restore',revision:settingsRevision});
});
let identityRevision = null, identityDirty = false, identityBusy = false;
function renderIdentity(s) {
  if (identityBusy) return;
  const i = s.availability === 'current' ? s.identity : null;
  const valid = i?.state === 'known' && typeof i.name === 'string' && typeof i.callsign === 'string';
  const writable = valid && i.browser_write === true;
  byId('appliance-label').textContent = valid
    ? 'G5JCC · ' + i.name + (i.callsign ? ' · ' + i.callsign : '') : 'G5JCC · Appliance';
  for (const id of ['identity-name','identity-call','identity-save']) byId(id).disabled = !writable;
  byId('identity-restore').disabled = !writable || !i.can_restore;
  if (!valid) { identityRevision = null; identityDirty = false; return; }
  if (identityRevision !== i.revision || !identityDirty) {
    byId('identity-name').value = i.name;
    byId('identity-call').value = i.callsign;
    identityDirty = false;
  }
  identityRevision = i.revision;
}
for (const id of ['identity-name','identity-call']) byId(id).addEventListener('input', () => {
  identityDirty = true; byId('identity-result').textContent = '';
});
async function saveIdentity(payload) {
  if (identityBusy || !identityRevision) return;
  identityBusy = true;
  for (const id of ['identity-name','identity-call','identity-save','identity-restore']) byId(id).disabled = true;
  let result, message;
  try {
    const r = await fetch('/api/settings/identity', {method:'POST',
      headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload),
      signal:AbortSignal.timeout(5000)});
    if (!r.ok) throw Error(r.status === 409 ? 'Identity changed; refresh and retry.' : 'Identity not saved. Check the name and callsign.');
    result = await r.json();
    message = 'Identity saved. Network and radio settings unchanged.';
    identityDirty = false;
  } catch (e) { message = e.message; }
  finally {
    identityBusy = false;
    if (result) renderIdentity({availability:'current',identity:result});
    byId('identity-result').textContent = message;
    poll();
  }
}
byId('identity-form').addEventListener('submit', e => {
  e.preventDefault();
  const name = byId('identity-name').value.trim(), callsign = byId('identity-call').value.trim().toUpperCase();
  if (!/^[A-Za-z0-9][A-Za-z0-9 ._-]{0,39}$/.test(name) ||
      (callsign && (!/^[A-Z0-9]+(?:\/[A-Z0-9]+)*$/.test(callsign) || callsign.length > 16))) {
    byId('identity-result').textContent = 'Use a simple name and optional callsign.';
    return;
  }
  saveIdentity({action:'apply',revision:identityRevision,name,callsign});
});
byId('identity-restore').addEventListener('click', () => {
  if (confirm('Restore the previous appliance identity?'))
    saveIdentity({action:'restore',revision:identityRevision});
});
function renderHardware(s) {
  const cards = byId('hardware-cards'); cards.replaceChildren();
  const h = s.availability === 'current' ? s.hardware : null;
  if (!h) { cards.append(item('Hardware','Unavailable','No fresh inventory')); return; }
  const d = h.display || {}, u = h.ups || {}, p = d.panel;
  const label = state => ({configured:'Configured',not_configured:'Not configured',
    unavailable:'Unavailable',custom_profile:'Custom profile'}[state] || 'Unavailable');
  cards.append(item('Board',h.board || 'Unavailable','Linux device tree'),
    item('Hostname',h.hostname || 'Unavailable','Actual network host name'),
    item('Architecture',h.architecture || 'Unavailable',h.kernel || 'Kernel unavailable'),
    item('Display',d.backend || label(d.state),'Configured backend, not verified output'),
    item('Panel',p?.state === 'configured' ? p.width + ' × ' + p.height + ' · ' + p.rotation + '°' : label(p?.state),'Configured geometry'),
    item('Buttons',label(d.buttons?.state),'Input profile, not physical acceptance'),
    item('UPS',u.backend || label(u.state),u.state === 'configured' ? 'I²C bus ' + u.bus + ' · 0x' + u.address.toString(16) : 'Optional power monitor'),
    item('SPI',(h.interfaces?.spi || []).join(', ') || 'None detected','Device nodes only'),
    item('I²C',(h.interfaces?.i2c || []).join(', ') || 'None detected','Device nodes only'),
    item('GPIO',(h.interfaces?.gpio || []).join(', ') || 'None detected','Device nodes only'));
}
const gestures = [['a_short','A short'],['b_short','B short'],['a_long','A hold'],['b_long','B hold'],['both','Both held']];
const actions = ['previous','next','pause','sleep','overview','none'];
const defaultActions = {a_short:'previous',b_short:'next',a_long:'pause',b_long:'sleep',both:'overview'};
for (const [key,label] of gestures) {
  const l = document.createElement('label'); l.htmlFor = 'hw-' + key; l.textContent = label;
  const select = document.createElement('select'); select.id = 'hw-' + key;
  for (const action of actions) {
    const option = document.createElement('option'); option.value = option.textContent = action; select.append(option);
  }
  byId('hw-actions').append(l,select);
}
let hwRevision = null, hwDirty = false, hwBusy = false, hwWritable = false;
const hwIds = ['hw-mode','hw-rotation','hw-width','hw-height','hw-custom',...gestures.map(([key])=>'hw-'+key)];
function hwControls() {
  for (const id of hwIds) byId(id).disabled = !hwWritable || hwBusy;
  byId('hw-rotation').disabled ||= byId('hw-mode').value !== 'configured';
  for (const id of ['hw-width','hw-height']) byId(id).disabled ||= byId('hw-mode').value !== 'image';
  byId('hw-actions').hidden = !byId('hw-custom').checked;
  byId('hw-save').disabled = !hwWritable || hwBusy;
}
for (const id of hwIds) byId(id).addEventListener('input', () => {
  hwDirty = true; hwControls(); byId('hw-result').textContent = '';
});
function renderHardwareSettings(s) {
  if (hwBusy) return;
  const cfg = s.availability === 'current' ? s.hardware_settings : null;
  const valid = cfg?.state === 'known' && /^[0-9a-f]{16}$/.test(cfg.revision);
  hwWritable = valid && cfg.browser_write === true;
  const out = s.display_output;
  const active = out && out.state !== 'unavailable';
  byId('hardware-config-status').textContent = !valid ? 'Configuration unavailable' :
    'Requested: ' + cfg.mode + ' · ' + (active ? 'Output: ' + out.backend +
      (out.state === 'fallback' ? ' (fallback)' : '') +
      (out.revision !== cfg.revision ? ' · Change not yet reported' : '') : 'Display runtime not reporting');
  if (valid && (hwRevision !== cfg.revision || !hwDirty)) {
    byId('hw-mode').value = cfg.mode;
    byId('hw-rotation').value = cfg.rotation;
    byId('hw-width').value = cfg.width;
    byId('hw-height').value = cfg.height;
    byId('hw-custom').checked = cfg.actions !== null;
    for (const [key] of gestures) byId('hw-'+key).value = (cfg.actions || defaultActions)[key];
    hwDirty = false;
  }
  hwRevision = valid ? cfg.revision : null;
  byId('hw-restore').disabled = !hwWritable || !cfg.can_restore;
  hwControls();
}
async function saveHardware(payload) {
  if (hwBusy || !hwWritable) return;
  hwBusy = true; hwControls(); byId('hw-restore').disabled = true;
  try {
    const r = await fetch('/api/settings/hardware', {method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify(payload),signal:AbortSignal.timeout(5000)});
    if (!r.ok) throw Error(r.status === 409 ? 'Settings changed; refresh.' : 'Unable to save. Check the geometry and choices.');
    hwDirty = false;
    byId('hw-result').textContent = 'Configuration saved; awaiting display runtime confirmation.';
  } catch(e) { byId('hw-result').textContent = e.message; }
  finally { hwBusy = false; hwControls(); poll(); }
}
byId('hardware-form').addEventListener('submit', e => {
  e.preventDefault();
  if (!hwRevision || !confirm('Apply display output changes? The radio and network will remain unchanged.')) return;
  const mapping = byId('hw-custom').checked ? Object.fromEntries(gestures.map(([k])=>[k,byId('hw-'+k).value])) : null;
  saveHardware({action:'apply',revision:hwRevision,mode:byId('hw-mode').value,
    rotation:Number(byId('hw-rotation').value),width:Number(byId('hw-width').value),
    height:Number(byId('hw-height').value),actions:mapping});
});
byId('hw-restore').addEventListener('click', () => {
  if (hwRevision && confirm('Restore previous display configuration?'))
    saveHardware({action:'restore',revision:hwRevision});
});
let powerRevision = null, powerDirty = false, powerBusy = false, powerWritable = false;
const powerIds = ['power-mode','power-shunt','power-capacity','power-interval','power-warning'];
for (const id of powerIds) byId(id).addEventListener('input', () => {
  powerDirty = true;
  if (fullReference) byId('battery-state').textContent = unsavedPower;
  fullReference = null;
  byId('battery-full').disabled = true;
  byId('battery-result').textContent = '';
  byId('power-result').textContent = '';
});
function renderPowerSettings(s) {
  if (powerBusy) return;
  const cfg = s.availability === 'current' ? s.power_settings : null;
  const valid = cfg?.state === 'known' && /^[0-9a-f]{16}$/.test(cfg.revision);
  powerWritable = valid && cfg.browser_write === true;
  for (const id of [...powerIds,'power-save']) byId(id).disabled = !powerWritable;
  byId('power-restore').disabled = !powerWritable || !cfg.can_restore;
  byId('power-config-status').textContent = !valid ? 'Preferences unavailable' :
    'Requested: ' + cfg.mode + ' · ' + (s.power?.revision === cfg.revision
      ? 'Monitor acknowledged: ' + s.power.state : 'Awaiting managed monitor acknowledgement');
  if (valid && (powerRevision !== cfg.revision || !powerDirty)) {
    byId('power-mode').value = cfg.mode;
    byId('power-shunt').value = cfg.shunt;
    byId('power-capacity').value = cfg.capacity_mah ?? '';
    byId('power-interval').value = cfg.interval;
    byId('power-warning').value = cfg.warning_mv ?? '';
    powerDirty = false;
  }
  powerRevision = valid ? cfg.revision : null;
}
async function savePower(payload) {
  if (powerBusy || !powerWritable) return;
  powerBusy = true;
  const starting = payload.action === 'full';
  const result = byId(starting ? 'battery-result' : 'power-result');
  fullReference = null;
  byId('battery-state').textContent = starting ? 'Requesting a new estimate…' : 'Saving UPS preferences…';
  byId('battery-full').disabled = true;
  for (const id of [...powerIds,'power-save','power-restore']) byId(id).disabled = true;
  try {
    const r = await fetch('/api/settings/power',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify(payload),signal:AbortSignal.timeout(5000)});
    if (!r.ok) throw Error(r.status === 409 ? 'Preferences changed; refresh.' : 'Unable to save UPS preferences.');
    powerDirty = false;
    if (starting) {
      pendingFull = {reference:payload.reference, until:performance.now() + 12000};
      result.textContent = '';
      byId('battery-state').textContent = 'Waiting for the next UPS sample…';
    } else {
      result.textContent = 'Preferences saved.';
    }
  } catch(e) { result.textContent = e.message; }
  finally { powerBusy = false; poll(); }
}
byId('battery-full').addEventListener('click', () => {
  if (!powerRevision || powerDirty || !fullReference) return;
  if (confirm('Have you confirmed a full battery and the correct shunt? This starts a new estimate at 100%.')) {
    savePower({action:'full', revision:powerRevision, reference:fullReference});
  }
});
byId('power-form').addEventListener('submit', e => {
  e.preventDefault();
  if (!powerRevision || !confirm('Apply UPS monitoring preferences? Confirm the shunt and advisory threshold against the hardware.')) return;
  const optional = id => byId(id).value === '' ? null : Number(byId(id).value);
  savePower({action:'apply',revision:powerRevision,mode:byId('power-mode').value,
    shunt:byId('power-shunt').value,capacity_mah:optional('power-capacity'),
    interval:Number(byId('power-interval').value),warning_mv:optional('power-warning')});
});
byId('power-restore').addEventListener('click', () => {
  if (powerRevision && confirm('Restore previous UPS monitoring preferences?'))
    savePower({action:'restore',revision:powerRevision});
});
let bridgeRevision = null, bridgeDirty = false, bridgeBusy = false, bridgeWritable = false;
const bridgeIds = ['bridge-name','bridge-volume','bridge-save','bridge-restore'];
for (const id of bridgeIds.slice(0,2)) byId(id).addEventListener('input', () => {
  bridgeDirty = true; byId('bridge-result').textContent = ''; byId('bridge-command').textContent = '';
});
function renderRadioDiagnostics(s) {
  const cards = byId('radio-cards'); cards.replaceChildren();
  const summary = byId('radio-summary');
  const r = s.availability === 'current' ? s.radio_diagnostics : null;
  if (!r) { summary.textContent = 'Information unavailable'; return; }
  const serial = r.devices?.serial || [], audio = r.devices?.audio || [];
  const a = r.bridge_audio;
  summary.textContent = a?.state === 'known' ? 'Bridge audio server observed' :
    'Bridge audio server observation unavailable; Linux inventory only.';
  const deviceLabel = u => u ? [u.manufacturer,u.product].filter(Boolean).join(' ') || u.vendor_id + ':' + u.product_id : 'USB parent not established';
  const topology = u => u ? 'USB ' + u.port + ' · ' + u.vendor_id + ':' + u.product_id : 'Association unavailable';
  if (!serial.length) cards.append(item('Serial candidates','None detected','Linux ttyACM / ttyUSB'));
  for (const d of serial) cards.append(item('Serial · ' + d.node,deviceLabel(d.usb),topology(d.usb)));
  if (!audio.length) cards.append(item('USB audio','None detected','Linux USB sound cards'));
  for (const d of audio) cards.append(item('ALSA · ' + d.card,deviceLabel(d.usb),
    topology(d.usb) + ' · ' + (d.capture ? 'capture ' : '') + (d.playback ? 'playback' : '')));
  if (a?.state === 'known') {
    const label = d => (d.null ? 'Null endpoint · ' : d.monitor ? 'Monitor source · ' : d.usb ? 'USB endpoint · ' : 'Endpoint · ') + d.state;
    cards.append(item('Default playback',a.default_sink || 'Unavailable','Bridge account audio server'),
      item('Default capture',a.default_source || 'Unavailable','Bridge account audio server'));
    for (const d of a.sinks) cards.append(item('Playback',d.description,label(d)));
    for (const d of a.sources) cards.append(item('Capture',d.description,label(d)));
  } else cards.append(item('Bridge audio server','Unavailable','Optional observer not running or server unreachable'));
}
function renderBridge(s) {
  const cards = byId('bridge-cards'); cards.replaceChildren();
  const live = s.availability === 'current';
  const b = live ? s.bridge : null;
  const listening = known(b?.tcp_listener);
  cards.append(item('Process',known(b?.process) || 'Unavailable','systemd'),
    item('TCP listener',listening === null ? 'Unavailable' : listening ? 'Detected' : 'Not detected','Port 13498; ownership not verified'),
    item('Established connections',numeric(known(b?.tcp_connections),0,''),'TCP only; not qFT8 session or TX state'),
    item('CAT and audio','Not verified','Upstream information API unavailable'));
  if (bridgeBusy) return;
  const cfg = live ? s.bridge_settings : null;
  const valid = cfg?.state === 'known' && /^[0-9a-f]{16}$/.test(cfg.revision);
  bridgeWritable = valid && cfg.browser_write === true;
  for (const id of bridgeIds) byId(id).disabled = !bridgeWritable;
  byId('bridge-restore').disabled = !bridgeWritable || !cfg.can_restore;
  if (!valid) { bridgeRevision = null; bridgeDirty = false; byId('bridge-command').textContent = ''; return; }
  if (bridgeRevision !== cfg.revision || !bridgeDirty) {
    byId('bridge-name').value = cfg.name;
    byId('bridge-volume').value = cfg.tx_volume ?? '';
    bridgeDirty = false;
    const cmd = 'sudo python3 -I /opt/qft8-appliance/current/src/qft8_appliance/bridge.py';
    byId('bridge-command').textContent = cfg.name && cfg.tx_volume != null ?
      cmd + ' show\n' + cmd + ' apply --name "' + cfg.name + '" --tx-volume ' + cfg.tx_volume +
      ' --expect CURRENT_REVISION' : 'No proposal saved. Current bridge settings are available through local maintenance.';
  }
  bridgeRevision = cfg.revision;
}
async function saveBridge(payload) {
  if (!bridgeWritable || bridgeBusy) return;
  bridgeBusy = true;
  for (const id of bridgeIds) byId(id).disabled = true;
  try {
    const r = await fetch('/api/settings/bridge',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify(payload),signal:AbortSignal.timeout(5000)});
    if (!r.ok) throw Error(r.status === 409 ? 'Proposal changed; refresh.' : 'Unable to save proposal.');
    bridgeDirty = false;
    byId('bridge-result').textContent = 'Proposal saved only. No running settings changed. Replace CURRENT_REVISION with the revision from the show command before local application.';
  } catch(e) { byId('bridge-result').textContent = e.message; }
  finally { bridgeBusy = false; poll(); }
}
byId('bridge-form').addEventListener('submit', e => {
  e.preventDefault();
  const name = byId('bridge-name').value.trim(), tx_volume = Number(byId('bridge-volume').value);
  if (!/^[A-Za-z0-9 ._-]{1,64}$/.test(name) || !Number.isInteger(tx_volume) || tx_volume < 1 || tx_volume > 100) return;
  saveBridge({action:'apply',revision:bridgeRevision,name,tx_volume});
});
byId('bridge-restore').addEventListener('click', () => {
  if (bridgeRevision && confirm('Restore the previous proposal only?'))
    saveBridge({action:'restore',revision:bridgeRevision});
});
function render(s) {
  renderBridge(s);
  renderRadioDiagnostics(s);
  renderIdentity(s);
  renderHardware(s);
  renderHardwareSettings(s);
  renderSettings(s);
  renderPowerSettings(s);
  renderPower(s);
  renderSystem(s);
  const cards = byId('cards'); cards.replaceChildren();
  if (s.availability !== 'current') {
    byId('headline').textContent = 'Information unavailable';
    byId('summary').textContent = 'Waiting for fresh appliance observations.';
    byId('details').textContent = 'No current information.';
    return;
  }
  const running = s.bridge.process.value === 'active';
  byId('headline').textContent = running ? 'Bridge process running' : 'Bridge needs attention';
  byId('summary').textContent = 'TCP evidence is passive. qFT8 session, CAT and audio opening are not verified.';
  const audio = s.audio.usb_cards.value || [];
  cards.append(item('Bridge process', s.bridge.process.value || 'Unknown', 'systemd; see Bridge for TCP evidence'),
    item('USB serial', s.radio.serial_candidates.value.join(', ') || 'None detected', 'Linux candidates only'),
    item('USB audio', audio.length ? audio.map(c => c.card + ': ' + (c.capture ? 'capture ' : '') + (c.playback ? 'playback' : '')).join(', ') : 'None detected', 'Linux interfaces, not qFT8 audio state'),
    item('Network', s.network.value?.join(', ') || 'No address reported', s.recovery.value?.mode === 'hotspot' ? 'Maintenance hotspot: ' + s.recovery.value.ssid : 'Local IPv4 inventory'),
    item('UTC', s.clock.value === 'yes' ? 'OS synchronised' : 'Not verified', 'Not a measurement of radio timing'),
    item('Software', s.appliance_version + ' / qFT8 ' + s.qft8_version, 'Appliance / upstream'));
  if (s.power?.state && !['not_configured','disabled'].includes(s.power.state)) {
    const p = s.power.state === 'known' ? s.power.value : null;
    if (p?.battery_percent != null) {
      cards.append(item('Estimated charge', numeric(p.battery_percent, 0, '%'),
        (confidence(p) || 'Unknown') + ' load confidence · ' + (p.runtime_minutes == null ? direction(p) : p.runtime_minutes + ' min estimated')));
    }
    cards.append(item('UPS voltage', numeric(p?.bus_voltage_v, 3, ' V'),
      p ? 'INA219 bus voltage; ' + direction(p) + (p.low_voltage_warning ? ' · Low voltage advisory' : '') : 'No fresh UPS sample'),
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
