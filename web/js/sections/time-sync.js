// Bounded browser clock measurements and explicit operator correction.
function createConsoleClock({ panels, card, make, value }, { set }) {
'use strict';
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

}
