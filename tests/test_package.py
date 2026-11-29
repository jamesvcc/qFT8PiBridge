"""Test the actual release archive, notices, manifest and deterministic bytes."""
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
import appliance
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from build_compat import build, ROOT
from package_release import package
with tempfile.TemporaryDirectory() as temp:
    root=Path(temp);a=root/'a';b=root/'b';dest=root/'extracted';dest.mkdir()
    build(a);build(b)
    package(a,root/'a.tar.gz');package(b,root/'b.tar.gz')
    assert (root/'a.tar.gz').read_bytes()==(root/'b.tar.gz').read_bytes()
    appliance.extract(root/'a.tar.gz',dest)
    assert (dest/'LICENSE').read_bytes()==(ROOT/'LICENSE').read_bytes()
    assert (dest/'THIRD_PARTY.md').is_file()
    (dest/'VERSION').write_text('tampered')
    try: appliance.verify_manifest(dest)
    except ValueError: pass
    else: raise AssertionError('Tampered package accepted')
print('PASS: deterministic package, original notice and file manifest verification')
