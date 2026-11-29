'use strict';
(()=>{
const $=id=>document.getElementById(id), make=(tag,text,cls)=>{const x=document.createElement(tag);if(text!==undefined)x.textContent=text;if(cls)x.className=cls;return x;};
const main=document.querySelector('main'), sections=[...main.querySelectorAll(':scope > .section')], cards=main.querySelector('.cards');
const nav=make('nav',undefined,'tabnav');nav.setAttribute('aria-label','Dashboard sections');main.insertBefore(nav,cards);
const panels={};
for(const name of ['Overview','Performance','Network & power','Radio & system','Time & sync','Maintenance','Settings']){const p=make('section',undefined,'panel');p.id='panel-'+Object.keys(panels).length;panels[name]=p;main.append(p);const b=make('button',name,'tab');b.type='button';b.setAttribute('aria-controls',p.id);nav.append(b);b.addEventListener('click',()=>select(name));}
panels.Overview.append(cards);panels.Performance.append(sections[0]);panels['Network & power'].append(sections[1]);panels['Radio & system'].append(sections[2]);
function select(name){for(const [k,p] of Object.entries(panels))p.hidden=k!==name;for(const b of nav.children)b.setAttribute('aria-pressed',String(b.textContent===name));}
select('Overview');
if('FontFace' in window){const font=new FontFace('Signika','url(/signika.woff2)');font.load().then(f=>{document.fonts.add(f);document.documentElement.classList.add('signika');}).catch(()=>{});}
const toolbar=make('div',undefined,'tools');const dark=make('button','Dark mode','secondary');dark.type='button';toolbar.append(dark);document.querySelector('.headright').append(toolbar);
try{document.documentElement.dataset.theme=localStorage.getItem('qft8-theme')||'light';}catch(e){}
dark.textContent=document.documentElement.dataset.theme==='dark'?'Light mode':'Dark mode';
dark.onclick=()=>{const next=document.documentElement.dataset.theme==='dark'?'light':'dark';document.documentElement.dataset.theme=next;dark.textContent=next==='dark'?'Light mode':'Dark mode';try{localStorage.setItem('qft8-theme',next);}catch(e){}};
function card(parent,title){const el=make('article',undefined,'card extra');el.append(make('h3',title));parent.append(el);return el;}
function value(parent,id,label){const row=make('div',undefined,'service');row.append(make('span',label));const v=make('strong','—');v.id=id;row.append(v);parent.append(row);}
function graph(parent,id,label){const c=card(parent,label),canvas=make('canvas');canvas.id=id;canvas.width=640;canvas.height=160;canvas.setAttribute('role','img');canvas.setAttribute('aria-label',label);c.append(canvas);return c;}
const quick=card(panels.Overview,'Station readiness');quick.append(make('p','Live service, radio, clock and power state. Use the other tabs for detailed measurements and maintenance.'));
value(quick,'readiness','Readiness');value(quick,'radio-model','Radio identification');value(quick,'remaining','Estimated battery runtime');value(quick,'previous','Previous qFT8 version');const quickLink=make('button','Open maintenance','secondary');quickLink.onclick=()=>select('Maintenance');quick.append(quickLink);
const extras=make('div',undefined,'split extra');panels['Network & power'].append(extras);
graph(extras,'battery-chart','Battery voltage history');graph(extras,'traffic-chart','Wi-Fi throughput history (KiB/s)');
const clientcard=card(panels['Network & power'],'Portable hotspot');value(clientcard,'station-count','Associated stations');clientcard.append(make('p','Association count from the wireless driver; client identities are not exposed.'));
const timePanel=panels['Time & sync'];
const timeIntro=card(timePanel,'UTC time & synchronisation');
timeIntro.append(make('p','FT8 requires accurate UTC. Measure against this device or request Internet NTP. No clock is changed automatically.'));
const clockGrid=make('div',undefined,'split extra');timePanel.append(clockGrid);
const deviceClock=card(clockGrid,'Connected device');value(deviceClock,'device-utc','UTC');
const piClock=card(clockGrid,'Raspberry Pi');value(piClock,'pi-utc','UTC (estimated live)');
const compare=card(timePanel,'Clock comparison');
value(compare,'clock-offset','Pi minus device');value(compare,'clock-rtt','Best round-trip latency');value(compare,'clock-samples','Valid samples');value(compare,'clock-source','Time confidence');value(compare,'clock-last','Last manual correction');value(compare,'clock-age','Age since correction');value(compare,'rtc-state','Hardware RTC');
const message=make('p','');message.setAttribute('role','status');compare.append(message);
const controls=make('div',undefined,'actiongrid');compare.append(controls);
const measure=make('button','Measure clock difference','secondary'),browserSync=make('button','Synchronise from this device','action'),ntp=make('button','Request Internet NTP','action');controls.append(measure,browserSync,ntp);
const rf=card(timePanel,'qFT8 emergency sync from received messages');
rf.append(make('p','1. On the same phone, tablet or computer, open qFT8, select FT8, turn TX OFF and receive signals on an active band. In Settings > Time and Location use Emergency Sync from Messages.'));
rf.append(make('p','2. Read the corrected Time Offset (ms) in qFT8. Enter the signed correction relative to the device clock: positive advances UTC, negative retards it. Verify the sign in the app before applying. If unsure, do not transfer it.'));
rf.append(make('p','3. Confirm the calendar date, hour and approximate minute independently. FT8 repeats every 15 seconds: radio timing alone cannot identify the absolute UTC date or slot. This transfers the app correction, not an automatic decoder on the bridge.'));
const rfLabel=make('label','Signed correction to device UTC (milliseconds)');rfLabel.htmlFor='rf-correction';rf.append(rfLabel);
const correction=make('input');correction.id='rf-correction';correction.type='number';correction.min='-7500';correction.max='7500';correction.step='1';correction.placeholder='e.g. -180';rf.append(correction);
const rfButton=make('button','Apply qFT8 correction to Pi','action');rfButton.type='button';rf.append(rfButton);
let clockBusy=false, comparison=null;
const fmtClock=ms=>new Date(ms).toISOString().slice(11,23)+' UTC';
function updateClock(){
  set('device-utc',fmtClock(Date.now()));
  if(comparison&&performance.now()-comparison.clientMono<30000){
    set('pi-utc',fmtClock(comparison.serverEpoch+performance.now()-comparison.clientMono));
  }else set('pi-utc','Measure to refresh');
}
setInterval(updateClock,250);updateClock();
async function measureClock(){
  const results=[];
  for(let i=0;i<10;i++){
    const t0=performance.now(), wall=Date.now();
    try{
      const res=await fetch('/api/time',{cache:'no-store',signal:AbortSignal.timeout(2000)});
      if(!res.ok)continue;const data=await res.json();
      const end=performance.now(),rtt=end-t0;
      if(!Number.isFinite(data.epoch_ms)||!Number.isFinite(data.mono_ms)||rtt>250||Math.abs(Date.now()-wall-rtt)>100)continue;
      results.push({rtt,serverEpoch:data.epoch_ms,serverMono:data.mono_ms,clientMono:t0+rtt/2,clientEpoch:wall+rtt/2});
    }catch(e){}
  }
  results.sort((a,b)=>a.rtt-b.rtt);
  if(results.length<3)throw Error('Fewer than three valid timing samples; retry on a stable local network.');
  const best=results[0];comparison=best;
  set('clock-offset',(best.serverEpoch-best.clientEpoch).toFixed(1)+' ms');
  set('clock-rtt',best.rtt.toFixed(1)+' ms');set('clock-samples',results.length+' / 10');
  updateClock();return best;
}
async function submitClock(action,timing){
  const res=await fetch('/api/action',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action,timing})});
  const data=await res.json();if(!data.ok)throw Error(data.error||'Clock request failed');
  // Wait for the particular maintenance job, not a stale previously completed job.
  for(let i=0;i<20;i++){
    await new Promise(resolve=>setTimeout(resolve,1000));
    try{
      const response=await fetch('/api/status',{cache:'no-store'});
      const status=await response.json(),m=status.maintenance||{};
      if(m.job_id!==data.job_id||m.phase==='running')continue;
      if(m.phase!=='succeeded')throw Error(m.message||'Clock correction failed');
      return m.message||'Completed';
    }catch(e){if(e instanceof TypeError)continue;throw e;}
  }
  return 'Request accepted; check maintenance progress.';
}
async function clockAction(fn){
  if(clockBusy)return;clockBusy=true;for(const b of [measure,browserSync,ntp,rfButton])b.disabled=true;
  try{await fn();}catch(e){message.textContent=e.message||'Clock operation failed';}
  finally{clockBusy=false;for(const b of [measure,browserSync,ntp,rfButton])b.disabled=false;}
}
measure.onclick=()=>clockAction(async()=>{message.textContent='Measuring ten local exchanges…';await measureClock();message.textContent='Comparison complete. Offset is relative to this device, not independently verified UTC.';});
async function applyClock(source,offset){
  if(!confirm('Ensure TX is OFF and no QSO is active. This changes the Pi system clock. Continue?'))return;
  await clockAction(async()=>{
    message.textContent='Measuring network delay…';
    const best=await measureClock();
    message.textContent='Applying clock correction…';
    const result=await submitClock('sync-clock',{source,epoch_ms:best.clientEpoch,server_mono_ms:best.serverMono,rtt_ms:best.rtt,correction_ms:offset});
    const verified=await measureClock();
    const residual=verified.serverEpoch-verified.clientEpoch-offset;
    message.textContent=result+' · Verified residual relative to selected source: '+residual.toFixed(1)+' ms. Absolute UTC accuracy depends on the source.';
  });
}
browserSync.onclick=()=>applyClock('browser',0);
rfButton.onclick=()=>{
  if(correction.value.trim()===''){message.textContent='Enter the signed qFT8 correction first.';return;}
  const n=Number(correction.value);
  if(!Number.isFinite(n)||Math.abs(n)>7500){message.textContent='Enter a verified correction between -7500 and +7500 ms.';return;}
  if(!confirm('This must be qFT8’s correction to the clock of THIS device, not a single station’s delta-T. Have you independently checked approximate UTC and the sign?'))return;
  applyClock('qft8-rf',n);
};
ntp.onclick=()=>clockAction(async()=>{if(!confirm('Ensure TX is OFF. Request Internet NTP synchronisation?'))return;message.textContent=await submitClock('sync-ntp');});
const settingsPanel=panels.Settings,settingsCard=card(settingsPanel,'Appliance settings');
settingsCard.append(make('p','Non-secret settings only. Test battery protection and watchdog before enabling. Wi-Fi credentials remain in the local operating system.'));
const defaults={name:'qFT8',battery_mah:1000,warning_v:3.4,shutdown_v:3.25,shutdown_seconds:90,auto_shutdown:false,watchdog:false,radio:'Auto',display_timeout:0,auto_update:true};
const inputs={};
for(const [k,label,kind] of [['name','Display name','text'],['radio','Preferred radio (manual label)','select'],['battery_mah','Nominal battery capacity (mAh)','number'],['warning_v','Warning voltage (V)','number'],['shutdown_v','Shutdown voltage (V)','number'],['shutdown_seconds','Sustained low-voltage period (seconds)','number'],['auto_shutdown','Enable automatic low battery shutdown','checkbox'],['watchdog','Enable hardware watchdog after reboot','checkbox'],['display_timeout','Backlight timeout (seconds; 0 = always on)','number'],['auto_update','Check and install qFT8 updates on home Wi-Fi','checkbox']]){
 const row=make('label',undefined,'setting-row');row.append(make('span',label));let el=make(kind==='select'?'select':'input');
 if(kind==='select'){for(const x of ['Auto','QMX','QMX+','QDX','IC-7300 Mk II','G90 / DE-19','PebbleHF','Other']){const o=make('option',x);o.value=x;el.append(o);}}
 else{el.type=kind;if(kind==='number')el.step=k.endsWith('_v')?'0.01':'1';}
 inputs[k]=el;row.append(el);settingsCard.append(row);
}
function fillSettings(c){for(const [k,el] of Object.entries(inputs)){const v=c[k]??defaults[k];if(el.type==='checkbox')el.checked=v;else el.value=v;}}
function getSettings(){const c={};for(const [k,el] of Object.entries(inputs))c[k]=el.type==='checkbox'?el.checked:el.type==='number'?Number(el.value):el.value;return c;}
fillSettings(defaults);let loadedSettings=false;
const settingsResult=make('p','');settingsResult.setAttribute('role','status');
const settingsButtons=make('div',undefined,'actiongrid');settingsCard.append(settingsButtons,settingsResult);
async function saveSettings(action,value){try{const res=await fetch('/api/action',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action,settings:value})});const d=await res.json();settingsResult.textContent=d.ok?'Settings job accepted; see Maintenance for result. Backlight and watchdog require reboot.':d.error||'Failed';}catch(e){settingsResult.textContent='Request failed';}}
for(const [label,handler] of [['Save settings',()=>{if(confirm('Save settings? Automatic shutdown and watchdog may interrupt operation if enabled.'))saveSettings('save-settings',getSettings());}],['Reset settings',()=>{if(confirm('Reset non-secret settings to defaults?')){fillSettings(defaults);saveSettings('reset-settings',defaults);}}],['Export configuration',()=>{const blob=new Blob([JSON.stringify(getSettings(),null,2)],{type:'application/json'}),a=make('a');a.href=URL.createObjectURL(blob);a.download='qft8-settings.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);}]]){
 const b=make('button',label,'secondary');b.onclick=handler;settingsButtons.append(b);
}
const importer=make('input');importer.type='file';importer.accept='.json,application/json';importer.onchange=async()=>{try{const d=JSON.parse(await importer.files[0].text());if(!d||typeof d!=='object'||Array.isArray(d)||Object.keys(d).some(k=>!(k in defaults)))throw Error('Unknown settings');fillSettings(d);settingsResult.textContent='Review imported settings and select Save.';}catch(e){settingsResult.textContent='Invalid settings file';}};const importLabel=make('label','Import configuration (review before saving)');importLabel.append(importer);settingsCard.append(importLabel);
const readiness=card(panels.Overview,'Pre-flight checks');
for(const [id,label] of [['pre-bridge','Bridge process'],['pre-usb','USB serial'],['pre-audio','USB audio inventory'],['pre-cat','CAT / PTT / SWR'],['pre-clock','UTC confidence'],['pre-power','Power and throttling'],['pre-storage','Kernel storage warnings'],['pre-version','Appliance version'],['pre-radio','Configured radio']])value(readiness,id,label);
const longPower=card(panels['Network & power'],'Battery endurance & history');
value(longPower,'long-mah','Estimated discharge this boot');value(longPower,'long-warning','Battery warning');value(longPower,'long-cutoff','Automatic shutdown');const longCanvas=make('canvas');longCanvas.id='long-battery';longCanvas.width=640;longCanvas.height=160;longPower.append(longCanvas);longPower.append(make('p','Up to 24 hours shown from 7 days of one-minute samples. mAh is integrated discharge, not a calibrated fuel gauge.'));
const hardware=card(panels['Radio & system'],'USB audio and hardware health');value(hardware,'audio-inventory','USB audio capture / playback');value(hardware,'hardware-flags','Firmware flags');value(hardware,'hardware-watchdog','Hardware watchdog device');value(hardware,'hardware-errors','Recent kernel storage warnings');value(hardware,'audio-rates','Advertised USB sample rates');const eventsCard=card(panels['Radio & system'],'Recent service warnings');const eventLog=make('pre','No events recorded');eventsCard.append(eventLog);value(hardware,'health-service','Health monitor');value(hardware,'broker-service','Maintenance broker');
function renderAppliance(d){
 const h=d.health||{},c={...defaults,...(d.settings||{})},ss=d.services;
 if(!loadedSettings){fillSettings(c);loadedSettings=true;}
 set('hostname',c.name==='qFT8'?d.hostname:c.name);
 set('pre-bridge',ss.bridge==='active'?'Running':'Check bridge');set('pre-usb',d.radio.detected?'Candidates detected':'Not detected');
 const audio=h.audio||[];const capture=audio.some(x=>x.capture),playback=audio.some(x=>x.playback);
 set('pre-audio',!h.monotonic?'Unavailable':capture&&playback?'Capture & playback detected':'Check USB audio');set('pre-cat','Unverified — bridge owns radio');set('pre-clock',d.system.clock_sync==='yes'?'OS reports synchronised':'Verify UTC in Time & sync');
 set('pre-power',h.flags==null?'Unavailable':h.flags&15?'Active firmware warning':h.flags?'Historical firmware warning':'No firmware flags');set('pre-storage',h.storage_errors==null?'Unavailable':h.storage_errors+' matching warnings (not a media test)');set('pre-version',d.appliance_version||'Unknown');set('app-installed',d.appliance_version||'Unknown');set('app-latest',d.maintenance?.appliance_latest|| (d.maintenance?.appliance_check==='unpublished'?'No release published':'Not checked'));set('app-channel',d.maintenance?.appliance_channel||(d.appliance_version?.includes('-rc.')?'Release candidates and stable':'Stable only'));set('app-check',d.maintenance?.appliance_check_message||'Not checked');set('app-checked',d.maintenance?.appliance_checked_at||'—');set('app-job',d.appliance_job?.message||'Idle');set('pre-radio',c.radio);
 set('long-mah',h.mah==null?'Unavailable':h.mah+' mAh');set('long-warning',!h.monotonic?'Unavailable':h.battery_warning?'LOW BATTERY':'Not indicated');set('long-cutoff',h.shutdown_pending?'Low voltage countdown':c.auto_shutdown?'Enabled':'Disabled');
 set('audio-inventory',audio.length?audio.map(x=>x.id+' ('+(x.capture?'RX ':'')+(x.playback?'TX':'')+')').join(', '):'No USB audio detected');set('hardware-flags',h.flags==null?'Unavailable':'0x'+h.flags.toString(16));set('hardware-watchdog',h.watchdog_available?'Detected; '+(c.watchdog?'requested':'disabled by default'):'Not detected');set('hardware-errors',h.storage_errors??'Unavailable');set('audio-rates',audio.flatMap(x=>x.advertised_rates||[]).join('; ')||'Not exposed');eventLog.textContent=(h.events||[]).map(x=>new Date(x.epoch*1000).toISOString()+' · '+x.unit+' · priority '+x.priority).join('\n')||'No recent warning events reported';set('health-service',ss.health);set('broker-service',ss.maintenance);
 const canvas=$('long-battery'),ctx=canvas.getContext('2d'),w=canvas.width,ht=canvas.height;ctx.clearRect(0,0,w,ht);ctx.strokeStyle='#E67202';ctx.lineWidth=2;const data=h.history||[];ctx.beginPath();let started=false;data.forEach((x,i)=>{if(!Number.isFinite(x.voltage)){started=false;return;}const px=12+(w-24)*i/Math.max(1,data.length-1),py=ht-12-(ht-24)*Math.max(0,Math.min(1,(x.voltage-3)/1.3));if(started)ctx.lineTo(px,py);else ctx.moveTo(px,py);started=true;});ctx.stroke();ctx.fillStyle='#8494a2';ctx.font='14px sans-serif';ctx.fillText('4.3 V',12,15);ctx.fillText('3.0 V',12,ht-3);
}

const maintenance=panels.Maintenance;
const manage=card(maintenance,'Administration');manage.append(make('p','Updates, network changes and reboot can interrupt a QSO. Finish operating before starting a maintenance job.'));
const buttons=make('div',undefined,'actiongrid');manage.append(buttons);
const definitions=[['scan','Scan all updates','Refresh signed Trixie package indexes and check qFT8 and appliance releases. No software will be installed.'],['scan-qft8','Check qFT8','Check the official stable qFT8 release only.'],['update-qft8','Update qFT8','Install the latest verified qFT8 release. Bridge may restart.'],['update-os','Update Trixie','Install ordinary package upgrades without removals. Services may restart.'],['update-all','Update everything','Update Trixie packages, qFT8 and any available eligible appliance release. This may take several minutes.'],['ap','Force hotspot','Switch to the portable hotspot. Reconnect to the hotspot and 192.168.50.1.'],['home','Join home Wi-Fi','Switch to the saved home network. Your connection will drop.'],['reboot','Reboot appliance','Restart the Pi. All radio operation will stop.']];
const result=make('p','');result.id='action-result';result.setAttribute('role','status');manage.append(result);
let busy=false;
for(const [action,label,description] of definitions){const b=make('button',label,action==='reboot'?'danger':'action');b.disabled=false;b.title=description;buttons.append(b);b.onclick=async()=>{if(!confirm(description+' Continue?'))return;busy=true;refreshButtons();try{const res=await fetch('/api/action',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action})});const data=await res.json();result.textContent=data.ok?'Job accepted. Follow progress below.':data.error||'Action failed';}catch(e){result.textContent='Connection interrupted or unavailable. Reconnect and check maintenance status.';}finally{busy=false;refreshButtons();}};}
let jobRunning=false;
function refreshButtons(){for(const b of buttons.children)b.disabled=busy||jobRunning;}
const appCard=card(maintenance,'Appliance software');value(appCard,'app-installed','Installed appliance version');value(appCard,'app-channel','Release channel');value(appCard,'app-latest','Latest eligible release');value(appCard,'app-check','Last release check');value(appCard,'app-checked','Checked at (UTC)');value(appCard,'app-job','Appliance update status');const appControls=make('div',undefined,'actiongrid');appCard.append(appControls);const appMessage=make('p','');appCard.append(appMessage);
for(const [action,label,desc] of [['scan-appliance','Check appliance release','Check published releases for the installed channel'],['update-appliance','Install appliance release','Install verified release for this channel; portal may restart'],['rollback-appliance','Restore previous appliance','Restore previous software snapshot; portal may restart']]){const b=make('button',label,'secondary');appControls.append(b);b.onclick=async()=>{if(!confirm(desc+'?'))return;try{const res=await fetch('/api/action',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action})});const d=await res.json();appMessage.textContent=d.ok?'Request accepted; follow progress here.':d.error||'Failed';}catch(e){appMessage.textContent='Connection interrupted; reconnect and check status.';}};}
const updates=card(maintenance,'Update centre');value(updates,'job-phase','Job status');value(updates,'job-message','Current operation');value(updates,'latest','Latest qFT8 release');value(updates,'scan-time','Last package scan');value(updates,'package-count','Available package upgrades');value(updates,'reboot-required','Reboot marker');const list=make('pre','No scan yet.','package-list');updates.append(list);
const log=card(maintenance,'Maintenance activity');const out=make('pre','No maintenance activity yet.','joblog');out.setAttribute('aria-live','off');log.append(out);
const diagnostics=card(maintenance,'Diagnostics');const download=make('button','Download sanitised report','secondary');diagnostics.append(download);let last=null;
download.onclick=()=>{if(!last)return;const d=last;const sanitized={sampled_at:d.sampled_at,version:d.version,services:d.services,system:d.system,battery:d.battery,radio:{detected:d.radio.detected,candidates:d.radio.ports.length,model:d.radio.model},network:{mode:d.network.mode,signal:d.network.signal,channel:d.network.channel},update:{phase:d.maintenance?.phase}};const blob=new Blob([JSON.stringify(sanitized,null,2)],{type:'application/json'}),a=make('a');a.href=URL.createObjectURL(blob);a.download='qft8-diagnostics.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);};
function renderExtras(d){last=d;renderAppliance(d);const b=d.battery,m=d.maintenance||{};const clockInfo=d.clock_sync||{},manual=clockInfo.last||{};set('clock-source',d.system.clock_sync==='yes'?'OS reports NTP synchronised':clockInfo.same_boot&&manual.source==='qft8-rf'?'qFT8 RF phase correction · approximate':clockInfo.same_boot&&manual.source==='browser'?'Connected device · not independently verified':'UTC unverified');set('clock-last',manual.at?manual.at+' · '+manual.source:'None recorded');set('clock-age',clockInfo.age_seconds!=null?duration(clockInfo.age_seconds):'Unknown / previous boot');set('rtc-state',clockInfo.rtc_detected?(clockInfo.rtc_name||'Detected'):'Not detected');const ready=d.services.bridge==='active'&&d.radio.detected&&d.system.clock_sync==='yes';set('readiness',ready?'Service, radio and UTC ready':'Check station status');set('radio-model',d.radio.model||'Unidentified USB interface');set('previous',d.previous_version||'Not available');set('remaining',b.runtime_hours!=null?'~'+b.runtime_hours.toFixed(1)+' hours (rough estimate)':'Not enough stable discharge data');set('station-count',d.network.stations??'Not available / not in AP mode');const history=d.history||[];plot('battery-chart',history,'voltage',5,'#E67202','V');const max=Math.max(10,...history.map(x=>x.throughput||0));plot('traffic-chart',history,'throughput',max,'#005BB8','');set('job-phase',m.phase||'Idle');set('job-message',m.message||'Ready');set('latest',m.latest_qft8?m.latest_qft8+(m.qft8_available?' · update available':' · current or newer'):'Not checked');set('scan-time',m.scanned_at||'Not scanned');set('package-count',m.scanned_at?m.packages?.length??0:'Not scanned');set('reboot-required',m.reboot_required?'Reboot indicated':'Not indicated (not a guarantee)');list.textContent=(m.packages||[]).join('\n')||'No package list available';out.textContent=(m.log||[]).join('\n')||'No maintenance activity yet.';jobRunning=m.phase==='running';refreshButtons();}
window.qft8Extras=renderExtras;
// Plain HTTP on a LAN does not support service workers in ordinary browsers.
})();
