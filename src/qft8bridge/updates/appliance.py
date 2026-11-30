#!/usr/bin/python3
# Verify, stage, activate and recover versioned appliance releases.
"""Root-owned release updater. Fixed source, digest verification, local snapshot/rollback."""
import ctypes
import fcntl
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.request
import uuid
from pathlib import Path
API='https://api.github.com/repos/jamesvcc/qFT8PiBridge/releases?per_page=100'
ASSET='qft8-pibridge.tar.gz'
# Pre-baseline development tags are excluded from the new release train.
LEGACY_TAGS={f'v1.0.0-rc.{n}' for n in range(1,6)}
LIB=Path('/usr/local/lib/qft8')
RELEASES=Path('/usr/local/lib/qft8-releases')
BACKUP=Path('/var/backups/qft8-appliance')
STATE=Path('/var/lib/qft8/appliance-job.json')
LOCK=Path('/run/lock/qft8-maintenance.lock')
JOURNAL=Path('/var/lib/qft8/activation.json')
RECOVERY_HELPER=Path('/usr/local/lib/qft8-recovery.py')
RECOVERY_UNIT=Path('/etc/systemd/system/qft8-recovery.service')
SERVICES=('qft8-admin','qft8-health','qft8-controller','qft8-status')
UNITROOT=Path('/etc/systemd/system')
UNITFILES=['qft8-admin.service','qft8-health.service','qft8-appliance-update.service','qft8-appliance-rollback.service','qft8-status.service.d','qft8-update.service.d']
REQUIRED={'MANIFEST.json','LICENSE','THIRD_PARTY.md','VERSION','install.sh','console/setup.sh','console/admin.py','console/clock_sync.py','console/settings.py','console/health.py','console/health.service','console/appliance.py','console/appliance-update.service','console/appliance-rollback.service','console/ui.js','console/theme.css','console/manifest.json','console/icon.svg','console/sw.js'}
VERSION_PATTERN = r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-(alpha|beta|rc)\.(0|[1-9][0-9]*))?'
STAGE = {'alpha': 0, 'beta': 1, 'rc': 2, None: 3}


def version(value):
    match = re.fullmatch(VERSION_PATTERN, value)
    if not match:
        raise ValueError('Invalid release version')
    major, minor, patch, stage, number = match.groups()
    return (int(major), int(minor), int(patch), STAGE[stage], int(number or 0))


def release_channel(installed):
    return ('Alpha, beta, release candidates and stable', 'Beta, release candidates and stable',
            'Release candidates and stable', 'Stable only')[version(installed)[3]]
def current():
    try:return (LIB/'APPLIANCE_VERSION').read_text().strip()
    except OSError:return '0.0.0'
def select_release(data,installed):
    """An empty eligible channel is a normal outcome."""
    if not isinstance(data,list):raise ValueError('Invalid GitHub release list')
    minimum_stage = version(installed)[3]
    eligible=[]
    for item in data:
        if not isinstance(item,dict):raise ValueError('Invalid GitHub release entry')
        tag=item.get('tag_name','')
        if item.get('draft') or not isinstance(tag,str) or not re.fullmatch('v' + VERSION_PATTERN, tag):continue
        if not installed.startswith('1.0.0-rc.') and version(installed)>=version('0.9.0-rc.1') and tag in LEGACY_TAGS:continue
        stage = version(tag[1:])[3]
        if bool(item.get('prerelease')) != (stage != STAGE[None]) or stage < minimum_stage:
            continue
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
    p.write_text(json.dumps(dict(phase=phase,message=message,at=time.time(),boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),**kw)));p.chmod(0o644);os.replace(p,STATE)
def run(*args,timeout=120):
    subprocess.run(args,timeout=timeout,check=True)
