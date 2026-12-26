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
byId('skip-workspace').onclick = () => {
  const heading = document.querySelector('main > section:not([hidden]) h1');
  heading.tabIndex = -1;
  heading.focus();
};
for (const button of document.querySelectorAll('[data-view]')) {
  button.setAttribute('aria-controls',button.dataset.view);
  button.addEventListener('click', () => {
    for (const b of document.querySelectorAll('[data-view]')) b.removeAttribute('aria-current');
    button.setAttribute('aria-current', 'page');
    const shell = byId('pi-shell');
    if (button.dataset.view === 'terminal') {
      if (!shell.hasAttribute('src')) shell.src = '/terminal/login';
    } else shell.removeAttribute('src');
    byId('wifi-key').value = '';
    if (button.dataset.view !== "settings") { closePreview(); faceCatalogue=null; }
    if (button.dataset.view !== 'settings') byId('secret').value = byId('repeat').value = '';
    for (const name of ['overview','bridge','power','network','update','settings','terminal']) byId(name).hidden = name !== button.dataset.view;
    if (button.dataset.view==='settings') openFace();
  });
}
const icons = {
  update:'M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5',
  terminal:'M3 4h18v16H3zM7 9l3 3-3 3m6 0h4',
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
  sun:'M7 12a5 5 0 1 0 10 0a5 5 0 1 0-10 0M12 1v3m0 16v3M1 12h3m16 0h3M4 4l2 2m12 12 2 2M4 20l2-2M18 6l2-2',
  paper:'M3 4h18v16H3zM6 8h12M6 12h5m-5 4h5m3-4h4v4h-4z',
  screen:'M2 4h20v13H2zM12 17v4m-5 0h10',
  link:'M10 13a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-2 2M14 11a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l2-2'
};
const cardIcons = {
  Voltage:'power', 'Battery power':'power', 'Charging at':'pulse', Battery:'power', Current:'pulse', Power:'power', Station:'temperature', Temperature:'temperature', 'Free space':'storage', 'Radio computer':'chip',
  'Bridge process':'bridge', Process:'bridge', 'Radio control':'usb', 'USB audio':'audio',
  Network:'network', UTC:'clock', Software:'chip', Uptime:'clock', 'CPU temperature':'temperature',
  'Available RAM':'chip', 'Load average':'pulse', 'Available disk':'storage',
  'Bridge link':'network', 'Established connections':'link', Display:'screen', Board:'chip',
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
    p ? direction(p) : 'No reading';
  byId('battery-charge').textContent = label;
  const time = p?.direction === 'discharging' ? timeLeft(p.runtime_minutes) : '';
  const timer = byId('battery-time');
  timer.replaceChildren();
  if (time) timer.append(icon('clock'), time + ' left');
  const overview = byId('overview-power');
  overview.hidden = s.availability !== 'current' || !['known','unavailable'].includes(s.power?.state);
  overview.replaceChildren();
  if (!overview.hidden) {
    const state = p?.low_voltage_warning ? 'Low voltage' : estimate ? direction(p) : 'Battery';
    overview.append(graphic.firstChild.cloneNode(true), [state,label,time].filter(Boolean).join(' · '));
  }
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
  if (Object.hasOwn(readingHelp,name)) card.querySelector('small').append(readingButton(name));
  return card;
}
const numeric = (v, digits, unit) => typeof v === 'number' && Number.isFinite(v)
  ? v.toFixed(digits) + unit : 'Unknown';
const direction = p => ({charging:'Charging', discharging:'Discharging', near_zero:'Battery steady'}[p?.direction] || (p ? 'Unknown' : 'Unavailable'));
const known = r => r?.state === 'known' ? r.value : null;

function renderBattery(s, p) {
  renderGauge(s,p);
  const labels = {setup:'Check sensor calibration in Settings',low:'Low voltage · Shut down',
    sampling:'Measuring…',checking_charge:'Checking charge',charging:'',tracking:'',idle:''};
  byId('battery-state').textContent = p ? (p.direction === 'near_zero' && !p.low_voltage_warning && p.estimate_state !== 'setup'
    ? 'Little or no current is flowing through the battery. The UPS cannot confirm whether a charger is connected.'
    : labels[p.estimate_state] || '') :
    s.power?.state === 'disabled' ? 'Monitoring paused' : 'Battery monitor unavailable';
}

function renderPower(s) {
  const live = s.availability === 'current';
  const p = live ? known(s.power) : null;
  const hardware = live ? s.power?.hardware : null;
  const autonomous = hardware?.kind === 'autonomous';
  const external = hardware?.kind === 'external';
  const noSensor = autonomous || external;
  byId('battery-session').hidden = noSensor;
  byId('profile-power').hidden = !noSensor;
  byId('pi-power-health').hidden = !live;
  const health = live ? known(s.system?.power_health) : null;
  const healthText = byId('pi-power-reading');
  healthText.textContent = !health ? 'Firmware power indications unavailable' :
    [health.undervoltage_supported === false ? 'Undervoltage detection not supported on Pi Zero' :
      health.undervoltage_now ? 'Undervoltage detected now' :
      health.undervoltage_occurred ? 'Undervoltage detected previously' : 'No undervoltage flag reported',
      health.throttled_now === true ? 'Pi currently throttled' : health.throttled_now === false ? 'No throttling flag reported' : 'Throttling status unavailable'].filter(Boolean).join(' · ');
  healthText.classList.toggle('alert', Boolean(health?.undervoltage_now || health?.throttled_now));
  renderBattery(s, p);
  if (noSensor) {
    byId('profile-power-heading').textContent = autonomous ? 'Geekworm X306 V1.3' : 'Unmonitored power';
    byId('profile-power-description').textContent = autonomous ?
      'The configured UPS manages charging and power delivery independently. Check the board’s physical LEDs for battery information. Hardware connection is not verified.' :
      'No software battery monitoring is configured.';
    const details = byId('profile-power-cards');
    details.replaceChildren();
    if (autonomous) {
      details.append(item('Battery type', hardware.battery_type));
      if (Number.isInteger(hardware.nominal_capacity_mah))
        details.append(item('Nominal capacity', hardware.nominal_capacity_mah + ' mAh', 'Operator supplied'));
    }
    const overview = byId('overview-power');
    if (autonomous) {
      overview.hidden = false;
      overview.replaceChildren(icon('power'), 'X306 V1.3 · Check physical LEDs');
    }
  }
  const cards = byId('power-cards'); cards.replaceChildren();
  const summary = byId('power-summary');
  byId('power-details').hidden = !p;
  summary.textContent = noSensor ? (autonomous ? 'Autonomous UPS' : 'Unmonitored power') :
    p?.low_voltage_warning ? 'Low voltage' : p ? (Number.isFinite(p.battery_percent) ? direction(p) : '') :
    s.power?.state === 'disabled' ? 'Paused' : 'Offline';
  summary.classList.toggle('alert', Boolean(p?.low_voltage_warning));
  if (!p) return;
  cards.append(
    item('Voltage', numeric(p.bus_voltage_v, 2, ' V')),
    item(p.direction === 'charging' ? 'Charging at' : 'Current', numeric(Math.abs(p.battery_current_ma ?? NaN), 0, ' mA')),
    item('Battery power', numeric(Math.abs(p.battery_power_w_estimate ?? NaN), 2, ' W')));
}

const navIcons = {overview:'overview',bridge:'bridge',network:'network',power:'power',
  update:'update',settings:'settings',terminal:'terminal'};
for (const button of document.querySelectorAll('[data-view]'))
  button.prepend(icon(navIcons[button.dataset.view]));


const disclosures = {
  'USB devices':['usb','Connected equipment'],
  'About qFT8PiBridge':['chip','Versions, licence and manual'],
  'Wi-Fi and hotspot':['network','Home and field connections'],
  'Passwords':['link','Bridge and hotspot access'],
  'Station name and callsign':['bridge','Station identity'],
  'Display & Brightness':['sun','Wake, dim and sleep'],
  'Display · Radio Face':['paper','E-paper layout and refresh timing'],
  'Display pages':['overview','First page and rotation interval'],
  'Screen and buttons':['screen','Output, orientation and shortcuts'],
  'UPS hardware and battery':['power','Select UPS and configure available readings'],
  'Bridge Configuration':['settings','Radio, SDR, network and status']
};
for (const row of document.querySelectorAll('details > summary')) {
  const title = row.textContent.trim();
  const entry = disclosures[title];
  if (!entry) continue;
  const copy = document.createElement('span'), note = document.createElement('small');
  note.textContent = entry[1];
  note.setAttribute('aria-hidden','true');
  copy.append(title,note);
  row.replaceChildren(icon(entry[0]),copy);
}

function indicator(symbol, label, actual, expected) {
  const card = item(label, actual ?? 'Unknown');
  card.querySelector('.glyph')?.remove();
  const state = actual == null ? 'unknown' :
    ['Not detected','Inactive','Waiting','Waiting for client'].includes(actual) ? 'idle' :
    actual === 'Maintenance' ? 'maintenance' :
    ['failed','fault','Failed'].includes(actual) ? 'fault' : actual === expected ? 'ok' : 'missing';
  card.dataset.state = state;
  const seal = document.createElement('span');
  seal.className = 'seal ' + state;
  seal.append(icon(symbol));
  if (!['idle','maintenance'].includes(state)) seal.append(icon(state === 'fault' ? 'missing' : state));
  card.prepend(seal);
  return card;
}

function dashboard(s) {
  const live = s.availability === 'current';
  const station = byId('station'), cards = byId('cards'), checks = byId('checks');
  const interfaces = byId('interfaces');
  for (const target of [station,cards,checks,interfaces]) target.replaceChildren();
  byId('fallback').textContent = '';
  byId('system-cards').replaceChildren();
  const summary = byId('summary');
  if (!live) {
    if (summary.textContent) summary.textContent = '';
    byId('headline').textContent = 'Waiting for station';
    station.append(item('Station','No current readings','Waiting for a fresh report'));
    checks.append(item('Station','No current readings'));
    interfaces.append(item('Network','No current readings'));
    return;
  }
  const process = known(s.bridge?.process), ports = known(s.radio?.serial_candidates);
  const audio = known(s.audio?.usb_cards), ips = known(s.network);
  const recovery = known(s.recovery);
  const connection = known(s.connection);
  const hotspot = connection ? connection.mode === 'Hotspot' : recovery?.mode === 'hotspot';
  const clock = known(s.clock);
  const detected = list => list == null ? null : list.length ? 'Detected' : 'Not detected';
  const sync = clock == null ? null : clock === 'yes' ? 'In sync' : 'Out of sync';
  const link = ips == null ? null : ips.length ? 'Connected' : 'No address';
  const info = known(s.information_server);
  const installing = Object.values(s.updates?.jobs || {}).some(job => job.state === 'installing');
  const listening = known(s.bridge?.tcp_listener);
  const service = process === 'failed' || info?.health === 'fault' ? 'Failed' :
    installing ? 'Maintenance' : process === 'active' ?
      (listening === false ? 'Port closed' : 'Running') : process === 'inactive' ? 'Inactive' : process;
  byId('headline').textContent = info?.model || 'Station overview';
  const networkName = connection?.ssid || (hotspot ? recovery?.ssid : ips?.[0]) || '';
  if (summary.textContent !== networkName) summary.textContent = networkName;
  const open = v => v == null ? null : v ? 'Open' : 'Closed';
  if (info?.clients === 1) {
    station.append(info.cat ? indicator('link','CAT',info.cat === 'ok' ? 'Connected' : info.cat,'Connected')
      : indicator('usb','Radio',open(info.serial_open),'Open'),
      indicator('audio','Audio in',open(info.input_open),'Open'),
      indicator('audio','Audio out',open(info.output_open),'Open'));
  } else {
    station.append(indicator('usb','Radio',detected(ports),'Detected'),
      indicator('bridge','Bridge',service,'Running'),
      indicator('audio','Audio',detected(audio),'Detected'));
  }
  if (info?.clients === 1) cards.append(indicator('bridge','Bridge',service,'Running'));
  const client = info?.clients === 1 ? 'Connected' : info?.clients === 0 && listening === true ?
    'Waiting for client' : null;
  cards.append(indicator('clients','Client',client,'Connected'),
    indicator('clock','Pi clock',sync,'In sync'),item('Network',hotspot ? 'Hotspot' : link),
    item('Temperature',numeric(known(s.system?.temperature_c),1,' °C')),
    item('Software',s.qft8_version ? 'qFT8 '+s.qft8_version : 'Unknown',
      Object.values(s.updates?.jobs || {}).some(job => job.state === 'ready') ? 'Update available' :
        s.appliance_version ? 'Appliance '+s.appliance_version : ''));
  const tests = [
    ['bridge','Bridge',process,'active'],
    ['port','Bridge link',listening == null ? null : listening ? 'Listening' : 'Closed','Listening'],
    ['network','Network',link,'Connected'], ['clock','UTC',sync,'In sync'],
    ['usb','Radio control',detected(ports),'Detected'],
    ...['capture','playback'].map(key=>['audio',key === 'capture' ? 'Audio in' : 'Audio out',
      detected(audio?.filter(card=>card[key])),'Detected'])
  ];
  if (info) {
    tests.push(['pulse','qFT8 health',info.health,'ok']);
    if (info.sharing) tests.push(['link','CAT',info.cat,'ok']);
  }
  tests.sort((a,b)=>Number(a[2]===a[3])-Number(b[2]===b[3]));
  for (const test of tests) {
    const card = indicator(...test);
    if (test[2] === 'active' || test[2] === 'ok') card.querySelector('strong').textContent = 'Healthy';
    checks.append(card);
  }
  byId('system-cards').append(item('Radio computer',s.hardware?.board || 'Unknown'),
    item('Temperature',numeric(known(s.system?.temperature_c),1,' °C')),
    item('Free space',numeric(known(s.system?.disk_available_gib),1,' GB')));
  const signal = hotspot ? null : known(s.wifi_dbm);
  const wifi = item('Wi-Fi',hotspot ? (Number.isInteger(recovery?.associated) ? 'Hotspot · '+recovery.associated+' linked' : 'Hotspot') : signal == null ? 'Unknown' : signal+' dBm');
  const bars = svgNode('svg',{class:'signal',viewBox:'0 0 50 32','aria-hidden':true});
  [-100,-80,-70,-60].forEach((threshold,i)=>bars.append(svgNode('rect',{
    x:i*13,y:24-8*i,width:9,height:8+8*i,rx:2,fill:'currentColor',
    opacity:signal != null && signal >= threshold ? 1 : .16})));
  if (signal != null) wifi.prepend(bars);
  if (connection?.ssid) {
    const networkName = document.createElement('small');
    networkName.textContent = connection.ssid;
    wifi.append(networkName);
  }
  interfaces.append(indicator('port','Network',link,'Connected'),
    ...(['Ethernet','LAN','Offline'].includes(connection?.mode) ? [] : [wifi]),
    item('Hotspot',hotspot ? 'Hotspot active' : ({lan:'Standby',waiting:'Waiting',unavailable:'Unavailable'})[recovery?.mode] || 'Unknown'));
  byId('fallback').textContent = recovery?.ssid ?
    [recovery.ssid, recovery.address].filter(Boolean).join(' · ') : 'Hotspot details unavailable';
}

