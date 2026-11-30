#!/usr/bin/python3
# Bounded health history and optional low-voltage shutdown.
"""Independent telemetry; never opens CAT/audio devices."""
import fcntl,json,os,re,sqlite3,subprocess,time,sys,signal
from collections import deque
from pathlib import Path
from settings import load
# Installed console is a subdirectory of the stable helper path.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from qft8_hardware import battery_snapshot
ROOT=Path('/var/lib/qft8')
RUN=Path('/run/qft8-health')
LOCK=Path('/run/lock/qft8-maintenance.lock')
def read(p):
    try:return Path(p).read_text().strip()
    except OSError:return ''
def cmd(*args):
    try:
        p=subprocess.run(args,capture_output=True,text=True,timeout=5)
        return p.stdout.strip() if not p.returncode else None
    except (OSError,subprocess.SubprocessError):return None
def battery(now):
    reading = battery_snapshot('/run/qft8-telemetry/battery.json', now)
    if not reading.get('available'):
        return {}
    return {**reading, 'current': reading['current_ma']}

def audio():
    cards=[]
    for p in sorted(Path('/sys/class/sound').glob('card[0-9]*')):
        try:
            n=int(p.name[4:])
            if not any(x.name.startswith('usb') for x in p.resolve().parents):continue
            streams='\n'.join(read(x) for x in Path(f'/proc/asound/card{n}').glob('stream*'))
            rates=sorted(set(x.strip()[:100] for x in re.findall(r'Rates:\s*([^\n]+)',streams)))
            cards.append({'card':n,'id':read(p/'id'),'capture':bool(list(Path('/dev/snd').glob(f'pcmC{n}D*c'))),'playback':bool(list(Path('/dev/snd').glob(f'pcmC{n}D*p'))),'advertised_rates':rates})
        except (OSError,ValueError):pass
    return cards
def bridge_summary():
    # Bounded journal window, fixed counters only; no raw lines, client IPs or secrets.
    raw=cmd('journalctl','-u','qft8-bridge','-b','-n','300','-o','cat','--no-pager')
    sockets=cmd('ss','-Hnt','state','established','sport = :13498')
    return {'journal_available':raw is not None,
            'connections':None if raw is None else len(re.findall(r'client connected:',raw,re.I)),
            'failsafes':None if raw is None else len(re.findall(r'FAIL-SAFE',raw,re.I)),
            'session_ends':None if raw is None else len(re.findall(r'session of .* ended:',raw,re.I)),
            'tcp_sessions':None if sockets is None else len(sockets.splitlines()),
            'audio_tools':all(__import__('shutil').which(x) for x in ('pactl','parec','pacat'))}

def low(b,c):return b.get('state')=='Discharging' and b.get('voltage',99)<=c['shutdown_v']
def shutdown_due(b,c,since,now):return c['auto_shutdown'] and low(b,c) and since is not None and now-since>=c['shutdown_seconds']
def flags():
    try:return int(cmd('vcgencmd','get_throttled').split('=')[1],16)
    except (AttributeError,IndexError,ValueError):return None
def errors():
    x=cmd('journalctl','-k','-b','-p','warning','--no-pager','-o','cat','-n','250')
    return None if x is None else sum(bool(re.search(r'I/O error|EXT4-fs error|mmc.*(?:timeout|error)|Buffer I/O',l,re.I)) for l in x.splitlines())
def events():
    # Metadata only: never expose raw service messages or credentials.
    text=cmd('journalctl','-b','-p','warning','-u','qft8-bridge','-u','qft8-controller','-u','qft8-network','-u','qft8-update','-u','qft8-admin','-u','qft8-health','-o','json','--no-pager','-n','40')
    result=[]
    for line in (text or '').splitlines():
        try:
            row=json.loads(line)
            result.append({'unit':row.get('_SYSTEMD_UNIT') or 'systemd','priority':row.get('PRIORITY'),'epoch':int(row['__REALTIME_TIMESTAMP'])/1e6})
        except (ValueError,KeyError,TypeError):pass
    return result
def publish(d):
    p=RUN/'status.tmp';p.write_text(json.dumps(d));p.chmod(0o644);os.replace(p,RUN/'status.json')
