#!/usr/bin/env python3
"""Local-only installed component inventory; does not contact external services."""
import hashlib
import json
from pathlib import Path
import subprocess

def collect():
    result=subprocess.run(['dpkg-query','-W','-f','${binary:Package}\t${Version}\n'],capture_output=True,text=True,check=True,timeout=30)
    components=[]
    for row in result.stdout.splitlines():
        name,sep,version=row.partition('\t')
        if sep:
            components.append({'type':'library','name':name,'version':version,
                               'properties':[{'name':'qft8:scope','value':'installed OS package'}]})
    binary=Path('/opt/qft8/qFT8')
    if binary.is_file():
        with binary.open('rb') as stream: digest=hashlib.file_digest(stream,'sha256').hexdigest()
        components.append({'type':'application','name':'qFT8','version':Path('/opt/qft8/VERSION').read_text().strip(),
                           'hashes':[{'alg':'SHA-256','content':digest}],
                           'externalReferences':[{'type':'website','url':'https://github.com/lquesada/qFT8'}]})
    appliance=Path('/usr/local/lib/qft8/APPLIANCE_VERSION')
    metadata={'component':{'type':'application','name':'qFT8 Pi Bridge','version':appliance.read_text().strip() if appliance.is_file() else 'not-installed','licenses':[{'license':{'id':'MIT'}}]}}
    return {'bomFormat':'CycloneDX','specVersion':'1.5','version':1,'metadata':metadata,'components':components}

if __name__=='__main__': print(json.dumps(collect(),indent=2))
