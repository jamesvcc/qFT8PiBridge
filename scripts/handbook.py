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
#  Purpose:     Compile and validate the illustrated handbook.
#
# =============================================================================

import ast
import hashlib
import json
import re
import sys
from html import escape
from pathlib import Path
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
AUTHOR = ROOT/'docs/author'
BOOK = ROOT/'docs/manual'
VERSION = (ROOT/'VERSION').read_text().strip()
GROUPS = {'start':'Start here','status':'Read the station','settings':'Personalise the Pi',
          'update':'Maintenance','faults':'Solve a problem','flow':'Inside the appliance',
          'commands':'Command reference','terms':'Reference and releases'}
CLI = dict(qualification='hardware-check',install='commands',configure_github='maintainers',bridge='bridge-cli',display='display-cli',
           settings='settings-cli',network='network-cli',power='sensors',radio='sensors',
           server='workers',maintenance='workers',support='workers',recover_install='workers',
           build_manual='maintainers',capture_manual='maintainers',handbook='maintainers',diagrams='maintainers')
STATES = {'modes':'Waiting for client|Bridge only|Radio unavailable|Connected|Idle|Decoding|Receiving|Transmitting|Client unknown|TCP connected|Listening',
          'instruments':'Armed|Disarmed|Clipping|On air|No reading|Even|Odd',
          'power-controls':'Sampling|Tracking|Charging|Checking charge|Battery steady|Setup|Low voltage',
          'offers':'Checking|Installing|Up to date|No eligible upgrades|Check again|Installed|Restart required|Failed'}
EXTRA = {'[data-view=terminal]':'terminal','#bridge-inspect':'preferences','#bridge-export':'preferences','#skip-workspace':'preferences',**dict.fromkeys(('#task-checks','#task-links','#task-controls','#task-support'),'station'),'#hardware-download':'hardware-check','#keep':'wifi','#refresh-console':'overview','#overview-power':'power',
         '#download':'support','/manual':'start','/licence':'support',
         'https://github.com/jamesvcc/qFT8PiBridge/releases':'offers'}
EXTRA["/manual#screens"]="screens"
for i,c in enumerate('radio support wifi settings settings display screens screens screens power-controls preferences'.split()):
    EXTRA[f'summary-{i}']=c


def require(ok,msg):
    if not ok:
        raise SystemExit(str(msg))


def check(path,content):
    if sys.argv[1:]==['--write']:
        path.write_text(content)
    require(path.read_text()==content,f'{path.name} has drifted. Review sources and regenerate.')


def console_inventory(ui, interactive, chapters, views):
    js=(ROOT/'web/app.js').read_text()
    pages={'overview':'overview','bridge':'radio','network':'station',
           'settings':'preferences','power':'power','update':'update','terminal':'terminal'}
    require({s['id'] for s in ui.select('section')}==pages.keys(),'Update page map')
    require({a['data-view'] for a in ui.select('[data-view]')}==pages.keys(),'Update navigation')
    warnings={'Pi clock out of sync':'field','Radio unavailable':'modes',
              'CAT fault':'radio','Audio fault':'radio','Client clock out of sync':'field',
              'TX armed':'modes','Bridge fault':'faults',
              'Client closed connection':'recovery','Client link lost':'recovery','Previous link loss':'recovery'}
    require(set(re.findall(r"flags[.]push[(]'([^']+)'[)]",js))==warnings.keys(),
            'Map every station warning')
    instruments={'Audio in':'level_dbfs','FT8 slot':'observed_at','FT4 slot':'observed_at','Mode':'mode','Wi-Fi':'wifi_dbm',
                 'Last slot':'slot_decodes','10 min':'recent_decodes','Client offset':'offset_ms',
                 'Pi clock':'clock','TX':'tx_armed'}
    require(set(re.findall(r"tile[(]'[^']+','([^']+)'",js))==instruments.keys()-{'FT8 slot','FT4 slot','Mode','Audio in'},
            'Update instrument tile reference')
    signals={'instruments':instruments,
             'power':{'Reserve':'battery_percent','Time':'runtime_minutes','Voltage':'bus_voltage_v',
                      'Current':'battery_current_ma','Power':'battery_power_w_estimate'},
             'radio':{'Dial':'frequency_hz','Radio mode':'radio_mode','Key':'keyed',
                      'Band':'band','CAT':'cat'},
             'station':{'Temperature':'temperature_c',
                        'Disk':'disk_available_gib'}}
    for ref,fields in signals.items():
        require(all(field in js for field in fields.values()),ref+' fields changed')
        require(any(v['chapter']==ref for v in views),ref+' has no illustration')
    settings={}
    for field in ui.select('input,select,textarea'):
        name=field['id']
        settings[name]={'chapter':interactive['#'+name],
                        'limits':{k:field[k] for k in ('type','min','max','maxlength','minlength','step')
                                  if field.has_attr(k)},
                        'choices':[o.get('value',o.text) for o in field.select('option')]}
    for gesture in re.findall(r"\['([a-z_]+)','[^']+'\]",js.split('const gestures = ')[1].split(';')[0]):
        settings['hw-'+gesture]={'chapter':interactive['#hw-'+gesture]}
    panels={el.get_text(strip=True):interactive['summary-'+str(i)]
            for i,el in enumerate(ui.select('summary'))}
    require(set(pages.values())|set(warnings.values())|set(panels.values())<=chapters.keys(),
            'Broken panel or warning reference')
    return dict(pages=pages,panels=panels,settings=settings,warnings=warnings,instruments=signals)


