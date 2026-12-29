// Behaviour of each standalone presentation, offline: node qa_standalone.mjs   (needs playwright + CH env var)
import {createRequire} from 'module'; const pw=createRequire(import.meta.url)('playwright');
import fs from 'fs'; import path from 'path'; import {fileURLToPath} from 'url';
const dir=path.join(path.dirname(fileURLToPath(import.meta.url)),'presentations');
const b=await pw.chromium.launch({executablePath:process.env.CH});
const budget={'10min':10,'20min':19,'30min':30};
const files=fs.readdirSync(dir).filter(f=>f.endsWith('.html')).sort();
let failed=files.length!==5;
for(const f of files){
  const name=f.replace('presentation-','').replace('.html','');
  const ctx=await b.newContext({viewport:{width:1600,height:900},offline:true}); const p=await ctx.newPage();
  const errs=[];p.on('console',m=>m.type()==='error'&&errs.push(m.text()));p.on('pageerror',e=>errs.push(String(e)));p.on('requestfailed',r=>errs.push('REQFAIL '+r.url()));
  await p.goto('file://'+dir+'/'+f); await p.waitForTimeout(300);
  const st=()=>p.evaluate(()=>deck.state());
  const n=(await st()).n;
  const info=await p.evaluate(()=>({nums:deck.slides.map(s=>s.dataset.num),foot:deck.slides[0].querySelector('.foot').textContent,
    steps:deck.slides.reduce((a,s)=>a+(+s.dataset.steps||0),0),images:[...document.images].every(i=>i.src.startsWith('data:')&&i.naturalWidth>0),
    notes:deck.slides.every(s=>s.querySelector('aside.notes').textContent.length>20)}));
  // walk the whole deck with the keyboard: every slide reached, every reveal step played
  const seen=new Set([0]); let advanced=0;
  for(let k=0;k<600;k++){const a=await st(); if(a.cur===n-1&&a.step===a.max)break; await p.keyboard.press('ArrowRight'); await p.waitForTimeout(110); const c=await st(); seen.add(c.cur); if(c.cur===a.cur&&c.step>a.step)advanced++;}
  const end=await st();
  await p.keyboard.press('n'); const panel=await p.evaluate(()=>getComputedStyle(document.getElementById('np')).display!=='none'&&document.getElementById('np').textContent.length>20); await p.keyboard.press('n');
  await p.keyboard.press('o'); await p.waitForTimeout(300); const ov=await p.evaluate(()=>document.querySelectorAll('#ov .ov-item').length); await p.keyboard.press('Escape');
  await p.keyboard.press('f'); await p.waitForTimeout(300); const full=await p.evaluate(()=>!!document.fullscreenElement);
  await p.goto('file://'+dir+'/'+f+'?print'); await p.waitForTimeout(400); const pages=await p.evaluate(()=>document.querySelectorAll('.slide').length);
  const ok=(!budget[name]||budget[name]===n)&&seen.size===n&&end.cur===n-1&&panel&&ov===n&&full&&pages===n&&info.images&&info.notes&&!errs.length&&info.foot.includes('/ ');
  if(!ok)failed=true;
  console.log(ok?'PASS':'FAIL',f,JSON.stringify({slides:n,reached:seen.size,revealSteps:advanced,ofDeclared:info.steps,overview:ov,notesPanel:panel,fullscreen:full,printPages:pages,images:info.images,notes:info.notes,errors:errs}));
  await ctx.close();
}
await b.close(); process.exit(failed?1:0);
