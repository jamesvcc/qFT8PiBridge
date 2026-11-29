"""Verify packaged binary manuals are byte-identical to the release downloads."""
import argparse
import ast
import base64
from pathlib import Path
import re
import tarfile
from manual_files import FILES, validate

def verify(archive, documents):
    with tarfile.open(archive, 'r:gz') as bundle:
        with bundle.extractfile('install.sh') as stream:
            source=stream.read().decode('utf-8')
    match=re.search(r"cat > /usr/local/lib/qft8/status.py <<'PY'\n(.*?)\nPY", source, re.S)
    if not match:
        raise ValueError('Generated status helper missing')
    assignments={node.targets[0].id: ast.literal_eval(node.value)
                 for node in ast.parse(match[1]).body
                 if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
                 and node.targets[0].id in ('MANUAL_DOWNLOADS','MANUAL_ASSETS')}
    downloads=assignments['MANUAL_DOWNLOADS']
    if not downloads:
        for route, payload in re.findall(r'^# manual-begin (.+)\n((?:# manual-data [A-Za-z0-9+/=]+\n)+)# manual-end
    if set(downloads) != {'/manual/'+name for name in FILES}:
        raise ValueError('Missing or unexpected portable manual')
    for name,mime in FILES.items():
        route='/manual/'+name
        declared,encoded=downloads[route]
        data=base64.b64decode(encoded,validate=True)
        validate(name,data)
        if declared != mime or data != (documents/name).read_bytes():
            raise ValueError('Packaged manual differs from release asset: '+name)
        if route not in assignments['MANUAL_ASSETS']['/manual/'][1]:
            raise ValueError('Missing offline download link: '+name)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive',type=Path)
    parser.add_argument('documents',type=Path)
    args=parser.parse_args()
    verify(args.archive,args.documents)
    print('PASS: embedded PDF and EPUB exactly match release files')
,match[1],re.M):
            name=route.rsplit('/',1)[-1]
            downloads[route]=(FILES[name],''.join(line[14:] for line in payload.splitlines()))
    if set(downloads) != {'/manual/'+name for name in FILES}:
        raise ValueError('Missing or unexpected portable manual')
    for name,mime in FILES.items():
        route='/manual/'+name
        declared,encoded=downloads[route]
        data=base64.b64decode(encoded,validate=True)
        validate(name,data)
        if declared != mime or data != (documents/name).read_bytes():
            raise ValueError('Packaged manual differs from release asset: '+name)
        if route not in assignments['MANUAL_ASSETS']['/manual/'][1]:
            raise ValueError('Missing offline download link: '+name)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive',type=Path)
    parser.add_argument('documents',type=Path)
    args=parser.parse_args()
    verify(args.archive,args.documents)
    print('PASS: embedded PDF and EPUB exactly match release files')
