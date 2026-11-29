#!/usr/bin/env python3
"""Render a legacy-format distribution from canonical source.

Existing rc.2 clients require the original archive shape and eight heredocs.
Only the generated distribution contains these; never edit generated output.
"""
from pathlib import Path
import argparse
import json
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'src' / 'qft8bridge'
HELPERS = {
    'qft8_release.py': 'updates',
    'qft8_update.py': 'updates',
    'qft8_network.py': 'services',
    'qft8_hardware.py': 'hardware',
    'oled-boot.py': 'hardware',
    'qft8_pages.py': 'hardware',
    'controller.py': 'services',
    'status.py': 'web',
}
WEB = {'HTML': 'web/index.html', 'CSS': 'web/css/base.css', 'JS': 'web/js/app.js'}
CONSOLE = ('setup.sh', 'admin.py', 'clock_sync.py', 'settings.py', 'health.py', 'health.service',
           'appliance.py', 'appliance-update.service', 'appliance-rollback.service',
           'ui.js', 'theme.css', 'manifest.json', 'icon.svg', 'sw.js')

def helper(name):
    code = (SOURCE / HELPERS[name] / name).read_text(encoding='utf-8')
    if name == 'status.py':
        # Legacy updater installs only the original fixed archive members.
        # Embed the three external assets in the generated compatibility artifact.
        for key, path in WEB.items():
            needle = f"{key} = (Path(__file__).resolve().parent / 'console' / '{Path(path).name}').read_text(encoding='utf-8')"
            if code.count(needle) != 1:
                raise ValueError('Missing web asset reference: ' + key)
            code = code.replace(needle, key + ' = ' + repr((ROOT / path).read_text(encoding='utf-8')))
    compile(code, name, 'exec')
    return code.rstrip('\n')

def build(destination):
    destination.mkdir(parents=True, exist_ok=True)
    template = (ROOT / 'scripts/install.in.sh').read_text(encoding='utf-8')
    for name in HELPERS:
        marker = '# @helper ' + name
        if template.count(marker) != 1:
            raise ValueError('Missing installer marker: ' + name)
        template = template.replace(marker, f"cat > /usr/local/lib/qft8/{name} <<'PY'\n{helper(name)}\nPY")
    def unit(match):
        name = match[1]
        content = (ROOT / 'systemd' / name).read_text().rstrip('\n')
        return f"cat > /etc/systemd/system/{name} <<'EOF'\n{content}\nEOF"
    template = re.sub(r'^# @unit ([\w.-]+)$', unit, template, flags=re.M)
    (destination / 'install.sh').write_text(template, encoding='utf-8')
    (destination / 'install.sh').chmod(0o755)
    shutil.copy2(ROOT / 'VERSION', destination / 'VERSION')
    (destination / 'console').mkdir(exist_ok=True)
    for name in CONSOLE:
        shutil.copy2(ROOT / 'console' / name, destination / 'console' / name)
    for optional in ('signika.woff2',):
        p = ROOT / 'console' / optional
        if p.is_file():
            shutil.copy2(p, destination / 'console' / optional)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    build(parser.parse_args().destination)
