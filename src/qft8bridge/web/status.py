#!/usr/bin/python3
# Unprivileged HTTP interface, telemetry and fixed broker forwarding.
"""Local qFT8 dashboard; cache hardware queries independently of HTTP."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from collections import deque
from datetime import datetime, timezone
import base64
import json
import logging
import os
import re
import shutil
import socket
import subprocess
import threading
import time
from urllib.parse import urlsplit
from qft8_hardware import radio_ports, battery_snapshot
from qft8_pages import cpu_counters
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'console'))

log = logging.getLogger('qft8-status')
CONFIG_PATH = Path('/etc/qft8/controller.conf')
BATTERY_PATH = Path('/run/qft8-telemetry/battery.json')
UPDATE_PATH = Path('/var/lib/qft8/last-update.json')
PROGRESS_PATH = Path('/run/qft8-update/status.json')
RECOVERY_PATH = Path('/boot/firmware/qft8-recovery')
SERVICES = {'bridge':'qft8-bridge','controller':'qft8-controller','network':'qft8-network','dashboard':'qft8-status','updater':'qft8-update','health':'qft8-health','maintenance':'qft8-admin'}
INTERVAL = 5
IDLE_INTERVAL = 60
VIEWER_LEASE = 20
CONSOLE = Path('/usr/local/lib/qft8/console')
MANUAL_ASSETS = {}  # Generated from canonical Markdown at packaging time.
MANUAL_DOWNLOADS = {}  # Fixed, version-matched PDF/EPUB assets; decoded only when requested.
# Generated metadata overrides this empty map without loading binary payloads.
if 'MANUAL_STREAMS' not in globals():
    MANUAL_STREAMS = {}
MAINTENANCE = Path('/var/lib/qft8/maintenance.json')
BROKER = '/run/qft8-admin/broker.sock'

def read(path, fallback=''):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return fallback

def config():
    return dict(line.split('=', 1) for line in read(CONFIG_PATH).splitlines()
                if '=' in line and not line.lstrip().startswith('#'))

def command(*args):
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=3)
        return result.stdout.strip() if result.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None

def integer(path):
    try:
        return int(read(path))
    except ValueError:
        return None

def cpu_percent(previous, current):
    if previous is None:
        return {}
    values = {}
    for core, (total, idle) in current.items():
        if core not in previous:
            continue
        dt, di = total - previous[core][0], idle - previous[core][1]
        if dt > 0 and 0 <= di <= dt:
            values[str(core)] = round(100 * (dt-di) / dt, 1)
    return values

def memory(text):
    try:
        values = {line.split(':', 1)[0]: int(line.split()[1]) * 1024
                  for line in text.splitlines() if ':' in line}
        total = values['MemTotal']
        return {'total': total, 'used': max(0, total-values['MemAvailable'])}
    except (KeyError, ValueError, IndexError):
        return {}

def json_file(path):
    try:
        value = json.loads(read(path))
        return value if isinstance(value, dict) else {}
    except (ValueError, TypeError):
        return {}

def battery(now):
    return battery_snapshot(BATTERY_PATH, now)

def service_states():
    output = command('systemctl','show','--property=Id,ActiveState',*[v+'.service' for v in SERVICES.values()])
    states = {}
    for block in (output or '').split('\n\n'):
        fields = dict(x.split('=',1) for x in block.splitlines() if '=' in x)
        states[fields.get('Id')] = fields.get('ActiveState')
    return {k:states.get(v+'.service') or 'unknown' for k,v in SERVICES.items()}

def network(cfg):
    interface = cfg.get('WIFI_IF','wlan0')
    profile = command('nmcli','--escape','no','-g','GENERAL.CONNECTION','device','show',interface)
    addresses = command('nmcli','--escape','no','-g','IP4.ADDRESS','device','show',interface)
    gateway = command('nmcli','--escape','no','-g','IP4.GATEWAY','device','show',interface)
    mode = 'Recovery' if RECOVERY_PATH.exists() else 'Portable hotspot' if profile == 'qft8-hotspot' else 'Home network' if profile == cfg.get('HOME_PROFILE','qft8-maintenance') and addresses else 'Other network' if addresses else 'Offline'
    signal = channel = rate = ssid = None
    if profile and profile != '--':
        ssid = command('nmcli','--escape','no','-g','802-11-wireless.ssid','connection','show','id',profile)
    if mode not in ('Portable hotspot','Offline'):
        listing = command('nmcli','-t','-f','IN-USE,SIGNAL,CHAN,RATE','device','wifi','list','ifname',interface,'--rescan','no')
        for line in (listing or '').splitlines():
            if line.startswith('*:'):
                fields = line.split(':',3)
                if len(fields)==4:
                    try:
                        signal,channel,rate = int(fields[1]),int(fields[2]),fields[3]
                    except ValueError:
                        pass
                break
    return {'mode':mode,'profile':profile if profile!='--' else None,'ssid':ssid,'interface':interface,
            'ipv4':addresses.splitlines() if addresses else [],'ap_ip':cfg.get('AP_IP','192.168.50.1'),'gateway':gateway,'signal':signal,'channel':channel,'link_rate':rate,
            'rx_bytes':integer('/sys/class/net/'+interface+'/statistics/rx_bytes'),
            'tx_bytes':integer('/sys/class/net/'+interface+'/statistics/tx_bytes')}

def timestamp(value):
    try:
        return datetime.fromtimestamp(value, timezone.utc).isoformat(timespec='seconds')
    except (TypeError, ValueError, OverflowError, OSError):
        return None

def clock_status(now):
    record=json_file(Path('/var/lib/qft8/clock-sync.json'))
    boot=read('/proc/sys/kernel/random/boot_id')
    stamp=record.get('monotonic')
    same_boot=bool(boot and record.get('boot_id')==boot)
    age=round(now-stamp) if same_boot and isinstance(stamp,(int,float)) and 0<=now-stamp else None
    rtc=Path('/sys/class/rtc/rtc0').exists()
    return {'last':record,'same_boot':same_boot,'age_seconds':age,'rtc_detected':rtc,
            'rtc_name':read('/sys/class/rtc/rtc0/name') if rtc else None}

def health_status(now):
    d=json_file(Path('/run/qft8-health/status.json'))
    stamp=d.get('monotonic')
    return d if isinstance(stamp,(int,float)) and 0<=now-stamp<=45 else {}

def collect(previous, history):
    cfg = config()
    now = time.monotonic()
    try:
        counters = cpu_counters(read('/proc/stat'))
    except (ValueError, IndexError):
        counters = {}
    cores = cpu_percent(previous, counters)
    cpu = round(sum(cores.values())/len(cores),1) if cores else None
    temp = integer('/sys/class/thermal/thermal_zone0/temp')
    temp = round(temp/1000,1) if temp is not None else None
    mem = memory(read('/proc/meminfo'))
    disk = shutil.disk_usage('/')
    services = service_states()
    net = network(cfg)
    b = battery(now)
    rx,tx = net['rx_bytes'],net['tx_bytes']
    traffic = rx+tx if isinstance(rx,int) and isinstance(tx,int) else None
    prev = history[-1] if history else {}
    elapsed = now-prev.get('monotonic',now)
    throughput = round((traffic-prev['traffic'])/elapsed/1024,1) if traffic is not None and isinstance(prev.get('traffic'),int) and traffic>=prev['traffic'] and elapsed>0 else None
    history.append({'time':int(time.time()),'monotonic':now,'cpu':cpu,'temp':temp,
                    'ram':round(100*mem['used']/mem['total'],1) if mem.get('total') else None,
                    'voltage':b.get('voltage'),'current':b.get('current_ma'),'traffic':traffic,'throughput':throughput})
    # Runtime estimate requires at least two minutes of reasonably stable discharge.
    currents=[x['current'] for x in history if isinstance(x.get('current'),(int,float)) and now-x['monotonic']<=120]
    if b.get('available') and b.get('state')=='Discharging' and len(currents)>=18 and all(x < -20 for x in currents):
        average=-sum(currents)/len(currents)
        if max(currents)-min(currents) <= average*.5:
            capacity=json_file(Path('/etc/qft8/appliance.json')).get('battery_mah',1000)
            if isinstance(capacity,(int,float)) and 100<=capacity<=20000:
                b['runtime_hours']=round(b['percent']*capacity/100/average,1)
    stations=json_file(Path('/run/qft8-admin/stations.json'))
    stamp=stations.get('time')
    net['stations']=stations.get('count') if isinstance(stamp,(int,float)) and 0<=now-stamp<45 else None
    update = json_file(UPDATE_PATH)
    progress = json_file(PROGRESS_PATH)
    stamp = progress.get('time')
    current_update = progress.get('lines') if isinstance(stamp,(int,float)) and 0<=now-stamp<180 and not progress.get('done') else None
    try:
        uptime = int(float(read('/proc/uptime').split()[0]))
    except (ValueError, IndexError):
        uptime = None
    ports = radio_ports(match=cfg.get('RADIO_MATCH',''))
    identity=' '.join(x[0] for x in ports).casefold()
    model=next((name for pattern,name in [('qmx+','QRP Labs QMX+'),('qmx','QRP Labs QMX family'),('qdx','QRP Labs QDX'),('ic-7300','Icom IC-7300 family'),('de-19','Xiegu DE-19 interface'),('pebble','PebbleHF interface')] if pattern in identity),None)
    os_release = next((x.split('=',1)[1].strip('"') for x in read('/etc/os-release').splitlines() if x.startswith('PRETTY_NAME=')),None)
    freq = integer('/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq')
    data = {'sampled_at':datetime.now(timezone.utc).isoformat(timespec='seconds'),'interval':INTERVAL,
            'hostname':socket.gethostname(),'version':read('/opt/qft8/VERSION') or None,'previous_version':read('/opt/qft8/VERSION.previous') or None,
            'services':services,'network':net,'battery':b,'maintenance':json_file(MAINTENANCE),
            'clock_sync':clock_status(now),'health':health_status(now),'settings':json_file(Path('/etc/qft8/appliance.json')),'appliance_version':read('/usr/local/lib/qft8/APPLIANCE_VERSION') or None,'appliance_job':json_file(Path('/var/lib/qft8/appliance-job.json')),
            'radio':{'detected':bool(ports),'model':model,'ports':[{'name':name,'device':'/dev/'+port} for name,port in ports],
                     'usb':(command('lsusb') or '').splitlines()},
            'system':{'model':read('/proc/device-tree/model').rstrip('\x00') or None,'os':os_release,'kernel':os.uname().release,
                      'uptime':uptime,'cpu':cpu,'cores':cores,'temperature':temp,'frequency_mhz':round(freq/1000) if freq else None,
                      'memory':mem,'disk':{'total':disk.total,'used':disk.used,'free':disk.free},
                      'clock_sync':command('timedatectl','show','-p','NTPSynchronized','--value'),
                      'rtc':cfg.get('RTC_ENABLED','0')=='1','display_timeout':cfg.get('OLED_DIM_AFTER','0'),
                      'hardware_profile':cfg.get('DEVICE_PROFILE','zero2-tft-ups'),
                      'capabilities':{'tft':cfg.get('HARDWARE_PROFILE','tft')=='tft','ups':cfg.get('UPS_PROFILE')=='waveshare-c','rtc_configured':cfg.get('RTC_ENABLED')=='1'},
                      'safe_mode':Path('/boot/firmware/qft8-safe-mode').exists(),
                      'recovery_service':Path('/usr/local/lib/qft8-recovery.py').is_file(),
                      'low_storage':disk.free<256*1024*1024},
            'update':{'last_result':update.get('lines',[]),'last_at':timestamp(update.get('recorded_at')),'progress':current_update},
            'history':list(history)}
    return data,counters

class Sampler:
    def __init__(self):
        self.lock = threading.Lock()
        self.latest = None
        self.history = deque(maxlen=120)
        self.wake = threading.Event()
        self.viewer_until = 0
    def interval(self, now):
        return INTERVAL if now < self.viewer_until else IDLE_INTERVAL
    def loop(self):
        previous = None
        while True:
            self.wake.clear()
            start = time.monotonic()
            with self.lock:
                interval = self.interval(start)
            try:
                data,previous = collect(previous,self.history)
                data['interval'] = interval
                with self.lock:
                    self.latest = (time.monotonic(), data)
            except Exception:
                log.exception('Telemetry sample failed')
            self.wake.wait(max(1,interval-(time.monotonic()-start)))
    def snapshot(self):
        with self.lock:
            now = time.monotonic()
            was_idle = self.interval(now) == IDLE_INTERVAL
            self.viewer_until = now + VIEWER_LEASE
            if was_idle:
                self.wake.set()
            if self.latest is None:
                return None
            stamp,data = self.latest
            return dict(data, age_seconds=round(time.monotonic()-stamp,1))

HTML = (Path(__file__).resolve().parent / 'console' / 'index.html').read_text(encoding='utf-8')
CSS = (Path(__file__).resolve().parent / 'console' / 'base.css').read_text(encoding='utf-8')
JS = (Path(__file__).resolve().parent / 'console' / 'app.js').read_text(encoding='utf-8')

# Literal headers avoid passing request-derived strings to the HTTP serializer.
def attachment_header(filename):
    if filename == 'qFT8-Pi-Bridge-manual.pdf':
        return 'attachment; filename="qFT8-Pi-Bridge-manual.pdf"'
    if filename == 'qFT8-Pi-Bridge-manual.epub':
        return 'attachment; filename="qFT8-Pi-Bridge-manual.epub"'
    raise ValueError('Unsupported download filename')


class Handler(BaseHTTPRequestHandler):
    def send_data(self, status, mime, data, filename=None):
        disposition = attachment_header(filename) if filename is not None else None
        self.send_response(status)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(data)))
        if disposition is not None:
            self.send_header('Content-Disposition', disposition)
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; font-src 'self'; manifest-src 'self'; worker-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError,ConnectionResetError):
            pass
    def stream_manual(self, path):
        mime, encoded_length = MANUAL_STREAMS[path]
        disposition = attachment_header(path.rsplit('/', 1)[-1])
        # Read fixed, verified release source; no client-controlled filesystem path.
        with Path(__file__).open('rb') as source:
            marker = ('# manual-begin '+path+'\n').encode()
            for line in source:
                if line == marker:
                    break
            else:
                self.send_data(404,'text/plain',b'Manual unavailable')
                return
            first = source.readline()
            if not first.startswith(b'# manual-data '):
                self.send_data(404,'text/plain',b'Manual unavailable')
                return
            # Determine exact binary length from final base64 chunk without retaining payload.
            start = source.tell()-len(first)
            last = first
            for line in source:
                if not line.startswith(b'# manual-data '):
                    break
                last = line
            padding = len(last.strip())-len(last.strip().rstrip(b'='))
            length = encoded_length//4*3-padding
            source.seek(start)
            self.send_response(200)
            self.send_header('Content-Type',mime)
            self.send_header('Content-Length',str(length))
            self.send_header('Content-Disposition',disposition)
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('X-Frame-Options','DENY')
            self.send_header('Referrer-Policy','no-referrer')
            self.send_header('Content-Security-Policy',"default-src 'none'; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers()
            try:
                for line in source:
                    if not line.startswith(b'# manual-data '):
                        break
                    self.wfile.write(base64.b64decode(line[14:].strip(),validate=True))
            except (BrokenPipeError,ConnectionResetError):
                pass
    def do_GET(self):
        path = urlsplit(self.path).path
        if path in MANUAL_DOWNLOADS:
            mime,encoded = MANUAL_DOWNLOADS[path]
            self.send_data(200,mime,base64.b64decode(encoded),filename=path.rsplit('/',1)[-1])
        elif path in MANUAL_STREAMS:
            self.stream_manual(path)
        elif path in MANUAL_ASSETS:
            mime,body = MANUAL_ASSETS[path]
            self.send_data(200,mime,body.encode('utf-8'))
        elif path == '/api/time':
            # Pair wall and monotonic clocks near response creation; no sampler delay.
            mono=time.monotonic_ns()/1e6
            epoch=time.time_ns()/1e6
            self.send_data(200,'application/json',json.dumps({'epoch_ms':epoch,'mono_ms':mono}).encode())
        elif path == '/api/install-settings':
            from settings import INSTALL_SCHEMA
            try:
                with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as sock:
                    sock.settimeout(8);sock.connect(BROKER);sock.sendall(b'{"action":"read-install-settings"}\n')
                    with sock.makefile('rb') as stream:data=json.loads(stream.readline(16384))
                if not data.get('ok'):raise ValueError()
                data['fields']=INSTALL_SCHEMA
                self.send_data(200,'application/json',json.dumps(data).encode())
            except (OSError,ValueError):
                self.send_data(503,'application/json',b'{"error":"Installed settings unavailable"}')
        elif path == '/api/settings-schema':
            try:
                from settings import SCHEMA,load
                data={'fields':SCHEMA,'values':load()}
                self.send_data(200,'application/json',json.dumps(data).encode())
            except ImportError:
                self.send_data(503,'application/json',b'{"error":"Settings schema unavailable"}')
        elif path == '/health':
            self.send_data(200,'text/plain; charset=utf-8',b'OK\n')
        elif path == '/api/status':
            data = self.server.sampler.snapshot()
            self.send_data(200 if data else 503,'application/json; charset=utf-8',json.dumps(data or {'error':'Sampling'}).encode())
        elif path in ('/','/style.css','/app.js'):
            mime,body = {'/':('text/html',HTML),'/style.css':('text/css',CSS),'/app.js':('text/javascript',JS)}[path]
            self.send_data(200,mime+'; charset=utf-8',body.encode())
        elif path in ('/theme.css','/ui.js','/manifest.json','/icon.svg','/sw.js','/signika.woff2'):
            types={'/theme.css':'text/css','/ui.js':'text/javascript','/manifest.json':'application/manifest+json','/icon.svg':'image/svg+xml','/sw.js':'text/javascript','/signika.woff2':'font/woff2'}
            try:
                data=(CONSOLE/path[1:]).read_bytes()
                self.send_data(200,types[path],data)
            except OSError:
                self.send_data(404,'text/plain',b'Not found')
        else:
            self.send_data(404,'text/plain; charset=utf-8',b'Not found\n')
    def do_POST(self):
        if self.path!='/api/action':
            self.send_data(404,'application/json',b'{"error":"Unknown endpoint"}'); return
        origin=self.headers.get('Origin','')
        if origin.lower()!='http://'+self.headers.get('Host','').lower() or self.headers.get('Content-Type')!='application/json':
            self.send_data(403,'application/json',b'{"error":"Invalid request origin"}'); return
        try:
            length=int(self.headers.get('Content-Length','0'))
            if not 0<length<=3072: raise ValueError()
            self.connection.settimeout(5)
            data=json.loads(self.rfile.read(length))
            action=data.get('action')
            if not isinstance(action,str) or len(action)>32: raise ValueError()
            request=json.dumps({'action':action,'timing':data.get('timing') if action=='sync-clock' else None,'settings':data.get('settings') if action in ('save-settings','save-install-settings','create-wifi-profile','save-commissioning') else None}).encode()+b'\n'
            with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as sock:
                sock.settimeout(5); sock.connect(BROKER); sock.sendall(request)
                with sock.makefile('rb') as stream: result=stream.readline(8192)
            self.send_data(200,'application/json',result)
        except (ValueError,AttributeError,OSError):
            self.send_data(400,'application/json',b'{"error":"Invalid request or maintenance broker unavailable"}')
    def log_message(self, format, *args):
        pass

def main():
    logging.basicConfig(level=logging.INFO)
    sampler=Sampler()
    threading.Thread(target=sampler.loop,daemon=True).start()
    server=ThreadingHTTPServer(('0.0.0.0',8080),Handler)
    server.sampler=sampler
    server.serve_forever()

if __name__ == '__main__':
    main()
