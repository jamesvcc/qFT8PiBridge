from settings import validate_install,installation_values
from pathlib import Path
import tempfile
assert validate_install({'WIFI_CONNECT_TIMEOUT':45,'RADIO_MATCH':'IC-7300','TFT_ROTATION':'90'})['WIFI_CONNECT_TIMEOUT']==45
for bad in ({'WIFI_CONNECT_TIMEOUT':True},{'WIFI_CONNECT_TIMEOUT':61},{'RADIO_MATCH':'x\nHOME_PROFILE=bad'},{'BRIDGE_PASSWORD':'short'},{'TFT_ROTATION':'45'},{}):
    try:validate_install(bad)
    except ValueError:pass
    else:raise AssertionError(bad)
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'controller.conf'
    p.write_text('WIFI_CONNECT_TIMEOUT=30\nRADIO_MATCH=Icom\nBRIDGE_PASSWORD=valid-long-secret\nAP_PASSWORD=valid-hotspot-secret\n')
    values=installation_values(p)
    assert values['WIFI_CONNECT_TIMEOUT']==30 and values['RADIO_MATCH']=='Icom'
    assert values['BRIDGE_PASSWORD']=='' and values['AP_PASSWORD']==''
print('PASS: installation schema and secret exclusion')

assert validate_install({'PI_HOSTNAME':'qft8-icom','AP_IP':'192.168.50.1','TX_VOLUME':70,'HOME_PROFILE':'Home'})['TX_VOLUME']==70
for bad in ({'PI_HOSTNAME':'bad host'},{'AP_IP':'8.8.8.8'},{'AP_IP':'192.168.50.0'},{'TX_VOLUME':101},{'AP_SSID':'x'*33},{'HOME_PROFILE':'qft8-hotspot'}):
    try:validate_install(bad)
    except ValueError:pass
    else:raise AssertionError(bad)

assert validate_install({'BRIDGE_PASSWORD':'','AP_PASSWORD':''})=={}
assert validate_install({'BRIDGE_PASSWORD':'a new password','AP_PASSWORD':'hotspot123'})['AP_PASSWORD']=='hotspot123'

for key in ('AP_SSID','BRIDGE_PASSWORD'):
    try:validate_install({key:'valid\ud800value'})
    except ValueError:pass
    else:raise AssertionError('Invalid Unicode accepted')

assert validate_install({'AUTO_RADIO_RECOVERY':'1'})=={'AUTO_RADIO_RECOVERY':'1'}
assert installation_values(Path('/nonexistent/qft8.conf'))['AUTO_RADIO_RECOVERY']=='0'
