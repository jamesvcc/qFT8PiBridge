from settings import validate_install,installation_values
from pathlib import Path
import tempfile
assert validate_install({'WIFI_CONNECT_TIMEOUT':45,'RADIO_MATCH':'IC-7300','TFT_ROTATION':'90'})['WIFI_CONNECT_TIMEOUT']==45
for bad in ({'WIFI_CONNECT_TIMEOUT':True},{'WIFI_CONNECT_TIMEOUT':61},{'RADIO_MATCH':'x\nHOME_PROFILE=bad'},{'BRIDGE_PASSWORD':'secret'},{'TFT_ROTATION':'45'},{}):
    try:validate_install(bad)
    except ValueError:pass
    else:raise AssertionError(bad)
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'controller.conf'
    p.write_text('WIFI_CONNECT_TIMEOUT=30\nRADIO_MATCH=Icom\nBRIDGE_PASSWORD=secret\n')
    values=installation_values(p)
    assert values['WIFI_CONNECT_TIMEOUT']==30 and values['RADIO_MATCH']=='Icom'
    assert 'BRIDGE_PASSWORD' not in values
print('PASS: installation schema and secret exclusion')
