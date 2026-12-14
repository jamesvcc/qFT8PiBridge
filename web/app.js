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
    for (const name of ['overview', 'bridge', 'power', 'system', 'network', 'hardware', 'settings', 'diagnostics']) byId(name).hidden = name !== button.dataset.view;
  });
}
const icons = {
  overview:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
  settings:'M3 7h4m4 0h10M3 17h10m4 0h4M7 5h4v4H7zM13 15h4v4h-4z',
  ok:'M4 12l5 5L20 6', missing:'M12 4v10m0 5v1', unknown:'M7 8a5 5 0 1 1 7 5q-2 1-2 3m0 4h.1',
  clients:'M7 3h10v18H7zM11 18h2',
  port:'M3 5h18v14H3zM7 9v2m5-2v2m5-2v2M9 19v-4h6v4',
  bridge:'M3 17V7h18v10zM7 12h.1M11 12h6M7 17v2m10-2v2',
  usb:'M12 19V3m-3 3 3-3 3 3M6 9v4l6 4m6-8v2l-6 3M5 8h2v2H5zm12-2h2v2h-2zM10 20a2 2 0 1 0 4 0 2 2 0 1 0-4 0',
  audio:'M3 11v2m4-6v10m5-14v18m5-15v12m4-8v4',
  network:'M2 8q10-9 20 0M5 12q7-7 14 0M8 16q4-4 8 0M11 20q1-1 2 0',
  clock:'M3 12a9 9 0 1 0 18 0 9 9 0 1 0-18 0m9-5v5l4 2',
  chip:'M5 5h14v14H5zM9 9h6v6H9zM9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3',
  temperature:'M9 14V5a3 3 0 1 1 6 0v9a5 5 0 1 1-6 0M12 9v9',
  storage:'M3 13l3-9h12l3 9v6H3zM3 13h18M7 16h1m3 0h1',
  pulse:'M2 12h5l3-8 4 16 3-8h5',
  power:'M14 2 5 14h6l-1 8 9-12h-6z',
  screen:'M2 4h20v13H2zM12 17v4m-5 0h10',
  link:'M10 13a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-2 2M14 11a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l2-2'
};
const cardIcons = {
  'Bridge process':'bridge', Process:'bridge', 'USB serial':'usb', 'USB audio':'audio',
  Network:'network', UTC:'clock', Software:'chip', Uptime:'clock', 'CPU temperature':'temperature',
  'Available RAM':'chip', 'Load average':'pulse', 'Available disk':'storage',
  'TCP listener':'network', 'Established connections':'link', Display:'screen', Board:'chip',
  Architecture:'chip', Buttons:'settings', Recovery:'network', Address:'port', Capture:'audio', Playback:'audio',
  UPS:'power', Panel:'screen', Hostname:'network', SPI:'link', 'I²C':'link', GPIO:'chip'
};

function svgNode(tag, attributes) {
  const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  return node;
}

function icon(name) {
  const svg = svgNode('svg', {viewBox:'0 0 24 24', class:'glyph', 'aria-hidden':true});
  svg.append(svgNode('path', {d:icons[name]}));
  return svg;
}

