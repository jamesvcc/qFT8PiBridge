# Display page content and button timing independent of the console.
"""Button timing and five-second hardware statistics for the three OLED pages."""
from collections import deque
import json
import logging
from pathlib import Path
import queue
import re
import shutil
import subprocess
import threading
import time

# Compact time since the Pi booted, not time since the controller was restarted.
def format_uptime(seconds):
    minutes = max(0, int(float(seconds))) // 60
    days, remaining = divmod(minutes, 1440)
    hours, minutes = divmod(remaining, 60)
    return f'{days}d{hours:02}h' if days else f'{hours:02}h{minutes:02}m'

class IdleBrightness:
    """Track user inactivity; ordinary status refreshes must not reset this timer."""
    def __init__(self, delay, normal, dim, now):
        self.delay, self.normal, self.dim = delay, normal, dim
        self.last_action = now

    def level(self, now):
        return self.dim if self.delay > 0 and now - self.last_action >= self.delay else self.normal

    def touch(self, now):
        was_dimmed = self.delay > 0 and now - self.last_action >= self.delay
        self.last_action = now
        return was_dimmed

class PressGesture:
    """Require an initial release; emit one action per deliberate press."""

    # Prepare the data needed by this object before it is used.
    def __init__(self, long_seconds, short=False):
        self.long_seconds = long_seconds
        self.short = short
        self.armed = False
        self.since = None
        self.fired = False

    # Measure each press and emit either a short-release action or one long-hold action.
    def update(self, pressed, now):
        if not pressed:
            duration = None if self.since is None else round((now - self.since) * 1000, 3)
            result = None
            if not self.fired and duration is not None:
                if duration >= self.long_seconds * 1000:
                    result = 'long'
                elif self.short and 50 < duration <= 1000:
                    result = 'short'
            self.armed = True
            self.since = None
            self.fired = False
            return result
        if not self.armed:
            return None
        if self.since is None:
            self.since = now
        if not self.fired and now - self.since >= self.long_seconds:
            self.fired = True
            return 'long'
        return None

class ButtonMonitor:
    """Sample buttons every 10 ms independently of slow network/display commands."""

    # Prepare the data needed by this object before it is used.
    def __init__(self, wifi, shutdown, wait_edges=None):
        self.read_wifi, self.read_shutdown = (wifi, shutdown)
        self.wait_edges = wait_edges
        self.events = queue.Queue()
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self.worker, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *args):
        self.stop.set()
        self.thread.join()

    # Read both GPIO inputs every 10 ms and queue the requested actions.
    def worker(self):
        wifi = PressGesture(3.0, short=True)
        shutdown = PressGesture(5.0, short=True)
        while not self.stop.is_set():
            now = time.monotonic()
            try:
                w = wifi.update(self.read_wifi(), now)
                s = shutdown.update(self.read_shutdown(), now)
                if w:
                    self.events.put('page' if w == 'short' else 'wifi')
                if s:
                    self.events.put('wake' if s == 'short' else 'shutdown')
            except Exception:
                logging.exception('Button input failed')
                self.events.put('input-error')
                return
            if self.wait_edges is None:
                self.stop.wait(0.01)
            else:
                try:
                    # Wake on edges or the next long-hold deadline; bounded stop latency.
                    deadlines = [g.since + g.long_seconds for g in (wifi, shutdown)
                                 if g.since is not None and not g.fired]
                    timeout = max(0, min([1.0] + [d-time.monotonic() for d in deadlines]))
                    self.wait_edges(timeout)
                except Exception:
                    logging.exception('Button edge wait failed')
                    self.events.put('input-error')
                    return

    # Return button actions captured since the controller last checked.
    def pending(self, timeout=0):
        result = []
        if timeout > 0:
            try:
                result.append(self.events.get(timeout=timeout))
            except queue.Empty:
                return result
        while True:
            try:
                result.append(self.events.get_nowait())
            except queue.Empty:
                return result

def cpu_counters(text):
    result = {}
    for line in text.splitlines():
        parts = line.split()
        if parts and re.fullmatch('cpu\\d+', parts[0]):
            # Guest time is already part of user/nice; do not count it twice.
            fields = list(map(int, parts[1:9]))
            if len(fields) >= 5:
                result[int(parts[0][3:])] = (sum(fields), fields[3] + fields[4])
    if not result:
        raise ValueError('No CPU counters')
    return result

class CpuAverage:
    """Use counter differences over a rolling 300-second window, per core."""

    # Prepare the data needed by this object before it is used.
    def __init__(self):
        self.samples = deque()

    # Add CPU counters and calculate the per-core rolling utilization percentages.
    def add(self, now, counters):
        self.samples.append((now, counters))
        cutoff = now - 300
        while len(self.samples) > 2 and self.samples[1][0] <= cutoff:
            self.samples.popleft()
        if len(self.samples) < 2:
            return 'CPU%: collecting...'
        first_time, first = self.samples[0]
        # Interpolate the window boundary if it falls between five-second samples.
        if first_time < cutoff:
            next_time, following = self.samples[1]
            fraction = (cutoff - first_time) / (next_time - first_time)
            first = {core: tuple((a + (b - a) * fraction for a,
                b in zip(value,
                following[core]))) for core,
                value in first.items() if core in following}
        values = []
        for core in sorted(counters):
            if core not in first:
                values.append('?')
                continue
            total = counters[core][0] - first[core][0]
            idle = counters[core][1] - first[core][1]
            if total <= 0 or idle < 0:
                values.append('?')
                continue
            percent = min(100, max(0, 100 * (total - idle) / total))
            values.append(f'{percent:.1f}' if percent < 10 else f'{percent:.0f}')
        return 'CPU%: ' + ' '.join(values)

