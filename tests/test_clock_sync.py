# Reject malformed or expired clock measurements without changing the host clock.
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'console'))
from clock_sync import validate
base={'source':'browser','epoch_ms':1795890000000,'server_mono_ms':100000,'rtt_ms':8,'correction_ms':0}
assert validate(base,101)==1795890001
assert abs(validate(dict(base,source='qft8-rf',correction_ms=-180),101)-1795890000.82)<0.001
for bad in [dict(base,rtt_ms=251),dict(base,epoch_ms=0),dict(base,server_mono_ms=0),dict(base,correction_ms=20),dict(base,source='qft8-rf',correction_ms=7501),dict(base,rtt_ms=float('nan')),dict(base,source='unknown')]:
    try: validate(bad,101)
    except ValueError: pass
    else: raise AssertionError(bad)
print('PASS: clock anchors, sign, source and numeric bounds')

for invalid in (dict(base, source=[]), dict(base, epoch_ms=10**400), dict(base, rtt_ms=float('nan'))):
    try: validate(invalid,101)
    except ValueError: pass
    else: raise AssertionError('Malformed timing accepted')
