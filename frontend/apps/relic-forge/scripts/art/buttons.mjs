import { form, line, ell, lin, rad, G, n, TAU, svg } from './kit.mjs';
const C = {
	bloom: { ink: '#24140d', gold: ['#fff4c4', '#f4c558', '#c07f22', '#6e3f0e'], face: ['#a5eea0', '#3f9a55', '#14492f', '#08281a'], leaf: ['#d3ec86', '#5fa148', '#27603a'], petal: ['#ffe3ea', '#ff93b0', '#d8446f'] },
	blight: { ink: '#1b0d14', gold: ['#ffe6cb', '#e19d68', '#9a552c', '#4a2110'], face: ['#ffb1e4', '#b03f8e', '#561849', '#2a0826'], leaf: ['#a99a6e', '#5f5a3c', '#2e2b1f'], petal: ['#ffc6ee', '#d653a8', '#6d1a5a'] },
};
const STOP = ['#ffc0a6', '#e0483a', '#8d1a1c', '#4a090f'], GOLD = ['#fffbe0', '#ffd768', '#d28f26', '#8a5512'];
const scallop = (R, amp, m) => { let d = ''; for (let i = 0; i < 240; i++) { const a = (i / 240) * TAU, r = R + amp * Math.pow(Math.abs(Math.cos((a * m) / 2)), 1.1); d += `${i ? 'L' : 'M'}${n(200 + Math.sin(a) * r)} ${n(200 - Math.cos(a) * r)}`; } return d + 'Z'; };
const disc = (c, f, r) => form(ell(200, 200, r, r), { fill: rad([[0, f[0]], [0.42, f[1]], [0.82, f[2]], [1, f[3]]], 0.42, 0.3, 0.82), ink: 6, stroke: c.ink, vol: '' })
	+ `<ellipse cx="200" cy="${200 - r * 0.5}" rx="${r * 0.68}" ry="${r * 0.36}" fill="#fff" opacity=".28"/><path d="M${200 - r * 0.78} ${200 + r * 0.26}A${r * 0.84} ${r * 0.84} 0 0 0 ${200 + r * 0.78} ${200 + r * 0.26}" fill="none" stroke="${f[0]}" stroke-width="5" opacity=".4" stroke-linecap="round"/>`;
/** The big Spin flower: gilded petals round a glossy enamel dome. */
function spin(k, face) {
	const c = C[k], g = rad([[0, c.gold[0]], [0.5, c.gold[1]], [0.8, c.gold[2]], [1, c.gold[3]]], 0.36, 0.28, 0.9); let dots = '', veins = '';
	for (let i = 0; i < 14; i++) { const a = (i / 14) * TAU, z = a + TAU / 28; veins += `M${n(200 + Math.sin(z) * 146)} ${n(200 - Math.cos(z) * 146)}L${n(200 + Math.sin(z) * 172)} ${n(200 - Math.cos(z) * 172)}`; dots += `<circle cx="${n(200 + Math.sin(a) * 160)}" cy="${n(200 - Math.cos(a) * 160)}" r="6.4" fill="${c.petal[1]}" stroke="${c.ink}" stroke-width="3"/><circle cx="${n(198.6 + Math.sin(a) * 160)}" cy="${n(198 - Math.cos(a) * 160)}" r="2.2" fill="#fff"/>`; }
	return svg(form(scallop(166, 22, 14), { fill: g, ink: 7, stroke: c.ink, vol: 'm' }) + line(veins, 3.4, c.gold[3], 0.6) + dots + form(ell(200, 200, 144, 144), { fill: lin([[0, c.gold[3]], [0.5, c.gold[2]], [1, c.gold[0]]], 0.1, 0, 0.9, 1), ink: 4.5, stroke: c.ink, vol: '' }) + disc(c, face ?? c.face, 129), { size: 400, rim: c.gold[0], rimOp: 0.35, fit: 0.97, seed: 6 });
}
/** Small round knob used by Auto, Turbo and the bet steps. */
function knob(k, on) {
	const c = C[k], g = lin([[0, c.gold[0]], [0.35, c.gold[1]], [0.7, c.gold[2]], [1, c.gold[3]]], 0.1, 0, 0.9, 1);
	return svg(form(ell(200, 200, 176, 176), { fill: g, ink: 9, stroke: c.ink, vol: 'm' }) + line(ell(200, 200, 168, 168), 5, c.gold[0], 0.7) + disc(c, on ? GOLD : [c.face[1], c.face[2], c.face[3], '#050d08'], 142), { size: 400, rimOp: 0, fit: 0.99, seed: 8 });
}
export const props = { 'bloom-spin': () => spin('bloom'), 'bloom-stop': () => spin('bloom', STOP), 'blight-spin': () => spin('blight'), 'blight-stop': () => spin('blight', STOP), 'bloom-knob': () => knob('bloom'), 'bloom-knob-on': () => knob('bloom', 1), 'blight-knob': () => knob('blight'), 'blight-knob-on': () => knob('blight', 1) };
