#!/usr/bin/python3
# Root broker for fixed validated maintenance actions; no arbitrary commands.
"""Root-only fixed-action broker. No shell, arbitrary commands, or HTTP listener."""
import fcntl
import grp
import json
import os
from pathlib import Path
import re
import socketserver
import subprocess
import threading
import time
import uuid
from clock_sync import validate
import settings
import appliance
from datetime import datetime, timezone

RUNTIME=Path('/run/qft8-admin')
STATE=Path('/var/lib/qft8/maintenance.json')
LOCK=Path('/run/lock/qft8-maintenance.lock')
RECOVERY=Path('/boot/firmware/qft8-recovery')
CLOCK_STATE=Path('/var/lib/qft8/clock-sync.json')
ACTIONS={'scan','scan-qft8','update-qft8','update-os','update-all','ap','home','reboot','sync-clock','sync-ntp','save-settings','reset-settings','scan-appliance','update-appliance','rollback-appliance','poweroff','restart-bridge','restart-controller','scan-wifi','save-install-settings','recover-audio','restore-install-settings','read-install-settings','create-wifi-profile','save-commissioning'}
MUTEX=threading.Lock()
ENV=dict(os.environ,DEBIAN_FRONTEND='noninteractive',LC_ALL='C',NEEDRESTART_MODE='l')
state={'phase':'idle','action':None,'message':'Ready','log':[],'packages':[],'latest_qft8':None,'scanned_at':None}
def now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')
def publish(**kw):
    state.update(kw)
    STATE.parent.mkdir(mode=0o755,parents=True,exist_ok=True)
    STATE.parent.chmod(0o755)
    p=STATE.with_suffix('.tmp')
    p.write_text(json.dumps(state))
    p.chmod(0o644)
    os.replace(p,STATE)
def cfg():
    return dict(x.split('=',1) for x in Path('/etc/qft8/controller.conf').read_text().splitlines() if '=' in x and not x.lstrip().startswith('#'))
def short(*args,timeout=10):
    return subprocess.run(args,env=ENV,text=True,capture_output=True,timeout=timeout,check=True).stdout.strip()
def active(unit):
    return subprocess.run(['systemctl','is-active','--quiet',unit],timeout=10).returncode==0
def maintenance_active(unit):
    try:
        return short('systemctl','show','-p','ActiveState','--value',unit) in ('active','activating','deactivating','reloading')
    except subprocess.SubprocessError:
        return True

def scan_wifi():
    interface=cfg().get('WIFI_IF','wlan0')
    # Cached scan only: do not interrupt the live AP or operating session.
    if short('nmcli','--escape','no','-g','GENERAL.CONNECTION','device','show',interface)=='qft8-hotspot':
        raise RuntimeError('Wi-Fi scan unavailable in hotspot mode; use local network setup')
    output=short('nmcli','--escape','yes','-t','-f','SSID,SIGNAL,SECURITY','device','wifi','list','--rescan','no','ifname',interface)
    # No BSSIDs, passwords or private network profile configuration.
    publish(wifi_scan=output.splitlines()[:50],wifi_scan_at=now(),
            message='Cached Wi-Fi scan retrieved')

def home_required():
    if Path('/boot/firmware/qft8-safe-mode').exists():raise RuntimeError('Software updates disabled in safe mode')
    c=cfg()
    if short('nmcli','--escape','no','-g','GENERAL.CONNECTION','device','show',c.get('WIFI_IF','wlan0'))!=c.get('HOME_PROFILE'):
        raise RuntimeError('Connect to the home network before checking or installing updates.')
def redact(line):
    line=re.sub(r'https?://\S+','[repository URL]',line.strip())
    # Redact the rest of a credential-bearing line, including spaces and quotes.
    line=re.sub(r'(?i)\b(password|passphrase|psk|token|secret)(?:\s*[:=]\s*|\s+).*',r'\1=[redacted]',line)
    return line[:500]
def run(*args):
    # Do not kill a running dpkg transaction on a timer. Report continuously.
    with subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,
                          text=True,errors='replace',env=ENV) as proc:
        lines=[]
        for line in proc.stdout:
            line=redact(line)
            if line:
                lines.append(line)
                publish(log=(state['log']+[line])[-160:])
        if proc.wait():
            raise RuntimeError('Command failed: '+args[0]+' (exit '+str(proc.returncode)+')')
        return lines
