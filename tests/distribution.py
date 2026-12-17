# =============================================================================
#  qFT8PiBridge
#  Raspberry Pi Appliance for qFT8 Bridge
# =============================================================================
#
#  Copyright (C) 2026 James Currie-Cathey (G5JCC)
#
#  SPDX-License-Identifier: GPL-3.0-or-later
#
#  This program is free software: you can redistribute it and/or modify
#  it under the terms of the GNU General Public License as published by
#  the Free Software Foundation, either version 3 of the License, or
#  (at your option) any later version.
#
#  This program is distributed in the hope that it will be useful,
#  but WITHOUT ANY WARRANTY; without even the implied warranty of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
#
#  See the LICENSE file for the full licence terms.
#
#  Project:     https://github.com/jamesvcc/qFT8PiBridge
#  Author:      James Currie-Cathey (G5JCC)
#  Maintainer:  James Currie-Cathey (G5JCC)
#
#  Purpose:     Verify edition parity and build the source inventory.
#
# =============================================================================

"""Verify committed and generated books, then account for the archived source."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import unicodedata
import zipfile
import xml.etree.ElementTree as ET

from bs4 import BeautifulSoup
from governance import ROOT, VERSION, git, require


def letters(text):
    return re.sub('[^a-z0-9]','',unicodedata.normalize('NFKC',text).lower())


def verify(directory, source):
    def check_words(name, text):
        words = letters(text)
        for node in source.select('main h2,main h3,main figcaption,main p,main li,main code'):
            phrase = letters(node.get_text())
            require(phrase[:30] in words and phrase[-30:] in words,
                    f'{name} missing text from {node.get_text()[:70]}')

    for paper, size in [('A4',(595,842)),('Letter',(612,792))]:
        pdf = directory/f'qFT8PiBridge-manual-{paper}.pdf'
        info = subprocess.check_output(['pdfinfo',pdf],text=True)
        dimensions = re.search(r'Page size:\s+([\d.]+) x ([\d.]+)',info)
        require(dimensions and tuple(round(float(n)) for n in dimensions.groups())==size,pdf)
        text = subprocess.check_output(['pdftotext',pdf,'-'],text=True)
        require(VERSION in text and '\ufffd' not in text,pdf)
        check_words(pdf,text)

    with zipfile.ZipFile(directory/'qFT8PiBridge-manual.epub') as z:
        require(z.testzip() is None,'Corrupt EPUB')
        opf = next(name for name in z.namelist() if name.endswith('.opf'))
        book = ET.fromstring(z.read(opf))
        require(VERSION in book.findtext('.//{*}title'),'EPUB version')
        items = book.findall('.//{*}item')
        for prop in ('cover-image','nav'):
            matches = [it for it in items if prop in it.get('properties','').split()]
            require(len(matches)==1 and str(Path(opf).parent/matches[0].get('href')) in z.namelist(),prop)
        check_words('EPUB',' '.join(''.join(ET.fromstring(z.read(n)).itertext())
                                    for n in z.namelist() if n.endswith('.xhtml')))
    print('Verified paper sizes, edition identifiers and text samples',directory)


def inventory(dist):
    sha = git('rev-parse','HEAD').decode().strip()
    created = git('show','-s','--format=%ct','HEAD').decode().strip()
    from datetime import datetime, timezone
    stamp = datetime.fromtimestamp(int(created),timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    files = []
    with tarfile.open(dist/'qft8pibridge-source.tar.gz') as archive:
        for item in archive:
            if item.isdir():
                continue
            path = Path(item.name)
            require(item.isfile() and not path.is_absolute() and '..' not in path.parts,item.name)
            content = archive.extractfile(item).read()
            require(content==(ROOT/path).read_bytes(),item.name)
            files.append({'fileName':'./'+item.name,'SPDXID':f'SPDXRef-File-{len(files)}',
                          'checksums':[{'algorithm':alg.upper(),'checksumValue':hashlib.new(alg,content).hexdigest()}
                                       for alg in ('sha1','sha256')],
                          'licenseConcluded':'NOASSERTION','copyrightText':'NOASSERTION'})
    require({f['fileName'][2:] for f in files}==set(git('ls-files','-z').decode().split('\0')[:-1]),
            'Incomplete archive')
    sbom={'spdxVersion':'SPDX-2.3','dataLicense':'CC0-1.0','SPDXID':'SPDXRef-DOCUMENT',
          'name':'qFT8PiBridge source '+VERSION,
          'documentNamespace':'https://github.com/jamesvcc/qFT8PiBridge/spdx/'+sha,
          'creationInfo':{'created':stamp,'creators':['Tool: qFT8PiBridge-source-inventory']},
          'files':files,'documentDescribes':[f['SPDXID'] for f in files]}
    (dist/'source.spdx.json').write_text(json.dumps(sbom,indent=2)+'\n')
    print('Archived files',len(files),'bytes',sum((ROOT/f['fileName']).stat().st_size for f in files))


if __name__=='__main__':
    dist = Path(sys.argv[1])
    reader = ROOT/'docs/manual'
    source = BeautifulSoup((reader/'index.html').read_text(),'html.parser')
    verify(reader,source)
    verify(dist,source)
    inventory(dist)
