"""Serve the actual generated portal with a fake sampler and no root operations."""
import importlib
import json
import sys
import tempfile
from datetime import datetime, timezone
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
from build_compat import HELPERS, build, helper

class Fixture:
    def snapshot(self):
        return {
            'hostname':'qft8-fixture','sampled_at':datetime.now(timezone.utc).isoformat(),
            'age_seconds':0,'version':'1.2.3','appliance_version':(ROOT/'VERSION').read_text().strip(),
            'services':{k:'active' for k in ['bridge','controller','network','dashboard','health','maintenance']} | {'updater':'inactive'},
            'network':{'mode':'Home network','ipv4':['127.0.0.1'],'ssid':'Fixture','signal':90},
            'battery':{'available':True,'state':'Discharging','voltage':3.8,'current_ma':-200,'percent':67,'low':False,'age':2},
            'system':{'model':'Simulated Pi','os':'Trixie','kernel':'test','clock_sync':'yes','cpu':12,'cores':{'0':12},'temperature':43,
                      'memory':{'total':500000000,'used':150000000},'disk':{'total':1000000000,'used':100000000,'free':900000000},
                      'uptime':3600,'display_timeout':'0'},
            'radio':{'detected':True,'ports':[{'name':'QMX','device':'/dev/test'}],'model':'QMX','usb':['Fixture USB']},
            'update':{'last_result':['Already current']},'history':[],
            'health':{'monotonic':1,'audio':[{'id':'QMX','capture':True,'playback':True}],'history':[],'flags':0,'storage_errors':0},
            'maintenance':{'phase':'idle'},'settings':{},'clock_sync':{}
        }

with tempfile.TemporaryDirectory() as d:
    directory=Path(d)
    build(directory/'bundle')
    for name in HELPERS:
        (directory/name).write_text(helper(name))
    sys.path.insert(0,str(directory))
    sys.path.insert(0,str(directory/'bundle/console'))
    status=importlib.import_module('status')
    status.CONSOLE=directory/'bundle/console'

    class Handler(status.Handler):
        def do_GET(self):
            if self.path=='/api/install-settings':
                from settings import INSTALL_SCHEMA
                values={k:v['default'] for k,v in INSTALL_SCHEMA.items()}
                values.update(PI_HOSTNAME='qft8-fixture',HOME_PROFILE='Fixture',AP_SSID='qFT8',AP_IP='192.168.50.1',BRIDGE_NAME='qFT8')
                self.send_data(200,'application/json',json.dumps({'ok':True,'fields':INSTALL_SCHEMA,'values':values,'profiles':['Fixture','Other'], 'restore_available':True}).encode())
                return
            super().do_GET()
        def do_POST(self):
            length=int(self.headers.get('Content-Length','0'))
            data=json.loads(self.rfile.read(length))
            self.send_data(200,'application/json',json.dumps({'ok':True,'job_id':'fixture','action':data.get('action')}).encode())

    server=ThreadingHTTPServer(('127.0.0.1',8765),Handler)
    server.sampler=Fixture()
    server.serve_forever()
