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
#  Purpose:     Test offline manual navigation, illustrations and search.
#
# =============================================================================

import hashlib
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
published = len(sys.argv) > 1
directory = Path(sys.argv[1]).resolve() if published else ROOT / 'docs/manual'
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'),args=['--no-sandbox'])
    for width,scheme in ((1280,'light'),(375,'dark')):
        page = browser.new_page(viewport=dict(width=width,height=900),color_scheme=scheme)
        errors = []
        page.on('pageerror', lambda e:errors.append(str(e)))
        page.route('http://**/*', lambda r:r.abort())
        page.route('https://**/*', lambda r:r.abort())
        page.goto((directory/'index.html').as_uri())
        assets = page.locator('link[rel=stylesheet],script[src],img').evaluate_all(
            "nodes=>nodes.map(e=>e.getAttribute('href')||e.getAttribute('src'))")
        for ref in assets:
            name = ref.split('?')[0]
            digest = hashlib.sha256((directory/name).read_bytes()).hexdigest()[:16]
            assert ref == (f'{name}?v={digest}' if published else name), ref
        assert page.locator('.skip').bounding_box()['y'] < 0
        if published:
            assert 'href="/qFT8PiBridge/"' in (directory/'404.html').read_text()
        assert (directory/'favicon.png').is_file()
        assert page.locator('meta[property="og:title"]').count() == 1
        if width > 760:
            sidebar = page.locator('#contents').bounding_box()
            article = page.locator('#reading').bounding_box()
            assert sidebar['x'] + sidebar['width'] <= article['x']
            assert sidebar['y'] == article['y']
        else:
            assert page.locator('#contents').is_hidden()
            assert page.locator('#menu').is_visible()
        assert page.locator('main section:visible').count()==1
        page.keyboard.press('Tab')
        assert page.locator('.skip').evaluate('a=>a===document.activeElement')
        page.keyboard.press('Enter')
        assert page.locator('#reading').evaluate('e=>e===document.activeElement')
        ids=page.locator('main h2').evaluate_all('els=>els.map(h=>h.id)')
        for key in ids:
            page.evaluate('k=>location.hash=k',key)
            page.wait_for_selector('#'+key,state='visible',timeout=4000)
            assert page.locator('#contents [aria-current]').get_attribute('href')=='#'+key
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(key,width)
            assert page.evaluate('Array.from(document.images).every(i=>i.naturalWidth)'),key
        page.evaluate("location.hash='install'")
        page.wait_for_selector('#install',state='visible')
        page.evaluate("Object.defineProperty(navigator, 'clipboard', {value:undefined})")
        page.locator('.copy-command:visible').first.click()
        selected = page.evaluate("getSelection().toString()")
        assert selected == page.locator('pre:visible code').first.text_content()
        assert 'git clone https://github.com/jamesvcc/qFT8PiBridge.git' in selected
        assert '--branch' not in selected and './install.sh --verify' in selected
        if width==375:
            page.locator('#menu').click()
        page.locator('#query').fill('dummy load')
        assert page.locator('#contents a[href="#instruments"]').is_visible()
        page.locator('#contents a[href="#instruments"]').click()
        page.wait_for_selector('#instruments',state='visible')
        page.locator('#turn a').last.click()
        page.wait_for_selector('#overview',state='visible')
        page.go_back()
        page.wait_for_selector('#instruments',state='visible')
        if os.getenv('AXE'):
            page.add_script_tag(path=os.environ['AXE'])
            print('Accessibility',page.evaluate('async()=> (await axe.run()).violations.map(v=>v.id)'))
        if os.getenv('PREVIEW'):
            page.screenshot(path=f'/tmp/guide{width}.png')
        assert not errors,errors
        print(width,scheme,len(ids),'chapters passed')
    browser.close()
