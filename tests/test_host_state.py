"""Prove recorded host-file restore is conservative; no real system writes."""
import importlib.util
from pathlib import Path
import tempfile
from unittest.mock import patch
from types import SimpleNamespace

source=Path(__file__).resolve().parents[1]/'scripts/host_state.py'
spec=importlib.util.spec_from_file_location('host_state',source)
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
with tempfile.TemporaryDirectory() as directory:
    root=Path(directory);a=root/'shared';b=root/'created'
    a.write_text('original')
    with patch.object(module,'ROOT',root/'state'),patch.object(module,'PATHS',(str(a),str(b))),patch.object(module.subprocess,'run',return_value=SimpleNamespace(stdout='inactive')):
        module.begin()
        a.write_text('installed');b.write_text('created')
        module.finish()
        module.restore(False)
        assert a.read_text()=='installed' and b.is_file()
        # An unrelated edit must not be silently reverted.
        a.write_text('later user change')
        module.restore(True)
        assert a.read_text()=='later user change' and not b.exists()
print('PASS: host configuration preview, conditional restoration and preservation of later edits')
