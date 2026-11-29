"""Wizard validation and private configuration serialization without hardware."""
import importlib.util
from pathlib import Path
import os
import subprocess
import tempfile

path=Path(__file__).resolve().parents[1]/'scripts/configure.py'
spec=importlib.util.spec_from_file_location('wizard',path)
wizard=importlib.util.module_from_spec(spec)
spec.loader.exec_module(wizard)
assert wizard.hostname('qFT8-1') and not wizard.hostname('qFT8.local')
assert not wizard.hostname('-bad') and not wizard.hostname('x'*64)
assert wizard.ap_address('192.168.50.1') and not wizard.ap_address('8.8.8.8')
assert not wizard.ap_address('192.168.50.0') and not wizard.ap_address('192.168.50.255')
with tempfile.TemporaryDirectory() as directory:
    p=Path(directory)/'config.sh'
    value="spaces ' quote $HOME ;"
    wizard.write_config(p,{'AP_SSID':value,'HOME_PROFILE':'existing profile'})
    assert p.stat().st_mode&0o777==0o600
    out=subprocess.check_output(['bash','-c','source "$1"; printf "%s" "$AP_SSID"','bash',str(p)],text=True)
    assert out==value
    try:wizard.write_config(p,{'AP_SSID':'new'})
    except FileExistsError:pass
    else:raise AssertionError('Existing configuration overwritten')
print('PASS: installer wizard validation, quoting and exclusive private file creation')
