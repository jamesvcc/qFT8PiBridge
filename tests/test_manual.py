"""The portable manual is a finite, self-contained build of canonical docs."""
import sys
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from build_manual import build_manual,render,CHAPTERS,ROUTES
assets=build_manual()
class Links(HTMLParser):
    def handle_starttag(self,tag,attrs):
        for key,value in attrs:
            if key in ('href','src') and value and value.startswith('/manual'):
                assert urlsplit(value).path in assets, value
for _,path,_ in CHAPTERS:
    mime,html=assets[ROUTES[path]]
    assert mime.startswith('text/html')
    assert '<h1' in html
    Links().feed(html)
    assert '<script src="/manual/search.js"' in html
html,_=render('<script>alert(1)</script>\n\n[bad](javascript:evil)\n\n**Good**','index.md')
assert '<script>' not in html and 'href="javascript:' not in html and '<strong>Good</strong>' in html
print('PASS: offline manual chapters, links, assets and escaped Markdown')