let settingsRevision = null, settingsDirty = false, settingsWritable = false;
let settingsBusy = false, settingsCanRestore = false;
// Keep the revision that opened the editor until a save succeeds or edits are discarded.
const faceDefaults = {version:2,slots:{A:'client',B:'meter',C:'dial',D:'wifi',E:'clock',F:'armed'},interval:15,flip:false};
const faceAreas = Object.keys(faceDefaults.slots);
const ep = key => byId('ep-'+key);
let faceSaved, faceDraft, faceRevision, facePrior, faceWritable, faceActive, faceBusy=false;
let selectedArea='A', previewRequest=0, previewURL, previewTimer;

function closePreview() {
  previewRequest++;
  clearTimeout(previewTimer);
  if (previewURL) URL.revokeObjectURL(previewURL);
  previewURL=null;
  ep('image').removeAttribute('src');
  ep('targets').hidden=true;
}
function previewPaper() {
  closePreview();
  if (!faceDraft || !byId('paper').open || document.hidden || byId('settings').hidden) return;
  const request=previewRequest;
  ep('caption').textContent='Preparing preview…';
  previewTimer=setTimeout(async ()=>{
    try {
      const response=await post('paper-preview',{values:faceDraft,source:'demo'},5000);
      if (!response.ok) throw Error();
      const blob=await response.blob();
      if (request!==previewRequest) return;
      previewURL=URL.createObjectURL(blob);
      ep('image').src=previewURL;
      ep('image').alt='Radio Face layout with sample readings';
      ep('caption').textContent='Layout preview · Sample values';
      ep('targets').hidden=false;
      ep('targets').classList.toggle('turned',faceDraft.flip);
    } catch {
      if (request===previewRequest) ep('caption').textContent='Preview unavailable. Check the appliance and try again.';
    }
  },150);
}
// Load metadata only while editing. Keep the regular appliance snapshots small.
let faceSnapshot, faceCatalogue, loadingCatalogue=false, catalogueFailed=false;
function openFace() {
  closePreview();
  if (!byId('paper').open || document.hidden || byId('settings').hidden) {
    faceCatalogue=null;
    return;
  }
  catalogueFailed=false;
  if (faceSnapshot) renderPaper(faceSnapshot);
  if (faceSnapshot?.availability==='current' && faceSnapshot?.paper?.catalogue) previewPaper();
}
async function fetchCatalogue() {
  loadingCatalogue=true;
  byId('paper-state').textContent='Loading layout…';
  try {
    const response=await fetch('/api/paper-catalogue',{cache:'no-store',signal:AbortSignal.timeout(5000)});
    if (!response.ok) throw Error();
    const catalogue=await response.json();
    if (!Array.isArray(catalogue) || !catalogue.length) throw Error();
    if (!byId('paper').open || document.hidden || byId('settings').hidden) return;
    faceCatalogue=catalogue;
    renderPaper(faceSnapshot);
    previewPaper();
  } catch {
    catalogueFailed=true;
    byId('paper-state').textContent='Could not load choices. Close and reopen Radio Face to retry.';
  } finally {
    loadingCatalogue=false;
  }
}
byId('paper').addEventListener('toggle',openFace);
document.addEventListener('visibilitychange',openFace);


function faceDirty() {
  return faceDraft && faceSaved && (faceDraft.interval!==faceSaved.interval ||
    faceDraft.flip!==faceSaved.flip || faceAreas.some(k=>faceDraft.slots[k]!==faceSaved.slots[k]));
}
function faceButtons() {
  const dirty=faceDirty(), locked=faceBusy || !faceWritable || faceSaved?.revision!==faceRevision;
  ep('save').disabled=locked || !dirty;
  ep('test').disabled=faceBusy || !faceWritable || Boolean(dirty) || !faceActive;
  ep('cancel').disabled=faceBusy || (!dirty && faceSaved?.revision===faceRevision);
  ep('defaults').disabled=faceBusy || !faceSaved;
  for (const key of ['interval','choice','flip']) ep(key).disabled=faceBusy;
}
function faceDetail() {
  const value=faceDraft.slots[selectedArea];
  const choice=faceSaved.catalogue.find(c=>c.id===value);
  ep('description').textContent=choice ? choice.description+
    (choice.availability==='Available'?'':' '+choice.availability) : 'Choose another reading.';
  for (const [index,area] of faceAreas.entries()) {
    const name=faceSaved.catalogue.find(c=>c.id===faceDraft.slots[area])?.name || 'Unavailable';
    const number=String(index+1);
    byId('area-'+area).textContent=number;
    byId('area-'+area).setAttribute('aria-label','Area '+number+', '+name);
    byId('area-'+area).title=name;
    byId('area-'+area).setAttribute('aria-pressed',String(area===selectedArea));
    byId('target-'+area).classList.toggle('selected',area===selectedArea);
  }
}
function selectArea(area) {
  selectedArea=area;
  ep('label').textContent='Area '+(faceAreas.indexOf(area)+1)+' content';
  const picker=ep('choice'), groups=new Map();
  picker.replaceChildren();
  for (const item of faceSaved.catalogue) {
    if (!item.slots.includes(area)) continue;
    if (!groups.has(item.group)) {
      const group=document.createElement('optgroup');
      group.label=item.group;
      groups.set(item.group,group);
      picker.append(group);
    }
    const option=new Option(item.name+(item.availability==='Available'?'':' · '+item.availability),item.id);
    option.disabled=!['Available','Unavailable'].includes(item.availability);
    groups.get(item.group).append(option);
  }
  picker.value=faceDraft.slots[area];
  faceDetail();
}
for (const area of faceAreas) {
  const key=document.createElement('button'), target=document.createElement('span');
  key.type='button';
  key.id='area-'+area;
  target.id='target-'+area;
  key.onclick=()=>selectArea(area);
  target.onclick=()=>{selectArea(area);key.focus({preventScroll:true});};
  ep('areas').append(key);
  ep('targets').append(target);
}
function loadFace(cfg) {
  faceDraft={version:2,slots:{...cfg.slots},flip:cfg.flip,interval:cfg.interval};
  ep('editor').hidden=false;
  ep('interval').value=cfg.interval;
  ep('flip').checked=cfg.flip;
  selectArea(selectedArea);
  faceButtons();
  previewPaper();
}
function editFace() {
  faceDraft.interval=Number(ep('interval').value);
  faceDraft.flip=ep('flip').checked;
  ep('note').textContent=faceDirty()?'Unsaved changes':'';
  faceButtons();
  previewPaper();
}
ep('interval').onchange=ep('flip').onchange=editFace;
ep('choice').onchange=()=>{
  faceDraft.slots[selectedArea]=ep('choice').value;
  faceDetail();
  editFace();
};
ep('cancel').onclick=()=>{
  faceRevision=faceSaved.revision;
  loadFace(faceSaved);
  ep('note').textContent='Showing saved settings.';
};
ep('defaults').onclick=()=>{
  loadFace(faceDefaults);
  ep('note').textContent=faceDirty()?'Defaults previewed. Apply to save.':'Defaults already in use.';
};
function renderPaper(s) {
  const returning=faceSnapshot?.availability!=='current';
  faceSnapshot=s;
  const cfg=s.availability==='current' && s.paper && {...s.paper,catalogue:s.paper.catalogue ?? faceCatalogue};
  const output=s.display_output;
  if (cfg && facePrior && cfg.revision===facePrior.revision && performance.now()<facePrior.until) return;
  faceWritable=Boolean(cfg && s.hardware_settings?.browser_write);
  const active=output?.backend==='epd-v4';
  faceActive=active && output.state==='active' && output.revision===cfg?.revision;
  ep('support').hidden=!active;
  if (cfg && !cfg.catalogue) {
    faceButtons();
    if (byId('paper').open && !document.hidden && !byId('settings').hidden &&
        !loadingCatalogue && !catalogueFailed) fetchCatalogue();
    return;
  }
  if (!cfg || !Array.isArray(cfg.catalogue)) {
    faceWritable=false;
    byId('paper-state').textContent='Settings unavailable';
    closePreview();
    faceButtons();
    return;
  }
  facePrior=null;
  const dirty=faceDirty();
  const changed=JSON.stringify(faceSaved?.catalogue)!==JSON.stringify(cfg.catalogue);
  faceSaved=cfg;
  if (!dirty && !faceBusy && faceRevision!==cfg.revision) {
    faceRevision=cfg.revision;
    loadFace(cfg);
  } else {
    if (changed) selectArea(selectedArea);
    if ((returning || changed) && byId('paper').open) previewPaper();
  }
  byId('paper-state').textContent=faceRevision!==cfg.revision ?
    'Saved settings changed elsewhere. Cancel to load the latest revision.' :
    !faceWritable ? 'Read only' : '';
  faceButtons();
}
async function savePaper(test) {
  const result=ep(test?'test-result':'note');
  if (faceBusy || ep(test?'test':'save').disabled) return;
  if (!confirm(test?'Show a test pattern on the physical panel?':'Apply Radio Face? Station details can remain visible after power loss.')) return;
  faceBusy=true;
  faceButtons();
  const revision=test?faceSnapshot.paper.revision:faceRevision;
  const payload={revision,...(test?{test:true}:{values:faceDraft})};
  try {
    const response=await post('settings/paper',payload);
    if (!response.ok) {
      result.textContent=response.status===409?'Settings changed. Reload and try again.':
        response.status===429?'Please wait a moment and retry.':'Request rejected. Check settings and retry.';
      return;
    }
    const saved=await response.json();
    facePrior={revision,until:performance.now()+12000};
    if (!test) {
      faceSaved={...faceSaved,...payload.values,...saved};
      faceRevision=saved.revision;
    }
    faceActive=false;
    byId('paper-state').textContent='';
    result.textContent=test?'Display test requested.':'Changes saved.';
    poll();
  } catch {
    result.textContent='Could not confirm the result. Reload before retrying.';
  } finally {
    faceBusy=false;
    faceButtons();
  }
}
byId('paper-form').onsubmit=e=>{e.preventDefault();savePaper(false);};
ep('test').onclick=()=>savePaper(true);
const pages = ['auto','overview','radio','network','system','power'];
function buttons() {
  byId('settings-apply').disabled = !settingsDirty || !settingsWritable || settingsBusy;
  byId('settings-restore').disabled = !settingsCanRestore || !settingsWritable || settingsBusy;
}
for (const id of ['display-page','display-interval'])
  byId(id).addEventListener('input', () => {
    settingsDirty = true; buttons();
    byId('settings-result').textContent = '';
  });
