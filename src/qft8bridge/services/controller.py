#!/usr/bin/python3
# Own GPIO, display, WLAN and USB recovery; respect maintenance locks.
"""GPIO buttons, NM mode switching, SH1106 status, and radio USB recovery."""
import fcntl, json, logging, os, subprocess, threading, time, socket, select
from contextlib import contextmanager
import gpiod
from qft8_pages import ButtonMonitor, SystemPages, IdleBrightness
from qft8_hardware import TftDisplay, colour_frame, radio_ports, ups_sample
from qft8_network import needs_hotspot, recovery_enabled
from gpiod.line import Direction, Bias, Value, Edge
from datetime import timedelta
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
log = logging.getLogger('qft8-controller')

# Read the installed version for the yellow OLED heading; show ? if the file cannot be read.
def bridge_heading():
    try:
        with open('/opt/qft8/VERSION', encoding='ascii') as stream:
            version = stream.read(64).strip()
        if not version or not all((part.isdecimal() for part in version.split('.'))):
            raise ValueError('Invalid installed version')
    except (OSError, UnicodeError, ValueError):
        # Keep the display usable if version metadata is missing.
        version = '?'
    return 'qFT8 BRIDGE v' + version

# Read non-secret hardware and Wi-Fi settings from the file created by this installer.
def read_config():
    with open('/etc/qft8/controller.conf', encoding='utf-8') as stream:
        return dict((line.strip().split('=',
            1) for line in stream if line.strip() and (not line.lstrip().startswith('#'))))
CONFIG = read_config()
CHIP = CONFIG.get('GPIO_CHIP', '/dev/gpiochip0')
AP = 'qft8-hotspot'
CLIENT = CONFIG.get('HOME_PROFILE', 'qft8-maintenance')
IF = CONFIG.get('WIFI_IF', 'wlan0')
BUTTON_WIFI = int(CONFIG.get('BUTTON_WIFI', '17'))
BUTTON_SHUT = int(CONFIG.get('BUTTON_SHUT', '27'))
TFT = CONFIG.get('HARDWARE_PROFILE', 'tft') == 'tft' and not os.path.exists('/boot/firmware/qft8-safe-mode')
SAFE_MODE = os.path.exists('/boot/firmware/qft8-safe-mode')
HEADLESS = CONFIG.get('HARDWARE_PROFILE') == 'headless' or SAFE_MODE
WIFI_CONNECT_TIMEOUT = int(CONFIG.get('WIFI_CONNECT_TIMEOUT', '45'))

# Run a system command and return its result to this helper program.
def run(*cmd, timeout=30):
    return subprocess.run(cmd, text=True, capture_output=True, timeout=timeout)

# Ask NetworkManager to change Wi-Fi mode; report an error if it cannot finish.
def nm(*args, timeout=40):
    r = run('nmcli', '--wait', str(timeout), *args, timeout=timeout + 10)
    if r.returncode:
        raise RuntimeError(r.stderr.strip() or r.stdout.strip())
    return r.stdout.strip()

# Find the name of the Wi-Fi profile currently in use.
def active():
    return run('nmcli', '-g', 'GENERAL.CONNECTION', 'device', 'show', IF).stdout.strip()

# Read the IPv4 address assigned to the Wi-Fi interface.
def address():
    return run('nmcli', '-g', 'IP4.ADDRESS', 'device', 'show', IF).stdout.strip()

def network_status():
    """Read connection name and IPv4 addresses in one NetworkManager call."""
    result = run('nmcli', '-g', 'GENERAL.CONNECTION,IP4.ADDRESS', 'device', 'show', IF)
    lines = result.stdout.splitlines() if result.returncode == 0 else []
    return (lines[0], lines[1:]) if lines else ('', [])

# Look for a matching USB device and a serial-port device; this is not an audio or CAT test.
def usb_radio():
    return radio_ports(match=CONFIG.get('RADIO_MATCH', ''))

# Read recent update messages; hide finished messages after 12 seconds and stale ones after 180.
def update_progress():
    try:
        with open('/run/qft8-update/status.json', encoding='utf-8') as stream:
            state = json.load(stream)
        age = time.monotonic() - state['time']
        if 0 <= age < (12 if state.get('done') else 180):
            return state['lines']
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None

