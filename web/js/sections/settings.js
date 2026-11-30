// Schema-driven non-secret settings form and portable presets.
function createConsoleSettings({ panels, card, make }, { }) {
'use strict';
const settingsPanel=panels.Settings,settingsCard=card(settingsPanel,'Appliance settings');
settingsCard.append(make('p','Non-secret settings only. Test battery protection and watchdog before enabling. Wi-Fi credentials remain in the local operating system.'));
const defaults={},inputs={};
async function initialiseSettings(){
  try{
    const res=await fetch('/api/settings-schema',{cache:'no-store'});
    if(!res.ok)throw Error('Settings schema unavailable');
    const data=await res.json();
    for(const [k,field] of Object.entries(data.fields)){
      defaults[k]=field.default;
      const row=make('label',undefined,'setting-row');row.append(make('span',field.label));
      const choices=field.options;
      const el=make(choices?'select':'input');
      if(choices){for(const x of choices){const o=make('option',x);o.value=x;el.append(o);}}
      else{el.type=field.kind;if(field.kind==='number'){el.min=field.min;el.max=field.max;el.step=field.step;}}
      inputs[k]=el;row.append(el);settingsCard.insertBefore(row,settingsButtons);
    }
    fillSettings(data.values);loadedSettings=true;
    for(const b of settingsButtons.children)b.disabled=false;
    importer.disabled=false;
  }catch(e){settingsResult.textContent=e.message;for(const b of settingsButtons.children)b.disabled=true;importer.disabled=true;}
}
function fillSettings(c){for(const [k,el] of Object.entries(inputs)){const v=c[k]??defaults[k];if(el.type==='checkbox')el.checked=v;else el.value=v;}}
function getSettings(){const c={};for(const [k,el] of Object.entries(inputs))c[k]=el.type==='checkbox'?el.checked:el.type==='number'?Number(el.value):el.value;return c;}
let loadedSettings=false;
const settingsResult=make('p','');settingsResult.setAttribute('role','status');
const settingsButtons=make('div',undefined,'actiongrid');settingsCard.append(settingsButtons,settingsResult);
async function saveSettings(action,value){try{const res=await fetch('/api/action',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action,settings:value})});const d=await res.json();settingsResult.textContent=d.ok?'Settings job accepted; see Maintenance for result. Backlight and watchdog require reboot.':d.error||'Failed';}catch(e){settingsResult.textContent='Request failed';}}
for(const [label,handler] of [['Save settings',()=>{if(confirm('Save settings? Automatic shutdown and watchdog may interrupt operation if enabled.'))saveSettings('save-settings',getSettings());}],['Reset settings',()=>{if(confirm('Reset non-secret settings to defaults?')){fillSettings(defaults);saveSettings('reset-settings',defaults);}}],['Export configuration',()=>{const blob=new Blob([JSON.stringify(getSettings(),null,2)],{type:'application/json'}),a=make('a');a.href=URL.createObjectURL(blob);a.download='qft8-settings.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);}]]){
 const b=make('button',label,'secondary');b.onclick=handler;settingsButtons.append(b);
}
const presets=card(settingsPanel,'Portable operating presets');presets.append(make('p','Presets only adjust the form. Review and Save; reboot to apply display timeout. No claimed battery-life improvement until measured.'));
for(const [label,timeout,auto] of [['Normal',0,false],['Portable',60,false],['Endurance',20,false]]){
 const b=make('button',label,'secondary');b.onclick=()=>{if(!loadedSettings)return;inputs.display_timeout.value=timeout;inputs.auto_update.checked=auto;settingsResult.textContent='Preset selected. Review settings and Save.';};presets.append(b);
}
const importer=make('input');importer.type='file';importer.accept='.json,application/json';importer.onchange=async()=>{try{const d=JSON.parse(await importer.files[0].text());if(!d||typeof d!=='object'||Array.isArray(d)||Object.keys(d).some(k=>!(k in defaults)))throw Error('Unknown settings');fillSettings(d);settingsResult.textContent='Review imported settings and select Save.';}catch(e){settingsResult.textContent='Invalid settings file';}};const importLabel=make('label','Import configuration (review before saving)');importLabel.append(importer);settingsCard.append(importLabel);for(const b of settingsButtons.children)b.disabled=true;importer.disabled=true;initialiseSettings();

const installCard=card(settingsPanel,'Advanced installation settings');
installCard.append(make('p','Trusted local network only. Stop radio operation before applying changes. Password fields are write-only; HTTP is unencrypted. Hardware overlays remain local-only. Network changes apply on next activation; bridge settings on next restart.'));
const installResult=make('p','');installResult.setAttribute('role','status');
const installInputs={};
async function loadInstallSettings(){
  try{
    const res=await fetch('/api/install-settings',{cache:'no-store'});
    if(!res.ok){installResult.textContent='Installed settings unavailable; check maintenance broker.';return;}
    const data=await res.json();
    const record=data.commissioning,context=data.commissioning_context;
    const matches=record?.at&&context&&context.appliance&&context.upstream&&['appliance','upstream','radio'].every(k=>record[k]===context[k]);
    for(const [i,k] of commissioningKeys.entries())commissioningInputs[i].checked=!!(matches&&record.checks?.[k]);
    commissioningInfo.textContent=record?.at?(matches?'Saved '+record.at+' — '+record.appliance+' / qFT8 '+record.upstream+' / '+record.radio:'Previous record does not match the current software or radio label. Repeat checks before saving.'):'No commissioning record saved.';
    for(const [key,field] of Object.entries(data.fields)){
      const row=make('label',undefined,'setting-row');row.append(make('span',field.label));
      const choices=key==='HOME_PROFILE'?[...new Set([data.values[key],...(data.profiles||[])])]:field.options;
      const el=make(choices?'select':'input');
      if(choices){for(const x of choices){const o=make('option',x);o.value=x;el.append(o);}}
      else{el.type=field.kind;if(field.kind==='number'){el.min=field.min;el.max=field.max;el.step=field.step;}}
      el.value=field.kind==='password'?'':(data.values[key]??field.default);if(field.kind==='password')el.autocomplete='new-password';installInputs[key]=el;row.append(el);installCard.append(row);
    }
    const save=make('button','Save installation settings','secondary');
    save.onclick=async()=>{if(!confirm('Save for next reboot? Stop radio operation before reboot.'))return;
      const settings={};for(const [k,el] of Object.entries(installInputs)){if(el.type==='password'&&!el.value)continue;settings[k]=el.type==='number'?Number(el.value):el.value;}
      await installAction('save-install-settings',settings);};
    const restore=make('button','Restore previous installation settings','secondary');
    restore.disabled=!data.restore_available;
    restore.onclick=()=>{if(confirm('Restore previous installation settings? Reboot while idle to apply.'))installAction('restore-install-settings');};
    const recover=make('button','Recover audio and restart bridge','secondary');
    recover.onclick=()=>{if(confirm('Disable TX and disconnect all radio clients first. Restart audio and bridge now?'))installAction('recover-audio');};
    installCard.append(save,restore,recover);
  }catch(e){installResult.textContent='Advanced settings unavailable';}
}
async function installAction(action,settings){
  try{const res=await fetch('/api/action',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action,settings})});
    const d=await res.json();if(d.ok)for(const el of Object.values(installInputs))if(el.type==='password')el.value='';installResult.textContent=d.ok?'Job accepted; check Maintenance for result.':d.error||'Request failed';
  }catch(e){installResult.textContent='Request failed';}
}
installCard.append(installResult);

