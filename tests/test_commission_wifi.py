from settings import validate_commission,validate_wifi,COMMISSION_STEPS
assert validate_wifi({'ssid':'Home','password':'password123'})['ssid']=='Home'
assert len(validate_commission(dict.fromkeys(COMMISSION_STEPS,False)))==9
for fn,v in [(validate_wifi,{'ssid':'Home','password':'short'}),(validate_wifi,{'ssid':'bad\nssid','password':'password123'}),(validate_commission,{'tx_swr':True})]:
    try:fn(v)
    except ValueError:pass
    else:raise AssertionError('invalid accepted')

try:validate_wifi({'ssid':'bad\ud800','password':'password123'})
except ValueError:pass
else:raise AssertionError('Invalid Unicode accepted')
