"""Extract and test the actual embedded helpers without running the installer."""
from pathlib import Path
import os
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build_compat import HELPERS, helper, build
blocks = [(name, helper(name)) for name in HELPERS]
assert len(blocks) == 8, 'Expected all eight Python helpers'
with tempfile.TemporaryDirectory(prefix='qft8-tests-') as directory:
    for name, code in blocks:
        compile(code, name, 'exec')
        Path(directory, name).write_text(code, encoding='utf-8')
    build(Path(directory, 'bundle'))
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([directory,str(Path(directory,'bundle','console'))]), QFT8_TEST_CONSOLE=str(Path(directory,'bundle','console')), PYTHONDONTWRITEBYTECODE='1')
    for test in sorted(Path(__file__).parent.glob('test_*.py')):
        print(f'Running {test.name}', flush=True)
        subprocess.run([sys.executable, '-B', str(test)], cwd=directory, env=env, check=True)
print('All embedded Python syntax and offline checks passed.')