function renderSettings(s) {
  renderPaper(s);
  if (settingsBusy) return;
  const cfg = s.availability === 'current' ? s.display_settings : null;
  const valid = cfg?.state === 'known' && /^[0-9a-f]{16}$/.test(cfg.revision)
    && pages.includes(cfg.page) && Number.isInteger(cfg.interval) && cfg.interval >= 3 && cfg.interval <= 60;
  for (const id of ['display-page','display-interval']) byId(id).disabled = !valid;
  settingsWritable = valid && cfg.browser_write === true;
  settingsCanRestore = valid && cfg.can_restore === true;
  if (!valid) {
    settingsRevision = null; settingsDirty = false; buttons();
    byId('settings-result').textContent = '';
    byId('settings-summary').textContent = cfg?.state === 'not_configured'
      ? 'No local display preference file configured.' : 'Current settings unavailable.';
    return;
  }
  byId('settings-summary').textContent = (s.display_output?.backend === 'hdmi' && cfg.page === 'auto' ? 'HDMI dashboard' : cfg.page === 'auto' ? 'Rotating every '+cfg.interval+' seconds' : 'Pinned to '+cfg.page)
    + (settingsWritable ? '' : ' · Browser changes not enabled');
  if (settingsRevision !== cfg.revision || !settingsDirty) {
    byId('display-page').value = cfg.page;
    byId('display-interval').value = cfg.interval;
    if (settingsRevision !== cfg.revision) {
      settingsDirty = false;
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
  saveSettings({action:'apply', revision:settingsRevision, page, interval});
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
    settingsDirty = false;
  } catch (e) { message = e.message; }
  finally {
    settingsBusy = false;
    if (cfg) renderSettings({availability:'current',display_settings:cfg});
    buttons();
    byId('settings-result').textContent = message;
  }
}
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
    ? i.name + (i.callsign ? ' · ' + i.callsign : '') : 'G5JCC · Appliance';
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
const gestures = [['a_short','A short'],['b_short','B short'],['a_long','A hold'],['b_long','B hold'],['both','Both held']];
const actions = ['previous','next','pause','sleep','overview','none'];
const defaultActions = {a_short:'previous',b_short:'next',a_long:'pause',b_long:'sleep',both:'overview'};
for (const [key,label] of gestures) {
  const l = document.createElement('label'); l.htmlFor = 'hw-' + key; l.textContent = label;
  const select = document.createElement('select'); select.id = 'hw-' + key;
  for (const action of key.endsWith('_short') ? actions : [...actions, 'network']) {
    const option = document.createElement('option'); option.value = action;
    option.textContent = ({network:'Switch hotspot / home Wi-Fi',previous:'Previous page',next:'Next page',pause:'Pause or resume',sleep:'Sleep',overview:'Overview',none:'No action'})[action]; select.append(option);
  }
  byId('hw-actions').append(l,select);
}
let hwRevision = null, hwDirty = false, hwBusy = false, hwWritable = false;
let installedScreen;
const hwIds = ['hw-mode','hw-origin','hw-grid','hw-rotation','hw-width','hw-height','hw-custom',...gestures.map(([key])=>'hw-'+key)];
function hwControls() {
  for (const id of hwIds) byId(id).disabled = !hwWritable || hwBusy;
  for (const key of ['hw-origin','hw-grid']) byId(key).disabled ||= byId('hw-mode').value !== 'configured';
  byId('hw-rotation').disabled ||= byId('hw-mode').value !== 'configured';
  for (const id of ['hw-width','hw-height']) byId(id).disabled ||= byId('hw-mode').value !== 'image';
  for (const id of ['hw-width','hw-height']) {
    byId(id).hidden = byId(id).closest('.field-row').hidden = byId('hw-mode').value !== 'image';
  }
  for (const id of ['hw-origin','hw-grid','hw-rotation']) {
    const field = byId(id);
    const hide = byId('hw-mode').value !== 'configured' || ['hdmi','epd-v4'].includes(installedScreen);
    field.hidden = field.closest('.field-row').hidden = hide;
  }
  byId('hw-actions').hidden = !byId('hw-custom').checked;
  byId('hw-save').disabled = !hwWritable || hwBusy;
}
for (const id of hwIds) byId(id).addEventListener('input', () => {
  hwDirty = true; hwControls(); byId('hw-result').textContent = '';
});
function renderHardwareSettings(s) {
  installedScreen = s.display_output?.backend;
  if (hwBusy) return;
  const cfg = s.availability === 'current' ? s.hardware_settings : null;
  const valid = cfg?.state === 'known' && /^[0-9a-f]{16}$/.test(cfg.revision);
  hwWritable = valid && cfg.browser_write === true;
  byId('hardware-config-status').textContent = !valid ? 'Screen unavailable' :
    s.display_output?.state === 'fallback' ? 'Using the backup display' :
    s.display_output?.backend === 'hdmi' ? 'HDMI output active' :
    installedScreen === 'epd-v4' ? 'Waveshare 2.13″ V4 · Edit the layout in Radio Face.' :
    ({ready:'Buttons ready',missing:'Buttons need a wiring profile. Run the installer over SSH.',
      failed:'Buttons unavailable. Check the wiring profile and GPIO access.'})[s.display_output?.buttons] || '';
  if (valid && (hwRevision !== cfg.revision || !hwDirty)) {
    byId('hw-mode').value = cfg.mode;
    byId('hw-origin').value = cfg.origin ?? -1;
    byId('hw-grid').checked = !!cfg.grid;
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
    origin:Number(byId('hw-origin').value),grid:byId('hw-grid').checked,
    rotation:Number(byId('hw-rotation').value),width:Number(byId('hw-width').value),
    height:Number(byId('hw-height').value),actions:mapping});
});
byId('hw-restore').addEventListener('click', () => {
  if (hwRevision && confirm('Restore previous display configuration?'))
    saveHardware({action:'restore',revision:hwRevision});
});
let powerRevision = null, powerDirty = false, powerBusy = false, powerWritable = false;
const powerIds = ['ups-profile','ups-capacity','power-mode','power-shunt','power-interval','power-warning'];
let localUpsCommissioned = false;
function showUpsOptions() {
  const profile = byId('ups-profile').value;
  const waveshare = profile === 'waveshare-c';
  const x306 = profile === 'geekworm-x306-v1.3';
  byId('sensor-config').hidden = !waveshare;
  byId('x306-config').hidden = !x306;
  for (const id of ['power-mode','power-shunt','power-interval','power-warning'])
    byId(id).disabled = !powerWritable || !waveshare;
  byId('ups-capacity').disabled = !powerWritable || !x306;
  byId('ups-profile-note').textContent = x306 ?
    'Zero 2 W only. This selection does not detect hardware or enable battery sensing.' :
    waveshare ? 'Uses the existing locally commissioned Waveshare sensor profile.' :
    'No battery readings. Existing Raspberry Pi power-health observations remain available.';
}
for (const id of powerIds) byId(id).addEventListener('input', () => {
  powerDirty = true;
  showUpsOptions();
  byId('power-result').textContent = '';
});
function renderPowerSettings(s) {
  if (powerBusy) return;
  const cfg = s.availability === 'current' ? s.power_settings : null;
  const valid = cfg?.state === 'known' && /^[0-9a-f]{16}$/.test(cfg.revision);
  powerWritable = valid && cfg.browser_write === true;
  for (const id of [...powerIds,'power-save']) byId(id).disabled = !powerWritable;
  byId('power-restore').disabled = !powerWritable || !cfg.can_restore;
  localUpsCommissioned = cfg?.local_commissioned ?? ['known','disabled'].includes(s.power?.state);
  byId('ups-profile').querySelector('[value="waveshare-c"]').disabled = !localUpsCommissioned;
  byId('power-config-status').textContent = !valid ? 'Preferences unavailable' :
    s.power?.hardware?.kind === 'autonomous' || s.power?.hardware?.kind === 'external' ||
    s.power?.revision === cfg.revision ? '' : 'Waiting for monitor…';
  if (valid && (powerRevision !== cfg.revision || !powerDirty)) {
    byId('ups-profile').value = !cfg.profile || cfg.profile === 'local' ?
      (localUpsCommissioned ? 'waveshare-c' : 'none') : cfg.profile;
    byId('ups-capacity').value = cfg.nominal_capacity_mah ?? '';
    byId('power-mode').value = cfg.mode;
    byId('power-shunt').value = cfg.shunt;

    byId('power-interval').value = cfg.interval;
    byId('power-warning').value = cfg.warning_mv ?? '';
    powerDirty = false;
  }
  showUpsOptions();
  powerRevision = valid ? cfg.revision : null;
}
async function savePower(payload) {
  if (powerBusy || !powerWritable) return;
  powerBusy = true;
  const result = byId('power-result');
  for (const id of [...powerIds,'power-save','power-restore']) byId(id).disabled = true;
  try {
    const r = await fetch('/api/settings/power',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify(payload),signal:AbortSignal.timeout(5000)});
    if (!r.ok) throw Error(r.status === 409 ? 'Preferences changed; refresh.' : 'Unable to save UPS preferences.');
    powerDirty = false;
    result.textContent = 'Preferences saved.';
  } catch(e) { result.textContent = e.message; }
  finally { powerBusy = false; poll(); }
}
byId('power-form').addEventListener('submit', e => {
  e.preventDefault();
  const profile = byId('ups-profile').value;
  if (!powerRevision || !confirm(profile === 'waveshare-c' ?
    'Apply UPS monitoring preferences? Confirm the shunt and advisory threshold against the hardware.' :
    'Save the configured UPS hardware? This does not change or verify the physical power supply.')) return;
  const optional = id => byId(id).value === '' ? null : Number(byId(id).value);
  savePower({action:'apply',revision:powerRevision,mode:byId('power-mode').value,
    profile, nominal_capacity_mah:optional('ups-capacity'),
    shunt:byId('power-shunt').value,capacity_mah:1000,
    interval:Number(byId('power-interval').value || 3),warning_mv:optional('power-warning')});
});
byId('power-restore').addEventListener('click', () => {
  if (powerRevision && confirm('Restore previous UPS monitoring preferences?'))
    savePower({action:'restore',revision:powerRevision});
});
let bridgeRevision = null, bridgeBusy = false;
const bridgeIds = ['bridge-name','bridge-volume','bridge-save','bridge-restore','bridge-export'];
for (const id of bridgeIds.slice(0,2)) byId(id).addEventListener('input', () => {
  byId('bridge-result').textContent = '';
});
function renderRadioDiagnostics(s) {
  const cards = byId('radio-cards'); cards.replaceChildren();
  const alert = byId('audio-alert'); alert.textContent = '';
  const r = s.availability === 'current' ? s.radio_diagnostics : null;
  if (!r) return;
  const a = r.bridge_audio;
  const issues = [];
  const status = known(s.information_server);
  if (status?.client_closed) issues.push('Client closed. Reconnect and use Disconnect before maintenance.');
  if (r.devices?.serial?.length === 0 || r.devices?.audio?.length === 0)
    issues.push('Check USB power and the data cable. After reconnecting, check both devices and restart qFT8 from Station when idle.');
  for (const [key,label] of [['serial','Radio control'],['audio','USB audio']]) {
    const devices = r.devices?.[key];
    if (!devices) continue;
    if (!devices.length) cards.append(item(label,'Disconnected'));
    for (const d of devices)
      cards.append(item(label,[d.usb?.manufacturer,d.usb?.product].filter(Boolean).join(' ') || 'Detected'));
  }
  if (a?.state === 'known') {
    for (const [label,list,selected] of [['Output',a.sinks,a.default_sink],['Input',a.sources,a.default_source]]) {
      const device = list?.find(d => d.name === selected);
      if (!device || device.null || device.monitor) issues.push(label+' unavailable');
    }
  }
  alert.textContent = issues.join(' · ');
}
function bridgePeers(bridge) {
  const peers = known(bridge?.tcp_peers);
  return Array.isArray(peers) ? peers.join(', ') : '';
}