def memory_line(text):
    values = {line.split(':')[0]: int(line.split()[1]) for line in text.splitlines() if ':' in line}
    total, available = (values['MemTotal'], values['MemAvailable'])
    return f'RAM: {max(0, total - available) // 1024}/{total // 1024}MiB'

# Show the measured ARM clock alongside actual firmware limit flags.
# A low frequency on its own is normal power saving, not evidence of throttling.
def cpu_frequency_line(mhz, flags):
    frequency = '?' if mhz is None else f'{mhz:.0f}'
    if flags is None:
        state = 'STATUS?'
    elif flags & 1:
        state = 'UNDERVOLTAGE!'
    elif flags & 4:
        state = 'THROTTLED!'
    elif flags & 8:
        state = 'TEMP LIMIT!'
    elif flags & 2:
        state = 'CAPPED!'
    elif flags & 0xF0000:
        state = 'PAST LIMIT'
    else:
        state = 'OK'
    return f'CPU: {frequency}MHz {state}'


def system_output(*args):
    return subprocess.run(args, capture_output=True, text=True, check=True, timeout=2).stdout.strip()

class SystemPages:
    """Collect data in a worker, so slow hardware queries do not block buttons."""

    # Prepare the data needed by this object before it is used.
    def __init__(self, interface, home_profile='qft8-maintenance'):
        self.interface = interface
        self.home_profile = home_profile
        self.cpu = CpuAverage()
        self.lock = threading.Lock()
        self.visible_until = 0
        self.wake = threading.Event()
        self.pages = {1: ('CPU%: collecting...',
            'RAM: reading...',
            'Temp: reading...',
            'CPU clock: reading...'),
            2: ('SD: reading...',
            'WLAN: reading...',
            'Last update:',
            'No result recorded')}
        threading.Thread(target=self.worker, daemon=True).start()

    # Return the four cached lines for the selected hardware page.
    def lines(self, page):
        with self.lock:
            idle = time.monotonic() >= self.visible_until
            self.visible_until = time.monotonic() + 10
            if idle:
                self.wake.set()
            return self.pages[page]

    # Read CPU usage, RAM, temperature, CPU clock/throttling, storage, Wi-Fi and update history.
    def collect(self):
        # Each reading fails independently: a missing utility does not hide other data.
        try:
            cpu = self.cpu.add(time.monotonic(), cpu_counters(Path('/proc/stat').read_text()))
        except Exception:
            cpu = 'CPU%: unavailable'
        try:
            memory = memory_line(Path('/proc/meminfo').read_text())
        except Exception:
            memory = 'RAM: unavailable'
        try:
            temp = float(Path('/sys/class/thermal/thermal_zone0/temp').read_text()) / 1000
            temperature = f'Temp: {temp:.1f}°C'
        except Exception:
            temperature = 'Temp: unavailable'
        # Measure the actual ARM clock in Hz, then convert to MHz for the display.
        # Read clock and throttle flags independently so one missing reading does
        # not hide the other. These readings share the five-second refresh cycle.
        try:
            reply = system_output('vcgencmd', 'measure_clock', 'arm')
            match = re.fullmatch(r'frequency\([^)]+\)=(\d+)', reply)
            if match is None or int(match.group(1)) <= 0:
                raise ValueError('Invalid ARM clock reading')
            mhz = int(match.group(1)) / 1000000
        except Exception:
            mhz = None
        try:
            reply = system_output('vcgencmd', 'get_throttled')
            match = re.fullmatch(r'throttled=(0x[0-9a-fA-F]+)', reply)
            if match is None:
                raise ValueError('Invalid throttle status')
            flags = int(match.group(1), 16)
        except Exception:
            flags = None
        clock_status = cpu_frequency_line(mhz, flags)
        try:
            disk = shutil.disk_usage('/')
            # Root filesystem, normally on the SD card; show actual free space.
            storage = f'SD free:{disk.free / 2 ** 30:.1f}/{disk.total / 2 ** 30:.1f}GiB'
        except Exception:
            storage = 'SD: unavailable'
        try:
            mode = system_output('nmcli', '-g', 'GENERAL.CONNECTION', 'device', 'show', self.interface)
            if mode == 'qft8-hotspot':
                wlan = 'WiFi:AP'
            elif mode == self.home_profile:
                # Use NetworkManager's last known signal; do not force a disruptive scan.
                listing = system_output('nmcli',
                    '-t',
                    '-f',
                    'IN-USE,SIGNAL',
                    'device',
                    'wifi',
                    'list',
                    'ifname',
                    self.interface,
                    '--rescan',
                    'no')
                signals = [line.split(':')[1] for line in listing.splitlines() if line.startswith('*:')]
                wlan = f'WiFi:{int(signals[0])}%' if signals else 'WiFi:?'
            else:
                wlan = 'WiFi:off'
        except Exception:
            wlan = 'WiFi:?'
        try:
            uptime = format_uptime(Path('/proc/uptime').read_text().split()[0])
        except Exception:
            uptime = '?'
        # Share one row so both lines of the saved update result remain visible.
        wlan = wlan + ' Up:' + uptime
        try:
            result = json.loads(Path('/var/lib/qft8/last-update.json').read_text())['lines']
            update = tuple(['Last: ' + str(result[0]), str(result[1]) if len(result) > 1 else ''])
        except Exception:
            update = ('Last update:', 'No result recorded')
        with self.lock:
            self.pages = {1: (cpu, memory, temperature, clock_status), 2: (storage, wlan, *update)}

    # Refresh the two hardware-information pages every five seconds.
    def worker(self):
        while True:
            self.wake.clear()
            started = time.monotonic()
            with self.lock:
                interval = 5 if started < self.visible_until else 60
            self.collect()
            self.wake.wait(max(0.1, interval - (time.monotonic() - started)))
