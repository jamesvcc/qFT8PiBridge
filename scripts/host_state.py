#!/usr/bin/env python3
"""Record a narrow host-configuration baseline and safely restore unchanged files."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile

ROOT=Path('/var/lib/qft8-install')
PATHS=('/boot/firmware/config.txt','/etc/modules-load.d/qft8-i2c.conf',
       '/etc/systemd/journald.conf.d/qft8.conf')
SERVICES=('qft8-bridge','qft8-controller','qft8-admin','qft8-health','qft8-status',
          'qft8-update','qft8-network','qft8-appliance-update','qft8-appliance-rollback')

def info(path):
    if path.is_symlink(): raise ValueError('Refusing symlink: '+str(path))
    if not path.exists(): return None
    if not path.is_file(): raise ValueError('Not a regular file: '+str(path))
    st=path.stat()
    return {'hash':hashlib.sha256(path.read_bytes()).hexdigest(),
            'mode':stat.S_IMODE(st.st_mode),'uid':st.st_uid,'gid':st.st_gid}

def write_atomic(path,data,mode=0o600,owner=None):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as stream:
        tmp=Path(stream.name)
        try:
            stream.write(data);stream.flush();os.fsync(stream.fileno())
            if owner is not None:os.chown(tmp,*owner)
            tmp.chmod(mode);os.replace(tmp,path)
            fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
            try:os.fsync(fd)
            finally:os.close(fd)
        finally:tmp.unlink(missing_ok=True)

def begin():
    ROOT.mkdir(mode=0o700,parents=True,exist_ok=True)
    manifest=ROOT/'host-state.json'
    if manifest.exists(): return
    entries={}
    for index,name in enumerate(PATHS):
        p=Path(name);original=info(p)
        if original:write_atomic(ROOT/f'original-{index}',p.read_bytes())
        entries[name]={'original':original,'backup':f'original-{index}'}
    write_atomic(manifest,json.dumps({'schema':1,'files':entries},indent=2).encode())

def load():
    data=json.loads((ROOT/'host-state.json').read_text())
    if data.get('schema')!=1 or set(data.get('files',{}))!=set(PATHS):
        raise ValueError('Unexpected host baseline')
    return data

def finish():
    data=load()
    for name,entry in data['files'].items():entry['installed']=info(Path(name))
    write_atomic(ROOT/'host-state.json',json.dumps(data,indent=2).encode())

def plan():
    data=load()
    for name,entry in data['files'].items():
        path=Path(name)
        if 'installed' not in entry:
            yield path,entry,'skip: incomplete installation; inspect manually'
        elif info(path)!=entry['installed']:
            yield path,entry,'skip: changed since installation'
        elif entry['original']==entry['installed']:
            yield path,entry,'unchanged'
        else:
            yield path,entry,'restore original' if entry['original'] else 'remove project-created file'

def restore(apply):
    actions=list(plan())
    for path,_,action in actions:print(f'{action}: {path}')
    if not apply:return
    if (ROOT/'pending').exists():raise ValueError('Interrupted installation: inspect the baseline manually')
    for service in SERVICES:
        result=subprocess.run(['systemctl','show','-p','ActiveState','--value',service+'.service'],capture_output=True,text=True,check=True,timeout=10)
        if result.stdout.strip() not in ('inactive','failed'):
            raise ValueError('Retire appliance services first')
    for path,entry,action in actions:
        if action not in ('restore original','remove project-created file'):continue
        # Recheck immediately before changing a shared host file.
        if info(path)!=entry['installed']:raise ValueError('Host file changed; inspect and retry')
        original=entry['original']
        if original:
            backup=ROOT/entry['backup'];data=backup.read_bytes()
            if hashlib.sha256(data).hexdigest()!=original['hash']:
                raise ValueError('Original backup digest mismatch')
            write_atomic(path,data,original['mode'],(original['uid'],original['gid']))
        else:path.unlink()
    print('Selected recorded host files restored. Review retained software, profiles, hostname, accounts and packages manually. Reboot while idle.')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('begin','finish','restore'))
    parser.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    if os.geteuid()!=0:raise SystemExit('Run locally with sudo')
    if args.action=='begin':begin()
    elif args.action=='finish':finish()
    else:restore(args.apply)
