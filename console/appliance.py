#!/usr/bin/python3
"""Root-owned release updater. Fixed source, digest verification, local snapshot/rollback."""
import fcntl, hashlib, json, os, re, shutil, subprocess, sys, tarfile, tempfile, time, urllib.request
from pathlib import Path
API='https://api.github.com/repos/jamesvcc/qFT8PiBridge/releases?per_page=100'
ASSET='qft8-pibridge.tar.gz'
LIB=Path('/usr/local/lib/qft8')
BACKUP=Path('/var/backups/qft8-appliance')
STATE=Path('/var/lib/qft8/appliance-job.json')
LOCK=Path('/run/lock/qft8-maintenance.lock')
SERVICES=('qft8-admin','qft8-health','qft8-controller','qft8-status')
UNITROOT=Path('/etc/systemd/system')
UNITFILES=['qft8-admin.service','qft8-health.service','qft8-appliance-update.service','qft8-appliance-rollback.service','qft8-status.service.d','qft8-update.service.d']
REQUIRED={'VERSION','install.sh','console/setup.sh','console/admin.py','console/clock_sync.py','console/settings.py','console/health.py','console/health.service','console/appliance.py','console/appliance-update.service','console/appliance-rollback.service','console/ui.js','console/theme.css','console/manifest.json','console/icon.svg','console/sw.js'}
def version(value):
    m=re.fullmatch(r'(\d+)\.(\d+)\.(\d+)(?:-rc\.(\d+))?',value)
    if not m:raise ValueError('Invalid release version')
    return tuple(map(int,m.groups()[:3]))+(1 if m[4] is None else 0,int(m[4] or 0))
def current():
    try:return (LIB/'APPLIANCE_VERSION').read_text().strip()
    except OSError:return '0.0.0'
def select_release(data,installed):
    """An empty eligible channel is a normal outcome."""
    if not isinstance(data,list):raise ValueError('Invalid GitHub release list')
    candidate_channel='-rc.' in installed
    eligible=[]
    for item in data:
        if not isinstance(item,dict):raise ValueError('Invalid GitHub release entry')
        tag=item.get('tag_name','')
        if item.get('draft') or not isinstance(tag,str) or not re.fullmatch(r'v\d+\.\d+\.\d+(?:-rc\.\d+)?',tag):continue
        rc='-rc.' in tag
        if bool(item.get('prerelease'))!=rc or (rc and not candidate_channel):continue
        eligible.append((version(tag[1:]),item))
    if not eligible:return None
    _,item=max(eligible,key=lambda x:x[0])
    tag=item['tag_name']
    for asset in item.get('assets',[]):
        digest=asset.get('digest') or '';url=asset.get('browser_download_url','')
        if asset.get('name')==ASSET and re.fullmatch(r'sha256:[0-9a-f]{64}',digest) and url==f'https://github.com/jamesvcc/qFT8PiBridge/releases/download/{tag}/{ASSET}':
            return {'version':tag[1:],'url':url,'sha256':digest[7:],'prerelease':bool(item.get('prerelease'))}
    raise ValueError('Published release '+tag+' is missing its verified appliance bundle')
def release():
    req=urllib.request.Request(API,headers={'User-Agent':'qFT8PiBridge','Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'})
    with urllib.request.urlopen(req,timeout=15) as res:data=json.load(res)
    return select_release(data,current())
def publish(phase,message,**kw):
    STATE.parent.mkdir(mode=0o755,parents=True,exist_ok=True)
    p=STATE.with_suffix('.tmp')
    p.write_text(json.dumps(dict(phase=phase,message=message,at=time.time(),**kw)));p.chmod(0o644);os.replace(p,STATE)
def run(*args,timeout=120):
    subprocess.run(args,timeout=timeout,check=True)
def download(rel,p):
    h=hashlib.sha256();total=0
    with urllib.request.urlopen(rel['url'],timeout=30) as source,p.open('wb') as dest:
        while chunk:=source.read(65536):
            total+=len(chunk)
            if total>20*1024*1024:raise ValueError('Archive too large')
            h.update(chunk);dest.write(chunk)
    if h.hexdigest()!=rel['sha256']:raise ValueError('Release digest mismatch')
def extract(archive,dest):
    seen=set();total=0
    with tarfile.open(archive,'r:gz') as tar:
        for member in tar:
            name=member.name
            if member.isdir() and name=='console':continue
            if name not in REQUIRED or name in seen or not member.isreg():raise ValueError('Unexpected archive entry '+name)
            total+=member.size
            if total>30*1024*1024:raise ValueError('Expanded archive too large')
            seen.add(name);p=dest/name;p.parent.mkdir(parents=True,exist_ok=True)
            with tar.extractfile(member) as source,p.open('wb') as output:shutil.copyfileobj(source,output)
    if seen!=REQUIRED:raise ValueError('Incomplete release bundle')
def snapshot(dest):
    dest.mkdir(mode=0o700)
    shutil.copytree(LIB,dest/'lib',symlinks=True)
    (dest/'units').mkdir()
    for name in UNITFILES:
        p=UNITROOT/name
        if p.is_dir():shutil.copytree(p,dest/'units'/name,symlinks=True)
        elif p.exists():shutil.copy2(p,dest/'units'/name,follow_symlinks=False)