function connectionBlock(s) {
  const bridge = s.bridge;
  const count = known(bridge?.tcp_connections);
  if (count > 0) {
    const peers = bridgePeers(bridge);
    return peers ? 'Disconnect client at ' + peers : 'Disconnect bridge clients';
  }
  if (known(bridge?.tcp_listener) === false) return 'Bridge port closed';
  if (count !== 0 || known(bridge?.tcp_listener) !== true || known(bridge?.tcp_idle) == null)
    return 'Connection status unavailable';
  if (known(bridge.tcp_idle) !== true) return 'Connection closing';
  const info = known(s.information_server);
  if (info?.clients > 0) return 'Disconnect the qFT8 client';
  if (info?.keyed === true) return 'Stop transmitting';
  return info?.maintenance_idle === true ? '' : (info?.maintenance_reason || 'Check qFT8 status and disable TX');
}

// Only the confirmed maintenance worker may disconnect clients. Configuration,
// recovery and network operations keep the stricter connectionBlock checks.
function maintenanceBlock(s) {
  if (s.availability !== 'current') return 'Wait for fresh station status';
  const info = known(s.information_server);
  if (info?.keyed || info?.activity === 'transmitting') return 'Stop transmitting and disable TX';
  if (info?.tx_armed) return 'Disable TX in qFT8';
  if (info?.maintenance_safe === true) {
    if (info.clients === 0) return connectionBlock(s);
    if (info.clients !== 1 || known(s.bridge?.tcp_connections) !== 1 ||
        known(s.bridge?.tcp_listener) !== true || known(s.bridge?.tcp_idle) !== false)
      return 'Client readings disagree. Wait for fresh status and check Radio.';
    return '';
  }
  if (info?.maintenance_safe === false) return info.client_closed ?
    'Reconnect and disconnect normally in qFT8, then retry' :
    'Disable TX, disconnect in qFT8 and check Radio for a fresh health report';
  return connectionBlock(s);
}

function interruption(command) {
  const after = {
    reboot:'The Pi will restart. Reconnect after startup.',
    shutdown:'The Pi will stay off until you restore power.',
    restart:'The bridge will restart.',
    rollback:'The previous appliance will be restored. Reload the console afterwards.'
  }[command] || 'The appliance will attempt to restore the previous bridge state afterwards.';
  return ' The bridge will stop and connected clients will be disconnected. '+after+
    '\n\nConfirm RF is physically inhibited, TX is disabled and you have a recovery path.';
}

function sessionLabel(info) {
  if (info.keyed || info.activity === 'transmitting') return 'Transmitting';
  if (info.clients === 0) return 'Waiting for client';
  if (info.clients !== 1) return 'Client unknown';
  if (info.serial_open === false) return 'Radio unavailable';
  if (info.activity === 'receiving') return 'Receiving';
  if (info.activity === 'decoding') return 'Decoding';
  if (info.activity === 'idle') return 'Idle';
  return info.sharing === false ? 'Bridge only' : 'Connected';
}

let slotClock = null;
function tickSlot() {
  if (!slotClock || document.hidden) return;
  const {start, utc, bar, label, period} = slotClock;
  const elapsed = performance.now() - start;
  if (elapsed > 12000) {
    bar.setAttribute('width',0);
    label.textContent = 'Waiting';
    slotClock = null;
    return;
  }
  const time = utc + elapsed;
  const phase = (time % period) / 1000;
  bar.setAttribute('width', phase * 300000 / period);
  label.textContent = (Math.floor(time/period)%2 ? 'Odd' : 'Even')+' · '+Math.floor(phase)+' / '+period/1000+' s';
}
setInterval(() => { if (!document.hidden) tickSlot(); }, 200);

function renderInstruments(strip,data,s) {
  slotClock = null;
  const sharing = data?.clients === 1 && data.sharing;
  const level = sharing && Number.isFinite(data.level_dbfs) ? data.level_dbfs : null;
  const client = document.createElement('small');
  client.className = 'client-line';
  const live = s.availability === 'current';
  const tcp = live ? known(s.bridge?.tcp_connections) : null;
  const connection = !live ? 'Waiting for station' : !data ?
    (tcp > 0 ? 'TCP connected · No qFT8 status' : known(s.bridge?.tcp_listener) ? 'Listening · No qFT8 status' : 'Check bridge') :
    data.clients === 1 ? ['Client',data.client_version,sharing ? '· Live status' : '· No shared readings'].filter(Boolean).join(' ') :
    data.clients === 0 ? 'No client' : 'Client unknown';
  client.append(icon('clients'),connection,readingButton('Client'));
  if (data?.encryption === 'on') client.append(' · Encrypted');
  strip.append(client);
  const signal = document.createElement('div');
  signal.className = 'signal-meter';
  const bars = svgNode('svg',{viewBox:'0 0 319 16',preserveAspectRatio:'none','aria-hidden':true});
  const count = level == null ? 0 : Math.round((90 + level) * 32 / 90);
  for (let i=0; i<32; i++) {
    bars.append(svgNode('rect',{x:i*10,y:0,width:8,height:16,rx:2,
      fill:i<27 || (level != null && data.clipping)?'currentColor':'var(--brand-copper)',opacity:i<count?1:.19}));
  }
  const audioLabel = document.createElement("b");
  audioLabel.append("Audio in",readingButton("Audio in"));
  signal.append(audioLabel,bars,level == null ? 'No reading' : data.clipping ? 'Clipping' : numeric(level,1,' dBFS'));
  if (level != null && data.clipping) signal.classList.add('clipping');
  strip.append(signal);
  const mode = live && sharing ? data.mode?.trim() : '';
  const period = mode?.toUpperCase()==='FT8' ? 15000 : mode?.toUpperCase()==='FT4' ? 7500 : null;
  if (period && Number.isFinite(s.observed_at) && known(s.clock)==='yes') {
    const lane = document.createElement('div'), label = document.createElement('span');
    lane.className = 'slot-lane';
    const track = svgNode('svg',{viewBox:'0 0 300 8',preserveAspectRatio:'none','aria-hidden':true});
    const bar = svgNode('rect',{width:0,height:8,rx:4,fill:'currentColor'});
    track.append(svgNode('rect',{width:300,height:8,rx:4,fill:'currentColor',opacity:.18}),bar);
    const slotTitle = document.createElement("b");
    slotTitle.append(mode+" slot",readingButton("Slot"));
    lane.append(slotTitle,track,label);
    strip.append(lane);
    slotClock = {start:performance.now(),utc:(s.observed_at+(s.age_seconds||0))*1000,bar,label,period};
    tickSlot();
  } else {
    const lane = document.createElement('div'), state = document.createElement('span');
    lane.className = 'slot-lane untimed';
    state.textContent = period ? 'Waiting for clock' :
      live && sharing ? [data.band,data.radio_mode].filter(Boolean).join(' · ') || '—' : '—';
    lane.append(mode || 'Mode unavailable',state);
    strip.append(lane);
  }
  const stats = document.createElement('div');
  stats.className = 'operating';
  function tile(symbol,label,value) {
    const box = document.createElement('div'), title = document.createElement('small');
    title.append(icon(symbol),label,readingButton(label));
    const reading = document.createElement('strong');
    reading.textContent = value;
    box.append(title,reading);
    stats.append(box);
    return box;
  }
  const signalDb = live && known(s.recovery)?.mode !== 'hotspot' ? known(s.wifi_dbm) : null;
  if (!['Ethernet','LAN','Offline'].includes(known(s.connection)?.mode)) {
  const wifi = tile('network','Wi-Fi',Number.isFinite(signalDb) ? signalDb+' dBm' :
    live && known(s.recovery)?.mode === 'hotspot' ? 'Hotspot' : '—');
  const strength = svgNode('svg',{class:'strength',viewBox:'0 0 32 20','aria-hidden':true});
  [-100,-80,-70,-60].forEach((threshold,i)=>strength.append(svgNode('rect',{
    x:i*8,y:15-5*i,width:6,height:5+5*i,rx:1,fill:'currentColor',
    opacity:Number.isFinite(signalDb) && signalDb>=threshold ? 1 : .2})));
  if (Number.isFinite(signalDb)) wifi.lastChild.prepend(strength);
  }
  const decodes = n=>Number.isFinite(n) ? n+(n===1?' decode':' decodes') : '—';
  if (sharing) {
    if (period || Number.isFinite(data.slot_decodes)) tile('audio','Last slot',decodes(data.slot_decodes));
    if (period || Number.isFinite(data.recent_decodes)) tile('pulse','10 min',decodes(data.recent_decodes));
    tile('clock','Client offset',data.offset_ms==null?'—':data.offset_ms+' ms');
  } else {
    tile('clock','Pi clock',!live || !known(s.clock) ? '—' : known(s.clock)==='yes'?'In sync':'Out of sync');
  }
  const tx = data?.keyed || data?.activity==='transmitting' ? 'On air' :
    data?.sdr_receiver && !data.tx_armed ? 'RX only' : !sharing || data.tx_armed==null ? '—' : data.tx_armed ? 'Armed' : 'Disarmed';
  const state = tile('power','TX',tx);
  if (tx==='On air'||tx==='Armed') state.className='armed';
  strip.append(stats);
}
const access = byId('password-form'), target = byId('target'), result = byId('password-result');
let accessBusy = false;
function renderAccess(s) {
  if (accessBusy) return;
  const recovery = known(s.recovery);
  const bridge = target.value === 'bridge';
  const reason = s.availability !== 'current' || !s.updates?.enabled || !s.identity?.browser_write
    ? 'Password changes unavailable' : bridge
    ? ((Number(s.qft8_version?.split('.')[0]) > 3 || (s.qft8_version?.startsWith('3.') && Number(s.qft8_version.split('.')[1]) >= 47)) ? connectionBlock(s) : 'Install qFT8 3.47 first')
    : recovery?.mode === 'lan' ? '' : 'Connect the station to your home network first';
  byId('target-hint').textContent = reason || (bridge ? 'Changing this password restarts the bridge.' : recovery.ssid);
  byId('password-save').disabled = Boolean(reason);
}
target.addEventListener('change', () => {
  byId('secret').value = byId('repeat').value = result.textContent = '';
  renderAccess(lastUpdates);
});
access.addEventListener('submit', async event => {
  event.preventDefault();
  const save = byId('password-save');
  if (accessBusy || save.disabled) return;
  const secret = byId('secret').value;
  if (!/^[A-Za-z0-9.!@#_+?=-]{8,63}$/.test(secret)) {
    result.textContent = 'Use the characters listed above.';
    return;
  }
  if (secret !== byId('repeat').value) {
    result.textContent = 'Passwords do not match.';
    return;
  }
  const bridge = target.value === 'bridge';
  if (!confirm(bridge ? 'Confirm TX is disabled and clients are disconnected. Change the password and restart the bridge?' :
    'Change the hotspot password? Use the new password next time you connect.')) return;
  accessBusy = true;
  for (const control of access.elements) control.disabled = true;
  byId('secret').value = byId('repeat').value = '';
  result.textContent = bridge ? 'Restarting the bridge…' : 'Saving…';
  try {
    const response = await fetch('/api/settings/password',{method:'POST', headers:{'Content-Type':'application/json'},
      body:JSON.stringify({target:target.value,password:secret}),signal:AbortSignal.timeout(215000)});
    const data = await response.json();
    result.textContent = response.ok && data.revision ? (bridge ? 'Bridge restarted. Reconnect with your new password.' :
      'Hotspot password saved.') : data.error || 'Could not save the password.';
  } catch { result.textContent = 'No confirmation received. Check the connection.'; }
  finally {
    accessBusy = false;
    for (const control of access.elements) control.disabled = false;
    renderAccess(lastUpdates);
    poll();
  }
});

// The collector owns measurement history; rendering never polls another source.
function instrumentValue(reading) {
  if (!reading || !['tx_sample','last_tx'].includes(reading.state) ||
      !Number.isFinite(reading.value)) return '—';
  return reading.value.toFixed(2).replace(/\.?0+$/, '') +
    (reading.unit === 'ratio' ? ':1' : ' ' + reading.unit);
}
function instrumentState(reading, age=0) {
  if (!reading) return 'Unknown';
  if (['tx_sample','last_tx'].includes(reading.state)) {
    const seconds = Math.max(0, Math.floor((reading.observed_age_s ?? 0)+age));
    return (reading.state === 'tx_sample' ? 'TX sample' : 'Last TX') +
      ' · seen ' + seconds + ' s ago';
  }
  return ({not_exposed:'Not exposed by qFT8',tx_only:'TX only · no sample',
           stale:'Last TX expired', invalid:'Invalid report', unavailable:'No reading',
           unknown:'Unknown'})[reading.state] || 'Unknown';
}
function renderRF(container, s, summary=false) {
  const measurements = s.availability === 'current' ? s.radio_instruments : null;
  container.replaceChildren();
  const keys = summary ? ['power_w','swr'] : ['power_w','swr','voltage_v','current_a','input_power_w'];
  const labels = {power_w:'RF output',swr:'SWR',voltage_v:'Radio supply voltage',
                  current_a:'Radio supply current',input_power_w:'Radio input power'};
  for (const key of keys) {
    const el = document.createElement('div'), title=document.createElement('small');
    const val=document.createElement('strong'), detail=document.createElement('small');
    title.textContent = labels[key];
    val.textContent = instrumentValue(measurements?.[key]);
    detail.textContent = instrumentState(measurements?.[key], s.age_seconds || 0);
    el.append(title,val,detail);
    container.append(el);
  }
}

function renderSession(s) {
  const data = s.availability === 'current' && known(s.information_server);
  const panel = byId('session'), strip = byId('session-overview');
  panel.replaceChildren();
  strip.replaceChildren();
  panel.hidden = !data;
  strip.hidden = false;
  if (!data) {
    const title = document.createElement('div');
    title.className = 'on-air';
    const name = document.createElement('strong');
    name.textContent = 'qFT8 bridge';
    title.append(name);
    strip.append(title);
    renderInstruments(strip,null,s);
    return;
  }
  const label = sessionLabel(data);
  const frequency = data.frequency_hz == null ? '' : (data.frequency_hz/1e6).toFixed(6).replace(/0{1,3}$/, '')+' MHz';
  const mode = [data.band,data.mode,data.radio_mode].filter(Boolean).join(' · ');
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
  const preview = headline.cloneNode(true);
  if (!/^(FT4|FT8)$/i.test(data.mode || "")) preview.querySelector("small")?.remove();
  strip.append(preview);
  if (data.model) {
    const radioIdentity = document.createElement('small');
    radioIdentity.textContent = data.model;
    strip.append(radioIdentity);
  }
  const rf = document.createElement('div');
  rf.className = 'rf-instruments rf-summary';
  renderRF(rf,s,true);
  strip.append(rf);
  renderInstruments(strip,data,s);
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
    lane.className = data.clipping ? 'rx-level clipping' : 'rx-level';
    lane.append(meter, numeric(data.level_dbfs,1,' dBFS') + (data.clipping ? ' · Clipping' : ''));
    panel.append(lane);
  }
  const stats = document.createElement('dl');
  for (const [name,value] of [
    ['Client version',data.client_version],
    ['Transceiver',data.model],['CAT',data.cat],
    ['Last slot decodes',data.slot_decodes],['Decodes · 10 min',data.recent_decodes],
    ['Clock offset',data.offset_ms == null ? null : data.offset_ms+' ms'],
    ['TX armed',data.tx_armed == null ? null : data.tx_armed ? 'Yes' : 'No']]) {
    if (value == null) continue;
    const term = document.createElement('dt'), description = document.createElement('dd');
    term.textContent = name;
    term.append(readingButton(name));
    description.textContent = value;
    stats.append(term,description);
  }
  panel.append(stats);
}