# Ask systemd to start an update in the background so the buttons do not wait for the download.
def request_update():
    with maintenance_guard() as acquired:
        if not acquired:
            return False
    try:
        result = run('systemctl', '--no-block', 'start', 'qft8-update.service', timeout=5)
        if result.returncode:
            log.warning('Cannot start update check: %s', result.stderr.strip())
            return False
        else:
            log.info('Client WLAN connected; automatic update check requested')
            return True
    except Exception:
        log.exception('Cannot request update check')
        return False

# Restart after a radio reconnect, unless the updater currently holds the installation lock.
@contextmanager
def maintenance_guard():
    """Same nonblocking lock used by web, package and appliance maintenance."""
    with open('/run/lock/qft8-maintenance.lock', 'a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield False
            return
        # A broker job can reserve an action before its systemd worker acquires
        # the lock. Never start a physical operation in that handoff window.
        try:
            with open('/var/lib/qft8/maintenance.json') as state_file:
                reserved = json.load(state_file).get('phase') == 'running'
        except (OSError, ValueError):
            reserved = False
        # Also cover the systemd handoff after the broker has returned.
        active_workers=run('systemctl','show','-p','ActiveState','--value','qft8-update.service','qft8-appliance-update.service','qft8-appliance-rollback.service',timeout=5)
        worker_busy=active_workers.returncode!=0 or any(x.strip() in ('active','activating','deactivating','reloading') for x in active_workers.stdout.splitlines())
        if reserved or worker_busy or os.path.exists('/var/lib/qft8/activation.json'):
            yield False
            return
        yield True

def bridge_idle():
    """Conservative TCP check; unknown state defers automatic recovery."""
    try:
        result=run('ss','-Hnt','state','established','sport = :13498',timeout=5)
        return result.returncode==0 and not result.stdout.strip()
    except (OSError,subprocess.SubprocessError):
        return False

def restart_radio_bridge():
    # Do not let USB recovery interrupt executable replacement or rollback.
    with maintenance_guard() as acquired:
        if not acquired or not bridge_idle():
            return False
        os.makedirs('/run/qft8-update', mode=0o755, exist_ok=True)
        with open('/run/qft8-update/install.lock', 'a') as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return False
            # Let PipeWire discover the new device before restarting the bridge.
            # Do not reset the bus or interrupt a known connected TCP client.
            if not bridge_idle():return False
            return run('systemctl', 'restart', 'qft8-bridge.service', timeout=20).returncode == 0

# One owner for display writes; other code only queues messages.
class OledStatus:
    """One I2C worker: display failures never block GPIO/network handling."""

    # Prepare the data needed by this object before it is used.
    def __init__(self):
        self.lock = threading.Lock()
        self.wake = threading.Event()
        self.brightness = IdleBrightness(
            int(CONFIG.get('OLED_DIM_AFTER', '0')),
            int(CONFIG.get('OLED_CONTRAST', '96')),
            int(CONFIG.get('OLED_DIM_CONTRAST', '8')), time.monotonic())
        self.frame = (bridge_heading(), ('Starting...', '', '', ''), threading.Event())
        threading.Thread(target=self.worker, name='qft8-oled', daemon=True).start()

    # Restore brightness and tell the caller whether this action woke a dimmed screen.
    def touch(self):
        with self.lock:
            was_dimmed = self.brightness.touch(time.monotonic())
        self.wake.set()
        return was_dimmed

    # Queue the next OLED frame; shutdown messages may wait at most one second for it to appear.
    def show(self, heading, *lines, wait=False):
        painted = threading.Event()
        with self.lock:
            self.frame = (heading, tuple(lines[:4]), painted)
        self.wake.set()
        if wait:
            # A missing screen must not prevent shutdown.
            painted.wait(1.0)

    # Write OLED frames in a separate thread; retry a missing display without stopping button handling.
    def worker(self):
        device = serial = None
        last_frame = None
        last_contrast = None
        retry_at = 0
        battery = ('Battery: unavailable', '')
        next_battery = 0
        while True:
            self.wake.wait(1.0)
            self.wake.clear()
            # Keep UPS telemetry available even if the TFT is disconnected.
            if TFT:
                if time.monotonic() >= next_battery:
                    battery, reading = ups_sample(CONFIG)
                    next_battery = time.monotonic() + 15
                    # Share existing measurements, not I2C access, with the unprivileged web service.
                    try:
                        from pathlib import Path
                        directory = Path('/run/qft8-telemetry')
                        directory.mkdir(mode=0o755, exist_ok=True)
                        temporary = directory / 'battery.tmp'
                        temporary.write_text(json.dumps({'schema': 2, 'lines': battery, 'reading': reading, 'monotonic': time.monotonic()}))
                        temporary.chmod(0o644)
                        os.replace(temporary, directory / 'battery.json')
                    except OSError:
                        log.warning('Could not publish battery telemetry', exc_info=True)
            if time.monotonic() < retry_at:
                continue
            with self.lock:
                heading, lines, painted = self.frame
                contrast = self.brightness.level(time.monotonic())
            try:
                if TFT:
                    if device is None:
                        device = serial = TftDisplay(CONFIG)
                        last_frame = last_contrast = None
                    if contrast != last_contrast:
                        device.contrast(contrast)
                        last_contrast = contrast
                    frame = (heading, lines, battery)
                    if contrast and frame != last_frame:
                        device.display(colour_frame(heading, lines, battery))
                        last_frame = frame
                    painted.set()
                    continue
                if device is None:
                    from luma.core.interface.serial import i2c
                    from luma.oled.device import sh1106
                    from PIL import Image, ImageDraw, ImageFont
                    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf', 9)
                    small_font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf', 8)
                    serial = i2c(port=int(CONFIG.get('OLED_I2C_BUS',
                        '1')),
                        address=int(CONFIG.get('OLED_I2C_ADDRESS',
                        '0x3C'),
                        0))
                    device = sh1106(serial, width=128, height=64, rotate=0)
                    last_contrast = None
                    last_frame = None
                    log.info('SH1106 display connected')
                # Adjust only when needed, even if no displayed text has changed.
                if contrast != last_contrast:
                    device.contrast(contrast)
                    last_contrast = contrast
                if (heading, lines) != last_frame:
                    image = Image.new('1', (128, 64))
                    draw = ImageDraw.Draw(image)
                    # Each text band is clipped so no pixels cross the color boundary.
                    for y, height, text in [(0,
                        16,
                        heading)] + [(16 + i * 12,
                        12,
                        line) for i,
                        line in enumerate(lines)]:
                        band = Image.new('1', (128, height))
                        painter = ImageDraw.Draw(band)
                        label = str(text)
                        line_font = font if painter.textlength(label, font=font) <= 128 else small_font
                        while label and painter.textlength(label, font=line_font) > 128:
                            label = label[:-1]
                        painter.text((0, 0), label, font=line_font, fill=1)
                        image.paste(band, (0, y))
                    device.display(image)
                    last_frame = (heading, lines)
                painted.set()
            except Exception as exc:
                log.warning('Display unavailable; retrying in 30s: %s', exc)
                if serial is not None:
                    try:
                        serial.cleanup()
                    except Exception:
                        pass
                device = serial = None
                retry_at = time.monotonic() + 30

# Watch the two buttons, recover Wi-Fi/radio connections, request updates, and refresh OLED status.
class NullStatus:
    """Display-free appliance: controller logic remains active."""
    def touch(self):
        return False

    def show(self, *args, **kwargs):
        pass

class NullButtons:
    def pending(self, timeout=0):
        time.sleep(timeout)
        return []

@contextmanager
def button_source():
    if HEADLESS:
        yield NullButtons()
        return
    # Edge mode is opt-in until physical gesture tests pass on supported boards.
    edge_mode = CONFIG.get('BUTTON_EDGE_EVENTS', '0') == '1'
    def settings():
        options = dict(direction=Direction.INPUT, bias=Bias.PULL_UP, active_low=True)
        if edge_mode:
            options.update(edge_detection=Edge.BOTH, debounce_period=timedelta(milliseconds=10))
        return gpiod.LineSettings(**options)
    with gpiod.request_lines(CHIP,
        consumer='qft8-controller',
        config={BUTTON_WIFI: settings(), BUTTON_SHUT: settings()}) as io:
        def wait_edges(seconds):
            if io.wait_edge_events(timedelta(seconds=seconds)):
                io.read_edge_events()
        with ButtonMonitor(lambda: io.get_value(BUTTON_WIFI) == Value.ACTIVE,
                           lambda: io.get_value(BUTTON_SHUT) == Value.ACTIVE,
                           wait_edges if edge_mode else None) as buttons:
            yield buttons

def device_events(notify, stop):
    """Optional kernel notifications; periodic recovery remains authoritative."""
    try:
        with socket.socket(socket.AF_NETLINK, socket.SOCK_DGRAM, 15) as sock:
            sock.bind((0, 1))
            while not stop.is_set():
                if not select.select([sock], [], [], 1)[0]:
                    continue
                message, sender = sock.recvfrom(8192)
                if sender[0] != 0:
                    continue
                fields = message.split(b'\0')
                if any(x in fields for x in (b'SUBSYSTEM=tty',b'SUBSYSTEM=usb',b'SUBSYSTEM=sound',b'SUBSYSTEM=net')):
                    notify()
    except OSError:
        log.warning('Device notifications unavailable; retaining periodic recovery')

def main():
    display = NullStatus() if HEADLESS else OledStatus()
    pages = SystemPages(IF, CLIENT) if not HEADLESS else None
    # Page 1 at startup; brief presses cycle through all three.
    current_page = 0
    with button_source() as buttons:
        event_pending = threading.Event()
        if CONFIG.get('DEVICE_EVENTS','0') == '1':
            threading.Thread(target=device_events,args=(event_pending.set,threading.Event()),daemon=True).start()
        last_update_mode = None
        radio_restart_pending = False
        radio_changed_at = 0
        next_recovery = 0
        switching = False
        last_radio = None
        last_poll = 0
        last_status = 0
        last_bridge_check = float("-inf")
        bridge_ok = False
        wifi_mode, ip = '', []
        last_network_check = float('-inf')
        while True:
            actions = buttons.pending(timeout=1.0)
            now = time.monotonic()
            if 'input-error' in actions:
                raise RuntimeError('Button reader stopped; restarting controller')
            # A shutdown request takes priority over pending page/WLAN actions.
            if 'shutdown' in actions:
                with maintenance_guard() as acquired:
                    display.touch()
                    if not acquired:
                        display.show('MAINTENANCE BUSY', 'Shutdown deferred', 'Try again when idle', wait=True)
                        continue
                    display.show('SHUTTING DOWN', 'Shutdown requested', 'Wait for Pi to halt', wait=True)
                    log.warning('Safe shutdown requested after five-second hold')
                    if run('systemctl', '--no-block', 'poweroff', timeout=10).returncode == 0:
                        return
            for action in actions:
                if action == 'wake':
                    display.touch()
                if action == 'page':
                    if display.touch():
                        continue  # First short press restores brightness without changing pages.
                    current_page = (current_page + 1) % 6
                    # Refresh the newly selected page promptly.
                    last_status = 0
            # More than 50 ms through 1000 ms changes a page on release. A three-second
            # hold requests WLAN once. Presses in between have no action.
            if 'wifi' in actions and (not switching) and not recovery_enabled():
                with maintenance_guard() as acquired:
                    if not acquired:
                        display.show('MAINTENANCE BUSY', 'Network switch deferred', 'Try again when idle', wait=True)
                        continue
                    display.touch()
                    switching = True
                    display.show('WLAN SWITCH', 'Changing network...', 'Please wait')
                    try:
                        log.info('Maintenance WLAN requested')
                        if active() == CLIENT:
                            nm('connection', 'up', 'id', AP, 'ifname', IF, timeout=40)
                            continue
                        nm('connection', 'up', 'id', CLIENT, 'ifname', IF, timeout=WIFI_CONNECT_TIMEOUT)
                        if not address():
                            raise RuntimeError('No IPv4 address from DHCP')
                        log.info('Maintenance connected at %s', address())
                    except Exception as e:
                        log.warning('Maintenance failed: %s; restoring AP', e)
                        display.show('WLAN RECOVERY', 'Client failed', 'Restoring access point')
                        try:
                            nm('connection', 'up', 'id', AP, 'ifname', IF, timeout=40)
                        except Exception:
                            log.exception('AP restore failed')
                    finally:
                        switching = False
                        last_network_check = float('-inf')
            # Every eight seconds, check radio presence and recover a lost client connection.
            if event_pending.is_set() or now - last_poll > 8:
                event_pending.clear()
                last_poll = now
                present = usb_radio()
                if last_radio is not None and present != last_radio:
                    log.warning('USB serial candidates changed: %s', present)
                    if present:
                        radio_restart_pending = True
                        radio_changed_at = now
                    else:
                        radio_restart_pending = False
                last_radio = present
                if radio_restart_pending and present and not SAFE_MODE and CONFIG.get('AUTO_RADIO_RECOVERY','0')=='1' and now-radio_changed_at>=5 and now>=next_recovery:
                    next_recovery=now+60
                    if restart_radio_bridge():
                        radio_restart_pending = False
                        log.info('USB reconnect recovery: bridge restarted while no TCP session detected')
                wifi_mode, ip = network_status()
                last_network_check = time.monotonic()
                if not recovery_enabled() and needs_hotspot((wifi_mode, ip)):
                    with maintenance_guard() as acquired:
                        if not acquired:
                            continue
                        # Both a boot-selected client and a manually selected client can fail.
                        # Stay in AP mode after fallback; no background switching to home Wi-Fi.
                        log.warning('No usable WLAN; recovering hotspot')
                        display.show('WLAN RECOVERY', 'Network unavailable', 'Restoring access point')
                        try:
                            nm('connection', 'up', 'id', AP, 'ifname', IF, timeout=40)
                        except Exception:
                            log.exception('AP recovery failed')
            # About once per second, refresh service/network status and the OLED.
            if now - last_status >= 1:
                last_status = now
                # Service state needs less frequent polling than OLED update progress.
                if not HEADLESS and now - last_bridge_check >= 5:
                    last_bridge_check = now
                    bridge_ok = run('systemctl', 'is-active', 'qft8-bridge.service').returncode == 0
                if now - last_network_check >= 5:
                    wifi_mode, ip = network_status()
                    last_network_check = now
                mode = ('RECOVERY MODE' if recovery_enabled() else 'HOME NETWORK' if wifi_mode == CLIENT and ip
                        else 'PORTABLE HOTSPOT' if wifi_mode == AP and ip else 'LAN' if ip else 'OFFLINE')
                # Remember Wi-Fi transitions; check for updates once per client connection with an IP address.
                if wifi_mode != CLIENT:
                    last_update_mode = wifi_mode
                elif ip and last_update_mode != CLIENT:
                    # One check per connection, including a client connection made outside the button.
                    if not recovery_enabled():
                        try:
                            from pathlib import Path
                            auto=json.loads(Path('/etc/qft8/appliance.json').read_text()).get('auto_update',False)
                        except (OSError,ValueError,AttributeError):auto=False
                        if not auto or request_update() is not False:
                            last_update_mode = CLIENT
                display_ip = ip[0].split('/')[0] if ip else 'No IPv4 address'
                radio = 'detected' if last_radio else 'checking' if last_radio is None else 'not detected'
                if HEADLESS:
                    continue
                progress_lines = update_progress()
                # Show update progress in place of ordinary status until the message expires.
                if progress_lines:
                    display.show('qFT8 UPDATE', *progress_lines)
                elif current_page in (1,2):
                    display.show(bridge_heading(), *pages.lines(current_page))
                elif current_page in (3,4,5):
                    from pathlib import Path
                    def load_json(path):
                        try:return json.loads(Path(path).read_text())
                        except (OSError,ValueError):return {}
                    if current_page == 3:
                        h=load_json('/run/qft8-health/status.json')
                        display.show('PORTABLE POWER','Used: '+str(h.get('mah','?'))+' mAh this boot','Warning: '+('LOW BATTERY' if h.get('battery_warning') else 'not indicated'),'Auto shutdown: '+('pending' if h.get('shutdown_pending') else 'not pending'),'See battery below')
                    elif current_page == 4:
                        import datetime
                        clock=load_json('/var/lib/qft8/clock-sync.json')
                        display.show('UTC CLOCK',datetime.datetime.now(datetime.timezone.utc).strftime('%H:%M:%S UTC'),datetime.datetime.now(datetime.timezone.utc).strftime('%d %b %Y'),'Last manual: '+str(clock.get('source','none')),'Verify time in console')
                    else:
                        display.show('CONNECT TO STATION','Mode: '+mode,display_ip,'Portal: port 8080','Use phone or tablet')
                else:
                    display.show(bridge_heading(),
                        'Bridge: ' + ('running' if bridge_ok else 'STOPPED'),
                        'Radio: ' + radio,
                        'WLAN: ' + mode,
                        display_ip)
if __name__ == '__main__':
    main()
