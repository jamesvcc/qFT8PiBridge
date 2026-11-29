// Client-side search over the bundled local documentation index.
'use strict';
const input=document.getElementById('search'),results=document.getElementById('results');
let chapters;
input.addEventListener('input',async()=>{
 const term=input.value.trim().toLowerCase();
 results.replaceChildren();
 if(!term)return;
 try{
   if(!chapters){const res=await fetch('/manual/search.json');if(!res.ok)throw Error('Search unavailable');chapters=await res.json();}
   if(term!==input.value.trim().toLowerCase())return;
   const words=term.split(/\s+/),matches=chapters.filter(c=>words.every(w=>(c.title+' '+c.text).toLowerCase().includes(w)));
   const summary=document.createElement('small');summary.textContent=matches.length+' matching chapters';results.append(summary);
   for(const c of matches){const a=document.createElement('a');a.href=c.url;a.textContent=c.title;results.append(a);}
 }catch(e){results.textContent='Search unavailable; use chapter navigation.';}
});