function batteryGraphic(p) {
  const live = Number.isFinite(p?.bus_voltage_v);
  const charging = live && p.direction === 'charging';
  const svg = svgNode('svg', {viewBox:'0 0 188 88', 'aria-hidden':true,
    class:'cell ' + (p?.low_voltage_warning ? 'warning' : charging ? 'charging' : 'on-battery')});
  svg.append(svgNode('rect', {x:3,y:3,width:166,height:82,rx:15,fill:'none',
    stroke:'currentColor','stroke-width':5}),
    svgNode('rect', {x:176,y:29,width:10,height:30,rx:5,fill:'currentColor'}));
  if (charging) {
    svg.append(svgNode('path', {d:'M94 12 62 49h20l-6 27 34-40H89Z',fill:'currentColor'}));
    for (const x of [21, 39, 119, 137]) {
      svg.append(svgNode('path', {class:'flow',d:'M'+x+' 32l10 12-10 12',fill:'none',
        stroke:'currentColor','stroke-width':5,'stroke-linecap':'round','stroke-linejoin':'round'}));
    }
  } else if (live && Number.isFinite(p.battery_percent)) {
    const percent = Math.min(100, Math.max(0, p.battery_percent));
    for (let i=0; i<10; i++) {
      const x = 13 + 15*i;
      svg.append(svgNode('rect', {x,y:13,width:11,height:62,rx:3,fill:'currentColor',opacity:.14}));
      if (percent > i*10) svg.append(svgNode('rect', {x,width:11,
        height:62*Math.min(1, (percent-i*10)/10),rx:3,fill:'currentColor',
        y:75-62*Math.min(1, (percent-i*10)/10)}));
    }
  } else {
    const mark = svgNode('text', {x:86,y:61,'text-anchor':'middle','font-size':50,
      'font-weight':700, fill:'currentColor'});
    mark.textContent = p?.low_voltage_warning ? '!' : '?';
    svg.append(mark);
  }
  return svg;
}

function timeLeft(minutes) {
  if (!Number.isFinite(minutes)) return '';
  const hours = Math.floor(minutes/60);
  return (hours ? hours + ' h ' : '') + (minutes % 60) + ' min';
}

function renderGauge(s, p) {
  const graphic = byId('battery-graphic');
  const key = [p?.direction, p?.battery_percent, p?.low_voltage_warning,
    Number.isFinite(p?.bus_voltage_v)].join('/');
  // Leave the current SVG in place across polls so charging motion stays smooth.
  if (graphic.dataset.key !== key) {
    graphic.dataset.key = key;
    graphic.replaceChildren(batteryGraphic(p));
  }
  const estimate = Number.isFinite(p?.battery_percent);
  const label = estimate ? p.battery_percent + '%' :
    p?.direction === 'charging' ? 'Charging' : p?.low_voltage_warning ? 'Low voltage' :
    p?.full_reference ? 'Ready' : p ? direction(p) : 'No reading';
  byId('battery-charge').textContent = label;
  const time = timeLeft(p?.runtime_minutes);
  const timer = byId('battery-time');
  timer.replaceChildren();
  if (time) timer.append(icon('clock'), time + ' left');
  const quality = byId('battery-quality');
  quality.replaceChildren();
  if (time && confidence(p)) {
    const bars = svgNode('svg', {viewBox:'0 0 26 20', width:26, height:20, 'aria-hidden':true});
    const level = ['low','medium','high'].indexOf(p.estimate_confidence);
    for (let i=0; i<3; i++) bars.append(svgNode('rect', {x:1+9*i,y:13-i*6,
      width:6,height:6+i*6,rx:1,fill:'currentColor',opacity:i<=level?1:.2}));
    quality.append(bars, confidence(p) + ' runtime confidence');
  }
  const overview = byId('overview-power');
  overview.hidden = s.availability !== 'current' || !['known','unavailable'].includes(s.power?.state);
  overview.replaceChildren();
  if (!overview.hidden) {
    const state = p?.low_voltage_warning ? 'Low voltage' : estimate ? direction(p) : 'Battery';
    overview.append(graphic.firstChild.cloneNode(true), [state,label,time].filter(Boolean).join(' · '));
  }
  const report = s.availability === 'current' && s.power?.report;
  const labels = {recording:'Recording', complete:'Last run · Save before next start', full:'Recording limit reached', error:'Recording failed'};
  byId('battery-report').hidden = !labels[report];
  byId('battery-report').querySelector('a').hidden = report === 'error';
  byId('report-state').textContent = report ? labels[report] : '';
}
byId('overview-power').addEventListener('click', event => {
  event.preventDefault();
  const tab = document.querySelector('[data-view="power"]');
  tab.click();
  tab.focus();
});

