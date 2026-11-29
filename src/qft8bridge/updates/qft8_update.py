#!/usr/bin/python3
# Checksum-verified binary replacement and interruption recovery.
"""On-demand client-WLAN update. Only the controller writes to the OLED."""
import fcntl
import hashlib
import json
import logging
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import tarfile
import tempfile
import time
import urllib.request
from qft8_release import select_release
MAX_ARCHIVE = 256 * 1024 * 1024
MAX_BINARY = 256 * 1024 * 1024
ROOT = Path('/opt/qft8')
STATE = Path('/run/qft8-update')
API = 'https://api.github.com/repos/lquesada/qFT8/releases/latest'
log = logging.getLogger('qft8-update')

# A named error for an interrupted update.
class Cancelled(Exception):
    pass

# A named error recording which old version was restored.
class RolledBack(Exception):

    # Prepare the data needed by this object before it is used.
    def __init__(self, version):
        self.version = version
        super().__init__('Previous executable restored: v' + version)

# Turn a stop request into an error the updater can handle and, if necessary, roll back.
def cancel(signum, frame):
    raise Cancelled('Update cancelled')

# Publish up to four OLED message lines. Replace the whole file so readers never see half a message.
def progress(*lines, done=False):
    STATE.mkdir(mode=0o755, parents=True, exist_ok=True)
    data = dict(lines=list(lines[:4]), time=time.monotonic(), done=done)
    temporary = STATE / 'status.tmp'
    temporary.write_text(json.dumps(data), encoding='utf-8')
    temporary.chmod(0o644)
    os.replace(temporary, STATE / 'status.json')
    if done:
        try:
            history = Path('/var/lib/qft8')
            history.mkdir(mode=0o755, parents=True, exist_ok=True)
            saved = history / 'last-update.tmp'
            with saved.open('w', encoding='utf-8') as stream:
                json.dump(dict(lines=list(lines[:4]), recorded_at=time.time()), stream)
                stream.flush()
                os.fsync(stream.fileno())
            saved.chmod(0o644)
            os.replace(saved, history / 'last-update.json')
        except OSError:
            log.exception('Could not save last update result; update outcome is unchanged')

# Run a Linux command, collect its reply, and stop waiting when its time limit is reached.
def command(*args, timeout=30, check=True):
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=check)

# Check that the Pi is still connected to its saved router Wi-Fi before continuing an update.
def require_client():
    with open('/etc/qft8/controller.conf', encoding='utf-8') as stream:
        config = dict((line.strip().split('=',
            1) for line in stream if line.strip() and (not line.lstrip().startswith('#'))))
    interface = config.get('WIFI_IF', 'wlan0')
    mode = command('nmcli', '-g', 'GENERAL.CONNECTION', 'device', 'show', interface, timeout=5).stdout.strip()
    if mode != config.get('HOME_PROFILE', 'qft8-maintenance'):
        raise RuntimeError('Client WLAN is not connected')

# Convert version text to numbers so 3.30 sorts after 3.9; treat 3.30.0 as 3.30.
def version_key(version):
    if not re.fullmatch('[0-9]+(?:\\.[0-9]+)*', version):
        raise ValueError('Installed version missing or invalid; rerun the installer')
    parts = list(map(int, version.split('.')))
    while len(parts) > 1 and parts[-1] == 0:
        parts.pop()
    return tuple(parts)

# Reject unencrypted download redirects.
class HTTPSOnly(urllib.request.HTTPRedirectHandler):

    # Allow a download to move to another address only if it stays encrypted with HTTPS.
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith('https://'):
            raise ValueError('Refusing non-HTTPS redirect')
        return super().redirect_request(req, fp, code, msg, headers, newurl)

# Open an internet download with a 30-second network timeout.
def response(url):
    request = urllib.request.Request(url,
        headers={'User-Agent': 'qft8-pi-updater',
        'Accept': 'application/vnd.github+json'})
    return urllib.request.build_opener(HTTPSOnly()).open(request, timeout=30)