def release_scan():
    from qft8_update import response,API,version_key
    from qft8_release import select_release
    home_required()
    with response(API) as stream:
        version,_,_=select_release(json.load(stream))
    current=Path('/opt/qft8/VERSION').read_text().strip()
    publish(latest_qft8=version,qft8_available=version_key(version)>version_key(current))
def appliance_scan():
    channel=appliance.release_channel(appliance.current())
    publish(appliance_checked_at=now(),appliance_channel=channel,appliance_check='checking',appliance_available=False,appliance_latest=None)
    try:
        rel=appliance.release()
        if rel is None:
            message='No appliance release published for this channel'
            publish(appliance_check='unpublished',appliance_check_message=message)
            return None
        available=appliance.version(rel['version'])>appliance.version(appliance.current())
        message='Appliance update available' if available else 'Appliance is already current'
        publish(appliance_check='available' if available else 'current',appliance_check_message=message,
                appliance_latest=rel['version'],appliance_available=available)
        return rel
    except Exception as exc:
        publish(appliance_check='error',appliance_check_message=redact(str(exc)))
        raise
def apt_scan():
    publish(message='Refreshing signed APT package indexes')
    run('apt-get','-o','APT::Update::Error-Mode=any','update')
    publish(message='Simulating conservative package upgrade')
    lines=run('apt-get','-s','--no-remove','upgrade')
    publish(packages=[x for x in lines if x.startswith('Inst ')][:300],scanned_at=now())
def apt_install():
    publish(message='Installing Trixie package updates (no removals)')
    run('apt-get','-y','--no-remove','-o','Dpkg::Options::=--force-confold','upgrade')
    lines=run('apt-get','-s','--no-remove','upgrade')
    publish(packages=[x for x in lines if x.startswith('Inst ')][:300],scanned_at=now(),
            reboot_required=Path('/run/reboot-required').exists())
def qft8_install():
    home_required()
    publish(message='Running checksum-verified qFT8 updater')
    run('systemctl','start','qft8-update.service')
    release_scan()
def switch(target):
    if RECOVERY.exists() or Path('/boot/firmware/qft8-safe-mode').exists(): raise RuntimeError('Network recovery or safe mode is enabled.')
    c=cfg(); interface=c.get('WIFI_IF','wlan0')
    home=c['HOME_PROFILE']; ap='qft8-hotspot'
    profile=ap if target=='ap' else home
    timeout=int(c.get('WIFI_CONNECT_TIMEOUT','45'))
    publish(message='Switching network; browser connection will disconnect')
    time.sleep(2)
    try:
        short('nmcli','--wait',str(timeout),'connection','up','id',profile,'ifname',interface,timeout=timeout+5)
        if not short('nmcli','-g','IP4.ADDRESS','device','show',interface):
            raise RuntimeError('No IPv4 address')
    except Exception:
        # Recover the previously proven network if the requested switch fails.
        fallback=home if target=='ap' else ap
        short('nmcli','--wait','45','connection','up','id',fallback,'ifname',interface,timeout=50)
        raise RuntimeError('Requested network failed; fallback profile activated')
def sync_clock(payload):
    target=validate(payload)
    before=time.time()
    time.clock_settime(time.CLOCK_REALTIME,target)
    measured=time.time()
    record={'source':payload['source'],'at':now(),'adjustment_ms':round((target-before)*1000,1),
            'rtt_ms':payload['rtt_ms'],'correction_ms':payload['correction_ms'],
            'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
            'monotonic':time.monotonic()}
    CLOCK_STATE.parent.mkdir(mode=0o755,parents=True,exist_ok=True)
    p=CLOCK_STATE.with_suffix('.tmp')
    p.write_text(json.dumps(record)); p.chmod(0o644); os.replace(p,CLOCK_STATE)
    publish(message='System clock corrected; compare again to verify')
def sync_ntp():
    # Enable the OS time service, not a forced manual step. NTP may take time to converge.
    short('timedatectl','set-ntp','true',timeout=20)
    if active('systemd-timesyncd.service'):
        short('systemctl','restart','systemd-timesyncd.service',timeout=30)
    publish(message='NTP requested; check live synchronisation status')
