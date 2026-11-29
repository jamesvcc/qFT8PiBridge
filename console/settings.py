import json, math, os
from pathlib import Path
PATH=Path('/etc/qft8/appliance.json')
DEFAULTS={'name':'qFT8','battery_mah':1000,'warning_v':3.4,'shutdown_v':3.25,'shutdown_seconds':90,'auto_shutdown':False,'watchdog':False,'radio':'Auto','display_timeout':0,'auto_update':True}
RADIOS=['Auto','QMX','QMX+','QDX','IC-7300 Mk II','G90 / DE-19','PebbleHF','Other']
def validate(value):
    if not isinstance(value,dict) or set(value)-set(DEFAULTS):raise ValueError('Unknown setting')
    c=dict(DEFAULTS,**value)
    for k in ('auto_shutdown','watchdog','auto_update'):
        if type(c[k]) is not bool:raise ValueError('Invalid '+k)
    for k,lo,hi in [('battery_mah',100,20000),('warning_v',3.3,3.8),('shutdown_v',3.0,3.5),('shutdown_seconds',60,600),('display_timeout',0,99999)]:
        n=c[k]
        if type(n) not in (int,float) or not math.isfinite(n) or not lo<=n<=hi:raise ValueError('Invalid '+k)
        if k in ('battery_mah','shutdown_seconds','display_timeout') and int(n)!=n:raise ValueError('Integer required')
    if c['shutdown_v']>=c['warning_v']:raise ValueError('Shutdown voltage must be below warning')
    if c['radio'] not in RADIOS:raise ValueError('Unknown radio preference')
    if not isinstance(c['name'],str) or not 1<=len(c['name'])<=40 or any(ord(x)<32 for x in c['name']):raise ValueError('Invalid name')
    return c
def load():
    try:return validate(json.loads(PATH.read_text()))
    except (OSError,ValueError):return dict(DEFAULTS)
def save(c):
    c=validate(c);p=PATH.with_suffix('.tmp');p.write_text(json.dumps(c,indent=2)+'\n');p.chmod(0o644);os.replace(p,PATH)
