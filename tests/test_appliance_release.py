import sys, tarfile, tempfile, io
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'console'))
from appliance import version,extract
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
