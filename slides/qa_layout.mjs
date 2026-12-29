// Layout probe: final state of every slide in headless Chromium. node qa_layout.mjs   (needs global playwright + CH env var)
import {createRequire} from 'module'; const pw=createRequire(import.meta.url)('playwright'); const engine=process.env.BROWSER||'chromium'; // or webkit, firefox
import path from 'path'; import {fileURLToPath} from 'url';
const here=path.resolve(process.env.DECK_DIR||path.dirname(fileURLToPath(import.meta.url))); // DECK_DIR=slides/tech checks the companion
const b=await pw[engine].launch(engine==='chromium'?{executablePath:process.env.CH}:{});
const p=await b.newPage({viewport:{width:1600,height:900}});
const errs=[];p.on('console',m=>m.type()==='error'&&errs.push(m.text()));p.on('pageerror',e=>errs.push(String(e)));p.on('requestfailed',r=>errs.push('REQFAIL '+r.url()));
await p.goto('file://'+(process.env.DECK_FILE?path.resolve(process.env.DECK_FILE):here+'/deck.html')+'?static');
await p.waitForTimeout(300);
const n=await p.evaluate(()=>deck.state().n);
const out=[];
for(let i=0;i<n;i++){
  const r=await p.evaluate((i)=>{
    deck.go(i,0);
    const s=deck.slides[i]; const sr=s.getBoundingClientRect(); const res=[]; const num=s.dataset.num;
    const items=[];
    const w=document.createTreeWalker(s,NodeFilter.SHOW_TEXT);let tn;
    while(tn=w.nextNode()){
      const t=tn.textContent.trim(); if(!t)continue; const el=tn.parentElement;
      if(el.closest('aside')||el.closest('.foot')||el.closest('.frame-tag'))continue;
      if(el.closest('.st')&&!el.closest('.st').classList.contains('on')&&el.closest('.st').dataset.s!==undefined)continue;
      const rg=document.createRange();rg.selectNodeContents(tn);const bb=rg.getBoundingClientRect();
      if(bb.width===0)continue;
      let fs=parseFloat(getComputedStyle(el).fontSize);
      const b={l:bb.left-sr.left,r:bb.right-sr.left,t:bb.top-sr.top,b:bb.bottom-sr.top};
      if(el.tagName==='text'||el.closest('svg')&&el.tagName==='tspan'){const y=parseFloat(el.getAttribute('y'))||0;}
      items.push({t:t.slice(0,34),b,fs,tag:el.closest('.ttl')?'ttl':(el.closest('.kick')?'kick':'')});
    }
    for(const it of items){
      const b=it.b;
      if(it.fs<16)res.push(`SMALL ${it.fs} "${it.t}"`);
      if(b.r>1530||b.l<62)res.push(`X-OUT ${Math.round(b.l)}-${Math.round(b.r)} "${it.t}"`);
      if(b.b>846&&it.tag==='')res.push(`Y-LOW ${Math.round(b.b)} "${it.t}"`);
    }
    for(let a=0;a<items.length;a++)for(let c=a+1;c<items.length;c++){
      const A=items[a].b,B=items[c].b;const ox=Math.min(A.r,B.r)-Math.max(A.l,B.l),oy=Math.min(A.b,B.b)-Math.max(A.t,B.t);
      if(ox>4&&oy>6)res.push(`OVERLAP "${items[a].t}" x "${items[c].t}"`);
    }
    // images
    s.querySelectorAll('img').forEach(im=>{if(!im.complete||!im.naturalWidth)res.push('IMG-MISSING '+im.src)});
    return {num,res};
  },i);
  out.push(r);
}
let bad=0;for(const r of out){ if(r.res.length){bad++;console.log('['+r.num+']');r.res.slice(0,12).forEach(x=>console.log('   '+x));} }
console.log('slides',n,'with findings',bad,'console errors',JSON.stringify(errs));
await b.close();
