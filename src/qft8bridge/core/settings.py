# Authoritative non-secret schema shared by browser and broker.
"""Single authority for non-secret configuration and UI metadata."""
from pathlib import Path
from typing import Any
import json
import math
import os

PATH = Path('/etc/qft8/appliance.json')
RADIOS = ['Auto', 'QMX', 'QMX+', 'QDX', 'IC-7300 Mk II', 'G90 / DE-19', 'PebbleHF', 'Other']
SCHEMA = {
    'name': {'default': 'qFT8', 'label': 'Display name', 'kind': 'text'},
    'radio': {'default': 'Auto', 'label': 'Preferred radio (manual label)', 'kind': 'select', 'options': RADIOS},
    'battery_mah': {'default': 1000, 'label': 'Nominal battery capacity (mAh)', 'kind': 'number', 'min': 100, 'max': 20000, 'step': 1},
    'warning_v': {'default': 3.4, 'label': 'Warning voltage (V)', 'kind': 'number', 'min': 3.3, 'max': 3.8, 'step': 0.01},
    'shutdown_v': {'default': 3.25, 'label': 'Shutdown voltage (V)', 'kind': 'number', 'min': 3.0, 'max': 3.5, 'step': 0.01},
    'shutdown_seconds': {'default': 90, 'label': 'Sustained low-voltage period (seconds)', 'kind': 'number', 'min': 60, 'max': 600, 'step': 1},
    'auto_shutdown': {'default': False, 'label': 'Enable automatic low battery shutdown', 'kind': 'checkbox'},
    'watchdog': {'default': False, 'label': 'Enable hardware watchdog after reboot', 'kind': 'checkbox'},
    'display_timeout': {'default': 0, 'label': 'Backlight timeout (seconds; 0 = always on)', 'kind': 'number', 'min': 0, 'max': 99999, 'step': 1},
    'auto_update': {'default': False, 'label': 'Check and install qFT8 updates on home Wi-Fi', 'kind': 'checkbox'},
}
DEFAULTS = {key: field['default'] for key, field in SCHEMA.items()}


def validate(value: dict[str, Any]) -> dict[str, Any]:
    """Validate complete or partial user settings against one shared schema."""
    if not isinstance(value, dict) or set(value) - set(DEFAULTS):
        raise ValueError('Unknown setting')
    settings = dict(DEFAULTS, **value)
    for key, field in SCHEMA.items():
        setting = settings[key]
        if field['kind'] == 'checkbox' and type(setting) is not bool:
            raise ValueError('Invalid ' + key)
        if field['kind'] == 'number':
            if (type(setting) not in (int, float) or not field['min'] <= setting <= field['max']
                    or not math.isfinite(setting)):
                raise ValueError('Invalid ' + key)
            if field['step'] == 1 and int(setting) != setting:
                raise ValueError('Integer required: ' + key)
        if field['kind'] == 'select' and setting not in field['options']:
            raise ValueError('Unknown ' + key)
    if settings['shutdown_v'] >= settings['warning_v']:
        raise ValueError('Shutdown voltage must be below warning')
    name = settings['name']
    if not isinstance(name, str) or not 1 <= len(name) <= 40 or any(ord(c) < 32 for c in name):
        raise ValueError('Invalid name')
    return settings


def load() -> dict[str, Any]:
    try:
        return validate(json.loads(PATH.read_text()))
    except (OSError, ValueError):
        return dict(DEFAULTS)


def save(value: dict[str, Any]) -> None:
    settings = validate(value)
    temporary = PATH.with_suffix('.tmp')
    temporary.write_text(json.dumps(settings, indent=2) + '\n')
    temporary.chmod(0o644)
    os.replace(temporary, PATH)

# Existing installation settings: deliberately separate from portable presets.
COMMISSION_STEPS = ('usb_audio','client_stable','receive','cat','utc','radio_reconnect','reboot','cold_start','tx_swr')
def validate_commission(value):
    if not isinstance(value,dict) or set(value)!=set(COMMISSION_STEPS) or any(type(v) is not bool for v in value.values()):
        raise ValueError('Invalid commissioning record')
    return value

def validate_wifi(value):
    if not isinstance(value,dict) or set(value)!={'ssid','password'}:
        raise ValueError('Invalid Wi-Fi request')
    ssid,password=value['ssid'],value['password']
    if not isinstance(ssid,str) or any(ord(c)<32 or ord(c)==127 or 0xD800<=ord(c)<=0xDFFF for c in ssid) or not 1<=len(ssid.encode())<=32:
        raise ValueError('Invalid SSID')
    if not isinstance(password,str) or not 8<=len(password)<=63 or not password.isascii() or any(ord(c)<32 or ord(c)==127 for c in password):
        raise ValueError('WPA personal password must be 8–63 printable ASCII characters')
    return value