const commissioning=card(settingsPanel,'Station commissioning');
commissioning.append(make('p','Operator checks, not automatic certification. Repeat after hardware, software or network changes. Disable TX until receive and CAT are verified.'));
const commissioningSteps=['Physical USB and audio detected','Stable client connection for at least 60 seconds','Receive waterfall and FT8 decoding','CAT frequency follows radio and client','UTC checked against an independent reference','Radio power cycle and reconnect','Pi reboot with radio on','Cold startup with radio initially off','Supervised low-power TX into suitable load; RF power and SWR verified'];
const commissioningKeys=['usb_audio','client_stable','receive','cat','utc','radio_reconnect','reboot','cold_start','tx_swr'],commissioningInputs=[];
for(const step of commissioningSteps){const label=make('label',undefined,'setting-row'),el=make('input');el.type='checkbox';commissioningInputs.push(el);label.append(make('span',step),el);commissioning.append(label);}
const commissioningInfo=make('p','');commissioningInfo.setAttribute('role','status');commissioning.append(commissioningInfo);
const saveCommission=make('button','Save commissioning record','secondary');saveCommission.onclick=()=>installAction('save-commissioning',Object.fromEntries(commissioningKeys.map((k,i)=>[k,commissioningInputs[i].checked])));commissioning.append(saveCommission);
commissioning.append(make('p','Records are stored on the appliance with radio and software versions. Recheck after changes.'));
const wifiCard=card(settingsPanel,'Add home Wi-Fi profile');
wifiCard.append(make('p','Creates a saved WPA personal profile without switching the current network. Reload Settings and select the new profile when ready. HTTP is unencrypted.'));
const ssid=make('input'),psk=make('input');psk.type='password';psk.autocomplete='new-password';
for(const [label,el] of [['Wi-Fi SSID',ssid],['Wi-Fi password',psk]]){const row=make('label',undefined,'setting-row');row.append(make('span',label),el);wifiCard.append(row);}
const addWifi=make('button','Create saved Wi-Fi profile','secondary');addWifi.onclick=async()=>{if(confirm('Create profile without switching networks?')){await installAction('create-wifi-profile',{ssid:ssid.value,password:psk.value});psk.value='';}};wifiCard.append(addWifi);
loadInstallSettings();

return { defaults };

}