function renderBridge(s) {
  renderSession(s);
  renderRF(byId('radio-instruments'),s);
  const cards = byId('bridge-cards'); cards.replaceChildren();
  const live = s.availability === 'current';
  const b = live ? s.bridge : null;
  const listening = known(b?.tcp_listener);
  const info = live ? known(s.information_server) : null;
  const count = info?.clients ?? known(b?.tcp_connections);
  cards.append(indicator('bridge','Bridge',listening == null ? null : listening ? 'Ready' : 'Offline','Ready'),
    indicator('link','Encryption',info?.encryption,'on'),
    indicator('clients',info ? 'Client' : 'Connection',count == null ? null : count ? 'Connected' : 'Waiting',
      count ? 'Connected' : 'Waiting'));
  const peers = info?.clients === 0 ? '' : bridgePeers(b);
  if (peers) {
    const addresses = document.createElement('small');
    addresses.className = 'peer-address';
    addresses.textContent = peers;
    cards.lastElementChild.append(addresses);
  }
}

const bridgePanel = document.querySelector('.bridge-config');
let bridgeProfile, secretTimer;
const advanced = byId('bridge-advanced');
const optionField = key => byId('bo-'+key);
function switchReceiver() {
  const sdr = optionField('mode').value === 'sdr';
  optionField('radio').hidden = sdr;
  optionField('sdr').hidden = !sdr;
  optionField('sdr').open = sdr;
  byId('bridge-volume').closest('.field-row').hidden = sdr;
}
optionField('mode').onchange = switchReceiver;
function clearSecret() {
  clearTimeout(secretTimer);
  optionField('secret').textContent = '';
  optionField('show-password').textContent = 'Show bridge password';
}
optionField('secret').closest('details').addEventListener('toggle', e=>{if(!e.target.open) clearSecret();});
document.addEventListener('visibilitychange', clearSecret);
window.addEventListener('pagehide', clearSecret);
function fillOptions(cfg) {
  advanced.hidden = !cfg.advanced;
  optionField('reset').hidden = !cfg.advanced;
  optionField('notice').textContent = cfg.advanced ? '' :
    'Extended options require the managed launcher and dedicated bridge 3.50 or 3.51.';
  if (!cfg.advanced) return;
  optionField('receiver').replaceChildren(...cfg.receivers.map(key => new Option(key,key)));
  for (const [key,value] of Object.entries(cfg.options)) {
    const el = optionField(key);
    if (typeof value === 'boolean') el.checked = value;
    else el.value = Array.isArray(value) ? value.join('\n') : value;
  }
  optionField('sdr_serial').disabled = cfg.sdr_serial_supported !== true;
  optionField('key-status').textContent = cfg.has_key ? 'Read key saved' : 'No read key saved';
  optionField('key').value = '';
  optionField('remove').checked = false;
  byId('bridge-preview').textContent = 'Saved arguments\n'+cfg.arguments.map(v =>
    /\s/.test(v) ? JSON.stringify(v) : v).join(' ');
  switchReceiver();
}
optionField('reset').onclick = () => {
  if (!bridgeProfile?.defaults || bridgeBusy) return;
  if (!confirm('Reset extended settings and remove the API key? Name, bridge password and TX audio stay unchanged. Apply changes to restart.')) return;
  fillOptions({...bridgeProfile, options:bridgeProfile.defaults});
  optionField('remove').checked = true;
};
function readOptions() {
  const options = {};
  for (const [key,value] of Object.entries(bridgeProfile.options)) {
    const el = optionField(key);
    options[key] = typeof value === 'boolean' ? el.checked :
      typeof value === 'number' ? Number(el.value) :
      Array.isArray(value) ? el.value.split('\n').map(s=>s.trim()).filter(Boolean) : el.value.trim();
  }
  return options;
}
function delta(target) {
  const current = bridgeProfile.options;
  if (!current) return '';
  const changes = Object.entries(target.options || {}).filter(([k,v]) =>
    JSON.stringify(current[k]) !== JSON.stringify(v));
  return changes.map(([k,v])=>'\n'+k.replaceAll('_',' ')+': '+JSON.stringify(v)).join('')+
    (target.key === undefined ? '' : target.key ? '\nReplace API key' : '\nRemove API key');
}
for (const action of ['devices','version','receivers','help','show-password','new-password']) {
  optionField(action).onclick = async () => {
    if (bridgeBusy || !bridgeRevision) return;
    const result = byId('bridge-result');
    const visible = optionField('secret').textContent;
    clearSecret();
    if (action === 'show-password' && visible) return;
    const risk = action.endsWith('password');
    const warning = risk ? 'Anyone monitoring HTTP can see the password. Use only an isolated network.\n' : '';
    const interruption = ['devices','new-password'].includes(action) ?
      'This restarts the bridge. Physically inhibit RF, disable TX and disconnect clients.\n' : '';
    if (!confirm(warning+interruption+optionField(action).textContent+'?')) return;
    const payload = {action,revision:bridgeRevision,confirmed:true};
    if (risk) payload.risk = true;
    bridgeBusy = advanced.disabled = true;
    optionField('output').textContent = '';
    result.textContent = 'Checking the installed bridge…';
    try {
      const r = await fetch('/api/settings/bridge',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify(payload),signal:AbortSignal.timeout(185000)});
      const data = await r.json();
      if (!r.ok) throw Error(data.error || 'Bridge action failed.');
      result.textContent = '';
      if (action === 'show-password' && bridgePanel.open && !document.hidden) {
        optionField('secret').textContent = data.secret;
        optionField(action).textContent = 'Hide password';
        secretTimer = setTimeout(clearSecret,15000);
      } else if (action === 'new-password') {
        result.textContent = data.output;
        bridgeRevision = null;
        for (const id of bridgeIds) byId(id).disabled = true;
      } else optionField('output').textContent = data.output || '';
    } catch(e) { result.textContent = e.message; }
    finally { bridgeBusy = false; advanced.disabled = !bridgeRevision; }
  };
}
byId('bridge-inspect').onclick = () => {
  const details = byId('bridge-details');
  details.hidden = !details.hidden;
  byId('bridge-inspect').setAttribute('aria-expanded', String(!details.hidden));
};
byId('bridge-export').onclick = () => {
  if (!bridgeProfile || bridgeBusy) return;
  // Positive list only. Never serialise a response, revision or discovery name.
  const safe = {schema:bridgeProfile.schema?.version ?? null, tx_volume:bridgeProfile.tx_volume};
  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob([JSON.stringify(safe,null,2)],{type:'application/json'}));
  link.download = 'bridge-settings.json';
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),60000);
};
function describeBridge(cfg) {
  return cfg.name + ' · ' + (cfg.options?.mode==='sdr' ? cfg.options.receiver+' · Receive only' : cfg.tx_volume + '% TX audio');
}
async function saveBridge(payload) {
  if (bridgeBusy) return;
  const reading = payload.action === 'read';
  if (!reading) {
    if (!bridgeRevision || !bridgeProfile) return;
    const restore = payload.action === 'restore';
    const target = restore ? bridgeProfile.previous : payload;
    if (target && target.name === bridgeProfile.name && target.tx_volume === bridgeProfile.tx_volume && !restore && !delta(target)) {
      byId('bridge-result').textContent = 'Already installed. No restart needed.';
      return;
    }
    const summary = target ? describeBridge(target) : 'Previous settings';
    const c = target?.options;
    if (c && (c.outside || !c.encryption || c.access !== 'device' || (c.mode==='sdr' && c.bias_tee))) {
      const warnings = [
        c.outside && 'Bridge accepts clients outside the LAN. Use a long password.',
        !c.encryption && 'Audio and commands will travel unencrypted. Match the client.',
        c.access !== 'device' && 'The status API will be accessible beyond this Pi: '+c.access+'.',
        c.mode==='sdr' && c.bias_tee && 'DC on antenna input. Check compatibility before enabling.'
      ].filter(Boolean);
      if (!confirm(warnings.join('\n')+'\nConfirm these settings?')) return;
      payload.risk = true;
    }
    if (!confirm((restore ? 'Restore previous settings' : 'Apply changes') +
        ' and restart qFT8?\n\nFrom ' + describeBridge(bridgeProfile) + '\nTo ' + summary + (target ? delta(target) : '') + (restore ? '\nRestore the previous API credential too.' : '') +
        '\n\nConfirm RF is physically inhibited, TX is disabled and all clients are disconnected. Check audio drive before transmitting.')) return;
    payload.confirmed = true;
  }
  bridgeBusy = true;
  advanced.disabled = true;
  clearSecret();
  bridgeProfile = null;
  byId('bridge-installed').textContent = '';
  byId('bridge-preview').textContent = '';
  const result = byId('bridge-result');
  result.textContent = reading ? 'Reading settings…' : 'Checking the station and restarting qFT8…';
  for (const id of bridgeIds) byId(id).disabled = true;
  try {
    const r = await fetch('/api/settings/bridge',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify(payload),signal:AbortSignal.timeout(185000)});
    const cfg = await r.json();
    if (!r.ok || !cfg.revision) throw Error(cfg.error || 'Reopen Bridge Configuration to check the installed values.');
    bridgeRevision = cfg.revision;
    bridgeProfile = cfg;
    byId('bridge-installed').textContent = 'Installed · ' + describeBridge(cfg);
    if (cfg.schema?.version === 1) {
      const {name,tx_volume} = cfg.schema;
      byId('bridge-name').maxLength = name.limit;
      byId('bridge-volume').min = tx_volume.min;
      byId('bridge-volume').max = tx_volume.max;
      byId('bridge-preview').textContent = 'Schema 1 · ' + name.option + ' [hidden] ' +
        tx_volume.option + ' ' + cfg.tx_volume;
    } else {
      byId('bridge-preview').textContent = 'Schema unavailable. Check the worker version.';
    }
    byId('bridge-name').value = cfg.name;
    byId('bridge-volume').value = cfg.tx_volume;
    fillOptions(cfg);
    advanced.disabled = !cfg.advanced;
    for (const id of bridgeIds) byId(id).disabled = false;
    byId('bridge-restore').disabled = !cfg.can_restore;
    result.textContent = reading ? '' : 'Settings applied. Bridge listener verified. Check audio before enabling TX.';
  } catch(e) {
    bridgeRevision = null;
    result.textContent = e.message + ' Close and reopen Bridge Configuration to reload.';
  } finally { bridgeBusy = false; }
}
bridgePanel.addEventListener('toggle', () => {
  clearSecret();
  optionField('key').value = '';
  optionField('output').textContent = '';
  if (bridgePanel.open) saveBridge({action:'read'});
});
byId('bridge-form').addEventListener('submit', e => {
  e.preventDefault();
  const name = byId('bridge-name').value.trim(), tx_volume = Number(byId('bridge-volume').value);
  if (name.startsWith('-') || !/^[A-Za-z0-9 ._-]{1,64}$/.test(name)) {
    byId('bridge-result').textContent = 'Use 1–64 letters, numbers, spaces, dots, underscores or hyphens. Start without a hyphen.';
    return;
  }
  const payload = {action:'apply',revision:bridgeRevision,name,tx_volume};
  if (bridgeProfile?.advanced) {
    payload.options = readOptions();
    if (optionField('remove').checked) payload.key = '';
    else if (optionField('key').value) payload.key = optionField('key').value;
  }
  saveBridge(payload);
});
byId('bridge-restore').onclick = () => saveBridge({action:'restore',revision:bridgeRevision});
byId('install-log').onclick = async () => {
  const note = byId('log-result');
  try {
    const r = await post('installation-log',{download:true});
    if (!r.ok) throw Error();
    const link = document.createElement('a');
    link.href = URL.createObjectURL(await r.blob());
    link.download = 'qFT8-install.log';
    link.click();
    setTimeout(()=>URL.revokeObjectURL(link.href),60000);
    note.textContent = 'Installation log downloaded. Review before sharing.';
  } catch { note.textContent = 'No installation log available. Earlier installations may have no record.'; }
};
let loadedRevision;
const software = {
  os: ['Raspberry Pi OS','chip','Install package updates for this OS release? Services may restart. Keep a current backup.'],
  bridge: ['qFT8','bridge','Install the latest stable ARM64 build from the qFT8 author? The bridge will restart.'],
  appliance: ['qFT8PiBridge','overview','Install this revision? Switching releases can install older software. The console and active display will restart.']
};
let updateBusy = false;
let lastUpdates = {};
const updatePanels = {};
for (const [key,[name,symbol]] of Object.entries(software)) {
  const panel = byId('update-' + key);
  const title = document.createElement('h2');
  title.append(icon(symbol), name, readingButton(name));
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
  if (key === 'appliance') {
    const force = document.createElement('button'), recover = document.createElement('button');
    force.id = 'force-update';
    force.textContent = 'Force update';
    force.setAttribute('aria-describedby',state.id);
    recover.id = 'recover-update';
    recover.textContent = 'Recover appliance';
    recover.hidden = true;
    controls.append(force,recover);
    Object.assign(updatePanels[key],{force,recover});
    force.onclick = () => {
      if (forceWaiting) { forceWaiting = false; return; }
      requestUpdate(key,lastUpdates?.updates?.jobs?.appliance?.state === 'ready',true);
    };
    recover.onclick = () => requestUpdate(key,false,false,true);
  }
  check.onclick = () => requestUpdate(key,false);
  apply.onclick = () => requestUpdate(key,true);
}

