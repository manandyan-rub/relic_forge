import { chromium } from 'playwright-core'; import fs from 'fs'; import { SCENES, SIZE } from './scenes.mjs'; import { workdir, chromePath } from './work.mjs';
process.chdir(workdir);
fs.mkdirSync('ui', { recursive: true });
const b = await chromium.launch({ executablePath: chromePath, args: ['--no-sandbox', '--force-color-profile=srgb'] });
for (const [k, f] of Object.entries(SCENES)) { const p = await b.newPage({ viewport: { width: SIZE[0], height: SIZE[1] } }); await p.setContent(`<style>html,body{margin:0;overflow:hidden}svg{display:block}</style>${f()}`); await p.screenshot({ path: `ui/scene-${k}.png` }); await p.close(); }
await b.close();
