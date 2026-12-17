// =============================================================================
//  qFT8PiBridge
//  Raspberry Pi Appliance for qFT8 Bridge
// =============================================================================
//
//  Copyright (C) 2026 James Currie-Cathey (G5JCC)
//
//  SPDX-License-Identifier: GPL-3.0-or-later
//
//  This program is free software: you can redistribute it and/or modify
//  it under the terms of the GNU General Public License as published by
//  the Free Software Foundation, either version 3 of the License, or
//  (at your option) any later version.
//
//  This program is distributed in the hope that it will be useful,
//  but WITHOUT ANY WARRANTY; without even the implied warranty of
//  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
//
//  See the LICENSE file for the full licence terms.
//
//  Project:     https://github.com/jamesvcc/qFT8PiBridge
//  Author:      James Currie-Cathey (G5JCC)
//  Maintainer:  James Currie-Cathey (G5JCC)
//
//  Purpose:     Navigate and search the offline reader.
//
// =============================================================================

'use strict';
(() => {
  const id = s => document.getElementById(s);
  const chapters = [...document.querySelectorAll('main section')];
  const links = [...document.querySelectorAll('#contents li a')];
  const narrow = matchMedia('(max-width: 760px)');
  const groups = [...document.querySelectorAll('#contents details')];
  const link = (text, hash) => {
    const a = document.createElement('a');
    a.href = hash;
    a.textContent = text;
    return a;
  };
  function drawer(open) {
    id('menu').hidden = !narrow.matches;
    id('contents').hidden = narrow.matches && !open;
    id('menu').setAttribute('aria-expanded',String(open));
  }
  id('menu').onclick = () => drawer(id('contents').hidden);
  narrow.addEventListener('change', () => drawer(false));
  id('finder').hidden = false;
  const key = s => s.toLowerCase().replace(/[−–‑]/g,'-').replace(/\s+/g,' ');
  const index = chapters.map(c => key(c.textContent));
  function search() {
    const term = key(id('query').value).trim();
    let matches = 0;
    links.forEach((a,i) => {
      const hit = term.split(' ').every(t => index[i].includes(t));
      a.parentElement.hidden = !hit;
      if (hit) matches++;
    });
    groups.forEach(g => {
      g.hidden = !g.querySelector('li:not([hidden])');
      g.open = term ? !g.hidden : Boolean(g.querySelector('[aria-current]'));
    });
    id('count').textContent = term ? matches+' matching chapters' : '';
  }
  id('query').oninput = search;
  chapters.forEach(c => [...c.querySelectorAll('h3')].forEach((h,i) => {
    h.id = c.querySelector('h2').id+'-topic-'+(i+1);
  }));
  function display() {
    const target = id(location.hash.slice(1));
    const section = target?.closest('main section') || chapters[0];
    const n = chapters.indexOf(section);
    chapters.forEach((c,i) => {
      c.hidden = i!==n;
      if (i===n) links[i].setAttribute('aria-current','page');
      else links[i].removeAttribute('aria-current');
    });
    id('cover').hidden = n!==0;
    id('trail').textContent = section.dataset.part+'  /  '+(n+1)+' of '+chapters.length;
    document.title = links[n].textContent+' · qFT8PiBridge';
    id('turn').replaceChildren();
    if (n) id('turn').append(link('← '+links[n-1].textContent,links[n-1].hash));
    if (links[n+1]) id('turn').append(link(links[n+1].textContent+' →',links[n+1].hash));
    id('within').replaceChildren(...[...section.querySelectorAll('h3')].map(h=>link(h.textContent,'#'+h.id)));
    id('query').value = '';
    search();
    drawer(false);
    if (location.hash && !narrow.matches) links[n].scrollIntoView({block:'nearest'});
    window.scrollTo(0,0);
    if (location.hash) id('reading').focus({preventScroll:true});
    if (target?.matches('h3')) target.scrollIntoView();
  }
  document.addEventListener('keydown', e => {
    if (e.key==='Escape') {
      id('query').value='';
      search();
      drawer(false);
      if (narrow.matches) id('menu').focus();
    }
  });
  id('contents').addEventListener('click', e=>{
    if (e.target.matches('a') && e.target.hash===location.hash) display();
  });
  window.addEventListener('hashchange',display);
  display();
})();
const viewer = document.querySelector('dialog');
if (viewer.showModal) {
  document.querySelectorAll('main img').forEach(img=>{
    const zoom = document.createElement('button');
    zoom.className = 'zoom';
    zoom.setAttribute('aria-label','Enlarge '+img.alt);
    img.replaceWith(zoom);
    zoom.append(img);
    zoom.onclick = ()=>{
      document.getElementById('enlarged').replaceChildren(img.cloneNode());
      viewer.showModal();
    };
  });
  document.getElementById('close').onclick = ()=>viewer.close();
}

// Keep the command selectable on plain HTTP and in readers without clipboard access.
document.querySelectorAll('pre > code').forEach(code => {
  const button = document.createElement('button');
  button.className = 'copy-command';
  button.type = 'button';
  button.textContent = navigator.clipboard?.writeText ? 'Copy command' : 'Select command';
  button.addEventListener('click', async () => {
    const original = navigator.clipboard?.writeText ? 'Copy command' : 'Select command';
    try {
      await navigator.clipboard.writeText(code.textContent);
      button.textContent = 'Copied';
    } catch {
      const range = document.createRange();
      range.selectNodeContents(code);
      const selection = getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      button.textContent = 'Selected · use Copy';
    }
    window.setTimeout(() => { button.textContent = original; }, 3000);
  });
  code.parentElement.before(button);
});