function operatorUpdateAllowed(s) {
  const info = known(s?.information_server);
  return s?.availability === 'current' && info?.operator_update === true &&
    info.keyed === false && !info.tx_armed && info.activity !== 'transmitting';
}
let forceWaiting = false;
function renderUpdates(s) {
  lastUpdates = s;
  byId('bridge-runtime').textContent = s.availability === 'current' && s.qft8_version ?
    ['qFT8 ' + s.qft8_version,s.qft8_distribution].filter(Boolean).join(' · ') : 'Version unavailable';
  const info = s.availability === 'current' && s.updates;
  const jobs = info?.jobs || {};
  if (info?.commit && !loadedRevision) loadedRevision = info.commit;
  if (info?.commit && info.commit !== loadedRevision && !byId('update').hidden &&
      info.jobs?.appliance?.state === 'installed' && !document.hidden) {
    location.reload();
    return;
  }
  byId('refresh-console').hidden = !info?.commit || info.commit === loadedRevision;
  const active = Object.keys(software).find(key=>['checking','installing'].includes(jobs[key]?.state));
  const pending = updateBusy || Boolean(active);
  const blocked = maintenanceBlock(s);
  for (const [key,view] of Object.entries(updatePanels)) {
    const job = jobs[key] || {};
    view.panel.hidden = false;
    view.panel.setAttribute('aria-busy',String(['installing','checking'].includes(job.state)));
    view.panel.dataset.state = job.state || 'unknown';
    const installed = {os:info?.os_name,bridge:[s.qft8_version,s.qft8_distribution].filter(Boolean).join(' · '),
      appliance:[s.appliance_version,info?.commit].filter(Boolean).join(' · ')}[key];
    view.version.textContent = info && installed ? installed : '';
    const messages = {current:key === 'bridge' ? 'Up to date' : key === 'os' ? 'No eligible upgrades' : 'Up to date',ready:job.label+' available',checking:'Checking…',
      installing:job.stage || 'Installing…',installed:key === 'appliance' && job.label?.includes(info?.commit) ? 'Installed' : 'Installed · '+job.label,failed:job.message,expired:'Check again'};
    let status = !info ? 'Waiting for station' : !info.enabled ? 'Updates unavailable' : messages[job.state] || '';
    if (job.state === 'ready' && job.offered_commit) status += ' · '+job.offered_commit;
    if (key === 'os' && info?.reboot) status = [status,'Restart required'].filter(Boolean).join(' · ');
    if (job.state === 'ready' && info.enabled) {
      const reason = active ? software[active][0] + ' maintenance in progress' :
        updateBusy ? 'Waiting for station' : blocked;
      if (key === 'appliance' && !active && !updateBusy && blocked && operatorUpdateAllowed(s))
        status += ' · Limited client status. Force update can disconnect the client.';
      else if (reason) status += ' · '+reason;
    }
    if (view.state.textContent !== status) view.state.textContent = status;
    view.check.disabled = !info?.enabled || pending;
    view.apply.hidden = job.state !== 'ready';
    view.apply.disabled = view.check.disabled || Boolean(blocked);
    if (view.force) {
      view.force.textContent = forceWaiting ? 'Cancel wait' : job.state === 'ready' ? 'Force update' : 'Force check';
      view.force.disabled = !forceWaiting && (!info?.enabled || updateBusy ||
        (job.state === 'ready' && Boolean(blocked) && !operatorUpdateAllowed(s)));
      view.recover.disabled = !info?.enabled || pending || Boolean(connectionBlock(s));
    }
  }
}

async function requestUpdate(key, install, force=false, recover=false) {
  const view = updatePanels[key];
  if (recover ? view.recover.disabled : force ? view.force.disabled : view.check.disabled || (install && (view.apply.disabled || view.apply.hidden))) return;
  const job = lastUpdates.updates.jobs[key] || {};
  const payload = {component:key,action:install ? 'install' : 'check'};
  if (recover) {
    if (!confirm('Restore the previous appliance after an interrupted update? Physically inhibit RF, disable TX and disconnect clients first.')) return;
    Object.assign(payload,{action:'recover',confirmed:true});
  }
  if (force && !install && !confirm('Wait up to three minutes to check for updates? No update will be installed.')) return;
  if (install) {
    const [name,,question] = software[key];
    const wait = force ? 'Wait up to three minutes for other work to finish. Keep this page open.\n\n' : '';
    const runtime = key === 'bridge' ? '\nThe dedicated bridge may install OpenJDK 21 Headless via APT. OS packages are not rolled back.' : '';
    const ordered = force && key === 'appliance' && operatorUpdateAllowed(lastUpdates);
    const notice = ordered ? 'Operator override. Client activity or arming may be unavailable. The bridge will disconnect clients, including any that reconnect. They may reconnect after restart. Confirm automatic TX is disabled on every client and RF is physically inhibited until verification.\n\n' : '';
    if (!confirm(notice+wait+name+' · '+job.label+'\n\n'+question+runtime+
      interruption('install'))) return;
    Object.assign(payload,{confirmed:true,revision:job.revision});
    if (ordered) payload.rf_inhibited=true;
  }
  updateBusy = true;
  view.feedback.textContent = '';
  renderUpdates(lastUpdates);
  try {
    const deadline = performance.now()+180000;
    let result;
    while (true) {
      const response = await fetch('/api/updates',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify(payload),signal:AbortSignal.timeout(6500)});
      result = await response.json();
      if (response.ok) break;
      if (view.recover) view.recover.hidden = !result.error?.startsWith('Interrupted installation');
      if (!force || !result.error?.startsWith('Maintenance busy:')) {
        view.feedback.textContent = result.error || 'Check the update service';
        return;
      }
      forceWaiting = true;
      renderUpdates(lastUpdates);
      view.feedback.textContent = result.error + ' Waiting for access…';
      await new Promise(resolve=>setTimeout(resolve,3000));
      if (!forceWaiting || performance.now() >= deadline || (install && maintenanceBlock(lastUpdates) && !(payload.rf_inhibited && operatorUpdateAllowed(lastUpdates)))) {
        view.feedback.textContent = !forceWaiting ? 'Wait cancelled' : 'Wait ended. Check station status.';
        return;
      }
      forceWaiting = false;
      renderUpdates(lastUpdates);
    }
    view.feedback.textContent = recover ? 'Recovery requested. Reload when available.' : '';
    if (recover) { view.recover.hidden = true; return; }
    // The collector can still hold the previous snapshot for a few seconds.
    for (let i=0;i<12 && lastUpdates?.updates?.jobs?.[key]?.revision !== result.revision;i++) {
      await new Promise(resolve=>setTimeout(resolve,1000));
    }
  } catch { view.feedback.textContent = 'Check station status before trying again'; }
  finally { forceWaiting = false; updateBusy = false; renderUpdates(lastUpdates); }
}

