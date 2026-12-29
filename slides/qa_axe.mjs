// axe-core 4.14.1 (installed package, no network) on every slide in its final state, plus overlay states.
import {createRequire} from 'module'; const pw=createRequire(import.meta.url)('playwright'); const engine=process.env.BROWSER||'chromium'; // or webkit, firefox
import fs from 'fs'; import path from 'path'; import {fileURLToPath} from 'url';
const here=path.resolve(process.env.DECK_DIR||path.dirname(fileURLToPath(import.meta.url))); // DECK_DIR=slides/tech checks the companion
const axeSrc=fs.readFileSync(createRequire(import.meta.url).resolve('axe-core/axe.min.js'),'utf8');
const b=await pw[engine].launch(engine==='chromium'?{executablePath:process.env.CH}:{});const p=await b.newPage({viewport:{width:1600,height:900}});
await p.goto('file://'+(process.env.DECK_FILE?path.resolve(process.env.DECK_FILE):here+'/deck.html')+'?static');await p.waitForTimeout(300);await p.evaluate(axeSrc);await p.waitForTimeout(3200);
const n=await p.evaluate(()=>deck.state().n);const agg={};
for(let i=0;i<n;i++){
  await p.evaluate(i=>deck.go(i,0),i);
  const r=await p.evaluate(async()=>{const res=await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa','wcag22aa','best-practice']}});return res.violations.map(v=>({id:v.id,impact:v.impact,n:v.nodes.length,t:v.nodes[0].target.join(' ').slice(0,80)}))});
  for(const v of r){(agg[v.id]??={impact:v.impact,slides:[],t:v.t}).slides.push(i+1)}
}
for(const [id,v] of Object.entries(agg)) console.log(id,v.impact,'slides',v.slides.length,'e.g.',v.t);
await p.evaluate(()=>document.body.classList.add('bar'));await p.waitForTimeout(500);
const rb=await p.evaluate(async()=>{const res=await axe.run(document.getElementById('bar'));return res.violations.map(v=>v.id)});console.log('toolbar visible, violations:',JSON.stringify(rb));
console.log('slides scanned',n,'distinct rules violated',Object.keys(agg).length);
await b.close();
