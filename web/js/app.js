// Poll and render the live station telemetry; no direct hardware access.

'use strict';
const $ = id => document.getElementById(id);
const set = (id,v) => { const el=$(id), next=v === null || v === undefined || v === '' ? '—' : String(v); if(el.textContent!==next)el.textContent=next; };
const numeric = v => typeof v === 'number' && Number.isFinite(v);
const pct = v => numeric(v) ? v.toFixed(0)+'%' : '—';
const unit = (v,u) => numeric(v) ? v.toFixed(1)+u : '—';
const size = v => numeric(v) ? (v>=1073741824 ? (v/1073741824).toFixed(1)+' GiB' : (v/1048576).toFixed(0)+' MiB') : '—';
const title = s => String(s||'Unknown').replace(/^./,x=>x.toUpperCase());
function color(id,state){ $(id).classList.remove('good','bad','blue'); if(state) $(id).classList.add(state); }
function bar(id,v){ $(id).value=numeric(v)?Math.min(100,Math.max(0,v)):0; }
function rows(id,items){const parent=$(id);parent.replaceChildren();for(const [k,v] of items){const dt=document.createElement('dt'),dd=document.createElement('dd');dt.textContent=k;dd.textContent=v??'—';parent.append(dt,dd);}}
function duration(s){if(!numeric(s))return '—';return Math.floor(s/86400)+'d '+Math.floor(s%86400/3600)+'h '+Math.floor(s%3600/60)+'m';}
function plot(id,history,key,max,stroke,suffix){const c=$(id);if(!c.getClientRects().length)return;const ctx=c.getContext('2d'),w=c.width,h=c.height;ctx.clearRect(0,0,w,h);ctx.font='14px system-ui';ctx.fillStyle='#536373';ctx.strokeStyle='#d5e0eb';for(const f of [0,.5,1]){const y=12+(1-f)*(h-34);ctx.beginPath();ctx.moveTo(43,y);ctx.lineTo(w-7,y);ctx.stroke();ctx.fillText(Math.round(f*max)+suffix,1,y+4);}ctx.strokeStyle=stroke;ctx.lineWidth=3;ctx.beginPath();let open=false;const end=history.at(-1)?.time;const values=history.filter(x=>Number.isFinite(x.time)&&x.time>=end-600);values.forEach((sample,i)=>{if(!numeric(sample[key])){open=false;return;}const x=43+(w-50)*Math.max(0,Math.min(1,(sample.time-end+600)/600)),y=12+(1-Math.min(1,Math.max(0,sample[key]/max)))*(h-34);if(open)ctx.lineTo(x,y);else{ctx.moveTo(x,y);open=true;}});ctx.stroke();ctx.fillStyle='#536373';ctx.fillText('10 min ago',43,h-3);ctx.fillText('Now',w-38,h-3);}
function render(d){
const n=d.network,b=d.battery,s=d.system,services=d.services,r=d.radio,u=d.update;
set('hostname',d.hostname);set('identity',(s.model||'Raspberry Pi')+' · '+(s.os||'Linux'));
set('clock',new Date(d.sampled_at).toISOString().slice(11,19));set('sync',s.clock_sync==='yes'?'NTP synchronised':s.clock_sync==='no'?'NTP not synchronised':'NTP status unknown');
set('bridge',services.bridge==='active'?'Running':title(services.bridge));color('bridge',services.bridge==='active'?'good':'bad');set('version','qFT8 '+(d.version?'v'+d.version:'version unavailable'));
set('radio',r.detected?'Detected':'Not detected');color('radio',r.detected?'good':'bad');set('radio-sub',r.ports.length+' USB serial candidate'+(r.ports.length===1?'':'s'));
set('mode',n.mode);color('mode',n.mode==='Offline'?'bad':'blue');set('ip',n.ipv4.join(', ')||'No IPv4 address');
set('battery',b.available?'~'+pct(b.percent):'Unavailable');color('battery',b.low?'bad':'');bar('battery-bar',b.percent);set('battery-state',b.available?b.state+' · '+b.voltage.toFixed(2)+' V · '+b.current_ma+' mA':b.state);
set('cpu',pct(s.cpu));set('frequency',numeric(s.frequency_mhz)?s.frequency_mhz+' MHz':'Frequency unavailable');set('temp',unit(s.temperature,' °C'));
const tempmax=Math.max(100,...d.history.filter(x=>numeric(x.temp)).map(x=>Math.ceil(x.temp/20)*20));
plot('cpu-chart',d.history,'cpu',100,'#E67202','%');plot('temp-chart',d.history,'temp',tempmax,'#005BB8','°');
const cores=$('cores');cores.replaceChildren();for(const [core,v] of Object.entries(s.cores)){const el=document.createElement('div');el.className='core';const strong=document.createElement('strong');strong.textContent=pct(v);el.append('Core '+core,strong);cores.append(el);}
const ram=s.memory.total?s.memory.used/s.memory.total*100:null,disk=s.disk.total?s.disk.used/s.disk.total*100:null;set('ram',pct(ram));set('ram-detail',size(s.memory.used)+' / '+size(s.memory.total));bar('ram-bar',ram);set('disk',pct(disk));set('disk-detail',size(s.disk.free)+' free of '+size(s.disk.total));bar('disk-bar',disk);
rows('network-details',[['Mode',n.mode],['SSID',n.ssid],['Interface',n.interface],['IPv4',n.ipv4.join(', ')||null],['Gateway',n.gateway],['Signal',numeric(n.signal)?pct(n.signal):null],['Channel',n.channel],['Advertised link rate',n.link_rate],['Received / sent',size(n.rx_bytes)+' / '+size(n.tx_bytes)]]);bar('signal-bar',n.signal);
rows('power-details',[['State',b.state],['Estimated charge',b.available?'~'+pct(b.percent):null],['Battery voltage',b.available?b.voltage.toFixed(2)+' V':null],['Signed current',b.available?b.current_ma+' mA':null],['Low voltage warning',b.available?(b.low?'LOW':'Not indicated'):null],['Sample age',b.available?b.age+' s':null],['Display backlight',s.display_timeout==='0'?'Always on':s.display_timeout+' s timeout']]);
const list=$('services');list.replaceChildren();for(const [key,label] of Object.entries({bridge:'Radio bridge',controller:'Hardware controller',network:'Network boot selector',dashboard:'Web dashboard',updater:'Automatic updater'})){const row=document.createElement('div'),tag=document.createElement('span');row.className='service';const state=services[key];tag.className='tag '+(state==='active'?'ok':state==='inactive'&&key==='updater'?'neutral':'warn');tag.textContent=key==='updater'&&state==='inactive'?'Idle':title(state);row.append(label,tag);list.append(row);}
set('update-result',(u.progress||u.last_result||[]).join(' · ')||'No update recorded');set('update-at',u.last_at?new Date(u.last_at).toLocaleString():'—');
rows('system-details',[['Model',s.model],['Operating system',s.os],['Kernel',s.kernel],['Uptime',duration(s.uptime)],['Clock synchronised',s.clock_sync],['RTC configured',s.rtc?'Yes':'No']]);
const ports=$('ports');ports.replaceChildren();for(const p of r.ports){const el=document.createElement('div');el.className='port';el.textContent=p.name+' · '+p.device;ports.append(el);}if(!r.ports.length)ports.textContent='No matching USB serial device';set('usb',r.usb.join('\n')||'USB inventory unavailable');
const stale=d.age_seconds>20;const status=$('live');status.textContent=stale?'Stale data':'Live';status.className='tag '+(stale?'warn':'ok');set('stamp','Sample '+new Date(d.sampled_at).toLocaleTimeString()+' · '+d.age_seconds+' s ago');const warnings=[];if(stale)warnings.push('Telemetry is stale.');if(services.bridge!=='active')warnings.push('Bridge service is not running.');if(b.low)warnings.push('Low battery voltage reported.');if(s.clock_sync==='no')warnings.push('NTP is not synchronised; verify UTC before operating.');$('notice').hidden=!warnings.length;set('notice',warnings.join(' '));
}
let pollTimer, polling=false, failures=0;
function schedulePoll(delay){clearTimeout(pollTimer);if(!document.hidden)pollTimer=setTimeout(poll,delay);}
async function poll(){
  if(document.hidden||polling)return;
  polling=true;
  try{
    const r=await fetch('/api/status',{cache:'no-store',signal:AbortSignal.timeout(8000)});
    if(!r.ok)throw Error('Telemetry unavailable');
    const data=await r.json();failures=0;
    if(!document.hidden){render(data);if(window.qft8Extras)window.qft8Extras(data);}
  }catch(e){
    failures=Math.min(failures+1,4);
    $('live').textContent='Connection lost';$('live').className='tag warn';$('notice').hidden=false;
    set('notice','Telemetry unavailable; retrying. Values shown may be out of date.');
  }finally{polling=false;schedulePoll(Math.min(60000,5000*2**failures));}
}
document.addEventListener('visibilitychange',()=>{clearTimeout(pollTimer);if(!document.hidden){failures=0;poll();}});
poll();
