# Select saved home WLAN or portable hotspot.
"""Explicit boot network selection and bounded recovery, independent of GPIO."""
import logging
import subprocess
from pathlib import Path

CLIENT = 'qft8-maintenance'
AP = 'qft8-hotspot'
log = logging.getLogger('qft8-network')

def connected(profile, state):
    name, addresses = state
    return name == profile and any(addresses)

def recovery_enabled():
    """A marker on the Mac-readable boot partition disables custom Wi-Fi management."""
    return Path('/boot/firmware/qft8-recovery').exists() or Path('/boot/firmware/qft8-safe-mode').exists()

def needs_hotspot(state):
    """Never replace a usable active profile, including OS recovery connections."""
    name, addresses = state
    return not (name and name != '--' and any(addresses))

def select_network(activate, status, timeout, prefer_client=True, client=CLIENT):
    """Try the saved router once, require IPv4, then activate the hotspot."""
    if prefer_client:
        try:
            if connected(client, status()) or (activate(client, timeout) and connected(client, status())):
                return client
        except (OSError, subprocess.SubprocessError, RuntimeError) as exc:
            log.warning('Client connection failed: %s', exc)
    try:
        if connected(AP, status()) or (activate(AP, 30) and connected(AP, status())):
            return AP
    except (OSError, subprocess.SubprocessError, RuntimeError) as exc:
        log.warning('Hotspot connection failed: %s', exc)
    return None

def main():
    logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
    config = dict(line.split('=', 1) for line in Path('/etc/qft8/controller.conf').read_text().splitlines()
                  if '=' in line and not line.lstrip().startswith('#'))
    interface = config.get('WIFI_IF', 'wlan0')
    client = config.get('HOME_PROFILE', CLIENT)
    if recovery_enabled():
        log.warning('Recovery marker present: leaving network management to Raspberry Pi OS')
        return 0
    timeout = int(config.get('WIFI_CONNECT_TIMEOUT', '45'))
    def status():
        result = subprocess.run(['nmcli', '-g', 'GENERAL.CONNECTION,IP4.ADDRESS', 'device', 'show', interface],
                                text=True, capture_output=True, timeout=5)
        lines = result.stdout.splitlines() if result.returncode == 0 else []
        return (lines[0], lines[1:]) if lines else ('', [])
    def activate(profile, seconds):
        log.info('Activating %s (timeout %ss)', profile, seconds)
        result = subprocess.run(['nmcli', '--wait', str(seconds), 'connection', 'up', 'id', profile,
                                 'ifname', interface], text=True, capture_output=True, timeout=seconds+5)
        if result.returncode:
            # nmcli is not passed credentials here; log its diagnostic, not the saved profile.
            log.warning('%s activation failed (exit %s): %s', profile, result.returncode,
                        (result.stderr or result.stdout).strip()[:600])
        return result.returncode == 0
    # Do not rescan or reactivate a working home connection.
    if connected(client, status()):
        log.info('Existing home connection already active: %s', client)
        return 0
    # NetworkManager can be running before Wi-Fi firmware/scan results are ready.
    try:
        scan = subprocess.run(['nmcli', '--wait', '10', 'device', 'wifi', 'rescan', 'ifname', interface],
                              capture_output=True, text=True, timeout=15)
        if scan.returncode:
            log.info('Initial Wi-Fi scan not ready: %s', scan.stderr.strip()[:300])
    except (OSError, subprocess.SubprocessError) as exc:
        log.info('Initial Wi-Fi scan unavailable: %s', exc)
    mode = select_network(activate, status, timeout, prefer_client=True, client=client)
    if mode is None:
        log.error('Neither network is available; controller will retry hotspot recovery')
        return 1
    log.info('Selected %s', mode)
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
