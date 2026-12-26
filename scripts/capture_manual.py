# =============================================================================
#  qFT8PiBridge
#  Raspberry Pi Appliance for qFT8 Bridge
# =============================================================================
#
#  Copyright (C) 2026 James Currie-Cathey (G5JCC)
#
#  SPDX-License-Identifier: GPL-3.0-or-later
#
#  This program is free software: you can redistribute it and/or modify
#  it under the terms of the GNU General Public License as published by
#  the Free Software Foundation, either version 3 of the License, or
#  (at your option) any later version.
#
#  This program is distributed in the hope that it will be useful,
#  but WITHOUT ANY WARRANTY; without even the implied warranty of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
#
#  See the LICENSE file for the full licence terms.
#
#  Project:     https://github.com/jamesvcc/qFT8PiBridge
#  Author:      James Currie-Cathey (G5JCC)
#  Maintainer:  James Currie-Cathey (G5JCC)
#
#  Purpose:     Capture isolated console examples.
#
# =============================================================================

import base64
import io
import json
import os
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/manual"
V = (ROOT / 'VERSION').read_text().strip()
REV = '0123456789abcdef'


def sample(value):
    return dict(state='known', value=value)


def settings(**kw):
    return dict(state='known', revision=REV, browser_write=True, can_restore=True, **kw)


def fixture():
    live = dict(clients=1, sharing=True, client_version="3.47", health="ok", mode="FT8",
                band="15m", radio_mode="USB-D", cat="ok", frequency_hz=21074000,
                model="QRP Labs QMX", activity="receiving", input_open=True, output_open=True,
                level_dbfs=-42.5, encryption="on", serial_open=True, slot_decodes=14,
                recent_decodes=196, sample_rate=48000, offset_ms=2, tx_armed=False)
    return dict(availability="current", observed_at=1800000006, age_seconds=0,
        appliance_version=V, qft8_version="3.51", qft8_distribution="Dedicated bridge", information_server=sample(live),
        bridge=dict(process=sample("active"),tcp_listener=sample(True),tcp_connections=sample(1),
                    tcp_idle=sample(False),tcp_peers=sample(["192.0.2.2"])),
        network=sample(["192.0.2.8"]),wifi_dbm=sample(-66),clock=sample("yes"),
        recovery=sample(dict(mode="lan",address="192.168.50.1",ssid="Field demo")),
        audio={"usb_cards":sample([dict(capture=True,playback=True)])},
        radio={"serial_candidates":sample(["ttyACM0"])}, saved_networks=['Workshop'],
        system={k:sample(v) for k,v in dict(temperature_c=49.2,cpu_percent=23,
            memory_used_percent=57,disk_used_percent=11,uptime_minutes=85,
            memory_available_mib=209,disk_available_gib=15,load_1m=.56).items()},
        identity=settings(name="Field demo",callsign=""),display_settings=settings(page="auto",interval=8),
        display_output=dict(state="active",buttons="ready"),
        hardware_settings=settings(mode="image",rotation=0,width=240,height=240,actions=dict(
            a_short="previous",b_short="next",a_long="pause",b_long="sleep",both="network")),
        bridge_settings=settings(name="Field demo",tx_volume=25,advanced=True,sdr_serial_supported=True,
            receivers=bridge_options.RECEIVERS, options=bridge_options.DEFAULTS,
            arguments=bridge_options.arguments({}, "[hidden]", 25)),
        power_settings=settings(mode="configured",shunt="0.01",capacity_mah=1000,interval=3,
                                profile="local",local_commissioned=True,nominal_capacity_mah=None),
        power=dict(revision=REV,**sample(dict(estimate_state="tracking",direction="discharging",
            battery_percent=67,runtime_minutes=100,bus_voltage_v=3.88,battery_current_ma=-402,
            battery_power_w_estimate=-1.56,capacity_mah=1000))),
        updates=dict(enabled=True,channel='stable',previous='1.0.0',os_name='Debian 13',
            jobs={k:dict(state='ready' if k!='appliance' else 'current',revision=REV,label=v)
                  for k,v in dict(appliance=V,bridge='3.51 · Dedicated bridge',os='3 packages').items()}))


