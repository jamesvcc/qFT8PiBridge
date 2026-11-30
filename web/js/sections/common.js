// Shared console DOM utilities and section navigation.
'use strict';
function createConsoleCommon() {
const $=id=>document.getElementById(id), make=(tag,text,cls)=>{const x=document.createElement(tag);if(text!==undefined)x.textContent=text;if(cls)x.className=cls;return x;};
const main=document.querySelector('main'), sections=[...main.querySelectorAll(':scope > .section')], cards=main.querySelector('.cards');
const nav=make('nav',undefined,'tabnav');nav.setAttribute('aria-label','Dashboard sections');main.insertBefore(nav,cards);
const panels={};
for(const name of ['Overview','Performance','Network & power','Radio & system','Time & sync','Maintenance','Settings']){const p=make('section',undefined,'panel');p.id='panel-'+Object.keys(panels).length;panels[name]=p;main.append(p);const b=make('button',name,'tab');b.type='button';b.setAttribute('aria-controls',p.id);nav.append(b);b.addEventListener('click',()=>select(name));}
panels.Overview.append(cards);panels.Performance.append(sections[0]);panels['Network & power'].append(sections[1]);panels['Radio & system'].append(sections[2]);
function select(name){for(const [k,p] of Object.entries(panels))p.hidden=k!==name;for(const b of nav.children)b.setAttribute('aria-pressed',String(b.textContent===name));}
const helpRoutes={'Overview':'operation','Performance':'power','Network & power':'network','Radio & system':'radio','Time & sync':'time','Maintenance':'updates','Settings':'configuration'};
for(const [name,panel] of Object.entries(panels)){const link=make('a','Help for '+name,'section-help');link.href='/manual/'+helpRoutes[name]+'/';panel.prepend(link);}
select('Overview');
if('FontFace' in window){const font=new FontFace('Signika','url(/signika.woff2)');font.load().then(f=>{document.fonts.add(f);document.documentElement.classList.add('signika');}).catch(()=>{});}
const toolbar=make('div',undefined,'tools');const dark=make('button','Dark mode','secondary');dark.type='button';toolbar.append(dark);document.querySelector('.headright').append(toolbar);
try{document.documentElement.dataset.theme=localStorage.getItem('qft8-theme')||'light';}catch(e){}
dark.textContent=document.documentElement.dataset.theme==='dark'?'Light mode':'Dark mode';
dark.onclick=()=>{const next=document.documentElement.dataset.theme==='dark'?'light':'dark';document.documentElement.dataset.theme=next;dark.textContent=next==='dark'?'Light mode':'Dark mode';try{localStorage.setItem('qft8-theme',next);}catch(e){}};
function card(parent,title){const el=make('article',undefined,'card extra');el.append(make('h3',title));parent.append(el);return el;}
function value(parent,id,label){const row=make('div',undefined,'service');row.append(make('span',label));const v=make('strong','—');v.id=id;row.append(v);parent.append(row);}
function graph(parent,id,label){const c=card(parent,label),canvas=make('canvas');canvas.id=id;canvas.width=640;canvas.height=160;canvas.setAttribute('role','img');canvas.setAttribute('aria-label',label);c.append(canvas);return c;}
const quick=card(panels.Overview,'Station readiness');quick.append(make('p','Live service, radio, clock and power state. Use the other tabs for detailed measurements and maintenance.'));
value(quick,'readiness','Readiness');value(quick,'radio-model','Radio identification');value(quick,'remaining','Estimated battery runtime');value(quick,'previous','Previous qFT8 version');const quickLink=make('button','Open maintenance','secondary');quickLink.onclick=()=>select('Maintenance');quick.append(quickLink);
const extras=make('div',undefined,'split extra');panels['Network & power'].append(extras);
graph(extras,'battery-chart','Battery voltage history');graph(extras,'traffic-chart','Wi-Fi throughput history (KiB/s)');
const clientcard=card(panels['Network & power'],'Portable hotspot');value(clientcard,'station-count','Associated stations');clientcard.append(make('p','Association count from the wireless driver; client identities are not exposed.'));

return { $, make, panels, card, value, graph, select };
}