def flush_history(db, pending):
    if db is None or not pending:
        return
    with db:
        db.executemany('insert into samples(epoch,boot,mono,voltage,current,temp,mah) values(?,?,?,?,?,?,?)', pending)
        db.execute('delete from samples where id < (select max(id)-10079 from samples)')
    pending.clear()

def main():
    ROOT.mkdir(mode=0o755,exist_ok=True)
    boot=read('/proc/sys/kernel/random/boot_id')
    try:
        db=sqlite3.connect(ROOT/'health.sqlite3')
        db.execute('create table if not exists samples (id integer primary key, epoch real, boot text, mono real, voltage real, current real, temp real, mah real)')
        db.commit()
        row=db.execute('select mono,mah from samples where boot=? order by id desc limit 1',(boot,)).fetchone()
    except sqlite3.Error as exc:
        print('History unavailable: '+str(exc),flush=True)
        db=None;row=None
    mah=row[1] if row and 0<=time.monotonic()-row[0]<360 else 0
    prev=None;since=None;last=-60;io=None;recent=[];audio_cache=[];bridge_cache={}
    history=deque(maxlen=1440);pending=[];stopping=False
    def stop(*_):
        nonlocal stopping
        stopping=True
    signal.signal(signal.SIGTERM,stop)
    signal.signal(signal.SIGINT,stop)
    if db is not None:
        history.extend(dict(zip(('time','voltage','current','temp','mah'),x)) for x in reversed(db.execute('select epoch,voltage,current,temp,mah from samples order by id desc limit 1440').fetchall()))
    while not stopping:
        now=time.monotonic();c=load();b=battery(now)
        if low(b,c) and c['auto_shutdown']:since=now if since is None else since
        else:since=None
        if prev and b and 0<now-prev[0]<60 and prev[1]<-20 and b['current']<-20:mah+=-(prev[1]+b['current'])/2*(now-prev[0])/3600
        prev=(now,b['current']) if b else None
        try:temp=int(read('/sys/class/thermal/thermal_zone0/temp'))/1000
        except ValueError:temp=None
        if now-last>=60:
            io=errors();recent=events();audio_cache=audio();bridge_cache=bridge_summary();last=now
            if db is not None:
                try:
                    sample=(time.time(),boot,now,b.get('voltage'),b.get('current'),temp,mah)
                    pending.append(sample)
                    history.append(dict(zip(('time','voltage','current','temp','mah'),(sample[0],*sample[3:]))))
                    if len(pending)>=5:
                        flush_history(db,pending)
                except sqlite3.Error as exc:
                    print('History write unavailable: '+str(exc),flush=True)
                    db.close();db=None;pending.clear()
        publish({'monotonic':now,'audio':audio_cache,'bridge':bridge_cache,'flags':flags(),'storage_errors':io,'mah':round(mah,1),'battery_warning':bool(b and b['state']=='Discharging' and b['voltage']<=c['warning_v']),'shutdown_pending':since is not None,'watchdog_available':Path('/dev/watchdog0').exists(),'history':list(history)[::5]+list(history)[-1:] if history else [],'events':recent})
        if shutdown_due(b,c,since,now) and not Path('/boot/firmware/qft8-safe-mode').exists():
            try:
                with LOCK.open('a') as lock:
                    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                    m=json.loads(read(ROOT/'maintenance.json') or '{}')
                    # The lock is authoritative for appliance workers; a stale
                    # previous-boot job must not suppress battery protection.
                    states=cmd('systemctl','show','-p','ActiveState','--value','qft8-update.service','qft8-appliance-update.service','qft8-appliance-rollback.service')
                    active_job=states is None or any(x.strip() in ('active','activating','deactivating','reloading') for x in states.splitlines())
                    if m.get('phase')!='running' and not active_job and not (ROOT/'activation.json').exists():
                        print('Sustained low voltage; orderly poweroff requested',flush=True)
                        try:
                            flush_history(db,pending)
                        except sqlite3.Error:
                            print('History flush failed; proceeding with battery protection',flush=True)
                        subprocess.run(['systemctl','--no-block','poweroff'],timeout=15,check=True);break
            except (OSError,ValueError,subprocess.SubprocessError):pass
        if not stopping:
            time.sleep(10)
    if db is not None:
        try:flush_history(db,pending)
        finally:db.close()
if __name__=='__main__':main()