# Each entry binds the caption to the exact component used for its marker.
PANELS = [
 ('wifi','Join a network', 'hotspot-name Rename the portable network|@rename Apply its name|wifi-list Pick a console profile|@join Try it now|@forget Remove that profile|wifi-name Enter the exact network name|wifi-key Enter its password|@save Store or replace the profile'),
 ('settings','Change a password','target Choose the hotspot or bridge|secret Enter the new secret|repeat Type it again|password-save Check the impact before confirming'),
 ('settings','Label the station','identity-name Set the console title|identity-call Add an optional callsign|identity-save Save both labels|identity-restore Recover the last pair'),
 ('display','Select a local page','display-page Rotate or pin a page|display-interval Set seconds per page|settings-apply Apply the page and interval|settings-restore Undo the last save'),
 ('screens','Set up the screen','hw-mode Select installed, virtual or off|hw-width Set pixel width|hw-height Set pixel height|hw-custom Override the button map|hw-a_short Tap A|hw-b_short Tap B|hw-a_long Hold A|hw-b_long Hold B|hw-both Hold both|hw-save Apply output and buttons|hw-restore Recover the previous setup'),
 ('power-controls','Configure the monitor','ups-profile Select locally commissioned hardware|power-mode Select monitoring mode|power-shunt Match the sensing resistor|power-interval Set seconds between readings|power-warning Set an optional warning in mV|power-save Apply monitoring changes|power-restore Recover the previous profile'),
 ('preferences','Apply bridge settings','bridge-name Name the bridge|bridge-volume Set TX audio level|bridge-save Confirm and restart|bridge-restore Restore previous settings')
]

MARK = """async ([png, points])=>{
const img=new Image(); img.src='data:image/png;base64,'+png; await img.decode();
const c=document.createElement('canvas'); c.width=img.width+80;c.height=img.height+56;
const g=c.getContext('2d');g.fillStyle='#e9f1f3';g.fillRect(0,0,c.width,c.height);
g.drawImage(img,40,28);g.textAlign='center';g.textBaseline='middle';g.font='bold 16px sans-serif';
points.forEach(([x,y,w,h],i)=>{
const left=img.height>600 && points.length===5 ? true : x< img.width*.48 && (x < 100 || points.length > 2);
const adjacent=points.some(([l,t,d,r],j)=>i!==j && t<y+h && y<t+r && (left?l+d<=x && x-l-d<29:l>=x+w && l-x-w<29));
const a=left?x+40:x+w+40,b=adjacent?y+28:y+28+Math.min(h/2,23);
const u=adjacent?x+58:(left?a-15:a+15);
g.strokeStyle='white';g.lineWidth=2;g.fillStyle='#075e63';
g.beginPath();g.arc(u,b,13,0,Math.PI*2);g.fill();g.stroke();
g.fillStyle='white';g.fillText(String(i+1),u,b+1);
});return c.toDataURL().split(',')[1]}"""


