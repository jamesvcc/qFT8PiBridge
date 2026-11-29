#!/usr/bin/env python3
"""Read-only preflight for Raspberry Pi OS installation; no configuration secrets."""
import argparse
import json
import shutil
import socket
import subprocess
from pathlib import Path

def command(*args):
    try:
        p=subprocess.run(args,capture_output=True,text=True,timeout=8)
        return p.stdout.strip() if p.returncode==0 else ''
    except (OSError,subprocess.SubprocessError):
        return ''

def checks(interface='wlan0'):
    os_release=Path('/etc/os-release').read_text()
    free=shutil.disk_usage('/').free
    results=[
      ('ARM64',command('dpkg','--print-architecture')=='arm64','64-bit ARM Raspberry Pi OS required'),
      ('Trixie', 'VERSION_CODENAME=trixie' in os_release.splitlines(),'Raspberry Pi OS Trixie required'),
      ('Pi firmware',Path('/boot/firmware/config.txt').is_file() and Path('/proc/device-tree/model').is_file(),'Raspberry Pi firmware configuration required'),
      ('Free storage',free>=1024**3,f'{free//1024**2} MiB available; minimum 1024 MiB'),
      ('NetworkManager',bool(shutil.which('nmcli')),'nmcli required'),
      ('Wireless interface',Path('/sys/class/net',interface).exists(),interface),
      ('Local IPv4',bool(command('nmcli','-g','IP4.ADDRESS','device','show',interface)),'A working local WLAN is required'),
      ('No existing installation',not Path('/usr/local/lib/qft8/status.py').exists() and not Path('/usr/local/lib/qft8').is_symlink(),'Use updater for existing appliance'),
    ]
    try:
        with socket.create_connection(('api.github.com',443),timeout=5):
            reachable=True
    except OSError:
        reachable=False
    results.append(('GitHub HTTPS reachability',reachable,'TCP connectivity only; not release or TLS validation'))
    return results

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--interface',default='wlan0')
    p.add_argument('--json',action='store_true')
    args=p.parse_args()
    rows=checks(args.interface)
    if args.json: print(json.dumps([dict(check=n,ok=ok,detail=d) for n,ok,d in rows],indent=2))
    else:
        for n,ok,d in rows:print(f'{"PASS" if ok else "FAIL":4}  {n}: {d}')
        print('Read-only check; no installation changes applied.')
    raise SystemExit(0 if all(ok for _,ok,_ in rows) else 1)
