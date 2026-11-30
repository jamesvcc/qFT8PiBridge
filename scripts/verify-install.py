#!/usr/bin/env python3
"""Read-only operational acceptance check, not radio qualification."""
import json
import shutil
import subprocess
import time
import urllib.request
from pathlib import Path

def check():
    units=['qft8-controller','qft8-bridge','qft8-status','qft8-health','qft8-admin']
    services={u:subprocess.run(['systemctl','is-active','--quiet',u+'.service'],timeout=5).returncode==0 for u in units}
    try:
        with urllib.request.urlopen('http://127.0.0.1:8080/api/status',timeout=3) as response:
            status=json.load(response)
        fresh=0<=status.get('age_seconds',999)<15 and status.get('appliance_version')==Path('/usr/local/lib/qft8/APPLIANCE_VERSION').read_text().strip()
        with urllib.request.urlopen('http://127.0.0.1:8080/manual/',timeout=3) as response:
            manual=response.status==200 and b'OFFLINE USER MANUAL' in response.read()
    except (OSError,ValueError):
        fresh=manual=False
    return {**services,'fresh telemetry':fresh,'offline manual':manual,'audio utilities':all(shutil.which(x) for x in ('pactl','parec','pacat'))}
if __name__=='__main__':
    deadline=time.monotonic()+60
    while True:
        result=check()
        if all(result.values()) or time.monotonic()>=deadline:break
        time.sleep(3)
    for name,ok in result.items(): print(('PASS' if ok else 'FAIL')+'  '+name)
    print('Physical USB audio, sustained client session, CAT, TX, UTC accuracy and hardware protection still require commissioning.')
    raise SystemExit(0 if all(result.values()) else 1)
