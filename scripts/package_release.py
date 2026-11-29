#!/usr/bin/env python3
"""Build a deterministic appliance archive from the canonical generated manifest."""
import argparse
import gzip
import io
import json
from pathlib import Path
import tarfile
from build_compat import build

def package(source, output):
    manifest=json.loads((source/'MANIFEST.json').read_text())
    names=sorted(set(manifest['files'])|{'MANIFEST.json'})
    with output.open('wb') as raw, gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as compressed:
        with tarfile.open(fileobj=compressed,mode='w',format=tarfile.USTAR_FORMAT) as archive:
            for name in names:
                data=(source/name).read_bytes()
                item=tarfile.TarInfo(name)
                item.size=len(data)
                item.mode=0o755 if name=='install.sh' else 0o644
                item.mtime=0
                archive.addfile(item,io.BytesIO(data))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('archive',type=Path)
    p.add_argument('--documents', type=Path)
    args=p.parse_args()
    build(args.directory, args.documents)
    package(args.directory,args.archive)
