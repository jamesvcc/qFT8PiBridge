# Release channel, archive safety, atomic pointer and journal recovery regression tests.
import sys, tarfile, tempfile, io
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'console'))
from appliance import version,extract,select_release,ASSET
assert version('1.0.0-rc.1')<version('1.0.0')
assert version('1.0.1')>version('1.0.0')
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp);out=root/'out';out.mkdir();archive=root/'test.tar.gz'
    with tarfile.open(archive,'w:gz') as tar:
        item=tarfile.TarInfo('../evil');item.size=1;tar.addfile(item,io.BytesIO(b'x'))
    try:extract(archive,out)
    except ValueError:pass
    else:raise AssertionError('Path traversal accepted')
    assert not (root/'evil').exists()
    with tarfile.open(archive,'w:gz') as tar:
        item=tarfile.TarInfo('VERSION');item.type=tarfile.SYMTYPE;item.linkname='/etc/passwd';tar.addfile(item)
    try:extract(archive,out)
    except ValueError:pass
    else:raise AssertionError('Symlink accepted')
print('PASS: stable version ordering and unsafe archive rejection')

def item(tag,rc=False,draft=False,verified=True):
    return {'tag_name':tag,'prerelease':rc,'draft':draft,'assets':[{'name':ASSET,'digest':'sha256:'+'a'*64 if verified else None,'browser_download_url':f'https://github.com/jamesvcc/qFT8PiBridge/releases/download/{tag}/{ASSET}'}]}
assert select_release([],'1.0.0-rc.1') is None
assert select_release([item('v1.0.0-rc.2',True)],'1.0.0') is None
assert select_release([item('v1.0.0-rc.2',True)],'1.0.0-rc.1')['version']=='1.0.0-rc.2'
assert select_release([item('v1.0.0-rc.2',True),item('v1.0.0')],'1.0.0-rc.1')['version']=='1.0.0'
assert select_release([item('v1.0.1-rc.1',True),item('v1.0.0')],'1.0.0')['version']=='1.0.0'
assert select_release([item('v1.0.1',draft=True)],'1.0.0') is None
try:select_release([item('v1.0.0',verified=False)],'1.0.0-rc.1')
except ValueError:pass
else:raise AssertionError('Unverified bundle accepted')
try:select_release({'message':'API error'},'1.0.0-rc.1')
except ValueError:pass
else:raise AssertionError('Invalid API response accepted')
print('PASS: empty release channel, candidate/stable separation, and digest requirement')

# Exercise actual filesystem pointer switching without touching the appliance.
from unittest.mock import patch
import appliance
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp);lib=root/'qft8';store=root/'qft8-releases';store.mkdir();lib.mkdir()
    (lib/'APPLIANCE_VERSION').write_text('1.0.0-rc.2')
    newer=store/'1.0.0-rc.3-123456789abc';newer.mkdir()
    (newer/'APPLIANCE_VERSION').write_text('1.0.0-rc.3')
    with patch.object(appliance,'LIB',lib),patch.object(appliance,'RELEASES',store):
        old=appliance.activate(newer)
        assert lib.is_symlink() and appliance.current()=='1.0.0-rc.3'
        assert (old/'APPLIANCE_VERSION').read_text()=='1.0.0-rc.2'
        assert appliance.previous_target()==old
        newest=store/'1.0.0-rc.4-123456789abc';newest.mkdir()
        (newest/'APPLIANCE_VERSION').write_text('1.0.0-rc.4')
        assert appliance.activate(newest)==newer
        assert appliance.current()=='1.0.0-rc.4'
        appliance.reactivate(newer,newest)
        assert appliance.current()=='1.0.0-rc.3'
        appliance.reactivate(old,newer)
        assert lib.is_dir() and not lib.is_symlink()
        assert appliance.current()=='1.0.0-rc.2'
print('PASS: atomic activation, successive release switches and legacy rollback')

# Simulate interruption before and after an atomic activation, including migration.
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp);lib=root/'qft8';store=root/'qft8-releases';store.mkdir();lib.mkdir()
    (lib/'APPLIANCE_VERSION').write_text('1.0.0-rc.4')
    candidate=store/'1.0.0-rc.5-123456789abc';candidate.mkdir()
    (candidate/'APPLIANCE_VERSION').write_text('1.0.0-rc.5')
    with patch.object(appliance,'LIB',lib),patch.object(appliance,'RELEASES',store),patch.object(appliance,'JOURNAL',root/'activation.json'),patch.object(appliance,'STATE',root/'job.json'):
        appliance.begin_activation(candidate)
        assert appliance.current()=='1.0.0-rc.5'
        assert appliance.recover_pending()
        assert appliance.current()=='1.0.0-rc.4' and not lib.is_symlink()
        assert not appliance.recover_pending()
        appliance.begin_activation(candidate)
        appliance.journal_clear()
        newer=store/'1.0.0-rc.6-123456789abc';newer.mkdir()
        (newer/'APPLIANCE_VERSION').write_text('1.0.0-rc.6')
        appliance.begin_activation(newer)
        assert appliance.current()=='1.0.0-rc.6'
        assert appliance.recover_pending()
        assert appliance.current()=='1.0.0-rc.5'
        assert appliance.previous_target().name.startswith('legacy-')