def apply_settings(payload):
    c=settings.validate(payload)
    if c['watchdog'] and not Path('/dev/watchdog0').exists():raise ValueError('Watchdog device not detected')
    p=Path('/etc/qft8/controller.conf')
    lines=[x for x in p.read_text().splitlines() if not x.startswith('OLED_DIM_AFTER=')]
    t=p.with_suffix('.tmp');t.write_text('\n'.join(lines+['OLED_DIM_AFTER='+str(int(c['display_timeout']))])+'\n')
    t.chmod(p.stat().st_mode&0o777);os.replace(t,p)
    wd=Path('/etc/systemd/system.conf.d/qft8-watchdog.conf');wd.parent.mkdir(parents=True,exist_ok=True)
    if c['watchdog']:wd.write_text('[Manager]\nRuntimeWatchdogSec=30s\n')
    else:wd.unlink(missing_ok=True)
    settings.save(c)
    publish(message='Settings saved; backlight and watchdog apply after reboot')


AUDIO_MESSAGES = {
    'usb_probe_unavailable': 'USB audio enumeration unavailable; inspect USB locally',
    'usb_audio_missing': 'No USB audio-class interface enumerated; check radio, cable and host',
    'alsa_probe_unavailable': 'ALSA inventory unavailable; inspect sound devices locally',
    'alsa_duplex_missing': 'USB audio enumerated but no USB ALSA card has both PCM directions',
    'pipewire_unavailable': 'Bridge user audio server or endpoint query unavailable',
    'pipewire_duplex_missing': 'No matching physical USB source and sink; check WirePlumber profile',
    'pipewire_mapping_unknown': 'USB audio endpoint mapping unavailable; inspect pactl properties',
    'audio_candidates_ambiguous': 'Multiple USB audio cards; identify the intended radio locally',
    'os_audio_visible': 'Physical USB audio pair visible; qFT8 device opening remains unverified',
    'session_check_failed': 'Cannot verify TCP session state; recovery refused',
    'clients_connected': 'Disconnect operating clients before audio recovery',
    'bridge_identity_failed': 'Bridge user unavailable or privileged; recovery refused',
    'bridge_stop_failed': 'Bridge stop failed; no audio restart attempted',
    'audio_restart_failed': 'User audio service restart failed; inspect user journal',
    'bridge_start_failed': 'qFT8 bridge start or active-state check failed; inspect bridge journal',
}


def usb_audio_interfaces(root=Path('/sys/bus/usb/devices')) -> int | None:
    """Count USB audio-class interfaces independently of ALSA driver binding."""
    try:
        classes = [
            (entry / 'bInterfaceClass').read_text().strip().lower()
            for entry in root.iterdir() if ':' in entry.name
        ]
    except OSError:
        return None
    return classes.count('01') if classes and all(re.fullmatch(r'[0-9a-f]{2}', x) for x in classes) else None


def usb_alsa_cards(sound=Path('/sys/class/sound'), dev=Path('/dev/snd')) -> dict | None:
    """Return card-index to PCM directions, using USB ancestry, not card labels."""
    try:
        cards = {}
        entries = list(sound.iterdir())
        try:
            pcm = {entry.name for entry in dev.iterdir()}
        except FileNotFoundError:
            pcm = set()
        for entry in entries:
            match = re.fullmatch(r'card(\d+)', entry.name)
            if not match:
                continue
            parents = entry.resolve(strict=True).parents
            if not any((p / 'idVendor').is_file() and (p / 'idProduct').is_file() for p in parents):
                continue
            index = int(match[1])
            cards[index] = {
                'capture': any(re.fullmatch(fr'pcmC{index}D\d+c', name) for name in pcm),
                'playback': any(re.fullmatch(fr'pcmC{index}D\d+p', name) for name in pcm),
            }
        return cards
    except OSError:
        return None


def pulse_cards(raw: str, cards: set[int], capture: bool) -> tuple[set[int], bool]:
    """Correlate physical Pulse endpoints with enumerated USB ALSA card indices."""
    rows = json.loads(raw)
    if not isinstance(rows, list):
        raise ValueError('Invalid endpoint inventory')
    matched = set()
    unmapped = False
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get('properties'), dict):
            raise ValueError('Invalid endpoint properties')
        props = row['properties']
        name = row.get('name')
        if not isinstance(name, str):
            raise ValueError('Invalid endpoint name')
        if capture and (name.endswith('.monitor') or props.get('device.class') == 'monitor'
                        or row.get('monitor_of_sink') not in (None, 'n/a', 4294967295, '4294967295')):
            continue
        indices = set()
        for key in ('alsa.card', 'api.alsa.card', 'api.alsa.pcm.card'):
            value = str(props.get(key, ''))
            if re.fullmatch(r'\d{1,6}', value):
                indices.add(int(value))
        if len(indices) == 1:
            matched.update(indices & cards)
        elif indices & cards or props.get('device.bus') == 'usb' or name.startswith(('alsa_input.usb-', 'alsa_output.usb-')):
            unmapped = True
    return matched, unmapped


