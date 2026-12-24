import { INK, form, line, ell, lin, rad, G, n, TAU, id, svg as wrap } from './kit.mjs';
import * as K from './kit.mjs';
const P = {
	BLOOM: { ink: '#24140d', hi: '#fff3c0', mid: '#f0c25a', lo: '#b8791f', deep: '#6e3f0e', body: ['#3f7a4c', '#24523a', '#143326'], leaf: ['#d3ec86', '#5fa148', '#27603a'], petal: ['#ffe3ea', '#ff93b0', '#d8446f'], heart: ['#fff6bf', '#ffc93c', '#c9741a'] },
	BLIGHT: { ink: '#1b0d14', hi: '#ffe0bf', mid: '#dd9560', lo: '#93502a', deep: '#4a2110', body: ['#6b3b58', '#432138', '#260f22'], leaf: ['#a99a6e', '#5f5a3c', '#2e2b1f'], petal: ['#ffc6ee', '#d653a8', '#6d1a5a'], heart: ['#ffe9b8', '#ff8a3c', '#8a2c10'] },
};
const doc = (w, h, body, defs = '') => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}"><defs>${defs}</defs>${body}</svg>`;
const kitDefs = (() => { const s = wrap('', { size: 10 }); return s.slice(s.indexOf('<defs>') + 6, s.indexOf('</defs>')); })();
const rr = (x, y, w, h, r) => `M${x + r} ${y}H${x + w - r}A${r} ${r} 0 0 1 ${x + w} ${y + r}V${y + h - r}A${r} ${r} 0 0 1 ${x + w - r} ${y + h}H${x + r}A${r} ${r} 0 0 1 ${x} ${y + h - r}V${y + r}A${r} ${r} 0 0 1 ${x + r} ${y}Z`;
const ring = (o, i) => `${o}${i}`;

/** 9-slice card frame, 240x240, corners 72. Transparent middle. */
export function tileFrame(w) {
	const c = P[w], g = lin([[0, c.hi], [0.28, c.mid], [0.62, c.lo], [1, c.deep]], 0, 0, 1, 1), g2 = lin([[0, c.deep], [0.5, c.lo], [1, c.hi]], 0, 0, 1, 1);
	const S = 240;
	const corner = (x, y, r) => G(`translate(${x} ${y}) rotate(${r})`, w === 'BLOOM'
		? `<path d="M0 0C12 -2 26 4 34 16C22 18 8 14 0 0ZM0 0C-2 12 4 26 16 34C18 22 14 8 0 0Z" fill="${c.leaf[1]}" stroke="${c.ink}" stroke-width="3.4" stroke-linejoin="round"/><path d="M4 2C14 4 24 9 31 15M2 4C4 14 9 24 15 31" stroke="${c.leaf[0]}" stroke-width="2.4" fill="none" stroke-linecap="round"/><circle r="8.5" fill="${c.petal[1]}" stroke="${c.ink}" stroke-width="3.4"/><circle r="3" fill="${c.heart[0]}"/>`
		: `<path d="M-2 -2L40 8L22 14L30 24L16 20L20 38L8 26L8 40Z" fill="${c.lo}" stroke="${c.ink}" stroke-width="3.4" stroke-linejoin="round"/><path d="M2 2L30 9M2 2L9 30" stroke="${c.hi}" stroke-width="2.4" stroke-linecap="round"/><circle r="8" fill="${c.petal[1]}" stroke="${c.ink}" stroke-width="3.4"/><circle r="2.8" fill="${c.heart[0]}"/>`);
	return doc(S, S, `
<path fill-rule="evenodd" d="${ring(rr(3, 3, 234, 234, 34), rr(25, 25, 190, 190, 18))}" fill="${c.ink}"/>
<path fill-rule="evenodd" d="${ring(rr(8, 8, 224, 224, 29), rr(20.5, 20.5, 199, 199, 21))}" fill="url(#${g[0]})"/>
<path d="${rr(10.5, 10.5, 219, 219, 27)}" fill="none" stroke="${c.hi}" stroke-width="2.4" opacity=".75"/>
<path d="${rr(18.4, 18.4, 203.2, 203.2, 22)}" fill="none" stroke="url(#${g2[0]})" stroke-width="2.6"/>
<path d="${rr(28, 28, 184, 184, 16)}" fill="none" stroke="#fff" stroke-width="2.4" opacity=".28"/>
${corner(17, 17, 0)}${corner(223, 17, 90)}${corner(223, 223, 180)}${corner(17, 223, 270)}`, g[1] + g2[1]);
}