# Ask the official release server for an update; retry briefly while internet/DNS becomes ready.
def latest():
    # DHCP may precede DNS/internet readiness. Three bounded attempts, no endless loop.
    for attempt in range(3):
        require_client()
        progress('Checking for updates', f'Attempt {attempt + 1}/3', 'Bridge keeps running')
        try:
            with response(API) as stream:
                return select_release(json.load(stream))
        except (OSError, ValueError) as exc:
            if attempt == 2:
                raise
            log.warning('Release lookup failed: %s', exc)
            time.sleep(3)

# Download in small pieces, report progress, and verify the complete file fingerprint.
def download(url, target, expected, version):
    digest = hashlib.sha256()
    received = 0
    last_update = 0
    progress(f'New version: v{version}', 'Downloading: 0%', 'Bridge keeps running')
    with response(url) as stream, target.open('wb') as output:
        total = int(stream.headers.get('Content-Length', '0'))
        if total < 0 or total > MAX_ARCHIVE:
            raise ValueError('Upstream archive exceeds download limit')
        deadline = time.monotonic() + 600
        while True:
            block = stream.read(128 * 1024)
            if not block:
                break
            if received + len(block) > MAX_ARCHIVE or time.monotonic() > deadline:
                raise ValueError('Upstream download size or deadline exceeded')
            output.write(block)
            digest.update(block)
            received += len(block)
            # Limit progress-file writes to roughly twice a second.
            if time.monotonic() - last_update >= 0.5:
                percent = f'{min(100, received * 100 // total)}%' if total else f'{received // 1024} KiB'
                progress(f'New version: v{version}', f'Downloading: {percent}', 'Bridge keeps running')
                last_update = time.monotonic()
        output.flush()
        os.fsync(output.fileno())
    progress(f'New version: v{version}', 'Verifying SHA-256')
    if digest.hexdigest().lower() != expected.lower():
        raise ValueError('Downloaded archive SHA-256 mismatch')

# Read only the expected program from the compressed archive; reject links and unexpected contents.
def extract(archive, target):
    with tarfile.open(archive, 'r:gz') as bundle:
        matches = []
        expanded = 0
        for count, member in enumerate(bundle, 1):
            expanded += member.size
            if count > 10000 or expanded > 512 * 1024 * 1024:
                raise ValueError('Upstream archive expansion limit exceeded')
            if member.name == 'qFT8/qFT8':
                matches.append(member)
        if len(matches) != 1 or not matches[0].isfile() or not 0 < matches[0].size <= MAX_BINARY:
            raise ValueError('Archive does not contain the expected qFT8 executable')
        # Copy this single regular file; never extract archive paths or links.
        with bundle.extractfile(matches[0]) as source, target.open('wb') as output:
            shutil.copyfileobj(source, output)
            output.flush()
            os.fsync(output.fileno())
    target.chmod(0o755)

# Save a readable version-number file and ask Linux to flush its contents to storage.
def save_version(path, version):
    with path.open('w', encoding='ascii') as stream:
        stream.write(version + '\n')
        stream.flush()
        os.fsync(stream.fileno())
    path.chmod(0o644)