INSTALL_SCHEMA = {
    'BRIDGE_PASSWORD': {'label':'New bridge password (blank keeps existing)','kind':'password','default':''},
    'AP_PASSWORD': {'label':'New hotspot password (blank keeps existing)','kind':'password','default':''},
    'PI_HOSTNAME': {'label':'Pi hostname (applies immediately)','kind':'text','default':''},
    'HOME_PROFILE': {'label':'Existing home Wi-Fi profile (next boot)','kind':'text','default':''},
    'AP_SSID': {'label':'Portable hotspot name (next activation)','kind':'text','default':''},
    'AP_IP': {'label':'Hotspot private IPv4 address (next activation)','kind':'text','default':''},
    'BRIDGE_NAME': {'label':'Bridge name (next restart)','kind':'text','default':''},
    'TX_VOLUME': {'label':'Transmit audio level, not RF watts (next restart)','kind':'number','min':0,'max':100,'step':1,'default':100},
    'AUTO_RADIO_RECOVERY': {'label':'Automatic bridge restart on USB return (experimental; next reboot)','kind':'select','options':['0','1'],'default':'0'},
    'DEVICE_EVENTS': {'label':'Experimental USB notifications (next reboot)','kind':'select','options':['0','1'],'default':'0'},
    'BUTTON_EDGE_EVENTS': {'label':'Experimental GPIO edge events (next reboot)','kind':'select','options':['0','1'],'default':'0'},
    'WIFI_CONNECT_TIMEOUT': {'label':'Home Wi-Fi timeout (seconds)','kind':'number','min':5,'max':60,'step':1,'default':45},
    'RADIO_MATCH': {'label':'Serial device name filter (blank = any)','kind':'text','default':''},
    'TFT_ROTATION': {'label':'TFT rotation (degrees)','kind':'select','options':['0','90','180','270'],'default':'180'},
    'TFT_Y_OFFSET': {'label':'TFT RAM Y offset','kind':'select','options':['0','80'],'default':'80'},
}
def validate_install(value):
    if not isinstance(value,dict) or not value or set(value)-set(INSTALL_SCHEMA):
        raise ValueError('Unknown installation setting')
    result={}
    for key,v in value.items():
        field=INSTALL_SCHEMA[key]
        if field['kind']=='number':
            if type(v) is not int or not field['min']<=v<=field['max']:
                raise ValueError('Invalid '+key)
        elif field['kind']=='select':
            if v not in field['options']:raise ValueError('Invalid '+key)
        elif not isinstance(v,str) or len(v)>160 or any(ord(c)<32 or ord(c)==127 or 0xD800<=ord(c)<=0xDFFF for c in v):
            raise ValueError('Invalid '+key)
        if key in ('BRIDGE_PASSWORD','AP_PASSWORD'):
            if not v:continue
            if key=='BRIDGE_PASSWORD' and not 7<=len(v)<=128:raise ValueError('Bridge password must be 7–128 characters')
            if key=='AP_PASSWORD' and (not 8<=len(v)<=63 or not v.isascii()):raise ValueError('Hotspot password must be 8–63 ASCII characters')
        if key=='PI_HOSTNAME':
            import re
            if not re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?',v):raise ValueError('Invalid hostname')
        if key in ('HOME_PROFILE','AP_SSID','BRIDGE_NAME') and not v.strip():raise ValueError('Empty '+key)
        if key=='AP_SSID' and len(v.encode())>32:raise ValueError('SSID exceeds 32 bytes')
        if key=='HOME_PROFILE' and v in ('qft8-hotspot','qft8-maintenance'):raise ValueError('Select an infrastructure profile')
        if key=='AP_IP':
            import ipaddress
            try:
                ip=ipaddress.IPv4Address(v)
                if not any(ip in ipaddress.IPv4Network(n) for n in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')) or int(ip)&255 in (0,255):raise ValueError()
            except ValueError:raise ValueError('Invalid private hotspot IPv4 address')
        result[key]=v
    return result

def installation_values(path=Path('/etc/qft8/controller.conf')):
    values={k:v['default'] for k,v in INSTALL_SCHEMA.items()}
    try:
        for line in path.read_text().splitlines():
            key,sep,val=line.partition('=')
            if sep and key in INSTALL_SCHEMA and INSTALL_SCHEMA[key]['kind']!='password':
                try:
                    candidate=int(val) if INSTALL_SCHEMA[key]['kind']=='number' else val
                    values.update(validate_install({key:candidate}))
                except ValueError:pass
    except OSError:pass
    return values