const feedback = byId('notice');
let lastChannel, managing = false;
function renderTools(s) {
  const u = s.updates || {};
  const live = s.availability === 'current';
  const allowed = live && u.enabled && s.identity?.browser_write;
  const block = live ? connectionBlock(s) : 'Waiting for station';
  const recovery = known(s.recovery);
  const safety = maintenanceBlock(s);
  byId('station-block').textContent = safety;
  byId('network-block').textContent = block;
  byId('keep').hidden = !live || !s.network_trial;
  byId('collect').disabled = collecting;
  byId('about').textContent = [s.appliance_version && 'qFT8PiBridge '+s.appliance_version,
    s.qft8_version && 'qFT8 '+s.qft8_version,u.os_name].filter(Boolean).join(' · ');
  if (u.channel && lastChannel !== u.channel) {
    byId('channel').value = lastChannel = u.channel;
  }
  byId('working').hidden = !Object.values(u.jobs || {}).some(j=>['checking','installing'].includes(j.state));
  byId('last-update').textContent = u.last ? 'Last update · '+software[u.last.component][0]+' · '+
    u.last.label+' · '+new Date(u.last.at*1000).toLocaleString() : '';
  const list = byId('wifi-list');
  const names = s.saved_networks || [];
  if (live && list.dataset.names !== JSON.stringify(names)) {
    list.replaceChildren(...names.map(n=>new Option(n,n)));
    list.dataset.names = JSON.stringify(names);
  }
  byId('hotspot-name').placeholder = recovery?.ssid || 'Hotspot';
  for (const button of document.querySelectorAll('[data-command]')) {
    const action = button.dataset.command;
    if (action === 'rollback') {
      button.hidden = !u.previous;
      button.textContent = 'Restore '+u.previous;
    }
    button.disabled = !allowed || managing || (['hotspot','join','clock'].includes(action) && !!block) ||
      (['restart','reboot','shutdown','rollback'].includes(action) && !!safety) ||
      (['join','forget'].includes(action) && !list.value) ||
      (['hotspot','rename'].includes(action) && recovery?.mode !== 'lan') ||
      (action === 'clock' && known(s.clock) === 'yes') || !byId('working').hidden;
  }
  byId('recover-radio').disabled = document.querySelector('[data-command="restart"]').disabled;
}
async function post(path,data,timeout=65000) {
  return fetch('/api/'+path,{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify(data),signal:AbortSignal.timeout(timeout)});
}
async function operate(payload) {
  if (managing) return;
  managing = true;
  feedback.textContent = 'Working…';
  renderTools(lastUpdates);
  try {
    const response = await post('control',payload,205000);
    const out = await response.json();
    if (!response.ok) throw new Error(out.error || 'Could not apply the change.');
    const recovery = known(lastUpdates.recovery);
    const address = payload.command === 'hotspot' ? 'http://'+recovery.address+':8080/' : 'the station console';
    feedback.textContent = out.switching ? 'Reconnect to '+address+' and select Keep connection within two minutes.' :
      ({reboot:'Restart requested',shutdown:'Shutdown requested',rollback:'Restored. Reload the console.'}[payload.command] || 'Done');
  } catch (e) { feedback.textContent = 'Check the station. '+e.message; }
  finally { managing = false; poll(); }
}
byId('keep').onclick = () => operate({action:'confirm-network',token:lastUpdates.network_trial});
for (const button of document.querySelectorAll('[data-command]')) button.onclick = () => {
  const command = button.dataset.command;
  const payload = {action:'control',command,confirmed:true};
  if (command === 'channel') payload.value = byId('channel').value;
  if (command === 'clock') payload.epoch = Math.floor(Date.now()/1000);
  if (command === 'rename') payload.name = byId('hotspot-name').value;
  if (['forget','join'].includes(command)) payload.name = byId('wifi-list').value;
  if (command === 'save') {
    payload.name = byId('wifi-name').value;
    payload.password = byId('wifi-key').value;
    if (payload.password.length < 8) { feedback.textContent = 'Use 8–63 characters.'; return; }
  }
  const message = ['channel','save','rename','forget'].includes(command) ? '' :
    ['restart','reboot','shutdown','rollback'].includes(command) ? interruption(command) :
    ' Disable TX and disconnect radio clients first.';
  const switching = ['hotspot','join'].includes(command) ? ' You will need to reconnect and confirm within two minutes.' : '';
  if (!confirm(button.textContent+'?'+message+switching)) return;
  byId('wifi-key').value = '';
  operate(payload);
};
let collecting=false;
const hardwareCase = byId('hardware-case');
const hardwareDownload = byId('hardware-download');
function clearHardwareReport() {
  if (hardwareDownload.href) URL.revokeObjectURL(hardwareDownload.href);
  hardwareDownload.removeAttribute('href');
  hardwareDownload.hidden = true;
  byId('hardware-note').textContent = '';
}
hardwareCase.onchange = clearHardwareReport;
byId('check-hardware').onclick = async () => {
  const button = byId('check-hardware'), note = byId('hardware-note');
  button.disabled = hardwareCase.disabled = true;
  clearHardwareReport();
  note.textContent = 'Reading equipment…';
  try {
    const response = await post('hardware-check', {case:hardwareCase.value}, 12000);
    if (!response.ok || response.headers.get('Content-Type') !== 'application/zip') throw new Error();
    hardwareDownload.href = URL.createObjectURL(await response.blob());
    hardwareDownload.download = 'qFT8-hardware-'+new Date().toISOString().replace(/:/g,'-')+'.zip';
    hardwareDownload.hidden = false;
    note.textContent = 'Ready. Read both files before sharing. Nothing has been sent.';
  } catch {
    note.textContent = 'Check failed. Try again or use the command in the manual.';
  } finally {
    button.disabled = hardwareCase.disabled = false;
  }
};
byId('collect').onclick = async () => {
  const link = byId('download'), note = byId('collect-note');
  collecting = byId('collect').disabled = true;
  if (link.href) URL.revokeObjectURL(link.href);
  link.hidden = true;
  note.textContent = 'Collecting station logs…';
  try {
    const r = await post('support',{collect:true});
    if (!r.ok || r.headers.get('Content-Type') !== 'application/zip') throw new Error();
    link.href = URL.createObjectURL(await r.blob());
    link.download = 'qFT8-support-'+new Date().toISOString().replace(/:/g,'-')+'.zip';
    link.hidden = false;
    note.textContent = 'Ready to download. Nothing has been sent.';
  } catch { note.textContent = 'Collection failed. Check the maintenance service.'; }
  finally { collecting = byId('collect').disabled = false; }
};

const lightKeys = ['dim','shade','sleep','battery_sleep','wake'];
let lightBase, timingBase, lightBusy = false, timingBusy = false;
function showLog(id, rows, format) {
  const list = byId(id);
  const lines = rows.map(format);
  list.hidden = !lines.length;
  list.previousElementSibling.hidden = list.hidden;
  if (id !== 'link-log') list.parentElement.hidden = list.hidden;
  if (list.dataset.lines === JSON.stringify(lines)) return;
  list.dataset.lines = JSON.stringify(lines);
  list.replaceChildren(...lines.map(line => {
    const li = document.createElement('li');
    li.textContent = line;
    return li;
  }));
}
byId('recover-radio').onclick = () => document.querySelector('[data-command="restart"]').click();
function renderField(s) {
  const restart = document.querySelector('[data-command="restart"]');
  byId('recover-radio').disabled = restart.disabled;
  const reason = byId('station-block').textContent;
  byId('recovery-reason').textContent = reason || (restart.disabled ?
    'Waiting for station controls' : 'Restart disconnects clients. Disable TX and physically inhibit RF first.');

  const live = s.availability === 'current';
  const cfg = s.lighting;
  const state = live && s.display_output?.light;
  const ready = live && cfg?.revision && s.hardware_settings?.browser_write;
  const supported = ['on','off','dim'].includes(state);
  for (const id of ['light-on','light-off','light-form']) byId(id).hidden = state === 'unsupported';
  byId('light-state').textContent = ({on:'Backlight on',off:'Screen asleep',dim:'Image dimmed',
    unsupported:'This output has no configured backlight'})[state] || 'Waiting for screen status';
  for (const id of [...lightKeys,'light-save','light-on','light-off'])
    byId(id).disabled = !ready || !supported || lightBusy;
  if (ready && (!lightBase || (!lightBusy && lightBase.revision !== cfg.revision && !byId('light-form').matches(':focus-within')))) {
    lightBase = cfg;
    for (const key of lightKeys) {
      if (key === 'wake') byId(key).checked = cfg[key];
      else byId(key).value = cfg[key];
    }
  }
  const timing = s.network_timing;
  const canTime = live && Array.isArray(timing) && s.identity?.browser_write && s.updates?.enabled;
  for (const id of ['fallback-delay','retry-delay','timing-save']) byId(id).disabled = !canTime || timingBusy;
  if (canTime && !timingBase) {
    timingBase = timing;
    byId('fallback-delay').value = timing[0];
    byId('retry-delay').value = timing[1];
  }
  const link = live && known(s.connection), recovery = live && known(s.recovery);
  byId('link-now').textContent = link?.mode === 'Hotspot' ?
    (recovery?.manual === true ? 'Selected hotspot' : recovery?.manual === false ? 'Automatic hotspot' : 'Hotspot') :
    '';
  const time = t => new Date(t*1000).toLocaleTimeString();
  if (!live) {
    for (const id of ['link-log','update-log','load-log']) {
      showLog(id, [], String);
    }
  } else {
    showLog('link-log',s.recent?.links || [],v=>time(v.at)+' · '+v.mode);
    showLog('update-log',s.updates?.history || [],v=>new Date(v.at*1000).toLocaleString()+' · '+
      (software[v.component]?.[0] || v.component)+' · '+v.label+' · '+v.state);
    showLog('load-log',s.recent?.load || [],v=>time(v.at)+' · '+numeric(Math.abs(v.watts ?? NaN),2,' W')+' · '+direction({direction:v.flow}));
  }
}
async function setLight(action) {
  if (!lightBase || lightBusy) return;
  const prefs = Object.fromEntries(lightKeys.map(k=>[k,action !== 'save' ? lightBase[k] :
    k === 'wake' ? byId(k).checked : Number(byId(k).value)]));
  lightBusy = true;
  renderField(lastUpdates);
  const note = byId('light-note');
  try {
    const response = await post('settings/light',{action,prefs,revision:lightBase.revision},6000);
    if (!response.ok) {
      if (response.status === 409) lightBase = null;
      throw Error('Check the latest screen settings and try again.');
    }
    lightBase = await response.json();
    note.textContent = action === 'save' ? 'Display preferences saved' : 'Request sent. Check screen status above.';
  } catch (e) { note.textContent = e.message; }
  finally { lightBusy = false; poll(); }
}
byId('light-form').onsubmit = e => {e.preventDefault(); setLight('save');};
byId('light-on').onclick = () => setLight('on');
byId('light-off').onclick = () => setLight('off');
byId('timing-form').onsubmit = async e => {
  e.preventDefault();
  if (!timingBase || timingBusy) return;
  const values = ['fallback-delay','retry-delay'].map(k=>Number(byId(k).value));
  timingBusy = true;
  renderField(lastUpdates);
  try {
    const r = await post('control',{action:'control',command:'timing',confirmed:true,values,previous:timingBase});
    if (!r.ok) throw Error((await r.json()).error || 'Check recovery settings');
    timingBase = values;
    byId('timing-note').textContent = 'Recovery settings saved';
  } catch (e) { timingBase = null; byId('timing-note').textContent = e.message; }
  finally { timingBusy = false; poll(); }
};

