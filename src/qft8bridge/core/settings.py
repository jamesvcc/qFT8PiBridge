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