def capture(page, out):
    data=fixture()
    files={'/terminal/login':'web/login.html','/terminal.js':'web/terminal.js','/terminal.css':'web/terminal.css','/':'web/index.html','/app.js':'web/app.js','/style.css':'web/style.css',
           '/tokens.css':'assets/brand/tokens.css','/icon.svg':'assets/brand/icon.svg'}
    def route(r):
        path=r.request.url.removeprefix('http://localhost')
        if path == "/api/paper-preview":
            png = io.BytesIO()
            paper.preview(data, r.request.post_data_json).save(png, format="PNG")
            r.fulfill(content_type="image/png", body=png.getvalue())
            return
        if path in files:
            r.fulfill(path=ROOT/files[path])
        elif path=='/api/hardware-check':
            r.fulfill(content_type='application/zip',body=b'fixture')
        elif path=='/api/settings/bridge':
            r.fulfill(json=data['bridge_settings'])
        elif path=='/api/status':
            r.fulfill(json=data)
        else:
            r.abort()
    page.set_default_timeout(2500)
    page.route('**/*',route)
    page.add_init_script('window.setInterval=()=>0')
    page.on('pageerror',lambda e: print(e))
    page.goto('http://localhost/')
    figures=[]
    def view(tab):
        page.locator(f'[data-view="{tab}"]').click()
        page.evaluate("s=>render(s)",data)
    def shot(ch,title,area,keys=''):
        loc=page.locator(area)
        # Crop before adding numbers so marks never modify the console.
        rect=loc.bounding_box()
        points=[]
        notes={}
        for key in keys.split('|') if keys else []:
            k,desc=key.split(' ',1)
            sel=f'[data-command="{k[1:]}"]' if k.startswith('@') else k if k=='summary' or k.startswith(('.',':','[')) else '#'+k
            b=loc.locator(sel).first.bounding_box()
            assert b,(title,sel)
            points.append([b['x']-rect['x'],b['y']-rect['y'],b['width'],b['height']])
            notes[sel]=desc
        png=loc.screenshot(animations='disabled')
        name=f'view-{len(figures)+1:02}.png'
        raw=page.evaluate(MARK,[base64.b64encode(png).decode(),points])
        Image.open(io.BytesIO(base64.b64decode(raw))).convert('RGB').quantize(128).save(out/name,optimize=True)
        figures.append(dict(chapter=ch,title=title,file=name,area=area,notes=notes))
        print(name,title,int(rect['height']),flush=True)
    data['recent'] = dict(load=[dict(at=1800000000,watts=1.46,flow='discharging')],
                          links=[dict(at=1800000000,mode='Wi-Fi')])
    view('overview')
    shot('start','Choose a workspace','nav','|'.join(f'[data-view={v}] {d}' for v,d in zip(
        'overview bridge power network update settings'.split(),['Read the station','Inspect the radio','Check reserve','Manage the Pi','Maintain software','Change preferences'])))
    shot('instruments','A shared FT8 session','#session-overview','.client-line Check the client and encryption|.signal-meter Read capture level|.slot-lane Follow the UTC interval|.operating Compare reception, timing and TX')
    shot('overview','Station at a glance','#station')
    shot('overview','Equipment readings','#cards')
    view('bridge')
    page.locator('#bridge details').evaluate('e=>e.open=true')
    shot('radio','Radio with USB details expanded','#bridge','bridge-cards Check the service|session Read live reports|:scope>>summary Expand the device list'.replace(':scope>>',''))
    view('power')
    shot('power','Running on battery','#power','battery-session Read remaining charge and time|power-details Check the load')
    view('network')
    page.locator('#task-links').click()
    shot('station','Connection path','#interfaces')
    page.locator('#task-checks').click()
    shot('station','Readiness checks','#checks')
    shot('station','Pi resources','#system-cards')
    page.locator('#task-links').click()
    shot('field','Take the station portable','#network .tools:has(#network-block)','@hotspot Start a temporary switch|@clock Copy this device’s time')
    page.locator('#task-controls').click()
    shot('field','Interrupting station services','#network .tools:has(#station-block)','@restart Restart qFT8|@reboot Restart the Pi|@shutdown Stop the Pi')
    page.locator('#task-support').click()
    shot('support','Prepare a support ZIP','#network .tools:has(#collect)','collect Gather recent events|install-log Download installation details')
    page.locator('#network details').evaluate('e=>e.open=true')
    shot('support','Find versions and licences','#network details','[href="/licence"] Read the licence|[href="/manual"] Open the offline book')
    data.update(information_server=sample(dict(clients=0,maintenance_idle=True)),clock=sample('no'),
                qft8_distribution='Full distribution')
    data['bridge'].update(tcp_connections=sample(0),tcp_idle=sample(True),tcp_peers=sample([]))
    view('update')
    page.set_viewport_size(dict(width=1100,height=950))
    shot('update','Review the three software tracks','#update','channel Choose appliance releases|@channel Store your choice|@rollback Revert appliance code|update-appliance Check the console|update-bridge Review qFT8|update-os Review system packages')
    data['qft8_distribution']='Dedicated bridge'
    page.set_viewport_size(dict(width=760,height=1100))
    view('settings')
    for i,(ch,title,keys) in enumerate(PANELS):
        area=f'#settings > details:nth-of-type({i+1+(i>=4)+(i>=5)})'
        page.locator(area).evaluate('e=>e.open=true')
        if "bridge-name" in keys:
            page.wait_for_function("document.querySelector('#bridge-name').value.length > 0")
        shot(ch,title,area,keys)
        page.locator(area).evaluate('e=>e.open=false')
    page.set_viewport_size(dict(width=375,height=900))
    page.emulate_media(color_scheme='dark')
    for title,kw in [('Waiting for client',dict(clients=0)),('Bridge only',dict(clients=1,sharing=False)),
                     ('Radio unavailable',dict(clients=1,serial_open=False)),('Decoding',dict(activity='decoding')),
                     ('Idle with TX armed',dict(activity='idle',tx_armed=True)),('Transmitting',dict(keyed=True)),
                     ('Clipping',dict(level_dbfs=-0.3,clipping=True))]:
        data=fixture()
        if 'clients' in kw:
            data['information_server']=sample(kw)
        else:
            data['information_server']['value'].update(kw)
        view('overview')
        if title == 'Clipping':
            assert page.locator('.signal-meter.clipping rect').evaluate_all(
                "bars => bars.length === 32 && bars.every(b => getComputedStyle(b).fill === 'rgb(255, 180, 171)')")
            assert page.locator('.rx-level.clipping meter').count() == 1
        shot('modes',title,'#session-overview')
    for title,p in [('Charging',dict(direction='charging',estimate_state='charging',bus_voltage_v=4.18)),
                    ('Low battery',dict(direction='discharging',bus_voltage_v=3.42,low_voltage_warning=True,battery_percent=9)),
                    ('Monitor absent',None)]:
        data['power']=sample(p)
        view('power')
        shot('power',title,'#battery-session')
    data=fixture()
    data['network_trial']='demo'
    data['recovery']=sample(dict(mode='hotspot',ssid='Field demo',address='192.168.50.1'))
    view('network')
    shot('wifi','Confirm a temporary switch','#keep')
    page.locator('#task-links').click()
    shot('wifi','Hotspot active','#interfaces')
    view('update')
    shot('offers','A connected peer blocks installation','#update-bridge')
    data['updates']['jobs']['bridge'].update(state='checking')
    view('update')
    shot('offers','Checking upstream','#update-bridge')
    data['updates']['jobs']['bridge'].update(state='failed',message='Check failed')
    view('update')
    shot('offers','A failed check','#update-bridge')
    data['information_server']=sample(None)
    data['clock']=sample('no')
    view('overview')
    shot('modes','TCP without shared status','#session-overview')
    # Exercise failure and review paths without ever accepting a real operation.
    data=fixture()
    data['information_server']['value'].update(audio_error=True,input_open=False)
    view('bridge')
    assert 'Closed' in page.locator('#session').inner_text() or 'error' in page.locator('#session').inner_text().lower()
    view('settings')
    page.locator('#settings > details:nth-of-type(4)').evaluate('e=>e.open=true')
    page.locator('#display-interval').fill('9')
    assert page.locator("#settings-apply").is_enabled()
    prompts=[]
    page.on('dialog',lambda d:(prompts.append(d.message),d.dismiss()))
    page.locator('#settings-restore').click()
    assert prompts and 'Restore' in prompts[-1]
    data.update(information_server=sample(None))
    data['bridge'].update(tcp_connections=sample(0),tcp_idle=sample(True),tcp_peers=sample([]))
    view('update')
    shot('update','When bridge status is missing','#update-bridge','update-state-bridge Read the reason|[aria-describedby=update-state-bridge] Wait for fresh station readings')
    view('network')
    page.locator('#task-support').click()
    page.locator('#check-hardware').click()
    page.locator('#hardware-download').wait_for(state='visible')
    shot('hardware-check','Record a new setup','#hardware-check','hardware-case Choose the observation|check-hardware Prepare a private report|hardware-download Save the ZIP for review')
    data=fixture()
    for mode in ('SSB','FT4'):
        data['information_server']['value'].update(mode=mode,slot_decodes=None,recent_decodes=None)
        view('overview')
        shot('instruments',mode+' on a phone','#session-overview')
    page.set_viewport_size(dict(width=760,height=1100))
    page.emulate_media(color_scheme='light')
    view('terminal')
    shot('terminal','Open the embedded login','#terminal','terminal-guide Read setup instructions')
    page.goto('http://localhost/terminal/login')
    shot('terminal','Sign in locally','#login','password Linux account password|connect Start the session')
    data=fixture()
    data.update(information_server=sample(dict(clients=0,maintenance_idle=True)))
    data['bridge'].update(tcp_connections=sample(0),tcp_idle=sample(True),tcp_peers=sample([]))
    data['updates']['jobs']['appliance'].update(state='ready',label='Next build (example)')
    page.goto('http://localhost/')
    view('update')
    data["information_server"]=sample(dict(clients=1,maintenance_safe=False,operator_update=True,keyed=False))
    data["bridge"].update(tcp_connections=sample(1),tcp_idle=sample(False))
    page.evaluate("s=>render(s)",data)
    shot("offers","Interrupt a reconnecting client","#update-appliance","force-update Confirm physical RF inhibition and stop the bridge")
    data["information_server"]=sample(dict(clients=0,maintenance_idle=True))
    data["bridge"].update(tcp_connections=sample(0),tcp_idle=sample(True))
    data.update(display_output=dict(light='on',state='active',buttons='ready'),
                lighting=dict(dim=60,shade=40,sleep=300,battery_sleep=120,wake=True,revision=REV),
                network_timing=[60,300],connection=sample(dict(mode='Wi-Fi',ssid='Field demo',address='192.0.2.8')))
    view('settings')
    page.locator('#lighting').evaluate('e=>e.open=true')
    shot('screens','Set screen timers','#lighting','light-on Wake the screen|light-off Sleep immediately|dim Choose the dim delay|shade Set the image level|sleep Choose the sleep delay|battery_sleep Override on battery|wake Wake on a new warning|light-save Save timers')
    view('network')
    page.locator('#task-links').click()
    shot('wifi','Choose recovery delays','#recovery-options','fallback-delay Wait for Wi-Fi|retry-delay Retry an unattended connection|timing-save Save both intervals')
    view('bridge')
    shot('radio','Restart an idle bridge','#radio-recovery','recover-radio Confirm the restart')
    view('settings')
    page.locator('#hw-mode').evaluate('e=>e.closest("details").open=true')
    page.locator('#hw-mode').select_option('configured')
    shot('screens','Align an installed TFT','details:has(#hw-mode)','hw-origin Choose panel window|hw-grid Check the corners|hw-rotation Turn the image')
    page.locator('#settings details').evaluate_all('els=>els.forEach(e=>e.open=false)')
    shot('preferences','Find a setting','#settings')
    page.locator('#lighting summary').click()
    page.locator('#lighting .help-dot').first.click()
    shot('preferences','Read a field explanation','#field-guide')
    data['power']=sample(dict(estimate_state='idle',direction='near_zero',battery_percent=98,
                               bus_voltage_v=4.11,battery_current_ma=0,battery_power_w_estimate=0))
    data['recent']=dict(load=[dict(at=1800000000,watts=0,flow='near_zero')])
    view('power')
    shot('power','A steady battery with no measured flow','#power')
    data.update(fixture())
    data["hardware"]={"board":"Zero 2 W"}
    view('network')
    page.locator('#task-checks').click()
    shot('station','Choose a station task','#network')
    data["paper"] = dict(paper.DEFAULT, revision="initial", catalogue=complications.catalogue(complications.DEMO))
    data["display_output"] = dict(backend="epd-v4", state="active", revision=data["paper"]["revision"])
    view("settings")
    page.locator("#paper > summary").click()
    page.locator("#ep-image[src]").wait_for()
    shot("screens", "Choose an area on Radio Face", "#ep-layout",
         "ep-preview Select a region on the example|ep-areas Select area 1 to 6 by keyboard")
    page.locator("#area-D").click()
    page.locator("#ep-choice").select_option("bars")
    page.locator("#ep-interval").select_option("30")
    page.locator("#ep-image[src]").wait_for()
    shot("screens", "Choose content and refresh interval", "#ep-select",
         "ep-choice Pick a compatible reading or Off|ep-detail Read the description|ep-interval Set the opportunity to refresh|ep-flip Turn the image upside down")
    shot("screens", "Apply or discard edits", "#paper-form .form-actions",
         "ep-save Confirm the new face|ep-cancel Return to saved settings|ep-defaults Preview the original layout")
    page.locator("#ep-cancel").click()
    page.locator("#paper > summary").click()
    shot("screens", "Find Radio Face in Settings", "#paper > summary")
    data["hardware_settings"] = dict(state="known", revision="0"*16, browser_write=True, mode="configured", rotation=-1, origin=-1, width=240, height=240, grid=False, actions=None)
    view("network")
    page.locator("#task-support").click()
    shot("support", "Test a commissioned V4 display", "#ep-support", "ep-test Confirm the test pattern")
    view("settings")
    page.set_viewport_size(dict(width=760,height=1100))
    page.locator(".bridge-config > summary").click()
    page.locator("#bo-mode").select_option("sdr")
    page.locator("#bo-receiver").select_option("rtl-net")
    page.locator("#bo-host").fill("receiver.test")
    page.locator("#bo-host").blur()
    shot("preferences","Configure a receive-only source","#bo-sdr",
         "bo-receiver Choose the receiver|bo-host Enter the network source|bo-gain Use a supported gain|bo-bias_tee Check antenna DC compatibility")
    page.locator("#bo-mode").select_option("radio")
    page.locator("#bo-radio > summary").click()
    page.locator("#bo-only").fill("QMX")
    page.locator("#bo-only").blur()
    shot("preferences","Limit the devices offered to clients","#bo-radio",
         "bo-max_tx Set the continuous limit|bo-only Add filters on separate lines|bo-serial Include extra serial ports")
    data=fixture()
    from qft8_appliance.instrumentation import record
    data["radio_instruments"] = {
        "power_w":record("power_w","tx_sample","supported",4.8,2),
        "swr":record("swr","tx_sample","supported",1.3,2),
        **{k:record(k,"not_exposed","unsupported") for k in ("voltage_v","current_a","input_power_w")}}
    data["information_server"]["value"].update(activity="transmitting",keyed=True)
    view("bridge")
    shot("radio","Radio instrumentation during TX (sample data)","#radio-instruments")
    data["radio_instruments"]["power_w"].update(state="last_tx",observed_age_s=20)
    data["radio_instruments"]["swr"].update(state="last_tx",observed_age_s=20)
    data["information_server"]["value"].update(activity="receiving",keyed=False)
    view("bridge")
    shot("radio","Last TX and unavailable supply readings (sample data)","#radio-instruments")
    from qft8_appliance import power_settings as ps
    data=fixture()
    prefs=dict(ps.DEFAULT, profile=ps.X306, nominal_capacity_mah=3500)
    data["power_settings"].update(prefs, local_commissioned=False)
    data["power"]=dict(state="autonomous", value=None, revision=REV, hardware=ps.describe(prefs, False))
    data["system"]["power_health"]=sample(dict(undervoltage_supported=False,undervoltage_now=None,undervoltage_occurred=None,
                                               throttled_now=False))
    view("power")
    shot("power","Autonomous UPS and Pi firmware indicators","#power",
         "profile-power Configured identity and nameplate capacity|pi-power-health Pi firmware flags, not battery status")
    view("settings")
    page.locator(".power-config").evaluate("e=>e.open=true")
    shot("power-controls","Configure an autonomous UPS",".power-config",
         "ups-profile Choose X306 V1.3|ups-capacity Optional operator-supplied capacity|power-save Save the selection")
    return figures