function item(name, value, detail) {
  const card = document.createElement('div'); card.className = 'item';
  if (Object.hasOwn(cardIcons, name)) card.append(icon(cardIcons[name]));
  for (const [tag, text] of [['small', name], ['strong', value], ['small', detail]]) {
    if (text == null || text === '') continue;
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
  setup: 'Set capacity and shunt in UPS preferences.',
  checking_charge: 'Checking for sustained charge…',
  low: 'Low voltage. Shut down manually.',
  awaiting_charge: 'Full charge required · 4.00–4.25 V',
  confirm: 'Confirm the battery is full before starting.',
  idle: 'Estimate active · Idle',
  sampling: 'Measuring load…',
  tracking: 'Estimate running'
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
    ? numeric(data.unmeasured_seconds, 1, ' s') + ' missed'
    : '';
}

const confidence = p => ({low:'Low', medium:'Medium', high:'High'}[p?.estimate_confidence]);

let pendingFull = null;
const unsavedPower = 'Apply your UPS preferences first.';

function fullChargeReason(s, p) {
  if (s.availability !== 'current') return 'Waiting for a live UPS reading.';
  if (!s.power || s.power.state === 'not_configured') return 'Set up the UPS monitor to use battery estimates.';
  if (s.power.state === 'disabled') return 'Resume monitoring in UPS preferences.';
  if (!p) return 'Waiting for a live UPS reading.';
  if (p.low_voltage_warning || p.estimate_state === 'low') return estimateMessages.low;
  if (p.estimate_state === 'checking_charge') return estimateMessages.checking_charge;
  if (p.direction === 'charging' || p.estimate_state === 'charging') {
    const rate = p.battery_current_ma > 0 ? numeric(p.battery_current_ma, 0, ' mA') : '';
    return rate || 'Wait for charging to finish.';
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
  renderGauge(s, p);
  const message = reason || estimateMessages.confirm;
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
  for (const level of [12,75,138]) {
    ctx.beginPath();
    ctx.strokeStyle = theme.getPropertyValue('--theme-border');
    ctx.globalAlpha = .22;
    ctx.lineWidth = 1;
    ctx.moveTo(0,level);
    ctx.lineTo(canvas.width,level);
    ctx.stroke();
  }
  ctx.globalAlpha = 1;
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
    const x = 9 + (canvas.width - 18) * (1 - point.age_s / points[0].age_s);
    if (!i || point.break_before) ctx.moveTo(x, y(values[i]));
    else ctx.lineTo(x, y(values[i]));
  });
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(canvas.width-9, y(values.at(-1)), 8, 0, Math.PI*2);
  ctx.fillStyle = ctx.strokeStyle;
  ctx.fill();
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
  byId('trend-period').textContent = 'Last ' + span;
}

function renderPower(s) {
  const p = s.availability === 'current' ? known(s.power) : null;
  renderBattery(s, p);
  renderEvents(s.availability === 'current' ? p || s.power?.diagnostics : null);
  renderTrends(p);
  const cards = byId('power-cards'); cards.replaceChildren();
  const summary = byId('power-summary');
  byId('power-details').hidden = !p;
  summary.textContent = p?.low_voltage_warning ? 'Low voltage' : p ? (Number.isFinite(p.battery_percent) ? direction(p) : '') :
    s.power?.state === 'disabled' ? 'Paused' : 'Offline';
  summary.classList.toggle('alert', Boolean(p?.low_voltage_warning));
  if (!p) return;
  cards.append(
    item('Bus voltage', numeric(p.bus_voltage_v, 3, ' V')),
    item('Current', numeric(p.battery_current_ma, 1, ' mA')),
    item('Power', numeric(p.battery_power_w_estimate, 3, ' W')),
    item('Charge used', numeric(p.discharge_mah, 2, ' mAh')),
    item('Average draw', numeric(p.average_draw_ma, 1, ' mA')),
    item('Capacity', numeric(p.capacity_mah, 0, ' mAh')),
    item('Shunt voltage', numeric(p.shunt_voltage_mv, 2, ' mV')),
    item('Shunt resistance', numeric(p.shunt_ohms, 2, ' Ω')),
    item('Low voltage alert', p.low_voltage_warning ? 'Active' :
      p.warning_mv == null ? 'Off' : numeric(p.warning_mv, 0, ' mV')));
}

