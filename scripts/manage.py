#!/usr/bin/env python3
"""Local root-only configuration backup, restore and retirement.

Backups contain secrets. Never share them or put them in the repository.
NetworkManager profiles and OS configuration are deliberately not overwritten.
"""
import argparse
import re
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sqlite3
import tarfile
import tempfile

CONFIG=Path('/etc/qft8')
LOCK=Path('/run/lock/qft8-maintenance.lock')
FILES={'controller.conf','bridge.env','appliance.json'}
SERVICES=('qft8-controller','qft8-bridge','qft8-status','qft8-admin','qft8-health',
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
        result=subprocess.run(['systemctl','disable','--now',unit+'.service'],check=False,timeout=60)
        if result.returncode: print('Inspect failed retirement of '+unit)
    print('Service retirement requested. Inspect systemctl status; no OS packages or files deleted.')
    print('Remove retained files and hardware overlays only after reviewing the original installation changes.')

def clear_history(apply):
    path=Path('/var/lib/qft8/health.sqlite3')
    print('Plan: delete recorded telemetry samples; future sampling continues. This is not secure erasure.')
    if apply and path.is_file():
        with sqlite3.connect(path,timeout=10) as database:
            database.execute('delete from samples')
        print('Recorded samples cleared; new telemetry can still be collected.')


def network_info():
    """Show non-secret saved infrastructure profiles without scanning or switching."""
    subprocess.run(['nmcli','-f','NAME,TYPE,AUTOCONNECT,AUTOCONNECT-PRIORITY','connection','show'],check=True,timeout=15)


def rename_host(name,apply):
    """Set the OS hostname only with explicit local confirmation."""
    if not re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?',name):
        raise ValueError('Invalid hostname; use one DNS label without .local')
    name=name.lower()
    print('Hostname plan: '+name+'; reconnect using the new name or current IPv4.')
    if not apply:return
    old=subprocess.check_output(['hostname','-s'],text=True,timeout=5).strip()
    if old==name:return
    p=Path('/etc/hosts')
    original=p.read_text()
    lines=[]
    for line in original.splitlines(keepends=True):
        body,sep,comment=line.partition('#')
        fields=body.split()
        if fields and fields[0]=='127.0.1.1' and old in fields[1:]:
            fields=[name if x==old else x for x in fields]
            line='\t'.join(fields)+(' #'+comment.rstrip('\n') if sep else '')+'\n'
        lines.append(line)
    subprocess.run(['hostnamectl','set-hostname',name],check=True,timeout=20)
    try:
        with tempfile.NamedTemporaryFile(mode='w',dir=p.parent,delete=False) as output:
            tmp=Path(output.name);output.writelines(lines);output.flush();os.fsync(output.fileno())
        tmp.chmod(p.stat().st_mode&0o777);os.replace(tmp,p)
    except Exception:
        subprocess.run(['hostnamectl','set-hostname',old],check=False,timeout=20)
        raise
    print('Hostname changed. Verify local name resolution after reboot.')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='action',required=True)
    b=sub.add_parser('backup');b.add_argument('path',type=Path)
    r=sub.add_parser('restore');r.add_argument('path',type=Path);r.add_argument('--apply',action='store_true')
    x=sub.add_parser('retire');x.add_argument('--apply',action='store_true')
    sub.add_parser('networks')
    history=sub.add_parser('clear-history');history.add_argument('--apply',action='store_true')
    host=sub.add_parser('hostname');host.add_argument('name');host.add_argument('--apply',action='store_true')
    args=p.parse_args()
    if os.geteuid()!=0:raise SystemExit('Run locally with sudo; never through the web portal')
    with LOCK.open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if Path('/var/lib/qft8/activation.json').exists():
            raise SystemExit('Recover the pending activation first')
        if args.action=='backup':backup(args.path)
        elif args.action=='restore':restore(args.path,args.apply)
        elif args.action=='retire':retire(args.apply)
        elif args.action=='networks':network_info()
        elif args.action=='clear-history':clear_history(args.apply)
        elif args.action=='hostname':rename_host(args.name,args.apply)
if __name__=='__main__':main()