if __name__=='__main__':
    import sys
    target=Path(sys.argv[1]) if len(sys.argv)>1 else OUT
    target.mkdir(exist_ok=True,parents=True)
    sys.path.insert(0,str(ROOT/'src'))
    from qft8_appliance import complications, display, paper, bridge_options
    status=fixture()
    status['connection']=sample(dict(mode='Wi-Fi',device='wlan0',ssid='Field demo',address='192.0.2.8'))
    status['recovery']=sample(None)
    status['power']['value']['battery_percent']=98
    for state, filename in (("Operating", "radio-face"), ("Standby", "standby"), ("Shutting down", "shutdown")):
        paper.render(complications.DEMO, paper.DEFAULT, state).save(target / (filename + ".png"))
    # Use the real state selector so examples cannot reuse a disconnected client.
    from copy import deepcopy
    example = deepcopy(complications.DEMO)
    info = example["information_server"]["value"]
    info.clear()
    info.update(health="ok", clients=0, serial_open=False, keyed=False, listening=True)
    example["bridge"]["tcp_connections"]["value"] = 0
    example["audio"] = dict(usb_cards=sample([dict(card="card1")]))
    paper.render(example, paper.DEFAULT, paper.state(example)).save(target / "radio-only.png")
    info.update(clients=1, sharing=False)
    example["bridge"]["tcp_connections"]["value"] = 1
    example["radio"]["serial_candidates"]["value"] = []
    example["audio"]["usb_cards"]["value"] = []
    paper.render(example, paper.DEFAULT, paper.state(example)).save(target / "client-only.png")
    for panel in display.PAGES:
        display.render(status,240,240,panel).save(target/('panel-'+panel+'.png'))
    display.hdmi_image(display.hdmi_model(status),1280,720).save(target/'panel-hdmi.png')
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'),args=['--no-sandbox'])
        figures=capture(browser.new_page(viewport=dict(width=760,height=1100),locale='en-GB'),target)
        ((ROOT/'docs/author' if target==OUT else target)/'views.json').write_text(json.dumps(figures,indent=2,ensure_ascii=False)+'\n')
        browser.close()