const navIcons = {overview:'overview',bridge:'bridge',network:'network',power:'power',
  system:'pulse',hardware:'chip',settings:'settings',diagnostics:'audio'};
for (const button of document.querySelectorAll('[data-view]'))
  button.prepend(icon(navIcons[button.dataset.view]));

function indicator(symbol, label, actual, expected) {
  const card = item(label, actual ?? 'Unknown');
  card.querySelector('.glyph')?.remove();
  const state = actual == null ? 'unknown' : actual === expected ? 'ok' : 'missing';
  const seal = document.createElement('span');
  seal.className = 'seal ' + state;
  seal.append(icon(symbol), icon(state));
  card.prepend(seal);
  return card;
}

function gauge(name, reading, unit, fraction) {
  const card = item(name, numeric(reading, unit === ' °C' ? 1 : 0, unit));
  const dial = svgNode('svg', {viewBox:'0 0 110 92',class:'dial','aria-hidden':true});
  if (!Number.isFinite(fraction)) card.classList.add('no-data');
  const arc = {d:'M19 81 A46 46 0 1 1 91 81',pathLength:100,fill:'none',
    stroke:'currentColor','stroke-width':9,'stroke-linecap':'round'};
  dial.append(svgNode('path',{...arc,opacity:.15}));
  if (Number.isFinite(fraction) && fraction > 0)
    dial.append(svgNode('path',{...arc,'stroke-dasharray':Math.min(100,fraction)+' 100'}));
  card.classList.add('meter');
  card.prepend(dial);
  return card;
}

function renderSystem(s) {
  const cards = byId('system-cards'); cards.replaceChildren();
  const summary = byId('system-summary');
  if (s.availability !== 'current') { summary.textContent = 'No current readings'; return; }
  const metric = key => known(s.system?.[key]);
  const temp = metric('temperature_c'), cpu = metric('cpu_percent');
  const ram = metric('memory_used_percent'), disk = metric('disk_used_percent');
  const up = metric('uptime_minutes');
  summary.textContent = up == null ? '' : 'Up ' + Math.floor(up/60) + ' h ' + up%60 + ' min';
  cards.append(gauge('CPU',cpu,'%',cpu), gauge('Temperature',temp,' °C',temp),
    gauge('RAM used',ram,'%',ram), gauge('Disk used',disk,'%',disk),
    item('Load average',numeric(metric('load_1m'),2,''),'1 minute'),
    item('Available RAM',numeric(metric('memory_available_mib'),0,' MiB')),
    item('Available disk',numeric(metric('disk_available_gib'),1,' GiB')));
}

