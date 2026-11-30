"""Exercise credential redaction and corrupted commissioning state without OS changes."""
import json
import tempfile
from pathlib import Path
from unittest.mock import patch
import admin

assert 'second-word' not in admin.redact('password: first second-word')
assert 'second-word' not in admin.redact("psk 'first second-word'")
with tempfile.TemporaryDirectory() as directory:
    path=Path(directory)/'commissioning.json'
    with patch.object(admin,'COMMISSION',path):
        assert admin.read_commissioning()=={}
        path.write_text('{broken')
        assert admin.read_commissioning()=={}
        path.write_text(json.dumps({'checks':dict.fromkeys(admin.settings.COMMISSION_STEPS,False),'password':'not-for-export'}))
        assert 'password' not in admin.read_commissioning()

with patch.object(admin.appliance,'current',return_value='0.96.0-rc.4'), patch.object(admin.settings,'load',return_value={'radio':'QMX'}):
    context=admin.commissioning_context()
    assert context['appliance']=='0.96.0-rc.4' and context['radio']=='QMX'
