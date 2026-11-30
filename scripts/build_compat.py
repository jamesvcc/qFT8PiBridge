#!/usr/bin/env python3
"""Render a legacy-format distribution from canonical source.

Existing rc.2 clients require the original archive shape and eight heredocs.
Only the generated distribution contains these; never edit generated output.
"""
from pathlib import Path
import argparse
import json
import hashlib
import re
import shutil
from build_manual import build_manual
from manual_files import encode_documents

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
CONSOLE = {
    "setup.sh": "scripts/provision-console.sh",
    "admin.py": "src/qft8bridge/services/admin.py",
    "clock_sync.py": "src/qft8bridge/core/clock_sync.py",
    "settings.py": "src/qft8bridge/core/settings.py",
    "health.py": "src/qft8bridge/services/health.py",
    "health.service": "systemd/qft8-health.service",
    "appliance.py": "src/qft8bridge/updates/appliance.py",
    "appliance-update.service": "systemd/qft8-appliance-update.service",
    "appliance-rollback.service": "systemd/qft8-appliance-rollback.service",
    "ui.js": "web/js/sections",
    "theme.css": "web/css/theme.css",
    "manifest.json": "web/manifest.json",
    "icon.svg": "web/assets/icon.svg",
    "sw.js": "web/js/sw.js"
}

def helper(name, documents=None):
    code = (SOURCE / HELPERS[name] / name).read_text(encoding='utf-8')
    if name == 'status.py':
        # Legacy updater installs only the original fixed archive members.
        # Embed the three external assets in the generated compatibility artifact.
        for key, path in WEB.items():
            needle = f"{key} = (Path(__file__).resolve().parent / 'console' / '{Path(path).name}').read_text(encoding='utf-8')"
            if code.count(needle) != 1:
                raise ValueError('Missing web asset reference: ' + key)
            code = code.replace(needle, key + ' = ' + repr((ROOT / path).read_text(encoding='utf-8')))
        marker = 'MANUAL_ASSETS = {}'
        if code.count(marker) != 1:
            raise ValueError('Missing offline manual marker')
        code = code.replace(marker, 'MANUAL_ASSETS = '+repr(build_manual(downloads=documents is not None)))
        marker = 'MANUAL_DOWNLOADS = {}'
        if code.count(marker) != 1:
            raise ValueError('Missing portable manual marker')
        # Store payloads as comments, not resident Python string constants.
        downloads = encode_documents(documents) if documents is not None else {}
        metadata = {route: (mime, len(encoded)) for route,(mime,encoded) in downloads.items()}
        code = code.replace(marker, 'MANUAL_DOWNLOADS = {}\nMANUAL_STREAMS = ' + repr(metadata))
        for route,(_,encoded) in downloads.items():
            code += '\n# manual-begin ' + route + '\n'
            code += ''.join('# manual-data ' + encoded[i:i+4096] + '\n' for i in range(0,len(encoded),4096))
            code += '# manual-end\n'
    compile(code, name, 'exec')
    return code.rstrip('\n')

def build(destination, documents=None):
    destination.mkdir(parents=True, exist_ok=True)
    template = (ROOT / 'scripts/install.in.sh').read_text(encoding='utf-8')
    for name in HELPERS:
        marker = '# @helper ' + name
        if template.count(marker) != 1:
            raise ValueError('Missing installer marker: ' + name)
        template = template.replace(marker, f"cat > /usr/local/lib/qft8/{name} <<'PY'\n{helper(name, documents)}\nPY")
    def unit(match):
        name = match[1]
        content = (ROOT / 'systemd' / name).read_text().rstrip('\n')
        return f"cat > /etc/systemd/system/{name} <<'EOF'\n{content}\nEOF"
    template = re.sub(r'^# @unit ([\w.-]+)$', unit, template, flags=re.M)
    (destination / 'install.sh').write_text(template, encoding='utf-8')
    (destination / 'install.sh').chmod(0o755)
    for name in ('VERSION', 'LICENSE', 'THIRD_PARTY.md'):
        shutil.copy2(ROOT / name, destination / name)
    (destination / 'console').mkdir(exist_ok=True)
    for name, path in CONSOLE.items():
        if name == 'ui.js':
            sections = ('common', 'time-sync', 'settings', 'health', 'maintenance', 'render')
            # Complete factories are individually parseable by static analysis.
            source = "'use strict';\n(()=>{\n" + '\n'.join(
                (ROOT / path / (section + '.js')).read_text(encoding='utf-8')
                for section in sections
            ) + """
const common = createConsoleCommon();
const telemetry = { set, duration, plot };
createConsoleClock(common, telemetry);
const settings = createConsoleSettings(common, telemetry);
const health = createConsoleHealth(common, telemetry, settings);
const maintenance = createConsoleMaintenance(common);
createConsoleRenderer(telemetry, health, maintenance);
})();
"""
            (destination / 'console' / name).write_text(source, encoding='utf-8')
        else:
            shutil.copy2(ROOT / path, destination / 'console' / name)
    for optional in ('signika.woff2',):
        p = ROOT / 'web/assets' / optional
        if p.is_file():
            shutil.copy2(p, destination / 'console' / optional)

    members = ['VERSION', 'LICENSE', 'THIRD_PARTY.md', 'install.sh'] + ['console/'+name for name in CONSOLE]
    manifest = {'schema': 1, 'version': (destination/'VERSION').read_text().strip(),
                'files': {name: hashlib.sha256((destination/name).read_bytes()).hexdigest() for name in sorted(members)}}
    (destination/'MANIFEST.json').write_text(json.dumps(manifest, sort_keys=True, indent=2)+'\n')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--documents', type=Path, help='Directory containing the exact release PDF and EPUB')
    args = parser.parse_args()
    build(args.destination, args.documents)