/** Card backing: light behind the character, rays and a faint petal damask. */
export function tileBack(w, [a, b, d]) {
	const g = rad([[0, a], [0.46, b], [1, d]], 0.5, 0.46, 0.72);
	let rays = ''; for (let i = 0; i < 18; i++) { const q = (i / 18) * TAU, z = q + TAU / 36; rays += `<path d="M240 146L${n(240 + Math.cos(q) * 420)} ${n(146 + Math.sin(q) * 420)}L${n(240 + Math.cos(z) * 420)} ${n(146 + Math.sin(z) * 420)}Z" fill="${a}" opacity=".2"/>`; }
	let dam = ''; for (let y = 0; y < 5; y++) for (let x = 0; x < 7; x++) dam += G(`translate(${x * 80 + (y % 2) * 40} ${y * 78}) scale(.62)`, [0, 72, 144, 216, 288].map((r) => `<path transform="rotate(${r})" d="M0 -6C-15 -18 -14 -40 0 -50C14 -40 15 -18 0 -6Z"/>`).join(''));
	const v = rad([[0.45, '#000', 0], [1, d, 0.75]], 0.5, 0.48, 0.72);
	return doc(480, 310, `<rect width="480" height="310" fill="url(#${g[0]})"/>${rays}<g fill="${d}" opacity=".15">${dam}</g><rect width="480" height="310" fill="url(#${v[0]})"/>`, g[1] + v[1]);
}

/** Reel backing: warm paper, soft light in the middle, each reel rounded like a drum, faint vines. */
export function reelBack(w) {
	const L = w === 'BLOOM' ? { a: '#fff8e2', b: '#f3e3ba', c: '#d9bd84', edge: '#7a5420', vine: '#9a7434', rod: ['#7c4d17', '#f3cd74', '#a5691d'] } : { a: '#e9dbe6', b: '#c5aebf', c: '#8d7089', edge: '#2c1029', vine: '#5a3552', rod: ['#3b1a18', '#d99468', '#6d3420'] };
	const g = rad([[0, L.a], [0.55, L.b], [1, L.c]], 0.5, 0.45, 0.75), dr = lin([[0, L.edge, 0.3], [0.16, L.edge, 0], [0.84, L.edge, 0], [1, L.edge, 0.3]], 0, 0, 1, 0), tb = lin([[0, L.edge, 0.55], [0.07, L.edge, 0.16], [0.18, L.edge, 0], [0.84, L.edge, 0], [0.94, L.edge, 0.14], [1, L.edge, 0.48]]);
	const W = 1250, H = 806, cw = W / 5;
	let o = `<rect width="${W}" height="${H}" fill="url(#${g[0]})"/>`;
	for (let r = 0; r < 5; r++) {
		const x = r * cw + cw / 2, m = r % 2 ? -1 : 1; let v = '', d = `M${x} ${H + 20}`;
		for (let i = 0; i < 8; i++) { const y = H - i * 110; d += `C${x + 62 * m * (i % 2 ? -1 : 1)} ${y - 36} ${x + 62 * m * (i % 2 ? -1 : 1)} ${y - 76} ${x} ${y - 110}`; const s = m * (i % 2 ? -1 : 1); v += G(`translate(${x + 40 * s} ${y - 56}) rotate(${s > 0 ? 35 : 145})`, `<path d="M0 0C12 -26 44 -32 66 -14C50 8 20 14 0 0Z" fill="${L.vine}"/>`) + G(`translate(${x + 14 * s} ${y - 100}) rotate(${s > 0 ? 200 : -20})`, `<path d="M0 0C10 -20 34 -26 50 -11C38 6 16 11 0 0Z" fill="${L.vine}"/>`); }
		o += `<g opacity=".1"><path d="${d}" fill="none" stroke="${L.vine}" stroke-width="7"/>${v}</g><rect x="${r * cw}" width="${cw}" height="${H}" fill="url(#${dr[0]})"/>`;
	}
	o += `<rect width="${W}" height="${H}" fill="url(#${tb[0]})"/>`;
	const rg = lin([[0, L.rod[0]], [0.4, L.rod[1]], [1, L.rod[2]]], 0, 0, 1, 0);
	for (let r = 1; r < 5; r++) o += `<rect x="${r * cw - 5}" width="10" height="${H}" fill="${L.edge}" opacity=".55"/><rect x="${r * cw - 3}" width="6" height="${H}" fill="url(#${rg[0]})"/>`;
	return doc(W, H, o, g[1] + dr[1] + tb[1] + rg[1]);
}