def audio_snapshot(env: list[str]) -> dict:
    """Passive, counts-only evidence; no CAT, capture or playback streams opened."""
    result = dict.fromkeys((
        'usb_interfaces', 'alsa_cards', 'alsa_capture_cards', 'alsa_playback_cards',
        'alsa_duplex_cards', 'pulse_capture_cards', 'pulse_playback_cards', 'pulse_duplex_cards',
    ))
    result['usb_interfaces'] = usb_audio_interfaces()
    cards = usb_alsa_cards()
    if cards is not None:
        capture = {index for index, value in cards.items() if value['capture']}
        playback = {index for index, value in cards.items() if value['playback']}
        duplex = capture & playback
        result.update(alsa_cards=len(cards), alsa_capture_cards=len(capture),
                      alsa_playback_cards=len(playback), alsa_duplex_cards=len(duplex))
    if result['usb_interfaces'] is None:
        code = 'usb_probe_unavailable'
    elif not result['usb_interfaces']:
        code = 'usb_audio_missing'
    elif cards is None:
        code = 'alsa_probe_unavailable'
    elif not duplex:
        code = 'alsa_duplex_missing'
    else:
        try:
            short(*env, 'pactl', 'info', timeout=3)
            sources, source_unknown = pulse_cards(
                short(*env, 'pactl', '--format=json', 'list', 'sources', timeout=3), capture, True)
            sinks, sink_unknown = pulse_cards(
                short(*env, 'pactl', '--format=json', 'list', 'sinks', timeout=3), playback, False)
            pairs = sources & sinks & duplex
            result.update(pulse_capture_cards=len(sources), pulse_playback_cards=len(sinks),
                          pulse_duplex_cards=len(pairs))
            if not pairs:
                code = 'pipewire_mapping_unknown' if source_unknown or sink_unknown else 'pipewire_duplex_missing'
            elif len(cards) != 1 or source_unknown or sink_unknown:
                code = 'audio_candidates_ambiguous'
            else:
                code = 'os_audio_visible'
        except (OSError, subprocess.SubprocessError, ValueError):
            code = 'pipewire_unavailable'
    return dict(result, code=code)


def recover_audio():
    # Explicit operator action only. TCP is an additional refusal check, never TX proof.
    # The existing job owns the maintenance lock throughout this operation.
    record = {'at': now(), 'before': None, 'after': None, 'code': 'checking'}
    publish(audio_recovery=record.copy())

    def finish(code):
        record.update(code=code, at=now())
        message = AUDIO_MESSAGES[code] + '; verify receive and CAT before TX'
        publish(audio_recovery=record.copy(), message=message)
        if code != 'os_audio_visible':
            raise RuntimeError(message)

    try:
        sessions = short('ss', '-Hnt', 'state', 'established', 'sport = :13498', timeout=5)
    except (OSError, subprocess.SubprocessError):
        finish('session_check_failed')
    if sessions:
        finish('clients_connected')
    try:
        import pwd
        user = short('systemctl', 'show', '-p', 'User', '--value', 'qft8-bridge.service')
        uid = pwd.getpwnam(user).pw_uid
        if uid == 0:
            raise ValueError('Privileged bridge')
    except (OSError, subprocess.SubprocessError, KeyError, ValueError):
        finish('bridge_identity_failed')
    env = ['runuser', '-u', user, '--', 'env', f'XDG_RUNTIME_DIR=/run/user/{uid}',
           f'DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/{uid}/bus',
           f'PULSE_SERVER=unix:/run/user/{uid}/pulse/native']
    record['before'] = audio_snapshot(env)
    if record['before']['code'] in ('usb_probe_unavailable', 'usb_audio_missing',
                                     'alsa_probe_unavailable', 'alsa_duplex_missing'):
        finish(record['before']['code'])  # A user-session restart cannot fix missing hardware.
    # Recheck after passive probes to narrow the client-reconnect window.
    try:
        sessions = short('ss', '-Hnt', 'state', 'established', 'sport = :13498', timeout=5)
    except (OSError, subprocess.SubprocessError):
        finish('session_check_failed')
    if sessions:
        finish('clients_connected')
    try:
        short('systemctl', 'stop', 'qft8-bridge.service', timeout=30)
    except (OSError, subprocess.SubprocessError):
        finish('bridge_stop_failed')
    restart_failed = False
    bridge_failed = False
    try:
        try:
            short(*env, 'systemctl', '--user', 'restart', 'pipewire', 'pipewire-pulse',
                  'wireplumber', timeout=30)
        except (OSError, subprocess.SubprocessError):
            restart_failed = True
        # Bounded discovery grace period. Never reset USB or open PCM handles.
        for attempt in range(3):
            record['after'] = audio_snapshot(env)
            if record['after']['code'] not in ('pipewire_unavailable', 'pipewire_duplex_missing',
                                                'pipewire_mapping_unknown'):
                break
            if attempt < 2:
                time.sleep(1)
    finally:
        # Preserve the original explicit-recovery contract: attempt bridge start even on failure.
        try:
            short('systemctl', 'start', 'qft8-bridge.service', timeout=30)
            bridge_failed = not active('qft8-bridge.service')
        except (OSError, subprocess.SubprocessError):
            bridge_failed = True
        if bridge_failed:
            finish('bridge_start_failed')
    if restart_failed:
        finish('audio_restart_failed')
    finish(record['after']['code'])