# Persist the previous executable and metadata on the same filesystem.
def sync_root():
    fd = os.open(ROOT, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def clear_intent():
    (ROOT / 'update-intent.json').unlink(missing_ok=True)
    sync_root()


def recover_binary():
    """Restore a previous executable and version after interrupted replacement."""
    intent = ROOT / 'update-intent.json'
    if not intent.exists():
        return False
    record = json.loads(intent.read_text())
    if record.get('schema') != 1:
        raise ValueError('Invalid upstream update journal')
    old_version = record['previous_version']
    version_key(old_version)
    backup = ROOT / 'qFT8.previous'
    if not backup.is_file() or backup.is_symlink():
        raise ValueError('Previous executable missing; local recovery required')
    if (ROOT / 'VERSION.previous').read_text().strip() != old_version:
        raise ValueError('Previous executable metadata mismatch')
    with tempfile.TemporaryDirectory(prefix='.recover-', dir=ROOT) as directory:
        staging = Path(directory)
        os.link(backup, staging / 'binary')
        os.replace(staging / 'binary', ROOT / 'qFT8')
        save_version(staging / 'version', old_version)
        os.replace(staging / 'version', ROOT / 'VERSION')
        sync_root()
    clear_intent()
    return True


# Back up the current executable, install the verified candidate, and restore the backup if startup fails.
def install(candidate, version, staging):
    # Controller USB-recovery restarts use this lock too.
    with (STATE / 'install.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        require_client()
        binary = ROOT / 'qFT8'
        metadata = ROOT / 'VERSION'
        backup = ROOT / 'qFT8.previous'
        old_version = metadata.read_text(encoding='ascii').strip()
        backup_link = staging / 'previous'
        # Same filesystem: keep the old executable intact.
        os.link(binary, backup_link)
        os.replace(backup_link, backup)
        save_version(staging / 'VERSION.previous', old_version)
        os.replace(staging / 'VERSION.previous', ROOT / 'VERSION.previous')
        new_metadata = staging / 'VERSION'
        save_version(new_metadata, version)
        intent = staging / 'update-intent.json'
        with intent.open('w') as stream:
            json.dump({'schema': 1, 'previous_version': old_version}, stream)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(intent, ROOT / 'update-intent.json')
        sync_root()
        stopping = replaced = False
        try:
            progress(f'Installing v{version}', 'Restarting bridge...', 'Please wait')
            stopping = True
            command('systemctl', 'stop', 'qft8-bridge.service', timeout=30)
            os.replace(candidate, binary)
            replaced = True
            os.replace(new_metadata, metadata)
            command('systemctl', 'start', 'qft8-bridge.service', timeout=30)
            # This is a service/process check, not proof of CAT/audio operation.
            invocation = command('systemctl',
                'show',
                '-p',
                'InvocationID',
                '--value',
                'qft8-bridge.service').stdout.strip()
            for _ in range(5):
                time.sleep(1)
                command('systemctl', 'is-active', '--quiet', 'qft8-bridge.service', timeout=5)
                if command('systemctl',
                    'show',
                    '-p',
                    'InvocationID',
                    '--value',
                    'qft8-bridge.service').stdout.strip() != invocation:
                    raise RuntimeError('New bridge restarted unexpectedly')
        except Exception as exc:
            # Allow rollback to finish even when systemd sends another termination signal.
            signal.signal(signal.SIGTERM, signal.SIG_IGN)
            progress('Update failed', 'Restoring old version')
            if stopping:
                command('systemctl', 'stop', 'qft8-bridge.service', timeout=25, check=False)
            if replaced:
                os.link(backup, staging / 'restore')
                os.replace(staging / 'restore', binary)
                save_version(new_metadata, old_version)
                os.replace(new_metadata, metadata)
            if stopping:
                command('systemctl', 'start', 'qft8-bridge.service', timeout=25)
            clear_intent()
            raise RolledBack(old_version) from exc
        sync_root()
        clear_intent()
        progress(f'Installed v{version}', 'Bridge is running', done=True)

# Check for a newer version, download and verify it, then install it or report the failure.
def main():
    signal.signal(signal.SIGTERM, cancel)
    signal.signal(signal.SIGINT, cancel)
    try:
        STATE.mkdir(mode=0o755, parents=True, exist_ok=True)
        if (ROOT / 'update-intent.json').exists():
            raise RuntimeError('Interrupted upstream update; reboot with recovery service enabled or recover locally')
        current = (ROOT / 'VERSION').read_text(encoding='ascii').strip()
        version_key(current)
        version, url, checksum = latest()
        # Do nothing if the installed version is already as new or newer.
        if version_key(version) <= version_key(current):
            progress(f'Installed v{current}', 'Already up to date', done=True)
            return 0
        with tempfile.TemporaryDirectory(prefix='.update-', dir=ROOT) as directory:
            staging = Path(directory)
            archive = staging / 'archive.tar.gz'
            candidate = staging / 'qFT8'
            download(url, archive, checksum, version)
            require_client()
            progress(f'New version: v{version}', 'Preparing installation')
            extract(archive, candidate)
            install(candidate, version, staging)
        return 0
    except RolledBack as exc:
        log.exception('Update failed; previous executable restored')
        progress('Update failed', f'Restored v{exc.version}', 'Bridge restarted', done=True)
        return 1
    except Exception:
        log.exception('Automatic update did not complete')
        progress('Update failed/skipped', 'See updater journal', done=True)
        return 1
if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    raise SystemExit(main())
