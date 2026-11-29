"""Generate an inventory of the exact appliance release archive (not the installed OS)."""
import argparse
import hashlib
import json
from pathlib import Path
import tarfile
import uuid

def inventory(path):
    components=[]
    with tarfile.open(path,'r:gz') as archive:
        for member in sorted(archive.getmembers(),key=lambda m:m.name):
            if not member.isfile():continue
            with archive.extractfile(member) as stream:
                digest=hashlib.file_digest(stream,'sha256').hexdigest()
            components.append({'type':'file','name':member.name,'hashes':[{'alg':'SHA-256','content':digest}]})
    return {'bomFormat':'CycloneDX','specVersion':'1.5','serialNumber':'urn:uuid:'+str(uuid.uuid4()),
            'version':1,'metadata':{'component':{'type':'application','name':'qFT8 Pi Bridge',
            'licenses':[{'license':{'id':'MIT'}}], 'description':'Appliance compatibility release bundle; excludes upstream qFT8 binary and OS packages'}},
            'components':components}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive',type=Path);p.add_argument('output',type=Path)
    args=p.parse_args()
    args.output.write_text(json.dumps(inventory(args.archive),indent=2)+'\n')