INSTALL_BACKUP=Path('/etc/qft8/install-settings.previous.json')
CONTROLLER=Path('/etc/qft8/controller.conf')
BRIDGE=Path('/etc/qft8/bridge.env')
CONTROLLER_KEYS={'HOME_PROFILE','AP_IP','WIFI_CONNECT_TIMEOUT','RADIO_MATCH','TFT_ROTATION','TFT_Y_OFFSET','DEVICE_EVENTS','BUTTON_EDGE_EVENTS','AUTO_RADIO_RECOVERY'}
BRIDGE_KEYS={'BRIDGE_NAME','TX_VOLUME','BRIDGE_PASSWORD'}
SECRET_KEYS={'BRIDGE_PASSWORD','AP_PASSWORD'}

def bridge_values():
    # Parse the installer's quoted EnvironmentFile syntax without executing it.
    import shlex
    result={}
    for line in BRIDGE.read_text().splitlines():
        key,sep,value=line.partition('=')
        if sep and key in BRIDGE_KEYS-SECRET_KEYS:
            parts=shlex.split(value)
            if len(parts)!=1:raise ValueError('Invalid bridge configuration')
            result[key]=int(parts[0]) if key=='TX_VOLUME' else parts[0]
    return result

def read_install_settings():
    import socket
    values=settings.installation_values()
    values.update(bridge_values())
    values['PI_HOSTNAME']=socket.gethostname()
    values['AP_SSID']=short('nmcli','--escape','no','-g','802-11-wireless.ssid','connection','show','id','qft8-hotspot')
    # Only names, no secrets or other NetworkManager configuration.
    values['HOME_PROFILE']=cfg().get('HOME_PROFILE','')
    profiles=[]
    for line in short('nmcli','--escape','no','-t','-f','NAME,TYPE','connection','show').splitlines():
        name,sep,kind=line.rpartition(':')
        if sep and kind in ('wifi','802-11-wireless') and name not in ('qft8-hotspot','qft8-maintenance'):
            if short('nmcli','-g','802-11-wireless.mode','connection','show','id',name) in ('','--','infrastructure'):
                profiles.append(name)
    return {'ok':True,'values':values,'profiles':sorted(set(profiles)),'restore_available':INSTALL_BACKUP.is_file(),'commissioning':read_commissioning(),'commissioning_context':commissioning_context()}

def atomic_text(path,text,mode):
    import tempfile
    fd,name=tempfile.mkstemp(prefix='.'+path.name+'.',dir=path.parent)
    try:
        with os.fdopen(fd,'w') as output:
            os.fchmod(output.fileno(),mode)
            output.write(text);output.flush();os.fsync(output.fileno())
        os.replace(name,path)
    finally:
        if os.path.exists(name):os.unlink(name)

