import { chromium } from 'playwright-core'; import fs from 'fs'; import * as F from './frames.mjs'; import { workdir, chromePath } from './work.mjs';
process.chdir(workdir);
fs.mkdirSync('ui', { recursive: true });
const b = await chromium.launch({ executablePath: chromePath, args: ['--no-sandbox', '--force-color-profile=srgb'] });
const shot = async (name, svg, w, h, scale = 1) => { const p = await b.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: scale }); await p.setContent(`<style>html,body{margin:0;background:transparent;overflow:hidden}svg{display:block}</style>${svg}`); await p.screenshot({ path: `ui/${name}.png`, omitBackground: true }); await p.close(); };
for (const w of ['BLOOM', 'BLIGHT']) { const k = w.toLowerCase();
	await shot(`${k}-tile-frame`, F.tileFrame(w), 240, 240); await shot(`${k}-reel-back`, F.reelBack(w), 1250, 806); await shot(`${k}-cabinet`, F.cabinet(w), 480, 480); await shot(`${k}-corner`, F.corner(w), 390, 390); }
for (const [k, c] of Object.entries(F.TILES)) await shot(`${k}-tile`, F.tileBack(k.split('-')[0].toUpperCase(), c), 480, 310);
await b.close();