/** Cabinet: 9-slice enamel and gold case, 480x480, corners 120. */
export function cabinet(w) {
	const c = P[w], S = 480, g = lin([[0, c.hi], [0.25, c.mid], [0.6, c.lo], [1, c.deep]], 0, 0, 1, 1), b = lin([[0, c.body[0]], [0.5, c.body[1]], [1, c.body[2]]], 0, 0, 0, 1), gi = lin([[0, c.deep], [0.45, c.lo], [1, c.hi]], 0, 0, 1, 1);
	return doc(S, S, `
<path d="${rr(3, 3, 474, 474, 54)}" fill="${c.ink}"/><path d="${rr(10, 10, 460, 460, 48)}" fill="url(#${g[0]})"/><path d="${rr(13, 13, 454, 454, 46)}" fill="none" stroke="${c.hi}" stroke-width="3" opacity=".8"/>
<path d="${rr(24, 24, 432, 432, 37)}" fill="${c.ink}"/><path d="${rr(28, 28, 424, 424, 34)}" fill="url(#${b[0]})"/><path d="${rr(34, 34, 412, 412, 30)}" fill="none" stroke="${c.mid}" stroke-width="2.6" opacity=".55"/>`, g[1] + b[1] + gi[1]);
}

const petalD = (r) => `M0 ${n(-r * 0.12)}C${n(-r * 0.6)} ${n(-r * 0.34)} ${n(-r * 0.54)} ${n(-r)} ${n(-r * 0.1)} ${n(-r * 1.02)}L0 ${n(-r * 0.88)}L${n(r * 0.1)} ${n(-r * 1.02)}C${n(r * 0.54)} ${n(-r)} ${n(r * 0.6)} ${n(-r * 0.34)} 0 ${n(-r * 0.12)}Z`;
function blossom(c, x, y, r, rot, k = 6, tone) {
	const t = tone ?? c.petal; let s = '';
	for (let i = 0; i < k; i++) s += G(`rotate(${(i * 360) / k})`, form(petalD(r), { fill: lin([[0, t[0]], [0.5, t[1]], [1, t[2]]]), ink: 5, stroke: c.ink, vol: 's', lines: [`M0 ${n(-r * 0.3)}L0 ${n(-r * 0.68)}`], inkIn: 2.6 }));
	return G(`translate(${x} ${y}) rotate(${rot})`, s + form(ell(0, 0, r * 0.27, r * 0.27), { fill: rad([[0, c.heart[0]], [0.5, c.heart[1]], [1, c.heart[2]]], 0.38, 0.34, 0.8), ink: 5, stroke: c.ink, vol: 's' }));
}
const sprig = (c, x, y, a, len, wide, tone = 0) => G(`translate(${x} ${y}) rotate(${a})`, form(`M0 0C${-wide} ${n(-len * 0.3)} ${-wide} ${n(-len * 0.72)} 0 ${-len}C${wide} ${n(-len * 0.72)} ${wide} ${n(-len * 0.3)} 0 0Z`, { fill: lin(tone ? [[0, c.leaf[1]], [1, c.leaf[2]]] : [[0, c.leaf[0]], [0.45, c.leaf[1]], [1, c.leaf[2]]]), ink: 5.5, stroke: c.ink, vol: `s@${a}`, lines: [`M0 -8L0 ${n(-len * 0.88)}`, `M0 ${n(-len * 0.34)}L${n(wide * 0.5)} ${n(-len * 0.52)}`, `M0 ${n(-len * 0.34)}L${n(-wide * 0.5)} ${n(-len * 0.52)}`], inkIn: 2.6 }));
const thorn = (c, d, wd) => line(d, wd + 11, c.ink) + line(d, wd, w3[0]) + G('translate(-1.6 -2)', line(d, wd * 0.36, w3[1], 0.9));
const w3 = ['#5a2c2a', '#c98468'];