def change_install(values,previous):
    import ipaddress
    # Defer activation: do not change the active WLAN or restart the bridge here.
    if 'HOME_PROFILE' in values:
        if values['HOME_PROFILE'] not in previous['profiles']:raise ValueError('Select an existing infrastructure Wi-Fi profile')
    if 'AP_IP' in values:
        net=ipaddress.IPv4Network(values['AP_IP']+'/24',strict=False)
        iface=cfg().get('WIFI_IF','wlan0')
        if short('nmcli','--escape','no','-g','GENERAL.CONNECTION','device','show',iface)!='qft8-hotspot':
            for line in short('nmcli','-g','IP4.ADDRESS','device','show',iface).splitlines():
                try: other=ipaddress.IPv4Interface(line).network
                except ValueError:continue
                if net.overlaps(other):raise ValueError('Hotspot overlaps the current home subnet')
    changed={k:v for k,v in values.items() if previous['values'].get(k)!=v}
    if not changed:return False
    old_controller=CONTROLLER.read_text();old_bridge=BRIDGE.read_text()
    # Snapshot only non-secret settings in the rollback file; bridge secret is never exported.
    snapshot={k:previous['values'][k] for k in changed if k in previous['values'] and k not in SECRET_KEYS}
    ap=[]
    if 'AP_SSID' in changed:ap+=['802-11-wireless.ssid',changed['AP_SSID']]
    if 'AP_IP' in changed:ap+=['ipv4.addresses',changed['AP_IP']+'/24']
    # Password change is last; avoid logging command arguments on failure.
    ap_password=changed.get('AP_PASSWORD')
    try:
        if ap:short('nmcli','connection','modify','id','qft8-hotspot',*ap)
        if 'PI_HOSTNAME' in changed:short('hostnamectl','set-hostname',changed['PI_HOSTNAME'])
        updates={k:v for k,v in changed.items() if k in CONTROLLER_KEYS}
        if updates:
            lines=[x for x in old_controller.splitlines() if x.split('=',1)[0] not in updates]
            atomic_text(CONTROLLER,'\n'.join(lines+[f'{k}={v}' for k,v in updates.items()])+'\n',0o644)
        updates={k:v for k,v in changed.items() if k in BRIDGE_KEYS}
        if updates:
            lines=[x for x in old_bridge.splitlines() if x.split('=',1)[0] not in updates]
            for key,value in updates.items():
                escaped=str(value).replace('\\','\\\\').replace('"','\\"')
                lines.append(f'{key}="{escaped}"')
            atomic_text(BRIDGE,'\n'.join(lines)+'\n',0o600)
        if ap_password:
            short('nmcli','connection','modify','id','qft8-hotspot','802-11-wireless-security.psk',ap_password)
        if snapshot:atomic_text(INSTALL_BACKUP,json.dumps(snapshot),0o600)
    except Exception:
        # Attempt every independent rollback even when one component is unavailable.
        operations=[lambda:atomic_text(CONTROLLER,old_controller,0o644),
                    lambda:atomic_text(BRIDGE,old_bridge,0o600)]
        if ap:
            operations.append(lambda:short('nmcli','connection','modify','id','qft8-hotspot','802-11-wireless.ssid',previous['values']['AP_SSID'],'ipv4.addresses',previous['values']['AP_IP']+'/24'))
        if 'PI_HOSTNAME' in changed:
            operations.append(lambda:short('hostnamectl','set-hostname',previous['values']['PI_HOSTNAME']))
        for operation in operations:
            try:operation()
            except Exception:pass
        raise RuntimeError('Configuration change failed; inspect settings locally before retrying') from None
    return True

def apply_install_settings(payload):
    values=settings.validate_install(payload)
    changed=change_install(values,read_install_settings())
    publish(message='Settings saved. Restart bridge or reboot while idle to apply; hotspot changes take effect on next activation. Password changes are not included in configuration restore.' if changed else 'No settings changed')

def restore_install_settings():
    if not INSTALL_BACKUP.is_file():raise ValueError('No previous configuration')
    values=settings.validate_install(json.loads(INSTALL_BACKUP.read_text()))
    change_install(values,read_install_settings())
    publish(message='Previous configuration restored; reboot while idle to apply')

COMMISSION=Path('/var/lib/qft8/commissioning.json')
def read_commissioning():
    try:
        record=json.loads(COMMISSION.read_text())
        settings.validate_commission(record['checks'])
        return {k:record.get(k) for k in ('checks','at','appliance','radio','upstream')}
    except (OSError,ValueError,KeyError,TypeError):return {}

def commissioning_context():
    """Identify software and configured radio label, not physical radio identity."""
    try:upstream=Path('/opt/qft8/VERSION').read_text().strip()
    except OSError:upstream=None
    return {'appliance':appliance.current(),'radio':settings.load()['radio'],'upstream':upstream}

def save_commissioning(payload):
    checks=settings.validate_commission(payload)
    record={'checks':checks,'at':now(),**commissioning_context()}
    COMMISSION.parent.mkdir(mode=0o755,parents=True,exist_ok=True)
    atomic_text(COMMISSION,json.dumps(record),0o644)
    publish(message='Operator commissioning record saved; not an automated safety certification')

