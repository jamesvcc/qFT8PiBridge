#!/usr/bin/env python3
"""Interactive first-install configuration; no secrets in summaries or logs."""
import getpass
import ipaddress
import os
from pathlib import Path
import re
import shlex
import socket
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / 'config.sh'
sys.path.insert(0, str(ROOT / 'src/qft8bridge/core'))
from settings import RADIOS, validate

PROFILES = ('zero2-tft-ups', 'zero2-headless', 'pi4-headless', 'pi5-headless')


def nm(*args):
    result = subprocess.run(['nmcli', '--escape', 'no', *args], text=True,
                            capture_output=True, timeout=15, check=True)
    return result.stdout.rstrip('\n')


def line(value):
    return bool(value) and not any(ord(c) < 32 or ord(c) == 127 for c in value)


def hostname(value):
    return bool(re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?', value))


def ap_address(value):
    try:
        address = ipaddress.IPv4Address(value)
        private = any(address in ipaddress.IPv4Network(net)
                      for net in ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16'))
        return private and 0 < int(str(address).split('.')[-1]) < 255
    except ValueError:
        return False


def ask(label, default, valid=lambda x: line(x)):
    while True:
        value = input(f'{label} [{default}]: ').strip() or str(default)
        if valid(value):
            return value
        print('Invalid value; try again.')


def number(label, default, lower, upper):
    return int(ask(label, default, lambda x: x.isascii() and x.isdecimal()
                   and lower <= int(x) <= upper))


def yes(label, default=False):
    return ask(label+' (yes/no)', 'yes' if default else 'no',
               lambda x: x.lower() in ('yes', 'no')).lower() == 'yes'


def secret(label, lower, upper=None):
    while True:
        value = getpass.getpass(label+': ')
        if not line(value) or len(value) < lower or (upper is not None and len(value) > upper):
            print('Password length or characters invalid.')
            continue
        if value != getpass.getpass('Confirm '+label.lower()+': '):
            print('Passwords do not match.')
            continue
        return value


def pick(label, choices, default):
    for index, choice in enumerate(choices, 1):
        print(f'  {index}. {choice}')
    return choices[number(label, choices.index(default)+1, 1, len(choices))-1]


def home_profile(interface):
    active = nm('-g', 'GENERAL.CONNECTION', 'device', 'show', interface)
    # Only a local terminal may deliberately establish a new connection.
    # NetworkManager handles the password prompt; do not store home credentials.
    if not os.environ.get('SSH_CONNECTION') and not os.environ.get('SSH_CLIENT') and not os.environ.get('SSH_TTY'):
        if yes('Connect to a new home Wi-Fi SSID now using NetworkManager', False):
            ssid = ask('Home Wi-Fi SSID', '', lambda x: line(x) and len(x.encode())<=32)
            print('NetworkManager may disconnect the current WLAN. Enter its password when requested.')
            subprocess.run(['sudo','nmcli','--ask','device','wifi','connect',ssid,'ifname',interface],check=True)
            active = nm('-g', 'GENERAL.CONNECTION', 'device', 'show', interface)
    choices = []
    for entry in nm('-t', '-f', 'NAME,TYPE', 'connection', 'show').splitlines():
        name, sep, kind = entry.rpartition(':')
        if not sep or kind not in ('wifi', '802-11-wireless') or name in ('qft8-hotspot', 'qft8-maintenance'):
            continue
        if not line(name):
            continue
        mode = nm('-g', '802-11-wireless.mode', 'connection', 'show', 'id', name)
        if mode in ('', '--', 'infrastructure'):
            choices.append(name)
    choices = sorted(set(choices))
    print('\nHome Wi-Fi — existing NetworkManager profiles')
    for name in choices:
        ssid = nm('-g', '802-11-wireless.ssid', 'connection', 'show', 'id', name)
        print(f'  {name}  (SSID: {ssid})'+(' — active' if name == active else ''))
    if not choices:
        raise ValueError('No saved infrastructure Wi-Fi. Configure home Wi-Fi locally with Raspberry Pi Imager or nmtui, then rerun.')
    default = active if active in choices else choices[0]
    name = ask('Home Wi-Fi profile name', default, lambda x: x in choices)
    if active not in choices or not nm('-g', 'IP4.ADDRESS', 'device', 'show', interface):
        raise ValueError('Connect the Pi to a working infrastructure WLAN with IPv4 before installing.')
    if name != active:
        print('Selected profile will be tried after reboot. The current WLAN is not switched now.')
        if not yes('Confirm the selected saved home profile', False):
            raise ValueError('Home profile selection cancelled.')
    return name


def write_config(path, config):
    # Exclusive creation prevents silently overwriting a private configuration.
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600),
                   'w', encoding='utf-8') as output:
        output.write('# Private qFT8 Pi Bridge first-install settings. Do not commit.\n')
        for key, value in config.items():
            output.write(f'{key}={shlex.quote(str(value))}\n')


# Explicit allowlist: new configuration fields are private until reviewed.
REVIEW_FIELDS = (
    'PI_HOSTNAME', 'COUNTRY', 'WIFI_IF', 'HOME_PROFILE', 'AP_SSID',
    'AP_IP', 'WIFI_CONNECT_TIMEOUT', 'BRIDGE_NAME', 'TX_VOLUME',
    'DEVICE_PROFILE', 'UPS_PROFILE', 'RTC_ENABLED', 'PREFERRED_RADIO',
    'BATTERY_MAH', 'OLED_DIM_AFTER', 'AUTO_UPDATE', 'TFT_ROTATION',
    'TFT_Y_OFFSET', 'RADIO_MATCH',
)


