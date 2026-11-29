"""Exercise real HTTP forwarding and Unix broker validation with a fake job worker."""
from pathlib import Path
import http.client
import json
import socketserver
import tempfile
import threading
from http.server import ThreadingHTTPServer
from unittest.mock import patch
import admin
import status

with tempfile.TemporaryDirectory() as directory:
    root=Path(directory)
    calls=[]
    complete=threading.Event()
    def fake_job(action,payload):
        calls.append((action,payload))
        admin.MUTEX.release()
        complete.set()
    with patch.object(admin,'LOCK',root/'lock'), patch.object(admin,'STATE',root/'state.json'), patch.object(admin.appliance,'JOURNAL',root/'journal'), patch.object(admin,'maintenance_active',return_value=False), patch.object(admin,'job',side_effect=fake_job), patch.object(status,'BROKER',str(root/'socket')):
        with socketserver.UnixStreamServer(str(root/'socket'),admin.Handler) as broker, ThreadingHTTPServer(('127.0.0.1',0),status.Handler) as web:
            threads=[threading.Thread(target=x.serve_forever,daemon=True) for x in (broker,web)]
            for thread in threads:thread.start()
            port=web.server_address[1]
            def request(payload,origin=None):
                conn=http.client.HTTPConnection('127.0.0.1',port,timeout=5)
                conn.request('POST','/api/action',json.dumps(payload),{'Content-Type':'application/json','Origin':origin or f'http://127.0.0.1:{port}'})
                response=conn.getresponse();data=json.loads(response.read());code=response.status;conn.close()
                return code,data
            try:
                assert request({'action':'unknown'})[1]['ok'] is False
                assert request({'action':'save-settings','settings':{'battery_mah':10**100}})[1]['ok'] is False
                assert request({'action':'reboot'},'http://invalid.example')[0]==403
                assert request({'action':'restart-bridge'})[1]['ok'] is True
                assert complete.wait(5)
                assert calls==[('restart-bridge',None)]
            finally:
                web.shutdown();broker.shutdown()
                for thread in threads:thread.join(timeout=5)
print('PASS: real HTTP to Unix broker, invalid actions/settings and permitted request forwarding (no OS operations)')
