"""Generate a self-contained print source from the canonical offline manual."""
from html import escape
from pathlib import Path
import re
import shutil
from build_manual import build_manual,CHAPTERS,ROUTES,ROOT,IMAGES
out=ROOT/'manual-export'
out.mkdir(exist_ok=True)
(out/'assets').mkdir(exist_ok=True)
for name in IMAGES:shutil.copy2(ROOT/'docs/assets'/name,out/'assets'/name)
assets=build_manual()
sections=[]
links=[]
for index,(_,path,title) in enumerate(CHAPTERS,1):
    key=f'chapter-{index}'
    html=assets[ROUTES[path]][1].split('<article>',1)[1].split('</article>',1)[0]
    html=re.sub(r'id="([^"]+)"',lambda m:'id="'+key+'-'+m[1]+'"',html)
    html=re.sub(r'href="#([^"]+)"',lambda m:'href="#'+key+'-'+m[1]+'"',html)
    for i,(_,source,_) in enumerate(CHAPTERS,1):
        html=html.replace('href="'+ROUTES[source]+'"','href="#chapter-'+str(i)+'"')
        html=html.replace('href="'+ROUTES[source]+'#','href="#chapter-'+str(i)+'-')
    html=html.replace('src="/manual/assets/','src="assets/')
    links.append('<li><a href="#'+key+'">'+escape(title)+'</a></li>')
    sections.append('<section class="chapter" id="'+key+'">'+html+'</section>')
version=escape((ROOT/'VERSION').read_text().strip())
channel = 'alpha' if '-alpha.' in version else 'beta' if '-beta.' in version else 'release candidate' if '-rc.' in version else 'stable'
css="""body{font:11pt/1.45 system-ui,sans-serif;color:#1f2933;max-width:780px;margin:0 auto}h1,h2,h3{line-height:1.2;break-after:avoid}h1{font-size:24pt;color:#1f1f1f}h2{font-size:16pt}h3{font-size:13pt}a{color:#994700}img{max-width:100%;max-height:220mm;display:block;margin:12px auto}table{border-collapse:collapse;width:100%;font-size:9pt}th,td{padding:6px;border-bottom:1px solid #d5e0eb;text-align:left;vertical-align:top}th{background:#edf2f7}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#edf2f7;padding:10px;font-size:9pt}code{overflow-wrap:anywhere}.note{border-left:4px solid #e67202;padding:10px;background:#edf2f7}.cover{padding-top:60mm;border-top:8px solid #e67202}.cover h1{font-size:34pt}.chapter{break-before:page}tr,pre,img,.note{break-inside:avoid}thead{display:table-header-group}@page{size:A4;margin:16mm 16mm 18mm}"""
(out/'manual.html').write_text('<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><title>qFT8 Pi Bridge manual</title><style>'+css+'</style></head><body><section class="cover"><h1>qFT8 Pi Bridge</h1><h2>Installation, operation and maintenance</h2><p>Appliance software '+version+' · '+channel+'</p><p>Reference hardware commissioning remains outstanding.</p><h2>Contents</h2><ol>'+''.join(links)+'</ol></section>'+''.join(sections)+'</body></html>',encoding='utf-8')