def create_wifi(payload):
    value=settings.validate_wifi(payload)
    name='qft8-home-'+uuid.uuid4().hex[:12]
    interface=cfg().get('WIFI_IF','wlan0')
    # Create only: do not disconnect the existing WLAN or enable autoconnect.
    try:
        short('nmcli','connection','add','type','wifi','ifname',interface,'con-name',name,'ssid',value['ssid'],'connection.autoconnect','no','wifi-sec.key-mgmt','wpa-psk','wifi-sec.psk',value['password'])
    except Exception:
        try:short('nmcli','connection','delete','id',name)
        except Exception:pass
        raise RuntimeError('Wi-Fi profile creation failed') from None
    publish(message='Saved Wi-Fi profile '+name+'; reload Settings to select it. Not yet connection-tested.')

def job(action,payload=None):
    try:
        if action in ('scan','scan-qft8','update-os','update-all','update-qft8'):
            home_required()
        if action in ('scan','scan-qft8','update-os','update-all','ap','home','reboot','poweroff','restart-bridge','restart-controller','scan-wifi','sync-clock','sync-ntp','save-settings','reset-settings','scan-appliance','save-install-settings','recover-audio','restore-install-settings','create-wifi-profile','save-commissioning'):
            # Same lock used by automatic updater; refuse conflicting actions.
            with LOCK.open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                if action=='scan':
                    apt_scan(); release_scan()
                    appliance_scan()
                elif action=='scan-qft8': release_scan()
                elif action in ('update-os','update-all'):
                    apt_scan(); apt_install()
                elif action in ('ap','home'): switch(action)
                elif action=='sync-clock': sync_clock(payload)
                elif action=='sync-ntp': sync_ntp()
                elif action=='save-settings': apply_settings(payload)
                elif action=='reset-settings': apply_settings(settings.DEFAULTS)
                elif action=='save-install-settings': apply_install_settings(payload)
                elif action=='recover-audio': recover_audio()
                elif action=='restore-install-settings': restore_install_settings()
                elif action=='create-wifi-profile': create_wifi(payload)
                elif action=='save-commissioning': save_commissioning(payload)
                elif action=='scan-appliance':
                    try:home_required()
                    except Exception as exc:
                        publish(appliance_check='error',appliance_available=False,appliance_latest=None,appliance_check_message=redact(str(exc)),appliance_checked_at=now());raise
                    appliance_scan();publish(message=state['appliance_check_message'])
                elif action=='scan-wifi':
                    scan_wifi()
                elif action in ('restart-bridge','restart-controller'):
                    unit={'restart-bridge':'qft8-bridge.service','restart-controller':'qft8-controller.service'}[action]
                    short('systemctl','restart',unit,timeout=30)
                    if not active(unit):raise RuntimeError('Service failed to become active')
                    publish(message='Service restarted; verify radio and network operation')
                elif action in ('reboot','poweroff'):
                    publish(phase='succeeded',message='Reboot requested' if action=='reboot' else 'Orderly poweroff requested',finished_at=now())
                    time.sleep(2)
                    short('systemctl','--no-block',action)
                    return
        if action in ('update-qft8','update-all'):
            qft8_install()
            if action=='update-all':
                rel=appliance_scan()
                if rel and appliance.version(rel['version'])>appliance.version(appliance.current()):
                    short('systemctl','--no-block','start','qft8-appliance-update.service')
        if action in ('update-appliance','rollback-appliance'):
            if action=='update-appliance':home_required()
            short('systemctl','--no-block','start','qft8-appliance-'+('update' if action=='update-appliance' else 'rollback')+'.service')
            publish(message='Independent appliance service requested; see appliance job status')
        publish(phase='succeeded',message=state['message'] if action in ('sync-clock','sync-ntp','save-settings','reset-settings','update-appliance','rollback-appliance','scan-appliance','restart-bridge','restart-controller','scan-wifi','save-install-settings','recover-audio','restore-install-settings','create-wifi-profile','save-commissioning') else 'Completed',finished_at=now())
    except Exception as exc:
        # Command exceptions may contain argv, including Wi-Fi credentials.
        sensitive=action in ('save-install-settings','restore-install-settings','create-wifi-profile')
        message='Configuration operation failed; inspect local settings and retry' if sensitive else redact(str(exc))
        publish(phase='failed',message=message,finished_at=now())
    finally:
        MUTEX.release()