def print_review(config):
    for key in REVIEW_FIELDS:
        if key in config:
            print(f'  {key:24} {config[key]}')


def main():
    if os.geteuid() == 0 or not sys.stdin.isatty():
        raise ValueError('Run the wizard interactively as your normal SSH/local user, not root.')
    if CONFIG.exists():
        raise ValueError('config.sh already exists. Edit it privately, or move it to a secure backup before rerunning.')
    print('qFT8 Pi Bridge | First installation\n')
    print('Your home Wi-Fi password remains in NetworkManager. No network is switched by the wizard.')
    current = socket.gethostname().split('.')[0]
    name = ask('Pi hostname (without .local)', current if hostname(current) else 'qFT8', hostname).lower()
    country = ask('Wi-Fi country (two-letter code)', 'GB', lambda x: bool(re.fullmatch('[A-Za-z]{2}', x))).upper()
    interface = ask('Wireless interface', 'wlan0', lambda x: bool(re.fullmatch(r'[A-Za-z0-9_.-]+', x)))
    home = home_profile(interface)
    ap = ask('Portable hotspot SSID', 'qFT8', lambda x: line(x) and 1 <= len(x.encode()) <= 32)
    password = secret('Hotspot WPA password', 8, 63)
    bridge_name = ask('qFT8 bridge name', ap, line)
    bridge_password = secret('Bridge password', 7)
    print('\nHardware profile (headless profiles are experimental)')
    profile = pick('Profile', PROFILES, PROFILES[0])
    tft = profile == PROFILES[0]
    ups = tft and yes('Waveshare UPS HAT (C) fitted', True)
    rtc = yes('DS3231 real-time clock fitted', False)
    radio = pick('Preferred radio label', RADIOS, 'Auto')
    tx_volume = number('qFT8 transmit audio volume (not RF watts)', 100, 0, 100)
    capacity = number('Nominal UPS battery capacity (mAh)', 1000, 100, 20000) if ups else 1000
    timeout = number('Backlight timeout in seconds (0 = always on)', 0, 0, 99999) if tft else 0
    auto = yes('Automatically install upstream qFT8 updates on home Wi-Fi (may interrupt radio use)', False)
    address, wait, rotation, offset, match = '192.168.50.1', 45, 180, 80, ''
    if yes('Configure advanced networking and hardware settings', False):
        address = ask('Hotspot IPv4 address (/24, private range)', address, ap_address)
        wait = number('Home Wi-Fi timeout (seconds)', 45, 5, 60)
        if tft:
            rotation = int(pick('TFT rotation', ('0','90','180','270'), '180'))
            offset = int(pick('TFT RAM Y offset', ('0','80'), '80'))
        match = input('Optional serial-device name substring [any]: ').strip()
        if match and not line(match):
            raise ValueError('Invalid serial-device substring')
    # Avoid a known overlapping subnet; other sites may still have conflicts.
    ap_net = ipaddress.IPv4Network(address+'/24', strict=False)
    for item in nm('-g', 'IP4.ADDRESS', 'device', 'show', interface).splitlines():
        try:
            if ap_net.overlaps(ipaddress.IPv4Interface(item).network):
                raise ValueError('Hotspot subnet overlaps the active home network. Rerun and choose a different private /24.')
        except ipaddress.AddressValueError:
            continue
    validate({'radio': radio, 'battery_mah': capacity, 'display_timeout': timeout, 'auto_update': auto})
    config = {'PI_HOSTNAME': name, 'COUNTRY': country, 'WIFI_IF': interface,
              'HOME_PROFILE': home, 'AP_SSID': ap, 'AP_PASSWORD': password,
              'AP_IP': address, 'WIFI_CONNECT_TIMEOUT': wait, 'BRIDGE_NAME': bridge_name,
              'BRIDGE_PASSWORD': bridge_password, 'TX_VOLUME': tx_volume,
              'DEVICE_PROFILE': profile, 'UPS_PROFILE': 'waveshare-c' if ups else 'none',
              'RTC_ENABLED': int(rtc), 'PREFERRED_RADIO': radio, 'BATTERY_MAH': capacity,
              'OLED_DIM_AFTER': timeout, 'AUTO_UPDATE': int(auto),
              'TFT_ROTATION': rotation, 'TFT_Y_OFFSET': offset, 'RADIO_MATCH': match}
    print('\nReview — passwords are never displayed')
    print_review(config)
    print('  Battery shutdown and watchdog remain OFF until commissioning.')
    if not yes('Create private configuration', False):
        print('Cancelled; no configuration written.')
        return 1
    write_config(CONFIG, config)
    print('Private config.sh created (0600). No system changes made.')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, OSError, subprocess.SubprocessError, EOFError, KeyboardInterrupt) as exc:
        # Do not echo commands or supplied secrets on errors.
        print('Setup stopped: '+(str(exc) if isinstance(exc, ValueError) else 'cancelled or local system command failed'), file=sys.stderr)
        sys.exit(1)