function dashboard(s) {
  const live = s.availability === 'current';
  const station = byId('station'), cards = byId('cards'), checks = byId('checks');
  const interfaces = byId('interfaces'), addresses = byId('addresses');
  for (const target of [station,cards,checks,interfaces,addresses]) target.replaceChildren();
  byId('fallback').textContent = '';
  byId('summary').textContent = '';
  if (!live) {
    byId('headline').textContent = 'Waiting for station';
    checks.append(item('Station','No current readings'));
    interfaces.append(item('Network','No current readings'));
    return;
  }
  const process = known(s.bridge?.process), ports = known(s.radio?.serial_candidates);
  const audio = known(s.audio?.usb_cards), ips = known(s.network);
  const recovery = known(s.recovery);
  const hotspot = recovery?.mode === 'hotspot';
  const clock = known(s.clock);
  const detected = list => list == null ? null : list.length ? 'Detected' : 'Missing';
  const sync = clock == null ? null : clock === 'yes' ? 'In sync' : 'Out of sync';
  const link = ips == null ? null : ips.length ? 'Connected' : 'No address';
  byId('headline').textContent = hotspot ? 'Recovery hotspot' :
    process === 'active' ? 'Bridge running' : process ? 'Bridge · ' + process : 'Bridge unknown';
  byId('summary').textContent = [s.appliance_version,s.qft8_version && 'qFT8 '+s.qft8_version].filter(Boolean).join(' · ');
  station.append(indicator('usb','USB serial',detected(ports),'Detected'),
    indicator('bridge','Bridge',process,'active'),indicator('audio','USB audio',detected(audio),'Detected'));
  cards.append(item('Network',ips?.join(', ') || link || 'Unknown',hotspot ? recovery.ssid : ''),
    indicator('clock','UTC',sync,'In sync'),item('CPU temperature',numeric(known(s.system?.temperature_c),1,' °C')));
  const listening = known(s.bridge?.tcp_listener);
  const tests = [
    ['bridge','Bridge',process,'active'],
    ['port','TCP listener',listening == null ? null : listening ? 'Listening' : 'Closed','Listening'],
    ['network','Network',link,'Connected'], ['clock','UTC',sync,'In sync'],
    ['usb','USB serial',detected(ports),'Detected'],
    ...['capture','playback'].map(key=>['audio',key === 'capture' ? 'Capture' : 'Playback',
      detected(audio?.filter(card=>card[key])),'Detected'])
  ];
  const info = known(s.information_server);
  if (info) {
    tests.push(['pulse','qFT8 health',info.health,'ok']);
    if (info.sharing) tests.push(['link','CAT',info.cat,'ok']);
  }
  tests.sort((a,b)=>Number(a[2]===a[3])-Number(b[2]===b[3]));
  for (const test of tests) checks.append(indicator(...test));
  const signal = hotspot ? null : known(s.wifi_dbm);
  const wifi = item('Wi-Fi',hotspot ? 'Hotspot' : signal == null ? 'Unknown' : signal+' dBm');
  const bars = svgNode('svg',{class:'signal',viewBox:'0 0 50 32','aria-hidden':true});
  [-100,-80,-70,-60].forEach((threshold,i)=>bars.append(svgNode('rect',{
    x:i*13,y:24-8*i,width:9,height:8+8*i,rx:2,fill:'currentColor',
    opacity:signal != null && signal >= threshold ? 1 : .16})));
  wifi.prepend(bars);
  interfaces.append(indicator('port','IPv4',link,'Connected'),wifi,
    item('Recovery',({lan:'Standby',waiting:'Waiting',hotspot:'Hotspot active'})[recovery?.mode] || 'Unavailable'));
  for (const ip of ips || []) addresses.append(item('Console','http://'+ip+':8080/'));
  byId('fallback').textContent = recovery?.ssid ?
    [recovery.ssid, recovery.address].filter(Boolean).join(' · ') : 'Hotspot details unavailable';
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
  const devices = byId('devices'); devices.replaceChildren();
  const h = s.availability === 'current' ? s.hardware : null;
  if (!h) { cards.append(item('Hardware','Unavailable','No fresh inventory')); return; }
  const inventory = s.radio_diagnostics?.devices;
  for (const [kind,symbol] of [['serial','usb'],['audio','audio']]) {
    for (const device of inventory?.[kind] || []) {
      const parent = device.usb;
      const name = [parent?.manufacturer,parent?.product].filter(Boolean).join(' ');
      const card = item(kind === 'serial' ? 'Serial' : 'Audio',name || device.node || device.card,
        [name && (device.node || device.card), parent?.port && 'USB '+parent.port].filter(Boolean).join(' · '));
      card.prepend(icon(symbol));
      devices.append(card);
    }
  }
  const d = h.display || {}, u = h.ups || {}, p = d.panel;
  const label = state => ({configured:'Configured',not_configured:'Not configured',
    unavailable:'Unavailable',custom_profile:'Custom profile'}[state] || 'Unavailable');
  cards.append(item('Board',h.board || 'Unavailable'),
    item('Hostname',h.hostname || 'Unavailable'),
    item('Architecture',h.architecture || 'Unavailable',h.kernel || 'Kernel unavailable'),
    item('Display',d.backend || label(d.state)),
    item('Panel',p?.state === 'configured' ? p.width + ' × ' + p.height + ' · ' + p.rotation + '°' : label(p?.state)),
    item('Buttons',label(d.buttons?.state)),
    item('UPS',u.backend || label(u.state),u.state === 'configured' ? 'I²C bus ' + u.bus + ' · 0x' + u.address.toString(16) : 'Optional power monitor'),
    item('SPI',(h.interfaces?.spi || []).join(', ') || 'None detected'),
    item('I²C',(h.interfaces?.i2c || []).join(', ') || 'None detected'),
    item('GPIO',(h.interfaces?.gpio || []).join(', ') || 'None detected'));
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
    s.power?.revision === cfg.revision ? '' : 'Waiting for monitor…';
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
  if (confirm('Is the battery full and the shunt correct? Starting at 100% replaces the previous discharge report.')) {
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
  const alert = byId('audio-alert'); alert.textContent = '';
  const r = s.availability === 'current' ? s.radio_diagnostics : null;
  if (!r) { summary.textContent = 'Information unavailable'; return; }
  const serial = r.devices?.serial || [], audio = r.devices?.audio || [];
  const a = r.bridge_audio;
  summary.textContent = a?.state === 'known' ? 'Audio server connected' :
    'Audio server unavailable';
  if (a?.state === 'known') {
    const issues = [];
    for (const [name,items,selected] of [['Playback',a.sinks,a.default_sink],['Capture',a.sources,a.default_source]]) {
      const endpoint = items?.find(device => device.name === selected);
      if (!endpoint) issues.push(name + ' unavailable');
      else if (endpoint.null) issues.push(name + ' uses a null device');
      else if (endpoint.monitor) issues.push(name + ' uses a monitor');
    }
    alert.textContent = issues.join(' · ');
  }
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
function bridgePeers(bridge) {
  const peers = known(bridge?.tcp_peers);
  return Array.isArray(peers) ? peers.join(', ') : '';
}

function connectionBlock(bridge) {
  const count = known(bridge?.tcp_connections);
  if (count > 0) {
    const peers = bridgePeers(bridge);
    return peers ? 'Close connection from ' + peers : 'Disconnect bridge clients';
  }
  if (known(bridge?.tcp_listener) === false) return 'Bridge port closed';
  if (count !== 0 || known(bridge?.tcp_listener) !== true || known(bridge?.tcp_idle) == null)
    return 'Connection status unavailable';
  return known(bridge.tcp_idle) === true ? '' : 'TCP connection changing';
}

function sessionLabel(info) {
  if (info.keyed || info.activity === 'transmitting') return 'Transmitting';
  if (info.clients === 0) return 'Waiting for client';
  if (info.clients !== 1) return 'Client unknown';
  if (info.activity === 'receiving') return 'Receiving';
  return info.sharing === false ? 'Bridge only' : 'Connected';
}

function renderSession(s) {
  const data = s.availability === 'current' && known(s.information_server);
  const panel = byId('session'), strip = byId('session-overview');
  panel.replaceChildren();
  strip.replaceChildren();
  panel.hidden = strip.hidden = !data;
  if (!data) return;
  const label = sessionLabel(data);
  const frequency = data.frequency_hz == null ? '' : (data.frequency_hz/1e6).toFixed(6).replace(/0{1,3}$/, '')+' MHz';
  const mode = [data.band,data.radio_mode,data.mode].filter(Boolean).join(' · ');
  const headline = document.createElement('div');
  headline.className = 'on-air';
  const title = document.createElement('strong');
  title.textContent = frequency || (data.clients === 1 ? 'Client connected' : 'qFT8 bridge');
  const badge = document.createElement('span');
  badge.append(icon('pulse'),label);
  if (data.keyed || data.activity === 'transmitting') badge.className = 'transmitting';
  headline.append(title,badge);
  if (mode) {
    const detail = document.createElement('small');
    detail.textContent = mode;
    headline.append(detail);
  }
  strip.append(headline.cloneNode(true));
  panel.append(headline);
  const grid = document.createElement('div');
  grid.className = 'grid streams';
  const stream = v => v == null ? null : v ? 'Open' : 'Closed';
  if (data.clients === 1) {
    grid.append(indicator('usb','Serial',stream(data.serial_open),'Open'),
      indicator('audio','Input',stream(data.input_open),'Open'),
      indicator('audio','Output',stream(data.output_open),'Open'));
    panel.append(grid);
  }
  if (Number.isFinite(data.level_dbfs)) {
    const meter = document.createElement('meter');
    meter.min = -90;
    meter.max = 0;
    meter.value = data.level_dbfs;
    meter.setAttribute('aria-label','Receive level in dBFS');
    const lane = document.createElement('div');
    lane.className = 'rx-level';
    lane.append(meter, numeric(data.level_dbfs,1,' dBFS') + (data.clipping ? ' · Clipping' : ''));
    panel.append(lane);
  }
  const stats = document.createElement('dl');
  for (const [name,value] of [
    ['Health',data.health],['Encryption',data.encryption],['Client version',data.client_version],
    ['Transceiver',data.model],['CAT',data.cat],
    ['Audio',data.sample_rate ? data.sample_rate/1000+' kHz' : null],
    ['Last slot',data.slot_decodes],['Decodes · 10 min',data.recent_decodes],
    ['Clock offset',data.offset_ms == null ? null : data.offset_ms+' ms'],
    ['TX armed',data.tx_armed == null ? null : data.tx_armed ? 'Yes' : 'No']]) {
    if (value == null) continue;
    const term = document.createElement('dt'), description = document.createElement('dd');
    term.textContent = name;
    description.textContent = value;
    stats.append(term,description);
  }
  panel.append(stats);
}

function renderBridge(s) {
  renderSession(s);
  const cards = byId('bridge-cards'); cards.replaceChildren();
  const live = s.availability === 'current';
  const b = live ? s.bridge : null;
  const listening = known(b?.tcp_listener);
  const count = known(b?.tcp_connections);
  cards.append(indicator('bridge','Process',known(b?.process), 'active'),
    indicator('port','Port 13498',listening === null ? null : listening ? 'Listening' : 'Closed','Listening'),
    indicator('clients','TCP connections',count == null ? null : count || (listening ? 'Idle' : '—'),
      count || (listening ? 'Idle' : '—')));
  const peers = bridgePeers(b);
  if (peers) {
    const addresses = document.createElement('small');
    addresses.className = 'peer-address';
    addresses.textContent = peers;
    cards.lastElementChild.append(addresses);
  }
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
let loadedRevision;
const software = {
  os: ['Raspberry Pi OS','chip','Install package updates for this OS release? Services may restart. Keep a current backup.'],
  bridge: ['qFT8','bridge','Install the approved ARM64 build from the qFT8 author? The bridge will restart.'],
  appliance: ['qFT8PiBridge','overview','Install the checked main revision? The console and active display will restart.']
};
let updateBusy = false;
let lastUpdates;
const updatePanels = {};
for (const [key,[name,symbol]] of Object.entries(software)) {
  const panel = byId('update-' + key);
  const title = document.createElement('h2');
  title.append(icon(symbol), name);
  const version = document.createElement('small');
  const state = document.createElement('strong');
  state.setAttribute('role','status');
  state.id = 'update-state-' + key;
  const check = document.createElement('button'), apply = document.createElement('button');
  check.textContent = 'Check for updates';
  apply.textContent = 'Install update';
  apply.setAttribute('aria-describedby',state.id);
  const feedback = document.createElement('small');
  feedback.setAttribute('role','alert');
  const controls = document.createElement('div');
  controls.append(check, apply);
  panel.append(title,version,state,controls,feedback);
  updatePanels[key] = {panel,version,state,check,apply,feedback};
  check.onclick = () => requestUpdate(key,false);
  apply.onclick = () => requestUpdate(key,true);
}

function renderUpdates(s) {
  lastUpdates = s;
  const info = s.availability === 'current' && s.updates;
  const jobs = info?.jobs || {};
  if (info?.commit && !loadedRevision) loadedRevision = info.commit;
  byId('refresh-console').hidden = !info?.commit || info.commit === loadedRevision;
  const active = Object.keys(software).find(key=>['checking','installing'].includes(jobs[key]?.state));
  const pending = updateBusy || Boolean(active);
  const blocked = connectionBlock(s.bridge);
  for (const [key,view] of Object.entries(updatePanels)) {
    const job = jobs[key] || {};
    view.panel.hidden = false;
    const installed = {os:info?.os_name,bridge:s.qft8_version,
      appliance:[s.appliance_version,info?.commit].filter(Boolean).join(' · ')}[key];
    view.version.textContent = info && installed ? installed : '';
    const messages = {current:key === 'bridge' ? 'Latest approved build' : key === 'os' ? 'No eligible upgrades' : 'Up to date',ready:job.label+' available',checking:'Checking…',
      installing:'Installing…',installed:'Installed · '+job.label,failed:job.message,expired:'Check again'};
    let status = !info ? 'Waiting for station' : !info.enabled ? 'Updates unavailable' : messages[job.state] || '';
    if (key === 'os' && info?.reboot) status = [status,'Restart required'].filter(Boolean).join(' · ');
    if (job.state === 'ready' && info.enabled) {
      const reason = active ? software[active][0] + ' maintenance in progress' :
        updateBusy ? 'Waiting for station' : blocked;
      if (reason) status += ' · ' + reason;
    }
    if (view.state.textContent !== status) view.state.textContent = status;
    view.check.disabled = !info?.enabled || pending;
    view.apply.hidden = job.state !== 'ready';
    view.apply.disabled = view.check.disabled || Boolean(blocked);
  }
}

async function requestUpdate(key, install) {
  const view = updatePanels[key];
  if (view.check.disabled || (install && (view.apply.disabled || view.apply.hidden))) return;
  const job = lastUpdates.updates.jobs[key];
  const payload = {component:key,action:install ? 'install' : 'check'};
  if (install) {
    const [name,,question] = software[key];
    if (!confirm(name+' · '+job.label+'\n\n'+question+
      '\n\nConfirm the station is idle, TX is disabled, clients are disconnected and SSH is available.')) return;
    Object.assign(payload,{confirmed:true,revision:job.revision});
  }
  updateBusy = true;
  view.feedback.textContent = '';
  renderUpdates(lastUpdates);
  try {
    const response = await fetch('/api/updates',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify(payload),signal:AbortSignal.timeout(6500)});
    const result = await response.json();
    if (!response.ok) { view.feedback.textContent = result.error || 'Check the update service'; return; }
    // The collector can still hold the previous snapshot for a few seconds.
    for (let i=0;i<12 && lastUpdates?.updates?.jobs?.[key]?.revision !== result.revision;i++) {
      await new Promise(resolve=>setTimeout(resolve,1000));
    }
  } catch { view.feedback.textContent = 'Check station status before trying again'; }
  finally { updateBusy = false; renderUpdates(lastUpdates); }
}

function render(s) {
  renderUpdates(s);
  renderBridge(s);
  renderRadioDiagnostics(s);
  renderIdentity(s);
  renderHardware(s);
  renderHardwareSettings(s);
  renderSettings(s);
  renderPowerSettings(s);
  renderPower(s);
  renderSystem(s);
  dashboard(s);
  if (s.availability !== 'current') {
    byId('details').textContent = 'No current information.';
    return;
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
