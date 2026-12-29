// Interaction and motion QA in headless Chromium: node qa_motion.mjs   (needs CH env var)
import {createRequire} from 'module'; const pw=createRequire(import.meta.url)('playwright'); const engine=process.env.BROWSER||'chromium'; // or webkit, firefox
import path from 'path'; import fs from 'fs'; import {fileURLToPath} from 'url';
const here=path.dirname(fileURLToPath(import.meta.url));
const out=path.join(here,'png-steps'); fs.mkdirSync(out,{recursive:true});
const b=await pw[engine].launch(engine==='chromium'?{executablePath:process.env.CH}:{});
const log=[]; const ok=(c,m)=>{log.push((c?'PASS ':'FAIL ')+m); if(!c) process.exitCode=1;};
async function open(opts={}){const ctx=await b.newContext({viewport:{width:1600,height:900},...opts});const p=await ctx.newPage();const errs=[];p.on('console',m=>m.type()==='error'&&errs.push(m.text()));p.on('pageerror',e=>errs.push(String(e)));p.on('requestfailed',r=>errs.push('REQFAIL '+r.url()));p.errs=errs;return p;}
const st=p=>p.evaluate(()=>deck.state());
// 1. step screenshots for every animated slide: step 0, middle, final (transitions settled)
let p=await open();
await p.goto('file://'+here+'/deck.html#1'); await p.waitForTimeout(300);
const info=await p.evaluate(()=>deck.slides.map((s,i)=>({i,steps:+s.dataset.steps,num:s.dataset.num})));
let shots=0;
for(const s of info){ if(!s.steps) continue;
  const mids=[...new Set([0,Math.ceil(s.steps/2),s.steps])];
  for(const k of mids){ await p.evaluate(([i,k])=>deck.go(i,k),[s.i,k]); await p.waitForTimeout(750);
    await p.screenshot({path:`${out}/s${String(s.i+1).padStart(2,'0')}-step${k}.png`}); shots++; } }
