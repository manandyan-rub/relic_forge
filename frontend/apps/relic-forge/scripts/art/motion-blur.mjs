// Photograph each finished reel symbol, exactly as the game draws it, on a clear background.
import { chromium } from 'playwright-core'; import fs from 'fs';
import { workdir, chromePath } from './work.mjs';
// Needs the dev server (pnpm dev). Afterwards run motion-blur.py.
process.chdir(workdir);
fs.mkdirSync('cells',{recursive:true});
const b=await chromium.launch({executablePath:chromePath,args:['--no-sandbox','--mute-audio']});
const p=await (await b.newContext({viewport:{width:1280,height:720},deviceScaleFactor:2,reducedMotion:'reduce'})).newPage();
for(const w of['BLOOM','BLIGHT']){await p.goto(`${process.env.APP_ORIGIN ?? 'http://127.0.0.1:3006'}/?demo=true`);await p.waitForFunction(()=>document.querySelector('.petal-world')?.dataset.busy==='false');if(w==='BLIGHT')await p.locator('.world-choice').nth(1).click();await p.waitForTimeout(700);
 for(const s of['keeper','traveler','guardian','flower','lantern','key','book','mushroom','wild','scatter']){
  const box=await p.evaluate(({s,w})=>{const k=w.toLowerCase();document.querySelector('#cell-shot')?.remove();const main=document.querySelector('.petal-world');const from=document.querySelector('.reel-cell .symbol-'+s)??document.querySelector('.reel-cell .symbol-keeper');const cell=from.closest('.reel-cell').getBoundingClientRect();
   const o=document.createElement('div');o.id='cell-shot';o.style.cssText=`position:fixed;left:100px;top:100px;width:${cell.width}px;height:${cell.height}px;z-index:99999`;const c=from.cloneNode(true);
   if(!document.querySelector('.reel-cell .symbol-'+s)){c.className='symbol special-art symbol-'+s;c.innerHTML=`<span class="card" style="background-image:url('./art/frame/${k}-${s}-tile.webp?v=1')"></span><span class="card-rays"></span><span class="card-frame"></span><img class="face special-img" src="./art/${k}-${s}.webp?v=5">`;}
   o.append(c);main.append(o);document.documentElement.style.background='transparent';document.body.style.background='transparent';main.style.background='transparent';for(const e of main.children)if(e!==o)e.style.visibility='hidden';return{x:100,y:100-cell.height*.2,width:cell.width,height:cell.height*1.4};},{s,w});
  await p.waitForFunction(()=>[...document.querySelectorAll('#cell-shot img')].every(i=>i.complete&&i.naturalWidth));await p.waitForTimeout(120);
  await p.screenshot({path:`cells/${w.toLowerCase()}-${s}.png`,clip:box,omitBackground:true});}
}
await b.close();
