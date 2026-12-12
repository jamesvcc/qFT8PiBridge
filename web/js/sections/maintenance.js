// Fixed maintenance action controls, progress and diagnostic export.
'use strict';
function createConsoleMaintenance({ panels, card, make, value }) {
const maintenance=panels.Maintenance;
const manage=card(maintenance,'Administration');manage.append(make('p','Updates, network changes and reboot can interrupt a QSO. Finish operating before starting a maintenance job.'));
const buttons=make('div',undefined,'actiongrid');manage.append(buttons);
const definitions=[['scan','Scan all updates','Refresh signed Trixie package indexes and check qFT8 and appliance releases. No software will be installed.'],['scan-qft8','Check qFT8','Check the official stable qFT8 release only.'],['update-qft8','Update qFT8','Install the latest verified qFT8 release. Bridge may restart.'],['update-os','Update Trixie','Install ordinary package upgrades without removals. Services may restart.'],['update-all','Update everything','Update Trixie packages, qFT8 and any available eligible appliance release. This may take several minutes.'],['ap','Force hotspot','Switch to the portable hotspot. Reconnect to the hotspot and its configured IPv4 address.'],['home','Join home Wi-Fi','Switch to the saved home network. Your connection will drop.'],['reboot','Reboot appliance','Restart the Pi. All radio operation will stop.'],['poweroff','Shut down appliance','Halt the Pi cleanly. Wait before removing power.'],['restart-bridge','Restart qFT8 bridge','Interrupts radio operation. Disable TX first.'],['restart-controller','Restart controller','Restarts display and network monitoring. Stop operating first.'],['scan-wifi','View cached Wi-Fi networks','Read cached WLAN scan; not available in portable hotspot mode.']];
const result=make('p','');result.id='action-result';result.setAttribute('role','status');manage.append(result);
let busy=false;
for(const [action,label,description] of definitions){const b=make('button',label,['reboot','poweroff'].includes(action)?'danger':'action');b.disabled=false;b.title=description;buttons.append(b);b.onclick=async()=>{const detail=action==='ap'&&last?.network?.ap_ip?' Portal: http://'+last.network.ap_ip+':8080/':'';if(!confirm(description+detail+' Continue?'))return;busy=true;refreshButtons();try{const res=await fetch('/api/action',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action})});const data=await res.json();result.textContent=data.ok?'Job accepted. Follow progress below.':data.error||'Action failed';}catch(e){result.textContent='Connection interrupted or unavailable. Reconnect and check maintenance status.';}finally{busy=false;refreshButtons();}};}
let jobRunning=false;
function refreshButtons(){for(const b of buttons.children)b.disabled=busy||jobRunning;}
const appCard=card(maintenance,'Appliance software');value(appCard,'app-installed','Installed appliance version');value(appCard,'app-channel','Release channel');value(appCard,'app-latest','Latest eligible release');value(appCard,'app-check','Last release check');value(appCard,'app-checked','Checked at (UTC)');value(appCard,'app-job','Appliance update status');const appControls=make('div',undefined,'actiongrid');appCard.append(appControls);const appMessage=make('p','');appCard.append(appMessage);
for(const [action,label,desc] of [['scan-appliance','Check appliance release','Check published releases for the installed channel'],['update-appliance','Install appliance release','Install verified release for this channel; portal may restart'],['rollback-appliance','Restore previous appliance','Restore previous software snapshot; portal may restart']]){const b=make('button',label,'secondary');appControls.append(b);b.onclick=async()=>{if(!confirm(desc+'?'))return;try{const res=await fetch('/api/action',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action})});const d=await res.json();appMessage.textContent=d.ok?'Request accepted; follow progress here.':d.error||'Failed';}catch(e){appMessage.textContent='Connection interrupted; reconnect and check status.';}};}
const updates=card(maintenance,'Update centre');value(updates,'job-phase','Job status');value(updates,'job-message','Current operation');value(updates,'latest','Latest qFT8 release');value(updates,'scan-time','Last package scan');value(updates,'package-count','Available package upgrades');value(updates,'reboot-required','Reboot marker');const list=make('pre','No scan yet.','package-list');updates.append(list);
const log=card(maintenance,'Maintenance activity');const out=make('pre','No maintenance activity yet.','joblog');out.setAttribute('aria-live','off');log.append(out);
const wifiResults=card(maintenance,'Cached Wi-Fi networks');const wifiList=make('pre','Not scanned');wifiResults.append(wifiList);
const diagnostics=card(maintenance,'Diagnostics');const download=make('button','Download sanitised report','secondary');diagnostics.append(download);let last=null;
const audioResult=make('p','No explicit audio recovery recorded');diagnostics.append(audioResult);
// Only the fixed diagnostic schema is exported; never include raw commands or device names.
function audioRecoveryReport(record) {
    if (!record || typeof record !== 'object') return null;
    const codes = new Set([
        'checking', 'usb_probe_unavailable', 'usb_audio_missing', 'alsa_probe_unavailable',
        'alsa_duplex_missing', 'pipewire_unavailable', 'pipewire_duplex_missing',
        'pipewire_mapping_unknown', 'audio_candidates_ambiguous', 'os_audio_visible',
        'session_check_failed', 'clients_connected', 'bridge_identity_failed',
        'bridge_stop_failed', 'audio_restart_failed', 'bridge_start_failed'
    ]);
    const code = value => codes.has(value) ? value : null;
    const count = value => Number.isSafeInteger(value) && value >= 0 ? value : null;
    const snapshot = value => {
        if (!value || typeof value !== 'object') return null;
        const result = {code: code(value.code)};
        for (const key of ['usb_interfaces', 'alsa_cards', 'alsa_capture_cards',
            'alsa_playback_cards', 'alsa_duplex_cards', 'pulse_capture_cards',
            'pulse_playback_cards', 'pulse_duplex_cards']) result[key] = count(value[key]);
        return result;
    };
    return {at: typeof record.at === 'string' && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+00:00$/.test(record.at) ? record.at : null,
        code: code(record.code), before: snapshot(record.before), after: snapshot(record.after)};
}
download.onclick=()=>{if(!last)return;const d=last;const sanitized={sampled_at:d.sampled_at,version:d.version,services:d.services,system:d.system,battery:d.battery,appliance_version:d.appliance_version,health:{flags:d.health?.flags,storage_errors:d.health?.storage_errors,events:d.health?.events,bridge:d.health?.bridge,audio:(d.health?.audio||[]).map(x=>({capture:x.capture,playback:x.playback,advertised_rates:x.advertised_rates}))},clock:{source:d.clock_sync?.last?.source},radio:{detected:d.radio.detected,candidates:d.radio.ports.length,model:d.radio.model},network:{mode:d.network.mode,signal:d.network.signal,channel:d.network.channel},audio_recovery:audioRecoveryReport(d.maintenance?.audio_recovery),update:{phase:d.maintenance?.phase}};const blob=new Blob([JSON.stringify(sanitized,null,2)],{type:'application/json'}),a=make('a');a.href=URL.createObjectURL(blob);a.download='qft8-diagnostics.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);};

return { renderMaintenance(d) { last = d; const m = d.maintenance || {}; const audio=audioRecoveryReport(m.audio_recovery); audioResult.textContent=audio?.code ? 'Last explicit audio recovery: '+(audio.at||'time unavailable')+' · '+audio.code.replaceAll('_',' ')+' (not live; qFT8 audio opening unverified)' : 'No explicit audio recovery recorded'; list.textContent=(m.packages||[]).join('\n')||'No package list available';out.textContent=(m.log||[]).join('\n')||'No maintenance activity yet.';wifiList.textContent=(m.wifi_scan||[]).join('\n')||'Not scanned';jobRunning=m.phase==='running'||d.appliance_job?.phase==='running';refreshButtons();for(const b of appControls.children)b.disabled=jobRunning; } };

}
