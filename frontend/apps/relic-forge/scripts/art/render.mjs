import { chromium } from 'playwright-core';
import fs from 'fs';
import { workdir, chromePath } from './work.mjs';
// node render.mjs <module> <outDir> <size> <frames> name...   (frames 0 = one still at rest)
const [mod, out, size, frames, ...names] = process.argv.slice(2);
globalThis.WIDE = Number(frames) > 0;
const m = await import(new URL(mod, import.meta.url)); process.chdir(workdir); fs.mkdirSync(out, { recursive: true });
const b = await chromium.launch({ executablePath: chromePath, args: ['--no-sandbox', '--force-color-profile=srgb'] });
const S = Number(size), F = Number(frames);
const p = await b.newPage({ viewport: { width: S, height: S } });
for (const k of names.length ? names : Object.keys(m.props)) {
	for (let i = 0; i < Math.max(1, F); i++) {
		await p.setContent(`<style>html,body{margin:0;background:transparent;overflow:hidden}svg{display:block}</style>${m.props[k](F ? i / F : null, S)}`);
		await p.screenshot({ path: `${out}/${k}${F ? '-' + String(i).padStart(2, '0') : ''}.png`, omitBackground: true });
	}
}
await b.close();