def verify_publisher(archive):
    """Fail closed; administrator provisions a trusted, current GitHub CLI."""
    verifier = shutil.which('gh', path='/usr/local/bin:/usr/bin')
    if verifier is None:
        raise RuntimeError('Publisher verifier unavailable; install a trusted current GitHub CLI or use the verified local migration')
    try:
        subprocess.run(
            [verifier, 'attestation', 'verify', str(archive), '--repo',
             'jamesvcc/qFT8PiBridge', '--signer-workflow',
             'jamesvcc/qFT8PiBridge/.github/workflows/release.yml',
             '--deny-self-hosted-runners'],
            env={'PATH': '/usr/bin:/bin', 'HOME': '/root', 'GH_PROMPT_DISABLED': '1',
                 'GH_NO_UPDATE_NOTIFIER': '1', 'GH_HOST': 'github.com'},
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, check=True, timeout=120,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError('Publisher attestation verification failed; release not installed') from exc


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
    verify_manifest(dest)

def verify_manifest(source):
    record=json.loads((source/'MANIFEST.json').read_text())
    if record.get('schema')!=1 or record.get('version')!=(source/'VERSION').read_text().strip():
        raise ValueError('Invalid package manifest version')
    files=record.get('files')
    if not isinstance(files,dict) or set(files)!=REQUIRED-{'MANIFEST.json'}:
        raise ValueError('Manifest file list mismatch')
    for name, digest in files.items():
        if not isinstance(digest,str) or not re.fullmatch(r'[0-9a-f]{64}',digest):
            raise ValueError('Invalid manifest digest')
        with (source/name).open('rb') as stream:
            if hashlib.file_digest(stream,'sha256').hexdigest()!=digest:
                raise ValueError('Manifest digest mismatch: '+name)
def sync_directory(path: Path) -> None:
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def atomic_link(path: Path, target: Path) -> None:
    """Replace a symlink without an absent-current interval."""
    temporary = path.parent / ('.link-' + uuid.uuid4().hex)
    temporary.symlink_to(target)
    try:
        os.replace(temporary, path)
        sync_directory(path.parent)
    finally:
        temporary.unlink(missing_ok=True)


def exchange(left: Path, right: Path) -> None:
    """Linux renameat2 RENAME_EXCHANGE, including directory/symlink exchange.

    Fail closed if the filesystem does not support the operation. Never
    emulate with a sequence that briefly removes the installed application.
    """
    libc = ctypes.CDLL(None, use_errno=True)
    renameat2 = getattr(libc, 'renameat2', None)
    if renameat2 is None:
        raise OSError('Atomic legacy migration requires renameat2')
    renameat2.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    renameat2.restype = ctypes.c_int
    if renameat2(-100, os.fsencode(left), -100, os.fsencode(right), 2):
        err = ctypes.get_errno()
        raise OSError(err, os.strerror(err))
    sync_directory(left.parent)
    if left.parent != right.parent:
        sync_directory(right.parent)


def active_target() -> Path:
    if LIB.is_symlink():
        target = LIB.resolve(strict=True)
        if target.parent != RELEASES.resolve() or not target.is_dir():
            raise ValueError('Active release points outside the release store')
        return target
    if not LIB.is_dir():
        raise ValueError('Installed appliance directory missing')
    return LIB


def previous_target() -> Path:
    p = RELEASES / 'previous'
    if not p.is_symlink():
        raise ValueError('No previous version available')
    target = p.resolve(strict=True)
    if target.parent != RELEASES.resolve() or not target.is_dir():
        raise ValueError('Previous release points outside the release store')
    return target


def activate(target: Path, legacy_path: Path | None = None) -> Path:
    """Commit a complete staged tree; return the formerly active directory."""
    target = target.resolve(strict=True)
    if target.parent != RELEASES.resolve() or not target.is_dir():
        raise ValueError('Invalid staged release directory')
    old = active_target()
    if old == LIB:
        # The legacy directory becomes the old release in the same atomic syscall.
        legacy = legacy_path or RELEASES / ('legacy-' + uuid.uuid4().hex)
        legacy.symlink_to(target)
        # Write recovery pointer before exchange. It resolves to the staged
        # version until exchange; after exchange it points at the complete old tree.
        atomic_link(RELEASES / 'previous', legacy)
        try:
            exchange(LIB, legacy)
        except Exception:
            legacy.unlink(missing_ok=True)
            (RELEASES / 'previous').unlink(missing_ok=True)
            raise
        return legacy
    # Previous pointer is durable before changing the current pointer.
    atomic_link(RELEASES / 'previous', old)
    atomic_link(LIB, target)
    return old


def reactivate(old: Path, failed: Path) -> None:
    """Restore the old pointer. Legacy rollback restores a real directory."""
    if old.name.startswith('legacy-'):
        # Exchange back so old rc.2 updater can still operate on a real directory.
        exchange(LIB, old)
        old.unlink(missing_ok=True)
        (RELEASES / 'previous').unlink(missing_ok=True)
        sync_directory(RELEASES)
    else:
        atomic_link(LIB, old)
        atomic_link(RELEASES / 'previous', failed)


def journal_write(record: dict) -> None:
    """Persist a pre-activation intent before modifying either pointer."""
    JOURNAL.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', dir=JOURNAL.parent, delete=False) as output:
        temp = Path(output.name)
        json.dump(record, output)
        output.flush()
        os.fsync(output.fileno())
    try:
        os.replace(temp, JOURNAL)
        sync_directory(JOURNAL.parent)
    finally:
        temp.unlink(missing_ok=True)


def journal_clear() -> None:
    JOURNAL.unlink(missing_ok=True)
    sync_directory(JOURNAL.parent)


def release_path(name: str) -> Path:
    if not isinstance(name, str) or not re.fullmatch(r'(?:legacy-[0-9a-f]{32}|' + VERSION_PATTERN + r'-[0-9a-f]{12})', name):
        raise ValueError('Invalid journal release identifier')
    path = RELEASES / name
    if path.is_symlink():
        raise ValueError('Unexpected symlink in release store')
    return path


def recover_pending() -> bool:
    """Undo an uncommitted activation before the appliance services start."""
    if not JOURNAL.exists():
        return False
    record = json.loads(JOURNAL.read_text())
    if record.get('schema') != 1:
        raise ValueError('Unsupported activation journal')
    target = release_path(record['target'])
    old_name = record['old']
    if old_name == 'legacy-directory':
        # Before exchange LIB remains a real directory; afterwards the
        # reserved legacy name contains that directory, not a symlink.
        legacy_name = record['legacy']
        if not re.fullmatch(r'legacy-[0-9a-f]{32}', legacy_name):
            raise ValueError('Invalid legacy journal identifier')
        legacy = RELEASES / legacy_name
        if LIB.is_symlink():
            if active_target() != target or not legacy.is_dir() or legacy.is_symlink():
                raise ValueError('Ambiguous legacy activation; local recovery required')
            reactivate(legacy, target)
        else:
            if not LIB.is_dir():
                raise ValueError('Legacy application missing')
            if legacy.is_symlink():
                if legacy.resolve() != target:
                    raise ValueError('Unexpected legacy link')
                legacy.unlink()
                (RELEASES / 'previous').unlink(missing_ok=True)
    else:
        old = release_path(old_name)
        if not old.is_dir() or not target.is_dir():
            raise ValueError('Release directory missing; local recovery required')
        active = active_target()
        if active == target:
            atomic_link(LIB, old)
        elif active != old:
            raise ValueError('Unexpected active version; local recovery required')
        previous = record.get('previous')
        if previous:
            prior = release_path(previous)
            if not prior.is_dir():
                raise ValueError('Previous release missing')
            atomic_link(RELEASES / 'previous', prior)
        else:
            (RELEASES / 'previous').unlink(missing_ok=True)
    journal_clear()
    publish('interrupted', 'Interrupted activation recovered; previous software restored', version=current())
    return True


def begin_activation(target: Path) -> Path:
    old = active_target()
    legacy = RELEASES / ('legacy-' + uuid.uuid4().hex) if old == LIB else None
    try:
        previous = previous_target().name
    except (OSError, ValueError):
        previous = None
    journal_write({'schema': 1, 'target': target.name,
                   'old': 'legacy-directory' if legacy else old.name,
                   'legacy': legacy.name if legacy else None, 'previous': previous})
    return activate(target, legacy)


def install_recovery_service() -> None:
    """Install a version-independent recovery helper, explicitly from local provisioning."""
    source = Path(__file__).resolve()
    temp = RECOVERY_HELPER.with_suffix('.new')
    shutil.copyfile(source, temp)
    temp.chmod(0o644)
    os.replace(temp, RECOVERY_HELPER)
    sync_directory(RECOVERY_HELPER.parent)
    unit = """[Unit]
Description=qFT8 interrupted activation recovery
After=local-fs.target
Before=qft8-network.service qft8-controller.service qft8-status.service qft8-admin.service qft8-health.service qft8-update.service qft8-bridge.service qft8-oled-boot.service
[Service]
Type=oneshot
ExecStart=/usr/bin/python3 /usr/local/lib/qft8-recovery.py recover
RemainAfterExit=yes
[Install]
WantedBy=multi-user.target
"""
    temp = RECOVERY_UNIT.with_suffix('.new')
    temp.write_text(unit)
    temp.chmod(0o644)
    os.replace(temp, RECOVERY_UNIT)
    # Only runtime units require recovery; leave SSH and NetworkManager available.
    for service in ('qft8-network','qft8-controller','qft8-status','qft8-admin','qft8-health','qft8-update','qft8-bridge'):
        directory = UNITROOT / (service + '.service.d')
        directory.mkdir(parents=True, exist_ok=True)
        (directory / 'recovery.conf').write_text('[Unit]\nRequires=qft8-recovery.service\nAfter=qft8-recovery.service\n')
    # Local provisioning adds tested-by-configuration restrictions without changing
    # the static unit bytes expected by existing appliance package migrations.
    hardening={
        'qft8-controller': '[Service]\nNoNewPrivileges=yes\nPrivateTmp=yes\nProtectHome=yes\n',
        'qft8-health': '[Service]\nNoNewPrivileges=yes\nPrivateTmp=yes\nProtectHome=yes\nProtectSystem=strict\nReadWritePaths=/var/lib/qft8 /run/qft8-health /run/lock\n',
        'qft8-admin': '[Service]\nNoNewPrivileges=yes\nPrivateTmp=yes\n',
        'qft8-network': '[Service]\nNoNewPrivileges=yes\nPrivateTmp=yes\nProtectHome=yes\n',
    }
    STATE.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
    STATE.parent.chmod(0o755)
    for name, content in hardening.items():
        directory=UNITROOT/(name+'.service.d')
        directory.mkdir(parents=True,exist_ok=True)
        (directory/'hardening.conf').write_text(content)
    run('systemctl', 'daemon-reload')
    run('systemctl', 'enable', 'qft8-recovery.service')


def stage(source: Path, ver: str, blocks: dict[str, str]) -> Path:
    RELEASES.mkdir(mode=0o755, parents=True, exist_ok=True)
    target = RELEASES / (ver + '-' + uuid.uuid4().hex[:12])
    target.mkdir(mode=0o755)
    try:
        for name, body in blocks.items():
            p = target / name
            p.write_text(body + '\n', encoding='utf-8')
            p.chmod(0o755 if name in ('qft8_update.py', 'controller.py', 'oled-boot.py') else 0o644)
        console = target / 'console'
        console.mkdir(mode=0o755)
        for name in REQUIRED:
            if not name.startswith('console/') or name.endswith('.service') or name.endswith('/setup.sh'):
                continue
            shutil.copy2(source / name, target / name)
        old_font = LIB / 'console/signika.woff2'
        if old_font.is_file():
            shutil.copy2(old_font, console / old_font.name)
        for notice in ('LICENSE', 'THIRD_PARTY.md', 'MANIFEST.json'):
            shutil.copy2(source / notice, target / notice)
        (target / 'APPLIANCE_VERSION').write_text(ver + '\n')
        # Files and directories must reach storage before activation.
        for p in target.rglob('*'):
            if p.is_file():
                with p.open('rb') as f:
                    os.fsync(f.fileno())
        sync_directory(console)
        sync_directory(target)
        sync_directory(RELEASES)
        return target
    except Exception:
        shutil.rmtree(target)
        raise


def prune() -> None:
    """Retain current and previous; keep any legacy tree for recovery."""
    keep = {active_target()}
    try:
        keep.add(previous_target())
    except (OSError, ValueError):
        pass
    for p in RELEASES.iterdir():
        if p in keep or p.is_symlink() or not p.is_dir() or p.name.startswith('legacy-'):
            continue
        if re.fullmatch(r'\d+\.\d+\.\d+(?:-rc\.\d+)?-[0-9a-f]{12}', p.name):
            shutil.rmtree(p)


def restart():
    run('systemctl','daemon-reload')
    available=[s for s in SERVICES if subprocess.run(['systemctl','cat',s+'.service'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0]
    run('systemctl','restart',*[s+'.service' for s in available])
    deadline=time.monotonic()+60
    healthy_since=None
    while time.monotonic()<deadline:
        try:
            if all(subprocess.run(['systemctl','is-active','--quiet',s+'.service']).returncode==0 for s in available):
                with urllib.request.urlopen('http://127.0.0.1:8080/health',timeout=2) as response:
                    if response.status!=200 or not response.read(16).startswith(b'OK'):raise RuntimeError('Health response invalid')
                with urllib.request.urlopen('http://127.0.0.1:8080/api/status',timeout=2) as response:
                    data=json.load(response)
                    if isinstance(data,dict) and 0 <= data.get('age_seconds',999)<15 and data.get('appliance_version')==current() and data.get('services'):
                        healthy_since=time.monotonic() if healthy_since is None else healthy_since
                        if time.monotonic()-healthy_since>=8:return
                    else:healthy_since=None
            else:
                healthy_since=None
        except (OSError,ValueError,RuntimeError):healthy_since=None
        time.sleep(2)
    raise RuntimeError('Appliance services did not become healthy')
def install(source: Path, expected: str | None = None) -> str:
    verify_manifest(source)
    ver = (source / 'VERSION').read_text().strip()
    version(ver)
    if expected and ver != expected:
        raise ValueError('Release tag/version mismatch')
    code = (source / 'install.sh').read_text()
    blocks = dict(re.findall(r"cat > /usr/local/lib/qft8/([^ ]+) <<'PY'\n(.*?)\nPY", code, re.S))
    expected_helpers = {'qft8_release.py', 'qft8_network.py', 'qft8_hardware.py', 'qft8_update.py',
                        'oled-boot.py', 'qft8_pages.py', 'controller.py', 'status.py'}
    if set(blocks) != expected_helpers:
        raise ValueError('Unexpected embedded helper set')
    for name, body in blocks.items():
        compile(body, name, 'exec')
    for p in (source / 'console').glob('*.py'):
        compile(p.read_text(), str(p), 'exec')
    run('bash', '-n', str(source / 'console/setup.sh'))
    # Unit paths remain stable for this compatibility channel. Changes to
    # service provisioning require a separately tested installer migration.
    for name in ('health.service', 'appliance-update.service', 'appliance-rollback.service'):
        unit = UNITROOT / ('qft8-' + name)
        if not unit.is_file() or unit.read_bytes() != (source / 'console' / name).read_bytes():
            raise ValueError('Unit migration required: ' + name + '; use the documented installer migration')
    # Additive, signed OS dependency; never remove packages on rollback.
    if version(ver) >= version('0.96.0-rc.2') and not all(shutil.which(x) for x in ('pactl','parec','pacat')):
        run('apt-get','-o','APT::Update::Error-Mode=any','update')
        run('apt-get','-y','--no-remove','install','pulseaudio-utils')
    target = stage(source, ver, blocks)
    if JOURNAL.exists():
        raise RuntimeError('Pending activation journal; recover before upgrading')
    try:
        begin_activation(target)
        restart()
        journal_clear()
    except Exception:
        if JOURNAL.exists():
            recover_pending()
            restart()
        raise
    try:
        prune()
    except OSError as exc:
        print('Release cleanup deferred:', exc, file=sys.stderr)
    return ver


def rollback() -> str:
    old = previous_target()
    current_target = active_target()
    if old == current_target:
        raise ValueError('Previous release is already active')
    # Both releases already exist in the versioned store. Keep a durable
    # intent exactly as for forward activation, including legacy targets.
    journal_write({'schema': 1, 'target': old.name, 'old': current_target.name,
                   'legacy': None, 'previous': old.name})
    try:
        atomic_link(RELEASES / 'previous', current_target)
        atomic_link(LIB, old)
        restart()
        journal_clear()
    except Exception:
        if JOURNAL.exists():
            recover_pending()
            restart()
        raise
    return current()


def main():
    if os.geteuid()!=0:raise SystemExit('Run as root')
    mode=sys.argv[1] if len(sys.argv)>1 else ''
    if mode not in ('update','rollback','local','recover','enable-recovery'):raise SystemExit('Usage: appliance.py update|rollback|local [source directory]|recover|enable-recovery')
    with LOCK.open('a') as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise SystemExit('Another maintenance operation is running; retry when idle')
        try:
            if mode=='enable-recovery':
                install_recovery_service();return
            if mode=='recover':
                recover_pending()
                try:
                    saved=json.loads(STATE.read_text())
                    if saved.get('phase')=='running':
                        publish('interrupted','Previous maintenance job interrupted by reboot',version=current())
                except (OSError, ValueError, AttributeError):
                    pass
                if (Path('/opt/qft8')/'update-intent.json').exists():
                    sys.path.insert(0,str(LIB))
                    from qft8_update import recover_binary
                    recover_binary()
                return
            if JOURNAL.exists():raise RuntimeError('Interrupted activation requires recovery before maintenance')
            if mode=='rollback':
                publish('running','Switching to previous appliance release');result=rollback()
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
                    publish('running','Downloading and verifying release',version=rel['version']);download(rel,archive);verify_publisher(archive);extract(archive,dest)
                    publish('running','Installing release; portal may reconnect',version=rel['version']);result=install(dest,rel['version'])
            publish('succeeded','Appliance operation completed',version=result)
        except Exception as exc:
            publish('failed',str(exc)[:500]);raise
if __name__=='__main__':main()