function render(s) {
  // Status cards are replaced on each sample. Preserve keyboard context.
  const focused = helpAnchor || document.activeElement.closest('.reading-help');
  const anchor = focused?.closest('[id]');
  const position = anchor ? [...anchor.querySelectorAll('.reading-help')].indexOf(focused) : -1;
  renderTools(s);
  renderField(s);
  const live = s.availability === 'current', data = live && known(s.information_server);
  const flags = [];
  if (live && known(s.clock) === 'no') flags.push('Pi clock out of sync');
  if (data?.clients === 1) {
    if (data.serial_open === false) flags.push('Radio unavailable');
    if (data.cat && data.cat !== 'ok') flags.push('CAT fault');
    if (data.input_open === false || data.output_open === false || data.audio_error) flags.push('Audio fault');
    if (data.clock_synced === false) flags.push('Client clock out of sync');
    if (data.tx_armed) flags.push('TX armed');
  }
  if (data?.client_closed && data?.faults?.some(event => event.active)) flags.push('Client closed connection');
  else if (data?.faults?.some(event => event.active)) flags.push('Client link lost');
  else if (data?.health === 'fault') flags.push('Bridge fault');
  else if (data?.faults?.some(event => !event.active)) flags.push('Previous link loss');
  // Leave unchanged live regions alone so polling does not interrupt a screen reader.
  const faults = byId('faults');
  if (faults.children.length !== flags.length ||
      flags.some((flag,i) => faults.children[i].textContent !== flag)) {
    faults.replaceChildren(...flags.map(f=>{
      const badge = document.createElement('span');
      badge.dataset.state = ['Bridge fault','CAT fault','Audio fault','Client link lost'].includes(f)
        ? 'fault' : ['Previous link loss','Client closed connection'].includes(f) ? 'history' : 'warning';
      badge.append(icon(badge.dataset.state === 'history' ? 'clock' : 'missing'),f);
      return badge;
    }));
  }
  renderUpdates(s);
  renderBridge(s);
  renderRadioDiagnostics(s);
  renderIdentity(s);
  renderAccess(s);
  renderHardwareSettings(s);
  renderSettings(s);
  renderPowerSettings(s);
  renderPower(s);

  dashboard(s);
  if (anchor && position >= 0) {
    const next = anchor.querySelectorAll('.reading-help')[position];
    if (next?.ariaLabel === focused.ariaLabel) {
      if (helpAnchor) setHelpAnchor(next);
      if (document.activeElement === document.body) next.focus({preventScroll:true});
    }
    positionHelp();
  }
}
let busy = false;
let expiry;
async function poll() {
  if (busy || document.hidden) return;
  busy = true;
  const started = performance.now();
  try {
    const r = await fetch('/api/status', {cache:'no-store', signal:AbortSignal.timeout(4000)});
    if (!r.ok) throw Error('status');
    const state = await r.json();
    clearTimeout(expiry);
    const remaining = 12000 - 1000 * (state.age_seconds ?? 0) - (performance.now() - started);
    if (document.hidden || remaining <= 0) throw Error('stale');
    render(state);
    expiry = setTimeout(() => render({availability:'unavailable'}), remaining);
  } catch { render({availability:'unavailable'}); }
  finally { busy = false; }
}
document.addEventListener('visibilitychange', () => { if (!document.hidden) { render({availability:'unavailable'}); poll(); } });
// Help is local and static. Never copy a field value (especially a password) into it.
const fieldHelp = {
  'fallback-delay':'How long to wait for a connection before starting the recovery hotspot. Allow more time if your router starts slowly.',
  'retry-delay':'An automatic hotspot may retry home Wi-Fi when idle with nobody joined. Never leaves that hotspot running until you switch.',
  'hardware-case':'Choose the symptom that best describes this setup. It labels the hardware report and changes no settings.',
  channel:'Choose Current Release for everyday use or Beta Release to test changes. Save the channel, then check for updates.',
  'hotspot-name':'The network name phones and laptops see when the Pi provides Wi-Fi. Reconnect using the new name after renaming.',
  'wifi-list':'Choose a network saved in this console. Join switches to it. Forget removes its saved connection.',
  'wifi-name':'Enter the exact Wi-Fi name, including spaces and capital letters. Saving an existing name replaces its details.',
  'wifi-key':'Use the password for the network you want the Pi to join. Your Pi hotspot has a separate password.',
  target:'Choose which connection to change. Reconnect affected devices with the new password.',
  secret:'Choose 8 to 63 characters using the symbols listed below the field. Send passwords only on a trusted network.',
  repeat:'Type the same new password again to catch typing mistakes before saving.',
  'identity-name':'The name shown in the console. Changing this label leaves the Pi network address unchanged.',
  'identity-call':'Optional text for the station display. Leave it empty to keep your callsign off the screen.',
  'display-page':'Automatic rotates the small panel and keeps a dashboard on HDMI. Choose Network to show connection details.',
  'display-interval':'Time on each rotating page. The HDMI dashboard stays in place.',
  'hw-mode':'Installed screen uses the local hardware profile. Virtual image writes a preview. Screen off stops output. Keep the console open when changing this.',
  'hw-origin':'Choose the visible part of a 240 × 240 TFT. Use the installed profile unless the picture is shifted or cropped.',
  'hw-grid':'Temporarily show corner marks to check alignment. Clear this option and apply again to restore status.',
  'hw-rotation':'Turn the TFT image to suit the enclosure. Use the installed orientation if the text is already upright.',
  'hw-width':'Width of the virtual preview in pixels. This setting leaves physical screens unchanged.',
  'hw-height':'Height of the virtual preview in pixels. Match the target aspect ratio.',
  'hw-custom':'Choose what each physical gesture does. Clear this option to use the installed button map.',
  'ups-profile':'Select unmonitored external power, locally commissioned Waveshare, or X306 V1.3. Selection is not physical detection.',
  'ups-capacity':'Optional nameplate capacity in mAh for X306 V1.3; not measured by the Pi.',
  'power-mode':'Pause readings when the battery monitor is disconnected. Resume monitoring to see charge and warnings.',
  'power-shunt':'Use the installed profile unless you know the resistor marking. An incorrect value distorts current and power readings.',
  'power-interval':'Seconds between sensor readings. A shorter interval responds sooner to changes.',
  'power-warning':'Show a warning below this battery voltage in millivolts. Leave blank to disable it. Shutdown remains manual.',
  'bridge-name':'The name shown in qFT8 discovery after the bridge restarts. The Pi hostname stays the same.',
  'bridge-volume':'Transmit audio drive applied when qFT8 restarts. This is a relative setting, independent of radio output watts.',
  dim:'Time without interaction before the picture darkens. Choose a shorter delay than sleep to see the dimmed image.',
  shade:'The percentage of image brightness retained after dimming. The backlight stays on.',
  sleep:'Turn off a supported backlight after inactivity. A button press or Wake screen brings it back.',
  battery_sleep:'While discharging, use a separate sleep delay. Choose Use normal delay to follow Sleep after.',
  wake:'Wake a sleeping panel when a new low-voltage warning or bridge fault appears. An existing warning does not keep waking it.'
};
for (const [key,name] of gestures) {
  fieldHelp['hw-'+key] = 'Choose the action for '+name+'. No action ignores this gesture.'+
    (key.endsWith('_short') ? '' : ' A network switch may disconnect the console.');
}
for (const task of document.querySelectorAll('.station-switch button')) {
  task.onclick = () => {
    for (const other of document.querySelectorAll('.station-switch button')) {
      other.setAttribute('aria-pressed',String(other === task));
      byId(other.getAttribute('aria-controls')).hidden = other !== task;
    }
  };
}
const guide = byId('field-guide');

// Use a top-layer, light-dismiss popover so help never submits or obscures a form.
let helpAnchor;
function setHelpAnchor(button) {
  if (button === helpAnchor) return;
  helpAnchor?.setAttribute('aria-expanded','false');
  helpAnchor?.removeAttribute('aria-describedby');
  helpAnchor = button;
  helpAnchor?.setAttribute('aria-expanded','true');
  helpAnchor?.setAttribute('aria-describedby','guide-copy');
}
function positionHelp() {
  if (!guide.matches(':popover-open')) return;
  if (!helpAnchor?.getClientRects().length) { guide.hidePopover(); return; }
  const box = helpAnchor.getBoundingClientRect();
  const w = document.documentElement.clientWidth, h = window.innerHeight;
  const below = h - box.bottom, above = box.top;
  guide.style.maxHeight = Math.max(80,Math.max(below,above)-22)+'px';
  const left = box.left + (box.width-guide.offsetWidth)/2;
  guide.style.left = Math.max(10,Math.min(left,w-guide.offsetWidth-10))+'px';
  guide.style.top = (below >= guide.offsetHeight+20 || below >= above ?
    box.bottom+6 : Math.max(10,box.top-guide.offsetHeight-6))+'px';
}
function explain(button,title,copy) {
  if (guide.matches(':popover-open')) guide.hidePopover();
  byId('guide-title').textContent = title;
  byId('guide-copy').textContent = copy;
  guide.showPopover({source:button});
  setHelpAnchor(button);
  positionHelp();
}
window.addEventListener('resize',positionHelp);
window.addEventListener('scroll',positionHelp);
guide.addEventListener('toggle', () => {
  if (!guide.matches(':popover-open')) setHelpAnchor(null);
});
for (const field of document.querySelectorAll('section input, section select')) {
  if (field.dataset.hint) fieldHelp[field.id] = field.dataset.hint;
  if (field.closest("#paper")) {
    fieldHelp[field.id] = {
      'ep-choice':'Choose a compatible reading for the selected area. Off leaves it blank. Unavailable readings can return when telemetry resumes.',
      'ep-interval':'How often to check for visible changes. Shorter intervals can use more power. Panel protection takes priority.',
      'ep-flip':'Rotate the physical image by half a turn for an inverted enclosure.'
    }[field.id];
  }
  const label = field.labels[0], title = label.textContent.trim();
  const row = document.createElement('div'), heading = document.createElement('div');
  row.className = 'field-row';
  heading.className = 'field-label';
  label.before(row);
  row.append(heading);
  const help = document.createElement('button');
  help.className = 'help-dot';
  help.type = 'button';

  help.setAttribute('aria-label','Help for '+title);
  help.setAttribute('aria-controls','field-guide');
  help.setAttribute('aria-expanded','false');
  help.addEventListener('click', () => {
    explain(help,title,fieldHelp[field.id]);
  });
  heading.append(label,help);
  if (!label.contains(field)) row.append(field);
}
const readingHelp = {
  'Pi clock':'Sync tells you whether the Pi has a time reference. Check the client clock separately before using timed modes.',
  Network:'A local connection lets you open the console. Internet access is separate.',
  'Wi-Fi':'Received strength in dBm. A less negative number is stronger. In hotspot mode the count is the number of devices joined.',
  Hotspot:'Standby means the fallback is ready. Active means the Pi is providing a network.',
  'Station controls':'Restart bridge affects only qFT8. Restart appliance reboots the Pi. Shut down stops the Pi. Physically inhibit RF and disable TX first. Clients will lose their connection.',
  "Portable hotspot":"Start hotspot changes the Pi network. Connect using the saved password, then open the Pi address on port 8080.",
  'Offline clock':'Copy time from this device only if its clock is accurate. The qFT8 client keeps a separate clock.',
  'Network recovery':'Choose how long to wait before fallback and when to retry home Wi-Fi. Save the two delays together.',
  'Recent connections':'Changes of connection type since the console started. Times use this browser’s local clock.',
  'Raspberry Pi':'Check the board, temperature and free space before maintenance.',
  'Hardware check':'Export a snapshot of the detected equipment. Review it before sharing.',
  'Report a problem':'This bundle includes recent events. Remove sensitive information before sharing.',
  'Bridge recovery':'Disable TX and physically inhibit RF. If the client link was lost, reconnect and disconnect normally before retrying.',
  'Recent battery flow':'Up to ten one-minute samples of power through the battery. Battery steady means little or no net flow. Charger input and total system load are not measured.',
  'Installation history':'Recent update outcomes, newest first. Check the running revision after an installation.',
  qFT8PiBridge:'The console and station services. A force check retries a busy installer. Force update can interrupt a reconnecting client after physical RF inhibition. The worker checks bridge health and TX again. Recover appliance restores a previous working installation when available.',
  qFT8:'The radio bridge on this Pi. This update leaves the client on your phone or computer unchanged.',
  'Raspberry Pi OS':'Eligible packages within the current operating system release. A restart may be required.',
  'Radio computer':'The Raspberry Pi board running this appliance.',
  Temperature:'Pi processor temperature. Check ventilation if you see overheating or throttling.',
  'Free space':'Space available on the Pi for software and updates.',
  Voltage:'Voltage across the UPS battery. A high voltage alone cannot confirm a connected charger.',
  'Battery charge':'Estimated remaining capacity. A connected charger may power the Pi while very little current flows through a nearly full battery. Time left appears during discharge.',
  'Battery power':'Power moving into or out of the battery. A zero reading can be normal while the charger supplies the Pi. This sensor cannot measure total Pi consumption.',
  Current:'Current at the battery sensor, in milliamps. Read the charge direction above.',
  'Charging at':'Current flowing into the battery in milliamps.',
  Power:'Estimated power at the UPS sensor in watts. This is separate from radio transmit power.',
  Bridge:'The service connects qFT8 to the radio. Ready means a listener is present. Check CAT and audio separately.',
  'Bridge link':'Listening means the Pi can accept a qFT8 connection.',
  'qFT8 health':'The bridge reports its own health. Check Radio for connection faults.',
  Radio:'A detected serial interface still needs to be opened by qFT8.',
  'Radio control':'A detected USB serial interface is available for radio control. Check CAT for communication.',
  'USB audio':'The Pi sees an audio interface. Check the input and output streams in Radio.',
  Audio:'USB audio detection alone cannot confirm an open radio stream.',
  'Audio in':'Audio from the radio. In dBFS, zero is the digital maximum. Clipping means the signal is too high.',
  'Audio out':'Playback to the radio. An open stream alone does not mean transmission.',
  Serial:'The serial port carries control messages between the bridge and radio.',
  Encryption:'Applies to the qFT8 connection only. The web console uses unencrypted HTTP.',
  Client:'A qFT8 device connected to this bridge. Confirmed maintenance may end a receive session.',
  Connection:'A TCP connection alone cannot confirm a live radio session.',
  CAT:'Computer control of the radio. Check the serial connection if the dial reading stops updating.',
  'Client version':'The version on the connected phone, tablet or computer. The bridge has its own version.',
  Transceiver:'The radio model reported by the connected client.',
  'Last slot':'Messages decoded during the last reported interval. Zero can be normal on a quiet band.',
  '10 min':'Messages decoded during the previous ten minutes, not the number of contacts.',
  'Client offset':'Clock difference reported by the client in milliseconds. Check time synchronisation if decodes stop.',
  Slot:"The bar follows the Pi clock through a 15 second FT8 or 7.5 second FT4 interval. Even and odd identify alternating intervals.",
  TX:'Armed means the client may transmit. On air means it reports transmission. Disable TX before maintenance.'
};
for (const [alias,key] of Object.entries({Input:'Audio in',Output:'Audio out',UTC:'Pi clock',
  'Last slot decodes':'Last slot','Decodes · 10 min':'10 min','Clock offset':'Client offset','TX armed':'TX'}))
  readingHelp[alias] = readingHelp[key];

function readingButton(name) {
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'reading-help';
  button.setAttribute('aria-controls','field-guide');
  button.setAttribute('aria-expanded','false');
  button.setAttribute('aria-label','Help for '+name);
  button.addEventListener('click', () => {
    explain(button,name,readingHelp[name]);
  });
  return button;
}

for (const heading of document.querySelectorAll('section h2,section h3')) {
  const name = heading.textContent.trim();
  if (!heading.querySelector('button') && Object.hasOwn(readingHelp,name)) heading.append(readingButton(name));
}
byId('battery-help').append('Battery charge',readingButton('Battery charge'));
poll(); setInterval(poll, 3000);
