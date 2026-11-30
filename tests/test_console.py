# Check local console source and fixed maintenance boundary.
"""Regression checks for the console's fixed action boundary (no root operations)."""
from pathlib import Path
import ast
import os
import re
from unittest.mock import patch
import status

source=(Path(os.environ['QFT8_TEST_CONSOLE'])/'admin.py').read_text()
tree=ast.parse(source)
actions=next(n for n in tree.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='ACTIONS')
assert ast.literal_eval(actions.value)=={'scan','scan-qft8','update-qft8','update-os','update-all','ap','home','reboot','sync-clock','sync-ntp','save-settings','reset-settings','scan-appliance','update-appliance','rollback-appliance','poweroff','restart-bridge','restart-controller','scan-wifi','save-install-settings','recover-audio','restore-install-settings','read-install-settings','create-wifi-profile','save-commissioning'}
assert 'shell=True' not in source
assert 'admin.token' not in source and 'LOCK_EX|fcntl.LOCK_NB' in source
assert "'--no-remove'" in source and 'full-upgrade' not in source
assert '/api/action' in Path('status.py').read_text()
assert 'http://' in Path('status.py').read_text()
assert '8443' not in Path('status.py').read_text()
assert 'Authorization' not in Path('status.py').read_text()
print('PASS: action allowlist, fixed argv, maintenance lock and single HTTP route present.')