/** Corner growth over the cabinet's edge. 260x260, drawn for the top-left corner. */
export function corner(w, flip = false) {
	const c = P[w]; let b;
	if (w === 'BLOOM') b = sprig(c, 96, 92, 84, 142, 25, 1) + sprig(c, 92, 96, 186, 142, 25, 1) + sprig(c, 98, 90, 62, 108, 22) + sprig(c, 90, 98, 208, 108, 22) + sprig(c, 92, 90, 108, 92, 19) + sprig(c, 90, 92, 162, 92, 19) + sprig(c, 88, 88, -45, 70, 20, 1) + sprig(c, 86, 90, -80, 58, 17) + sprig(c, 90, 86, -12, 58, 17)
		+ blossom(c, 172, 72, 25, 12, 5, ['#fff6df', '#ffd993', '#e2954a']) + blossom(c, 72, 172, 25, 40, 5, ['#fff6df', '#ffd993', '#e2954a']) + blossom(c, 92, 90, 52, 9) + blossom(c, 134, 122, 21, 30, 5, ['#fff', '#ffc9d8', '#ee7fa0']);
	else b = thorn(c, 'M40 40C90 30 150 62 236 42', 15) + thorn(c, 'M40 40C30 90 62 150 42 236', 15) + thorn(c, 'M60 58C110 70 130 110 186 104', 9) + thorn(c, 'M58 60C70 110 110 130 104 186', 9)
		+ [[118, 40, -160], [176, 56, 20], [212, 44, -150], [40, 118, -100], [56, 176, 70], [44, 212, -110], [150, 104, 160]].map(([x, y, a]) => G(`translate(${x} ${y}) rotate(${a})`, form('M-8 2L0 -25L9 2Z', { fill: lin([[0, '#ffd9b0'], [1, '#8a4a38']]), ink: 4.6, stroke: c.ink, vol: '' }))).join('')
		+ sprig(c, 104, 66, 72, 70, 15, 1) + sprig(c, 66, 104, 198, 70, 15, 1) + sprig(c, 86, 84, 135, 78, 17) + blossom(c, 166, 66, 24, 14, 5, ['#ffd9b8', '#e8763c', '#7c2712']) + blossom(c, 66, 166, 24, 40, 5, ['#ffd9b8', '#e8763c', '#7c2712']) + blossom(c, 82, 82, 50, 8, 5);
	return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 260 260" width="390" height="390"><defs>${kitDefs}</defs><g filter="url(#rim)"><g filter="url(#hand)"><g transform="${flip ? 'translate(260 0) scale(-1 1)' : ''}">${flip ? '' : b}</g></g></g></svg>`;
}
export const TILES = {
	'bloom-keeper': ['#fff0a6', '#eeb53a', '#a8641a'], 'bloom-traveler': ['#ffc9ad', '#dd6f5a', '#8a2c34'], 'bloom-guardian': ['#d3f0ff', '#6fa9d2', '#2f5d8c'],
	'blight-keeper': ['#ff9c7c', '#b53b3d', '#4e0f22'], 'blight-traveler': ['#dcb6ff', '#8356b0', '#381a5c'], 'blight-guardian': ['#a8f0da', '#3f8f86', '#123f45'],
	'bloom-wild': ['#8fd98a', '#2f7a48', '#0f3b29'], 'bloom-scatter': ['#c9a2ff', '#6a3fa6', '#2b1457'], 'blight-wild': ['#ffb0de', '#a23a80', '#431038'], 'blight-scatter': ['#ffd9a0', '#c98a4a', '#5f3016'],
};