class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        self.request.settimeout(4)
        try:
            raw=self.rfile.readline(4097)
            if len(raw)>4096: return
            req=json.loads(raw)
            action=req.get('action')
            if not isinstance(action,str):
                self.reply({'ok':False,'error':'Invalid request'}); return
            if action not in ACTIONS:
                self.reply({'ok':False,'error':'Unknown action'}); return
            if action=='read-install-settings':
                try:self.reply(read_install_settings())
                except (OSError,ValueError,subprocess.SubprocessError):self.reply({'ok':False,'error':'Installed settings unavailable'})
                return
            payload=req.get('timing') if action=='sync-clock' else req.get('settings') if action in ('save-settings','save-install-settings','create-wifi-profile','save-commissioning') else None
            if action in ('create-wifi-profile','save-commissioning'):
                try: (settings.validate_wifi if action=='create-wifi-profile' else settings.validate_commission)(payload)
                except ValueError as exc:
                    self.reply({'ok':False,'error':str(exc)});return
            if action=='save-install-settings':
                try:settings.validate_install(payload)
                except ValueError as exc:
                    self.reply({'ok':False,'error':str(exc)});return
            if action=='save-settings':
                try:settings.validate(payload)
                except ValueError as exc:
                    self.reply({'ok':False,'error':str(exc)});return
            if action=='sync-clock':
                try: validate(payload)
                except ValueError as exc:
                    self.reply({'ok':False,'error':str(exc)}); return
            if appliance.JOURNAL.exists() or maintenance_active('qft8-appliance-update.service') or maintenance_active('qft8-appliance-rollback.service'):
                self.reply({'ok':False,'error':'Appliance maintenance is running'});return
            if not MUTEX.acquire(blocking=False):
                self.reply({'ok':False,'error':'Another maintenance job is running'}); return
            try:
                if maintenance_active('qft8-update.service'):
                    MUTEX.release()
                    self.reply({'ok':False,'error':'The qFT8 updater is running; retry when idle'}); return
                with LOCK.open('a') as admission:
                    fcntl.flock(admission,fcntl.LOCK_EX|fcntl.LOCK_NB)
                    publish(phase='running',action=action,job_id=uuid.uuid4().hex,started_at=now(),finished_at=None,message='Starting',log=[])
                threading.Thread(target=job,args=(action,payload),daemon=True).start()
            except Exception:
                MUTEX.release(); raise
            self.reply({'ok':True,'job_id':state['job_id']})
        except (ValueError,AttributeError,OSError,subprocess.SubprocessError):
            self.reply({'ok':False,'error':'Request could not be processed'})
    def reply(self,value):
        try: self.wfile.write(json.dumps(value).encode()+b'\n')
        except OSError: pass
def stations():
    while True:
        try:
            c=cfg(); iface=c.get('WIFI_IF','wlan0')
            mode=short('nmcli','-g','GENERAL.CONNECTION','device','show',iface)
            count=None
            if mode=='qft8-hotspot':
                output=short('iw','dev',iface,'station','dump')
                count=len(re.findall(r'^Station\s',output,re.M))
            p=RUNTIME/'stations.tmp'
            p.write_text(json.dumps({'count':count,'time':time.monotonic()}))
            p.chmod(0o644); os.replace(p,RUNTIME/'stations.json')
        except Exception: pass
        time.sleep(15)
def restrict_broker_path(path, group, mode):
    """Grant only the dedicated web-service group access, never other users."""
    if mode not in (0o750, 0o660):
        raise ValueError('Invalid broker mode')
    os.chown(path, 0, group)
    os.chmod(path, mode)
    actual = path.stat()
    if actual.st_uid != 0 or actual.st_gid != group or actual.st_mode & 0o777 != mode:
        raise PermissionError('Broker ownership or permissions not established')


def main():
    previous={}
    try: previous=json.loads(STATE.read_text())
    except (OSError,ValueError): pass
    if isinstance(previous,dict):
        state.update(previous)
        if state.get('phase')=='running':
            state.update(phase='interrupted',message='Maintenance service restarted; inspect APT and qFT8 state before retrying')
    publish()
    group=grp.getgrnam('qft8-web').gr_gid
    restrict_broker_path(RUNTIME, group, 0o750)
    sock=RUNTIME/'broker.sock'
    sock.unlink(missing_ok=True)
    # Bind initially with owner-only permissions, then grant the dedicated group.
    previous_umask = os.umask(0o177)
    try:
        server = socketserver.UnixStreamServer(str(sock), Handler)
    finally:
        os.umask(previous_umask)
    with server:
        restrict_broker_path(sock, group, 0o660)
        threading.Thread(target=stations,daemon=True).start()
        server.serve_forever()
if __name__=='__main__': main()
