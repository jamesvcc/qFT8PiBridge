# Validate official upstream release metadata and ARM64 asset.
import json
import re
import sys
import urllib.request

# Read the download link supplied by the official release; reject links outside its repository.
def asset_url(asset):
    url = asset.get('browser_download_url', '')
    if not url.startswith('https://github.com/lquesada/qFT8/releases/download/') or any((c.isspace() for c in url)):
        raise ValueError('Invalid official release asset URL')
    return url

# Choose the newest stable ARM64 archive and its published SHA-256 fingerprint.
def select_release(release):
    if release.get('draft') or release.get('prerelease'):
        raise ValueError('Refusing a draft or prerelease')
    assets = release.get('assets', [])
    candidates = []
    # The upstream rolling "main" release contains several versions at once.
    # Compare numeric components: 3.30 is newer than 3.9; ignore beta/RC assets.
    for asset in assets:
        match = re.fullmatch('qFT8-v([0-9]+(?:\\.[0-9]+)*)-linux-arm64\\.tar\\.gz', asset.get('name', ''))
        if match:
            version = match.group(1)
            candidates.append((tuple(map(int, version.split('.'))), version, asset))
    if not candidates:
        raise ValueError('No stable Linux ARM64 qFT8 archive in the latest release')
    _, version, asset = max(candidates, key=lambda item: item[0])
    url = asset_url(asset)
    digest = asset.get('digest') or ''
    if re.fullmatch('sha256:[0-9a-fA-F]{64}', digest):
        checksum = digest.split(':', 1)[1].lower()
    else:
        # Older GitHub assets may lack a digest: use the exact published checksum file.
        sums = [a for a in assets if a.get('name') == f'qFT8-v{version}-SHA256SUMS.txt']
        if len(sums) != 1:
            raise ValueError('No published SHA-256 for the newest ARM64 archive')
        request = urllib.request.Request(asset_url(sums[0]), headers={'User-Agent': 'qft8-pi-installer'})
        with urllib.request.urlopen(request, timeout=30) as response:
            if not response.geturl().startswith('https://'):
                raise ValueError('Checksum download redirected away from HTTPS')
            text = response.read(1024 * 1024).decode('utf-8-sig')
        matches = []
        for line in text.splitlines():
            entry = re.fullmatch('([0-9a-fA-F]{64})[ \\t]+\\*?(.+)', line)
            if entry and entry.group(2) == asset['name']:
                matches.append(entry.group(1).lower())
        if len(matches) != 1:
            raise ValueError('Missing or ambiguous SHA-256 entry for the ARM64 archive')
        checksum = matches[0]
    return (version, url, checksum)

# Read the downloaded release list and print the selected version, URL and checksum for Bash.
def main():
    try:
        with open(sys.argv[1], encoding='utf-8-sig') as stream:
            selection = select_release(json.load(stream))
        print('\n'.join(selection))
    except Exception as exc:
        sys.exit(f'ERROR: Cannot resolve latest verified qFT8 release: {exc}')
if __name__ == '__main__':
    main()