print('PASS: persistent activation journal and interrupted legacy/versioned recovery')

# Legacy development release tags must never outrank the rebased 0.9 release train.
assert select_release([item('v1.0.0-rc.4',True),item('v0.9.0-rc.2',True)],'0.9.0-rc.1')['version']=='0.9.0-rc.2'
assert select_release([item('v1.0.0-rc.4',True)],'0.9.0-rc.1') is None
assert select_release([item('v1.0.0')],'0.9.0-rc.1')['version']=='1.0.0'

# Explicit rollback must also carry a durable journal and recover on restart failure.
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp);lib=root/'qft8';store=root/'qft8-releases';store.mkdir()
    old=store/'0.9.0-rc.1-123456789abc';old.mkdir()
    new=store/'0.9.0-rc.2-123456789abc';new.mkdir()
    (old/'APPLIANCE_VERSION').write_text('0.9.0-rc.1')
    (new/'APPLIANCE_VERSION').write_text('0.9.0-rc.2')
    lib.symlink_to(new);(store/'previous').symlink_to(old)
    with patch.object(appliance,'LIB',lib),patch.object(appliance,'RELEASES',store),patch.object(appliance,'JOURNAL',root/'activation.json'),patch.object(appliance,'STATE',root/'job.json'),patch.object(appliance,'restart',side_effect=[RuntimeError('failed'),None]):
        try: appliance.rollback()
        except RuntimeError: pass
        else: raise AssertionError('Failed rollback accepted')
        assert appliance.active_target()==new and appliance.previous_target()==old
        assert not appliance.JOURNAL.exists()
print('PASS: failed explicit rollback restores original release')

# 0.95 RC supersedes the 0.9 train without reviving historical 1.0 RC tags.
assert select_release([item('v1.0.0-rc.4',True),item('v0.95.0-rc.1',True)],'0.9.0-rc.1')['version']=='0.95.0-rc.1'
assert select_release([item('v1.0.0-rc.4',True)],'0.95.0-rc.1') is None

# Prerelease precedence, intentional beta opt-in and historical tag exclusion.
assert version('1.0.0-alpha.9') < version('1.0.0-beta.1') < version('1.0.0-rc.6') < version('1.0.0')
assert version('1.0.0-beta.2') < version('1.0.0-beta.10')
for invalid in ('1.0.0-beta', '1.0.0-beta.01', '01.0.0', '1.0.0-preview.1'):
    try: version(invalid)
    except ValueError: pass
    else: raise AssertionError('Invalid version accepted')
beta = item('v1.0.0-beta.1', True)
assert select_release([beta], '0.96.0-rc.4') is None
assert select_release([beta], '1.0.0-beta.1')['version'] == '1.0.0-beta.1'
assert select_release([item('v1.0.0-beta.2', True), item('v1.0.0-rc.4', True)], '1.0.0-beta.1')['version'] == '1.0.0-beta.2'
assert select_release([item('v1.0.0-rc.6', True), item('v1.0.0')], '1.0.0-beta.1')['version'] == '1.0.0'
assert select_release([item('v1.0.0-beta.2')], '1.0.0-beta.1') is None
assert select_release([item('v1.1.0-alpha.1', True)], '1.0.0-beta.1') is None
assert select_release([beta], '1.0.0-alpha.1')['version'] == '1.0.0-beta.1'
with tempfile.TemporaryDirectory() as tmp:
    with patch.object(appliance, 'RELEASES', Path(tmp)):
        assert appliance.release_path('1.0.0-beta.1-123456789abc').parent == Path(tmp)
with patch.object(appliance.shutil, 'which', return_value=None):
    try: appliance.verify_publisher(Path('archive'))
    except RuntimeError: pass
    else: raise AssertionError('Missing publisher verifier accepted')
with patch.object(appliance.shutil, 'which', return_value='/usr/bin/gh'), patch.object(appliance.subprocess, 'run') as verify:
    appliance.verify_publisher(Path('archive'))
    assert '--signer-workflow' in verify.call_args.args[0]
    assert '--deny-self-hosted-runners' in verify.call_args.args[0]
    assert verify.call_args.kwargs['check']
    verify.side_effect = appliance.subprocess.CalledProcessError(1, 'gh')
    try: appliance.verify_publisher(Path('archive'))
    except RuntimeError: pass
    else: raise AssertionError('Failed attestation accepted')
print('PASS: prerelease ordering, channel separation, recovery identifier and publisher verification')
