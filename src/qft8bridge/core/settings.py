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
INSTALL_SCHEMA = {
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
        elif not isinstance(v,str) or len(v)>160 or any(ord(c)<32 or ord(c)==127 for c in v):
            raise ValueError('Invalid '+key)
        result[key]=v
    return result

def installation_values(path=Path('/etc/qft8/controller.conf')):
    values={k:v['default'] for k,v in INSTALL_SCHEMA.items()}
    try:
        for line in path.read_text().splitlines():
            key,sep,val=line.partition('=')
            if sep and key in INSTALL_SCHEMA:
                try:
                    candidate=int(val) if INSTALL_SCHEMA[key]['kind']=='number' else val
                    values.update(validate_install({key:candidate}))
                except ValueError:pass
    except OSError:pass
    return values
