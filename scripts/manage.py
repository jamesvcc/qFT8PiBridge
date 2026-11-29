#!/usr/bin/env python3
"""Local root-only configuration backup, restore and retirement.

Backups contain secrets. Never share them or put them in the repository.
NetworkManager profiles and OS configuration are deliberately not overwritten.
"""
import argparse
import fcntl
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile

CONFIG=Path('/etc/qft8')
LOCK=Path('/run/lock/qft8-maintenance.lock')
FILES={'controller.conf','bridge.env','appliance.json'}
SERVICES=('qft8-bridge','qft8-controller','qft8-status','qft8-admin','qft8-health',
          'qft8-update','qft8-network','qft8-oled-boot','qft8-appliance-update',
          'qft8-appliance-rollback','qft8-recovery')
LIMIT=1024*1024

def backup(destination):
    with os.fdopen(os.open(destination,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),'wb') as output:
        with tarfile.open(fileobj=output,mode='w:gz') as archive:
            for name in sorted(FILES):
                path=CONFIG/name
                if path.is_file() and not path.is_symlink():
                    archive.add(path,arcname=name,recursive=False)
    print('Private appliance backup created. Contains credentials; store securely.')
    print('Saved NetworkManager profiles, hostname, OS and telemetry are not included.')

def read_backup(source):
    result={}
    with tarfile.open(source,'r:gz') as archive:
        for item in archive:
            if item.name not in FILES or item.name in result or not item.isreg() or not 0<item.size<=LIMIT:
                raise ValueError('Unexpected or unsafe backup entry')
            with archive.extractfile(item) as stream:
                data=stream.read(LIMIT+1)
            if len(data)!=item.size:raise ValueError('Truncated backup')
            result[item.name]=data
    if not {'controller.conf','bridge.env'}<=set(result):
        raise ValueError('Incomplete appliance backup')
    if 'appliance.json' in result:
        settings=json.loads(result['appliance.json'])
        if not isinstance(settings,dict):raise ValueError('Invalid settings file')
        # Use installed authoritative schema; no execution of configuration.
        import sys
        sys.path.insert(0,'/usr/local/lib/qft8/console')
        from settings import validate
        validate(settings)
    return result

def restore(source,apply):
    data=read_backup(source)
    print('Restore plan: '+', '.join(sorted(data)))
    print('Same appliance only. Confirm existing home/hotspot NetworkManager profiles are compatible.')
    if not apply:return
    # A new local backup is required before modifying configuration.
    backup_path=Path(tempfile.mkdtemp(prefix='qft8-config-',dir='/var/backups'))/'before-restore.tar.gz'
    backup(backup_path)
    print('Prior configuration saved at '+str(backup_path))
    for name,content in data.items():
        with tempfile.NamedTemporaryFile(dir=CONFIG,delete=False) as output:
            path=Path(output.name);output.write(content);output.flush();os.fsync(output.fileno())
        path.chmod(0o600 if name=='bridge.env' else 0o644)
        os.replace(path,CONFIG/name)
    print('Configuration restored. Reboot while idle to apply; verify the radio and WLAN.')
    print('Watchdog systemd settings and NetworkManager profiles are not restored by this command.')

def retire(apply):
    print('Retirement plan: stop and disable qFT8 services; retain software, credentials, OS, network profiles and hardware settings.')
    if not apply:return
    for unit in SERVICES:
        subprocess.run(['systemctl','disable','--now',unit+'.service'],check=False,timeout=60)
    print('Service retirement requested. Inspect systemctl status; no OS packages or files deleted.')
    print('Remove retained files and hardware overlays only after reviewing the original installation changes.')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='action',required=True)
    b=sub.add_parser('backup');b.add_argument('path',type=Path)
    r=sub.add_parser('restore');r.add_argument('path',type=Path);r.add_argument('--apply',action='store_true')
    x=sub.add_parser('retire');x.add_argument('--apply',action='store_true')
    args=p.parse_args()
    if os.geteuid()!=0:raise SystemExit('Run locally with sudo; never through the web portal')
    with LOCK.open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if Path('/var/lib/qft8/activation.json').exists():
            raise SystemExit('Recover the pending activation first')
        if args.action=='backup':backup(args.path)
        elif args.action=='restore':restore(args.path,args.apply)
        else:retire(args.apply)
if __name__=='__main__':main()
