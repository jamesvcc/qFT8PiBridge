"""Build a compact, offline manual from the same Markdown as GitHub Pages.

Only standard-library modules are needed on the appliance. The compatibility
bundle embeds a finite path-to-content map in status.py, so older release
updaters can install it without changing the signed archive layout.
"""
from html import escape
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
CHAPTERS = (
    ('Start here','index.md','Manual home'),
    ('Getting started','manual/hardware.md','Hardware and assembly'),
    ('Getting started','manual/installation.md','Installation and first start'),
    ('Getting started','BUILD.md','Build and commissioning'),
    ('Operation','manual/operation.md','Everyday operation'),
    ('Operation','manual/network.md','Networking'),
    ('Operation','manual/radio.md','Radio integration'),
    ('Operation','manual/console.md','Management console'),
    ('Operation','manual/screenshots.md','Interface gallery'),
    ('Operation','manual/time.md','Time synchronisation'),
    ('Operation','manual/power.md','Power and battery'),
    ('Operation','manual/configuration.md','Configuration'),
    ('Maintenance','UPDATES.md','Updates and recovery'),
    ('Maintenance','manual/troubleshooting.md','Troubleshooting'),
    ('Reference','ARCHITECTURE.md','Architecture'),
    ('Reference','API.md','Local API'),
    ('Reference','manual/glossary.md','Glossary'),
    ('Reference','manual/documentation.md','Documentation development'),
    ('Reference','architecture/decisions/0003-trusted-network.md','Trusted-network decision'),
    ('Reference','architecture/decisions/0007-release-recovery.md','Release and recovery decision'),
    ('Reference','assurance/privacy.md','Privacy and data'),
    ('Reference','assurance/remediation.md','Assurance remediation'),
    ('Reference','assurance/beta-qualification.md','Beta qualification'),
    ('Reference','assurance/beta-acceptance.md','Public beta acceptance'),
    ('Reference','assurance/commissioning-template.md','Commissioning record template'),
)
ROUTES = {path: '/manual/' if path=='index.md' else '/manual/'+PurePosixPath(path).stem.lower()+'/'
          for _,path,_ in CHAPTERS}
IMAGES = ('system-overview.svg','network.svg','radio.svg','gpio.svg','icon.svg')
TOKEN = re.compile(r'(!?\[([^\]\n]+)\]\(([^)\n]+)\)|\x60([^\x60\n]+)\x60|\*\*([^*\n]+)\*\*)')


def safe_link(target, source):
    parts = urlsplit(target)
    if parts.scheme in ('http','https') and parts.netloc:
        return target
    if parts.scheme or parts.netloc:
        return None
    if target.startswith('#'):
        return target
    resolved = posixpath.normpath(posixpath.join(posixpath.dirname(source),parts.path))
    if resolved in ROUTES:
        return ROUTES[resolved]+('#'+parts.fragment if parts.fragment else '')
    if resolved.startswith('assets/') and PurePosixPath(resolved).name in IMAGES:
        return '/manual/assets/'+PurePosixPath(resolved).name
    return None


def inline(value, source):
    output = []
    last = 0
    for match in TOKEN.finditer(value):
        output.append(escape(value[last:match.start()]))
        raw, label, target, code, bold = match.groups()
        if code is not None:
            output.append('<code>'+escape(code)+'</code>')
        elif bold is not None:
            output.append('<strong>'+escape(bold)+'</strong>')
        else:
            url = safe_link(target,source)
            if raw.startswith('!') and url and url.startswith('/manual/assets/'):
                output.append('<img loading="lazy" src="'+escape(url,quote=True)+'" alt="'+escape(label,quote=True)+'">')
            elif url and not raw.startswith('!'):
                output.append('<a href="'+escape(url,quote=True)+'">'+escape(label)+'</a>')
            else:
                output.append(escape(label))
        last = match.end()
    output.append(escape(value[last:]))
    return ''.join(output)


def slug(text):
    return re.sub(r'[^a-z0-9_-]+','-',text.lower()).strip('-')