ok(shots>0,`captured ${shots} intermediate step screenshots`);
// 2. navigation semantics (slides with steps open at step 1: the first group enters on arrival)
await p.evaluate(()=>deck.go(1,0)); await p.waitForTimeout(250); let s=await st(p); ok(s.cur===1&&s.step===1,'arriving on an animated slide plays its first group (step 1)');
await p.keyboard.press('ArrowRight'); s=await st(p); ok(s.step===2,'ArrowRight advances step');
await p.keyboard.press('Space'); s=await st(p); ok(s.step===3,'Space advances to the final step');
await p.keyboard.press('ArrowRight'); await p.waitForTimeout(250); s=await st(p); ok(s.cur===2&&s.step===1,'ArrowRight at final step moves to next slide (first group plays)');
await p.keyboard.press('ArrowLeft'); await p.waitForTimeout(250); s=await st(p); ok(s.cur===1&&s.step===3,'ArrowLeft returns to previous slide at its final step (deterministic back)');
await p.keyboard.press('ArrowLeft'); s=await st(p); ok(s.step===2,'ArrowLeft steps back');
await p.keyboard.press('ArrowLeft'); s=await st(p); ok(s.step===1,'ArrowLeft steps back to the minimum step'); await p.keyboard.press('ArrowLeft'); await p.waitForTimeout(250); s=await st(p); ok(s.cur===0,'ArrowLeft at minimum step leaves the slide');
const sig=()=>p.evaluate(()=>[...deck.slides[deck.state().cur].querySelectorAll('[data-s],[data-u]')].map(e=>e.classList.contains('on')?1:0).join(''));
await p.evaluate(()=>deck.go(1,0)); await p.waitForTimeout(250); for(let k=0;k<2;k++) await p.keyboard.press('ArrowRight'); const fwd=await sig();
await p.keyboard.press('ArrowLeft'); await p.keyboard.press('ArrowLeft'); await p.keyboard.press('ArrowRight'); await p.keyboard.press('ArrowRight'); const again=await sig();
ok(fwd===again,'visibility signature identical after forward/back/forward');
// reset and replay
await p.keyboard.press('x'); s=await st(p); ok(s.step===1,'X resets slide to its minimum step');
await p.keyboard.press('r'); await p.waitForTimeout(4200); s=await st(p); ok(s.step===s.max,'R replays to final step');
await p.keyboard.press('r'); await p.waitForTimeout(150); s=await st(p); ok(s.step===0,'replay restarts from step 0, then advances by itself'); await p.waitForTimeout(500); s=await st(p); ok(s.step>=1,'replay advances'); await p.keyboard.press('x');
// home/end/pgdn/pgup
await p.keyboard.press('Home'); s=await st(p); ok(s.cur===0,'Home'); await p.keyboard.press('End'); s=await st(p); ok(s.cur===s.n-1,'End');
await p.keyboard.press('PageUp'); s=await st(p); ok(s.cur===s.n-2,'PageUp'); await p.keyboard.press('PageDown'); s=await st(p); ok(s.cur===s.n-1,'PageDown');
// hash navigation
await p.goto('file://'+here+'/deck.html#12.3'); await p.waitForTimeout(300); s=await st(p); ok(s.cur===11&&s.step===3,'hash #12.3 opens slide 12 at step 3');
await p.evaluate(()=>{location.hash='#20'}); await p.waitForTimeout(200); s=await st(p); ok(s.cur===19,'hashchange to #20');
ok((await p.evaluate(()=>location.hash)).startsWith('#20'),'hash kept in sync after navigation');
// short path: next and previous stay on its slides, G still reaches the others
await p.goto('file://'+here+'/deck.html?path=brief#1'); await p.waitForTimeout(300);
const on=await p.evaluate(()=>deck.slides.map((s,i)=>(' '+s.dataset.paths+' ').includes(' brief ')?i:-1).filter(i=>i>=0));
const seen=[0]; for(let k=0;k<200&&seen.length<on.length;k++){ await p.keyboard.press('ArrowRight'); const c=(await st(p)).cur; if(c!==seen.at(-1)) seen.push(c); }
ok(on.length===10&&JSON.stringify(seen)===JSON.stringify(on),`brief path visits its 10 slides in order ${JSON.stringify(seen)}`);
await p.keyboard.press('PageUp'); ok((await st(p)).cur===on.at(-2),'brief path: PageUp stays on the path');
await p.keyboard.press('g'); await p.keyboard.type('20'); await p.keyboard.press('Enter'); ok((await st(p)).cur===19,'brief path: G still reaches any slide');
await p.goto('file://'+here+'/deck.html#1'); await p.waitForTimeout(200);
// go to
await p.keyboard.press('g'); await p.keyboard.type('7'); await p.keyboard.press('Enter'); s=await st(p); ok(s.cur===6,'G 7 Enter goes to slide 7');
await p.keyboard.press('g'); await p.keyboard.type('b3'); await p.keyboard.press('Enter'); s=await st(p); ok(await p.evaluate(()=>deck.slides[deck.state().cur].dataset.num)==='B3','G b3 goes to backup 3');
// notes panel
await p.keyboard.press('n'); ok(await p.evaluate(()=>getComputedStyle(document.getElementById('np')).display!=='none'&&document.getElementById('np').textContent.length>50),'N shows notes panel with text'); await p.screenshot({path:`${out}/notes-open.png`}); await p.keyboard.press('n');
// overview
await p.keyboard.press('o'); await p.waitForTimeout(500); ok(await p.evaluate(()=>document.querySelectorAll('#ov .ov-item').length===deck.slides.length),'O opens overview grid with all slides'); await p.screenshot({path:`${out}/overview.png`});
await p.locator('#ov .ov-item').nth(4).click(); s=await st(p); ok(s.cur===4&&await p.evaluate(()=>!document.body.classList.contains('ovw')),'click in overview opens that slide and closes it');
// fullscreen request
const fs_=await p.evaluate(async()=>{try{await document.documentElement.requestFullscreen();return !!document.fullscreenElement}catch(e){return 'err:'+e.message}});
log.push('INFO fullscreen request result: '+fs_); await p.keyboard.press('f');
// controls bar buttons
await p.goto('file://'+here+'/deck.html#2'); await p.waitForTimeout(200); await p.waitForTimeout(250); await p.locator('#bar [data-act=next]').click(); s=await st(p); ok(s.step===2,'toolbar Next button');
await p.locator('#bar [data-act=reset]').click(); s=await st(p); ok(s.step===1,'toolbar Reset button');
// frame time sanity during replay of the heaviest slide
await p.goto('file://'+here+'/deck.html#21'); await p.waitForTimeout(300);
const ft=await p.evaluate(()=>new Promise(res=>{const ts=[];let n=0;function f(t){ts.push(t);if(++n<150)requestAnimationFrame(f);else{const d=ts.slice(1).map((x,i)=>x-ts[i]);res({avg:d.reduce((a,b)=>a+b)/d.length,max:Math.max(...d),over50:d.filter(x=>x>50).length});}}deck.replay();requestAnimationFrame(f);}));
log.push(`INFO frame times during replay (slide 21): avg ${ft.avg.toFixed(1)} ms, max ${ft.max.toFixed(0)} ms, frames >50 ms: ${ft.over50}`); ok(ft.avg<25,'average frame time under 25 ms');
ok(p.errs.length===0,'no console errors or failed requests: '+JSON.stringify(p.errs));
// 3. reduced motion
const q=await open({reducedMotion:'reduce'}); await q.goto('file://'+here+'/deck.html#2'); await q.waitForTimeout(300);
const rm=await q.evaluate(()=>{const s=deck.slides[1];const on=[...s.querySelectorAll('[data-s]')].every(e=>e.classList.contains('on'));const tr=getComputedStyle(s.querySelector('.st')).transitionDuration;return {on,tr,mode:deck.state().mode}});
ok(rm.on&&rm.mode==='static'&&/^0s/.test(rm.tr),`reduced motion: final state at once, no transitions (${JSON.stringify(rm)})`);
await q.keyboard.press('ArrowRight'); ok((await st(q)).cur===2,'reduced motion: arrow goes to next slide'); ok(q.errs.length===0,'reduced motion: no console errors');
// 4. print mode
const pr=await open(); await pr.goto('file://'+here+'/deck.html?print'); await pr.waitForTimeout(500);
const pm=await pr.evaluate(()=>{const sl=[...document.querySelectorAll('.slide')];const frames=sl.filter(s=>s.dataset.frame).length;const hiddenTransient=sl.filter(s=>!s.dataset.frame).some(s=>[...s.querySelectorAll('[data-u]')].some(e=>e.classList.contains('on')));const hiddenInitial=sl.filter(s=>!s.dataset.frame).some(s=>[...s.querySelectorAll('[data-s]:not([data-u])')].some(e=>!e.classList.contains('on')));return {pages:sl.length,frames,hiddenTransient,hiddenInitial}});
ok(!pm.hiddenTransient&&!pm.hiddenInitial,'print: every final page shows all steps and no transient layer '+JSON.stringify(pm));
await b.close(); console.log(log.join('\n'));