def restart():
    run('systemctl','daemon-reload')
    available=[s for s in SERVICES if subprocess.run(['systemctl','cat',s+'.service'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0]
    run('systemctl','restart',*[s+'.service' for s in available])
    deadline=time.monotonic()+45
    while time.monotonic()<deadline:
        try:
            if all(subprocess.run(['systemctl','is-active','--quiet',s+'.service']).returncode==0 for s in available):
                with urllib.request.urlopen('http://127.0.0.1:8080/health',timeout=2) as response:
                    if response.status!=200 or not response.read(16).startswith(b'OK'):raise RuntimeError('Health response invalid')
                with urllib.request.urlopen('http://127.0.0.1:8080/api/status',timeout=2) as response:
                    data=json.load(response)
                    if isinstance(data,dict) and data.get('services'):return
        except (OSError,ValueError,RuntimeError):pass
        time.sleep(2)
    raise RuntimeError('Appliance services did not become healthy')
def restore(source):
    if not (source/'lib').is_dir():raise ValueError('No previous snapshot available')
    for service in SERVICES:subprocess.run(['systemctl','stop',service+'.service'],timeout=30)
    for service in ('qft8-health','qft8-admin'):
        if not (source/'units'/(service+'.service')).exists():subprocess.run(['systemctl','disable',service+'.service'])
    shutil.rmtree(LIB)
    shutil.copytree(source/'lib',LIB,symlinks=True)
    for name in UNITFILES:
        p=UNITROOT/name;q=source/'units'/name
        if p.is_dir() and not p.is_symlink():shutil.rmtree(p)
        else:p.unlink(missing_ok=True)
        if q.is_dir():shutil.copytree(q,p,symlinks=True)
        elif q.exists():shutil.copy2(q,p,follow_symlinks=False)
    restart()
def install(source,expected=None):
    ver=(source/'VERSION').read_text().strip();version(ver)
    if expected and ver!=expected:raise ValueError('Release tag/version mismatch')
    code=(source/'install.sh').read_text()
    blocks=dict(re.findall(r"cat > /usr/local/lib/qft8/([^ ]+) <<'PY'\n(.*?)\nPY",code,re.S))
    expected_helpers={'qft8_release.py','qft8_network.py','qft8_hardware.py','qft8_update.py','oled-boot.py','qft8_pages.py','controller.py','status.py'}
    if set(blocks)!=expected_helpers:raise ValueError('Unexpected embedded helper set')
    for name,body in blocks.items():compile(body,name,'exec')
    for p in (source/'console').glob('*.py'):compile(p.read_text(),str(p),'exec')
    run('bash','-n',str(source/'console/setup.sh'))
    BACKUP.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='transaction-',dir=BACKUP) as tmp:
        snap=Path(tmp)/'snapshot';snapshot(snap)
        try:
            for name,body in blocks.items():
                p=LIB/name;t=p.with_suffix('.new');t.write_text(body+'\n');t.chmod(0o755 if name=='qft8_update.py' else 0o644);os.replace(t,p)
            run('bash',str(source/'console/setup.sh'),'--defer')
            restart()
        except Exception:
            restore(snap);raise
        prev=BACKUP/'previous'
        if prev.exists():shutil.rmtree(prev)
        os.replace(snap,prev)
    return ver
def main():
    if os.geteuid()!=0:raise SystemExit('Run as root')
    mode=sys.argv[1] if len(sys.argv)>1 else ''
    if mode not in ('update','rollback','local'):raise SystemExit('Usage: appliance.py update|rollback|local [source directory]')
    with LOCK.open('a') as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise SystemExit('Another maintenance operation is running; retry when idle')
        try:
            if mode=='rollback':
                publish('running','Restoring previous appliance snapshot')
                with tempfile.TemporaryDirectory(prefix='rollback-',dir=BACKUP) as tmp:
                    snap=Path(tmp)/'snapshot';snapshot(snap)
                    try:restore(BACKUP/'previous');result=current()
                    except Exception:restore(snap);raise
            elif mode=='local':
                publish('running','Installing local checkout');result=install(Path(sys.argv[2]).resolve())
            else:
                publish('running','Checking appliance release channel');rel=release()
                if rel is None:
                    publish('succeeded','No eligible appliance release has been published',version=current());return
                if version(rel['version'])<=version(current()):
                    publish('succeeded','Appliance already current',version=current());return
                with tempfile.TemporaryDirectory(prefix='qft8-release-') as tmp:
                    temp=Path(tmp);archive=temp/'release.tar.gz';dest=temp/'bundle';dest.mkdir()
                    publish('running','Downloading and verifying release',version=rel['version']);download(rel,archive);extract(archive,dest)
                    publish('running','Installing release; portal may reconnect',version=rel['version']);result=install(dest,rel['version'])
            publish('succeeded','Appliance operation completed',version=result)
        except Exception as exc:
            publish('failed',str(exc)[:500]);raise
if __name__=='__main__':main()