def render(markdown,source):
    """Controlled Markdown subset: headings, paragraphs, lists, tables, code and notes.

    Raw HTML is never interpreted. The hosted edition supports richer Markdown;
    this edition retains every chapter and readable procedures without a browser
    framework or external asset request.
    """
    lines = markdown.splitlines()
    out = []
    headings = []
    i = 0
    ids = set()
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped or stripped.startswith('<!--') or stripped in ('</div>','<div class="grid cards" markdown>'):
            i += 1
            continue
        if stripped.startswith('\x60\x60\x60'):
            language = stripped[3:]
            content = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith('\x60\x60\x60'):
                content.append(lines[i])
                i += 1
            i += 1
            out.append('<pre><code>'+escape('\n'.join(content))+'</code></pre>')
            continue
        h = re.match(r'^(#{1,6})\s+(.+)$',stripped)
        if h:
            level = len(h[1])
            title = h[2]
            anchor = slug(title)
            original = anchor
            suffix = 2
            while anchor in ids:
                anchor = original+'-'+str(suffix)
                suffix += 1
            ids.add(anchor)
            if level > 1:
                headings.append((anchor,title,level))
            out.append(f'<h{level} id="{anchor}">'+inline(title,source)+f'</h{level}>')
            i += 1
            continue
        if stripped.startswith('!!! '):
            label = re.match(r'!!!\s+(\w+)(?:\s+"([^"]+)")?',stripped)
            title = label[2] or label[1].capitalize()
            i += 1
            content = []
            while i < len(lines) and (lines[i].startswith('    ') or not lines[i].strip()):
                content.append(lines[i][4:] if lines[i].startswith('    ') else '')
                i += 1
            body,_ = render('\n'.join(content),source)
            out.append('<aside class="note '+escape(label[1])+'"><strong>'+escape(title)+'</strong>'+body+'</aside>')
            continue
        if stripped.startswith('|') and i+1<len(lines) and re.fullmatch(r'[\s|:-]+',lines[i+1]):
            rows = [[x.strip() for x in stripped.strip('|').split('|')]]
            i += 2
            while i<len(lines) and lines[i].strip().startswith('|'):
                rows.append([x.strip() for x in lines[i].strip().strip('|').split('|')])
                i += 1
            out.append('<div class="table-wrap"><table><thead><tr>'+''.join('<th>'+inline(x,source)+'</th>' for x in rows[0])+'</tr></thead><tbody>')
            for row in rows[1:]:
                out.append('<tr>'+''.join('<td>'+inline(x,source)+'</td>' for x in row)+'</tr>')
            out.append('</tbody></table></div>')
            continue
        item = re.match(r'^(-|\*|\d+\.)\s+(.+)$',stripped)
        if item:
            ordered = item[1].endswith('.')
            tag = 'ol' if ordered else 'ul'
            start = int(item[1][:-1]) if ordered else 1
            out.append(f'<{tag}'+(f' start="{start}"' if ordered and start!=1 else '')+'>')
            while i < len(lines):
                item = re.match(r'^(-|\*|\d+\.)\s+(.+)$',lines[i].strip())
                if not item or item[1].endswith('.')!=ordered:
                    break
                out.append('<li>'+inline(item[2],source))
                i += 1
                # Preserve indented command blocks/continuations inside numbered procedures.
                continuation = []
                while i<len(lines) and (lines[i].startswith('    ') or (not lines[i].strip() and i+1<len(lines) and lines[i+1].startswith('    '))):
                    continuation.append(lines[i][4:] if lines[i].startswith('    ') else '')
                    i += 1
                if continuation:
                    body,_=render('\n'.join(continuation),source)
                    out.append(body)
                out.append('</li>')
            out.append(f'</{tag}>')
            continue
        paragraph = [stripped]
        i += 1
        while i<len(lines) and lines[i].strip() and not re.match(r'^\s*(?:#|!!! |\x60\x60\x60|\||[-*]\s|\d+\.\s|<)',lines[i]):
            paragraph.append(lines[i].strip())
            i += 1
        out.append('<p>'+inline(' '.join(paragraph),source)+'</p>')
    return '\n'.join(out),headings


def build_manual(root=ROOT, downloads=False):
    docs = root/'docs'
    version = (root/'VERSION').read_text().strip()
    assets = {}
    index = []
    for group,path,title in CHAPTERS:
        raw = (docs/path).read_text(encoding='utf-8')
        if path=='manual/screenshots.md':
            raw += '\nThe offline edition omits generated screenshots to keep the appliance package small. All seven tabs are described in [Management console](console.md). The hosted manual includes the simulated screenshot gallery.\n'
        body,headings = render(raw,path)
        nav=[]
        last=None
        for section,source,label in CHAPTERS:
            if section!=last:
                nav.append('<h2>'+escape(section)+'</h2>')
                last=section
            current=' aria-current="page"' if path==source else ''
            nav.append('<a href="'+ROUTES[source]+'"'+current+'>'+escape(label)+'</a>')
        toc=''.join('<a href="#'+anchor+'" class="level-'+str(level)+'">'+escape(label)+'</a>' for anchor,label,level in headings)
        portable = ('<p class="manual-downloads"><strong>Download this edition:</strong> <a download href="/manual/qFT8-Pi-Bridge-manual.pdf">PDF (A4)</a> · <a download href="/manual/qFT8-Pi-Bridge-manual.epub">EPUB</a></p>' if downloads else '')
        page='<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+escape(title)+' | qFT8 Pi Bridge</title><link rel="stylesheet" href="/manual/manual.css"><link rel="icon" href="/manual/assets/icon.svg"><script src="/manual/search.js" defer></script></head><body><header><a class="brand" href="/manual/">qFT8 Pi Bridge <span>Manual</span></a><a class="return" href="/">Back to console</a></header><div class="layout"><nav aria-label="Manual chapters"><label for="search">Search manual</label><input id="search" type="search" placeholder="Search chapters…" autocomplete="off"><div id="results" role="status"></div>'+''.join(nav)+'</nav><main><p class="edition">OFFLINE USER MANUAL · '+escape(version)+'</p>'+portable+'<article>'+body+'</article><footer>Bundled with appliance '+escape(version)+' · <a href="/">Station console</a></footer></main><aside class="toc" aria-label="On this page"><h2>On this page</h2>'+toc+'</aside></div></body></html>'
        assets[ROUTES[path]]=('text/html; charset=utf-8',page)
        index.append({'title':title,'group':group,'url':ROUTES[path],'text':raw})
    assets['/manual']=assets['/manual/']
    for name in IMAGES:
        assets['/manual/assets/'+name]=('image/svg+xml',(docs/'assets'/name).read_text(encoding='utf-8'))
    assets['/manual/manual.css']=('text/css; charset=utf-8',(root/'web/manual/manual.css').read_text())
    assets['/manual/search.js']=('text/javascript; charset=utf-8',(root/'web/manual/search.js').read_text())
    assets['/manual/search.json']=('application/json; charset=utf-8',json.dumps(index,ensure_ascii=False))
    return assets
