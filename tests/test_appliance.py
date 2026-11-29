# Regression cases for non-secret settings and health logic.
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'console'))
from settings import validate,DEFAULTS
from health import shutdown_due
assert validate({})==DEFAULTS
c=validate({'auto_shutdown':True})
assert not shutdown_due({'state':'Discharging','voltage':3.1},c,0,89)
assert shutdown_due({'state':'Discharging','voltage':3.1},c,0,90)
assert not shutdown_due({'state':'Charging','voltage':3.1},c,0,100)
assert not shutdown_due({},c,0,100)
for bad in [{'battery_mah':0},{'watchdog':1},{'warning_v':3.3,'shutdown_v':3.5},{'unknown':1}]:
    try:validate(bad)
    except ValueError:pass
    else:raise AssertionError(bad)
print('PASS: settings and battery protection validation')
