"""Fixed names and bounded validation for release-matched portable manuals."""
import base64
import hashlib
import json
from pathlib import Path
import re
import urllib.request
import zipfile

REPO = 'jamesvcc/qFT8PiBridge'
FILES = {'qFT8-Pi-Bridge-manual.pdf': 'application/pdf',
         'qFT8-Pi-Bridge-manual.epub': 'application/epub+zip'}
MAX_FILE = 4 * 1024 * 1024


def validate(name, data):
    """Check size and basic format; document rendering is a build-time concern."""
    if name not in FILES or not 0 < len(data) <= MAX_FILE:
        raise ValueError('Invalid manual name or size: ' + name)
    if name.endswith('.pdf'):
        if not data.startswith(b'%PDF-') or b'%%EOF' not in data[-1024:]:
            raise ValueError('Invalid PDF manual')
    else:
        import io
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            if archive.read('mimetype') != b'application/epub+zip':
                raise ValueError('Invalid EPUB manual')


def encode_documents(directory):
    """Encode only the two fixed files; keep the existing package allowlist."""
    result = {}
    for name, mime in FILES.items():
        path = directory / name
        if path.stat().st_size > MAX_FILE:
            raise ValueError('Manual exceeds size limit: ' + name)
        data = path.read_bytes()
        validate(name, data)
        result['/manual/' + name] = (mime, base64.b64encode(data).decode('ascii'))
    return result


def fetch_documents(version, directory):
    """Fetch only the exact version's published manual assets and verify SHA-256."""
    if not re.fullmatch(r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-(alpha|beta|rc)\.(0|[1-9][0-9]*))?', version):
        raise ValueError('Invalid appliance version')
    tag = 'v' + version
    url = f'https://api.github.com/repos/{REPO}/releases/tags/{tag}'
    request = urllib.request.Request(url, headers={'User-Agent': 'qFT8PiBridge', 'Accept': 'application/vnd.github+json'})
    with urllib.request.urlopen(request, timeout=20) as response:
        release = json.loads(response.read(2 * 1024 * 1024))
    if release.get('tag_name') != tag or release.get('draft'):
        raise ValueError('No published manual edition for this version')
    directory.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        url = f'https://github.com/{REPO}/releases/download/{tag}/{name}'
        assets = [a for a in release.get('assets', []) if a.get('name') == name]
        if len(assets) != 1:
            raise ValueError('Manual not published: ' + name)
        asset = assets[0]
        digest = asset.get('digest') or ''
        if asset.get('browser_download_url') != url or not re.fullmatch(r'sha256:[0-9a-f]{64}', digest):
            raise ValueError('Unverified release manual: ' + name)
        with urllib.request.urlopen(url, timeout=30) as response:
            data = response.read(MAX_FILE + 1)
        validate(name, data)
        if hashlib.sha256(data).hexdigest() != digest[7:]:
            raise ValueError('Manual digest mismatch: ' + name)
        (directory / name).write_bytes(data)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('version')
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    fetch_documents(args.version, args.destination)
