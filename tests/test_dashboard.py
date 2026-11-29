# Check generated dashboard telemetry and routes.
"""Offline regression tests for dashboard calculations and HTTP routes."""
import json
import tempfile
from pathlib import Path
from unittest.mock import patch
import status
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import threading

assert status.cpu_percent(None,{0:(100,50)}) == {}
assert status.cpu_percent({0:(100,50)},{0:(200,75)}) == {'0':75.0}
assert status.cpu_percent({0:(100,50)},{0:(100,50)}) == {}
assert status.memory('MemTotal: 1000 kB\nMemAvailable: 250 kB') == {'total':1024000,'used':768000}
assert status.memory('') == {}
with tempfile.TemporaryDirectory() as directory:
    p=Path(directory)/'battery.json'
    p.write_text(json.dumps({'monotonic':100,'lines':['Battery: ~63%  3.75V','Discharging  -51mA']}))
    with patch.object(status,'BATTERY_PATH',p):
        b=status.battery(110)
        assert b['available'] and b['percent']==63 and b['current_ma']==-51
        assert not status.battery(160)['available']
        p.write_text(json.dumps({'monotonic':100,'reading':{'voltage':3.8,'current_ma':-250.4,'percent':67,'state':'Discharging','low':False}}))
        assert status.battery(110)['current_ma']==-250.4
        assert not status.battery(160)['available']
assert '/api/status' in status.JS and 'HADARS' not in status.HTML and 'qFT8 Station Console' in status.HTML and '#E67202' in status.CSS
server=ThreadingHTTPServer(('127.0.0.1',0),status.Handler)
server.sampler=status.Sampler()
thread=threading.Thread(target=server.serve_forever,daemon=True)
thread.start()
try:
    for path,expected in [('/',200),('/style.css',200),('/app.js',200),('/health',200),('/api/status',503),('/unknown',404),('/manual/',200),('/manual/time/',200),('/manual/search.json',200),('/manual/assets/gpio.svg',200),('/manual/../api/status',404),('/manual/no-such-file',404)]:
        conn=HTTPConnection('127.0.0.1',server.server_port,timeout=3)
        conn.request('GET',path)
        response=conn.getresponse()
        assert response.status==expected
        assert response.getheader('Cache-Control')=='no-store'
        body=response.read()
        if path=='/manual/':
            assert b'Back to console' in body and b'OFFLINE USER MANUAL' in body
        if path=='/manual/search.json':
            index = json.loads(body)
            # Compare the served index to the actual generated manual, not a historical count.
            assert index == json.loads(status.MANUAL_ASSETS['/manual/search.json'][1])
            assert len(index) >= 18
        conn.close()
finally:
    server.shutdown()
    server.server_close()
print('PASS: dashboard telemetry calculations, stale battery data and HTTP routes.')