def compile_book():
    source=(AUTHOR/'chapters.html').read_text()
    views=json.loads((AUTHOR/'views.json').read_text())
    paths=json.loads((AUTHOR/'paths.json').read_text())
    nav=[]
    sections=[]
    chapters={}
    figure=0
    controls=dict(EXTRA)
    for shot in views:
        controls.update(dict.fromkeys(shot['notes'],shot['chapter']))
    ui=BeautifulSoup((ROOT/'web/index.html').read_text(),'html.parser')
    controls.update({'#'+el['id']:'preferences' for el in ui.select('#bridge-advanced [id]')})
    for i,summary in enumerate(ui.select('summary')):
        if summary.find_parent(id='bridge-advanced'):
            controls['summary-'+str(i)]='preferences'
    controls['#bo-reset']='preferences'
    interactive={}
    for el in ui.select('button, input, select, textarea, summary, a'):
        key=f'[data-view={el["data-view"]}]' if el.has_attr('data-view') else None
        if el.has_attr('id'):
            key='#'+el['id']
        elif el.name=='a':
            key=el['href']
        elif el.name=='summary':
            key='summary-'+str(ui.select('summary').index(el))
        elif el.has_attr('data-command'):
            key=f'[data-command="{el["data-command"]}"]'
        require(key in controls, f'Unmapped control {el}')
        interactive[key]=controls[key]
    for key in ('a_short','b_short','a_long','b_long','both'):
        interactive['#hw-'+key]=controls['#hw-'+key]
    interactive['#force-update']='offers'
    interactive['#recover-update']='offers'
    for k in ('appliance','bridge','os'):
        for op in ('check','install'):
            interactive[f'#update-{k} {op}']='offers'
    for chunk in source.split('<h2 id="')[1:]:
        key,title,body=re.fullmatch(r'([^"]+)">([^<]+)</h2>(.*)',chunk,re.S).groups()
        require(key not in chapters,key)
        chapters[key]=title
        if key in GROUPS:
            if nav:
                nav.append('</ol></details>')
            group=GROUPS[key]
            nav.append(f'<details open><summary>{group}</summary><ol>')
        nav.append(f'<li><a href="#{key}">{title}</a></li>')
        body=body.strip()
        if key=="layout":
            body=body.replace('<img ', '<div class="map"><img ',1).replace('display.">','display."></div>',1)
        if key in paths:
            label,*lanes=paths[key]
            alt='. '.join(l.replace('|',' to ') for l in lanes)
            figure+=1
            body=f'<figure><img src="path-{key}.png" alt="{alt}"><figcaption>Figure {figure} · {label}</figcaption></figure>\n'+body
        for v in views:
            if v['chapter']!=key:
                continue
            figure+=1
            title2=escape(v['title'])
            small=22<=int(v['file'][5:7])<60
            items=''.join('<li>'+escape(t)+'</li>' for t in v['notes'].values())
            notes='<ol>'+items+'</ol>' if items else ''
            kind='compact' if small else 'plate'
            body+=f'\n<figure class="{kind}"><img src="{v["file"]}" alt="Console example — {title2}"><figcaption>Figure {figure} · {title2}</figcaption>{notes}</figure>'
        sections.append(f'<section data-part="{group}"><h2 id="{key}">{title}</h2>\n{body}\n</section>')
    nav.append('</ol></details>')
    book='\n'.join(sections)
    header=source.split('<h2 id="start"')[0]
    site=header+f'''<!doctype html>
<html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>qFT8PiBridge · Operator and technical manual</title>
<meta name="description" content="Install a Raspberry Pi bridge for qFT8. Connect your radio and check audio, timing and Wi-Fi at home or in the field.">
<meta property="og:title" content="qFT8PiBridge · Operator and technical manual">
<meta property="og:description" content="Connect your radio to qFT8 over a private network with a Raspberry Pi.">
<meta property="og:type" content="website">
<meta property="og:url" content="https://jamesvcc.github.io/qFT8PiBridge/">
<meta property="og:image" content="https://jamesvcc.github.io/qFT8PiBridge/cover.png">
<link rel="icon" href="favicon.png" type="image/png">
<link rel="stylesheet" href="guide.css"><script defer src="guide.js"></script></head>
<body><a href="#reading" class="skip">Skip to article</a>
<header><h1><a href="#start">qFT8PiBridge</a></h1> <span>{VERSION} · {"Field edition" if "-" in VERSION else "Release edition"}</span>
<button hidden id="menu" aria-controls="contents" aria-expanded="false">Chapters</button></header>
<div class="layout"><nav id="contents" aria-label="Chapters">
<label hidden id="finder">Search the manual<input type="search" id="query"></label>
<output id="count"></output>
{''.join(nav)}
<aside><strong>Download</strong>
<a href="qFT8PiBridge-manual-A4.pdf">PDF · A4</a>
<a href="qFT8PiBridge-manual-Letter.pdf">PDF · US Letter</a>
<a href="qFT8PiBridge-manual.epub">EPUB · Apple Books</a>
<a href="https://github.com/jamesvcc/qFT8PiBridge">GitHub ↗</a></aside></nav>
<main aria-label="Reader" id="reading" tabindex="-1"><p id="trail">Operator and technical manual</p>
<img id="cover" src="cover.png" alt="qFT8PiBridge operator and technical manual by James Currie-Cathey, G5JCC">
<nav id="within" aria-label="In this chapter"></nav>
<div id="chapters"><p hidden>{VERSION}</p>
{book}
</div><nav id="turn" aria-label="Previous and next"></nav>
<footer>James Currie-Cathey · G5JCC · <a href="#roadmap">Roadmap</a> · <a href="#release-100">Release history</a></footer>
</main></div><dialog aria-label="Expanded illustration"><button id="close">Close</button><div id="enlarged"></div></dialog></body></html>
'''
    doc=BeautifulSoup(site,'html.parser')
    ids=[e['id'] for e in doc.select('[id]')]
    require(len(ids)==len(set(ids)),'Repeated anchor')
    for e in doc.select('[href],[src]'):
        url=e.get('href',e.get('src'))
        if url.startswith('#'):
            require(url[1:] in ids,url)
        elif not url.startswith('https://'):
            require((BOOK/url).is_file(),url)
        if e.name=='img':
            require(e.get('alt'),url)
    require(set(controls.values())|set(CLI.values())|set(paths)<=set(chapters),'Unmapped chapter')
    require(set(v['file'] for v in views)==set(p.name for p in BOOK.glob('view-*.png')),'Capture set changed')
    for view in views:
        img=doc.find('img',src=view['file'])
        require(img and img.find_parent('section').h2['id']==view['chapter'],view['title'])
        require([li.get_text() for li in img.parent.select('li')]==list(view['notes'].values()),
                'Incorrect callout order in '+view['file'])
    for key,words in STATES.items():
        for word in words.split('|'):
            require(word.lower() in doc.find(id=key).parent.get_text().lower(),(key,word))
    options={}
    files={}
    for pattern in ('src/**/*.py','scripts/*.py','web/*','terminal/*','systemd/**/*','install.sh','assets/brand/tokens.css','VERSION'):
        for f in sorted(ROOT.glob(pattern)):
            if not f.is_file():
                continue
            rel=str(f.relative_to(ROOT))
            files[rel]=hashlib.sha256(f.read_bytes()).hexdigest()
            if f.suffix!='.py':
                continue
            for node in ast.walk(ast.parse(f.read_text())):
                if isinstance(node,ast.Call) and getattr(node.func,'attr','')=='add_argument':
                    flag=ast.literal_eval(node.args[0])
                    ref=CLI[f.stem]
                    require(flag in doc.find(id=ref).parent.get_text() or flag=='action',(rel,flag))
                    options.setdefault(rel,[]).append(ast.unparse(node))
    check(BOOK/'index.html',site)
    data=dict(console=console_inventory(ui,interactive,chapters,views),
              version=VERSION,chapters=chapters,controls=interactive,states=STATES,utilities=CLI,
              options=options,diagrams=paths,figures=views,inputs=files,
              illustrations={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(BOOK.glob('*.png'))})
    check(AUTHOR/'coverage.json',json.dumps(data,indent=2,ensure_ascii=False)+'\n')
    print(len(chapters),'chapters',len(interactive),'controls',len(views),'console views',len(paths),'diagrams')


if __name__=='__main__':
    compile_book()
