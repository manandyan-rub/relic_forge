import { INK, form, line, tube, ell, star4, glint, glow, svg, lin, rad, G, n, sin, cos, bump, TAU, id } from './kit.mjs';

const brass = () => lin([[0, '#fff0b0'], [0.3, '#f0bf55'], [0.68, '#bd7d24'], [1, '#77430f']]);
const iron = () => lin([[0, '#8a6a4c'], [0.4, '#543c2c'], [1, '#2a1b16']]);

/* ---------------- Lantern ---------------- */
function lantern(t, size) {
	const w = t === null, k = w ? 0 : t;
	const sway = w ? 0 : sin(k) * 7, flick = w ? 1 : 1 + 0.13 * sin(k, 3, 0.1) + 0.07 * sin(k, 5, 0.3), lean = w ? 0 : sin(k, 2) * 9;
	const glass = rad([[0, '#fffbe0'], [0.22, '#ffe58a'], [0.55, '#ffb63c'], [0.85, '#e0701c'], [1, '#a83f10']], 0.5, 0.6, 0.62);
	const g = rad([[0, '#fff', 1], [0.4, '#fff3b8', 1], [1, '#ffd968', 0.95]], 0.5, 0.75, 0.6), f = rad([[0, '#ffd95e'], [0.65, '#ff9326'], [1, '#e8590f']], 0.5, 0.75, 0.7);
	const flame = (s, fill, dx = 0) => `<path d="M200 ${n(292)}c${n(-34 * s)} 0 ${n(-40 * s)} ${n(-34 * s)} ${n(-20 * s)} ${n(-62 * s * flick)}c${n(9 * s + dx)} ${n(-16 * s)} ${n(16 * s + dx)} ${n(-22 * s)} ${n(17 * s + dx)} ${n(-44 * s * flick)}c${n(26 * s)} ${n(22 * s)} ${n(46 * s)} ${n(50 * s)} ${n(41 * s)} ${n(78 * s)}c${n(-4 * s)} ${n(18 * s)} ${n(-18 * s)} ${n(28 * s)} ${n(-38 * s)} ${n(28 * s)}Z" fill="url(#${fill})"/>`;
	const body = `
${tube('M150 104C120 72 140 26 200 26C260 26 280 72 250 104', 9, '#c98f38', '#ffe9a8')}
${form('M200 40c12 0 20 8 20 19s-8 19-20 19s-20-8-20-19s8-19 20-19Z', { fill: brass(), vol: 's' })}
${form('M128 152C130 112 160 84 200 78C240 84 270 112 272 152Z', { fill: iron(), shade: ['M226 78C252 92 262 118 262 154H290V70Z'], light: ['M150 146C152 118 168 100 188 92C174 108 166 124 166 146Z'], lines: ['M200 80C188 104 186 128 186 152', 'M214 82C228 104 232 128 232 152'] })}
${form('M112 148H288C296 148 300 154 298 160L292 172H108L102 160C100 154 104 148 112 148Z', { fill: brass(), vol: 's', shade: ['M110 164H300V180H100Z'] })}
<defs>${glass[1]}${g[1]}${f[1]}</defs>
<path d="M132 172H268C290 218 290 270 266 320H134C110 270 110 218 132 172Z" fill="url(#${glass[0]})" stroke="${INK}" stroke-width="17" stroke-linejoin="round"/>
<path d="M132 172H268C290 218 290 270 266 320H134C110 270 110 218 132 172Z" fill="url(#${glass[0]})"/>
<path d="M134 176H168C152 220 152 270 168 316H136C114 268 114 220 134 176Z" fill="#7a2408" opacity=".34"/><path d="M266 176H238C254 220 254 270 238 316H264C286 268 286 220 266 176Z" fill="#7a2408" opacity=".42"/>
${G(`rotate(${n(lean * 0.6)} 200 292)`, flame(1.08, f[0], lean) + flame(0.62, g[0], lean * 0.6))}
<path d="M148 190C136 226 136 262 146 298" stroke="#fffbe0" stroke-width="9" stroke-linecap="round" fill="none" opacity=".8"/><path d="M160 186L157 200" stroke="#fffbe0" stroke-width="7" stroke-linecap="round" opacity=".7"/>
${tube('M200 172C196 220 196 274 200 320', 6, '#6b4a30', '#e7b96a', '#0006', 5)}
${tube('M132 172C110 218 110 270 134 320', 9, '#7a5232', '#f0c77a', '#0006', 6)}${tube('M268 172C290 218 290 270 266 320', 9, '#5c3c26', '#c98f4a', '#0006', 6)}
${form('M118 316H282C290 316 294 322 292 328L286 342H114L108 328C106 322 110 316 118 316Z', { fill: brass(), vol: 's', shade: ['M110 332H296V348H100Z'] })}
${form('M134 342H266L284 374C286 380 282 384 276 384H124C118 384 114 380 116 374Z', { fill: iron(), shade: ['M116 366H290V390H110Z', 'M232 342L250 384H290V342Z'], light: ['M142 346H172L164 362H134Z'] })}
${[[120, 151, -1], [280, 151, 1]].map(([x, y, s]) => G(`translate(${x} ${y})`, form(`M0 0C${10 * s} -20 ${34 * s} -26 ${48 * s} -12C${40 * s} 6 ${20 * s} 12 0 0Z`, { fill: lin([[0, '#c8e87c'], [1, '#4c8a3a']]), ink: 5.5, vol: 's', lines: [`M${4 * s} -1C${18 * s} -8 ${30 * s} -12 ${42 * s} -11`] }))).join('')}`;
	const halo = glow(200, 250, 190 * flick, 180 * flick, '#ffb648', w ? 0.42 : 0.75);
	const stars = w ? '' : [[84, 120, 0.1], [318, 96, 0.42], [330, 268, 0.7], [70, 286, 0.88]].map(([x, y, c]) => glint(x, y, 30 * bump(k, c, 0.2), bump(k, c, 0.2))).join('');
	return svg(G(`rotate(${n(sway)} 200 30)`, body), { size, under: halo, over: stars, seed: 2 });
}

/* ---------------- Flowerpot ---------------- */
function flowerpot(t, size) {
	const w = t === null, k = w ? 0 : t;
	const leaf = (x, y, len, ang, bend, wide, tone, ph) => {
		const a = ang + (w ? 0 : sin(k, 1, ph) * 7);
		const d = `M0 0C${n(-wide)} ${n(-len * 0.32)} ${n(bend - wide * 0.9)} ${n(-len * 0.72)} ${n(bend)} ${n(-len)}C${n(bend + wide * 0.75)} ${n(-len * 0.68)} ${n(wide)} ${n(-len * 0.3)} 0 0Z`;
		const c = [['#d3ec86', '#6cab45', '#2c6a35'], ['#a9d868', '#46903f', '#1f5732'], ['#7dbb58', '#2f7439', '#164429']][tone];
		return G(`translate(${x} ${y}) rotate(${n(a)})`, form(d, { fill: lin([[0, c[0]], [0.45, c[1]], [1, c[2]]]), ink: 6.5, vol: 's', shade: [`M0 0C${n(wide * 0.2)} ${n(-len * 0.4)} ${n(bend * 0.7)} ${n(-len * 0.7)} ${n(bend)} ${n(-len)}L${n(bend + wide * 2)} ${n(-len * 0.6)}L${n(wide * 2)} 0Z`], lines: [`M0 -8C${n(bend * 0.12)} ${n(-len * 0.4)} ${n(bend * 0.6)} ${n(-len * 0.7)} ${n(bend * 0.94)} ${n(-len * 0.92)}`] }));
	};
	const bloom = (x, y, r, rot, ph, tone = 0) => {
		const s = w ? 1 : 1 + 0.17 * bump(k, ph, 0.34), bob = w ? 0 : sin(k, 1, ph) * 4;
		const c = tone ? ['#fff4d6', '#ffcf86', '#e88a4c'] : ['#ffe3ea', '#ff8fae', '#d8396f'];
		let petals = '';
		const turn = rot + (w ? 0 : sin(k, 1, ph) * 10), near = (((turn % 60) + 60) % 60), nudge = near < 1.5 ? 1.5 - near : near > 58.5 ? 58.5 - near : 0;
		for (let i = 0; i < 6; i++) petals += G(`rotate(${i * 60 + nudge})`, form(`M0 ${n(-r * 0.12)}C${n(-r * 0.56)} ${n(-r * 0.34)} ${n(-r * 0.5)} ${n(-r)} ${n(-r * 0.08)} ${n(-r * 1.02)}L0 ${n(-r * 0.9)}L${n(r * 0.08)} ${n(-r * 1.02)}C${n(r * 0.5)} ${n(-r)} ${n(r * 0.56)} ${n(-r * 0.34)} 0 ${n(-r * 0.12)}Z`, { fill: lin([[0, c[0]], [0.5, c[1]], [1, c[2]]]), ink: 5, vol: 's', lines: [`M0 ${n(-r * 0.3)}L0 ${n(-r * 0.66)}`], inkIn: 2.4 }));
		return G(`translate(${n(x)} ${n(y + bob)}) rotate(${n(rot + (w ? 0 : sin(k, 1, ph) * 10))}) scale(${n(s)})`, petals + form(ell(0, 0, r * 0.28, r * 0.28), { fill: rad([[0, '#fff6bf'], [0.5, '#ffc93c'], [1, '#c9741a']], 0.38, 0.34, 0.8), ink: 5, vol: 's' }));
	};
	const pot = `${form('M104 236H296L270 366C268 378 258 386 246 386H154C142 386 132 378 130 366Z', { fill: lin([[0, '#f0694f'], [0.35, '#c0342f'], [1, '#5f0f1c']], 0, 0, 0.8, 1), vol: 'l', shade: ['M236 230L222 390H310V230Z', 'M100 236H300V258H100Z'], light: ['M132 262C134 300 142 332 152 360C160 334 158 296 156 262Z'], shadeOp: 0.3 })}
${line('M136 306Q200 326 264 306', 7, '#f7c765')}${line('M136 306Q200 326 264 306', 2.6, '#fff1b4')}
${G('translate(200 322)', [0, 72, 144, 216, 288].map((a) => G(`rotate(${a})`, `<path d="M0 -3C-9 -8 -8 -20 0 -24C8 -20 9 -8 0 -3Z" fill="#f7c765" stroke="${INK}" stroke-width="2.4"/>`)).join('') + `<circle r="6" fill="#fff1b4" stroke="${INK}" stroke-width="2.4"/>`)}
${form('M92 204H308C318 204 324 211 322 220L317 238C315 246 309 250 301 250H99C91 250 85 246 83 238L78 220C76 211 82 204 92 204Z', { fill: lin([[0, '#ff9276'], [0.45, '#d2443a'], [1, '#84182a']]), vol: 'm', shade: ['M80 232H322V256H80Z', 'M262 200L256 254H330V200Z'], light: ['M104 211H214V219H102Z'] })}`;
	const back = leaf(164, 214, 158, -46, -20, 24, 2, 0.1) + leaf(240, 214, 156, 48, 22, 24, 2, 0.35) + leaf(182, 214, 176, -20, -8, 24, 1, 0.55) + leaf(222, 214, 176, 24, 10, 24, 1, 0.8) + leaf(140, 216, 118, -72, -22, 20, 1, 0.2) + leaf(262, 216, 118, 74, 22, 20, 1, 0.7);
	const front = leaf(200, 218, 78, 2, 6, 27, 0, 0.45) + leaf(170, 218, 116, -34, -16, 22, 0, 0.15) + leaf(234, 218, 114, 36, 16, 22, 0, 0.9);
	const blooms = bloom(98, 108, 34, 10, 0.12) + bloom(304, 104, 34, -14, 0.62) + line('M200 200C196 150 204 110 200 74', 13) + line('M200 200C196 150 204 110 200 74', 5, '#5a9a44') + bloom(200, 60, 38, 14, 0.36) + bloom(146, 150, 27, 24, 0.8, 1) + bloom(256, 156, 27, -20, 0.05, 1) + bloom(200, 142, 46, 12, 0.5);
	const spark = w ? '' : [[60, 70, 0.2], [342, 60, 0.45], [350, 190, 0.7], [52, 196, 0.95]].map(([x, y, c]) => glint(x, y, 26 * bump(k, c, 0.2), bump(k, c, 0.2), '#fff1f4')).join('');
	const sq = w ? '' : `translate(200 386) scale(${n(1 + 0.035 * sin(k, 2))} ${n(1 - 0.035 * sin(k, 2))}) translate(-200 -386)`;
	return svg(G(sq, back + `<path d="M92 204Q200 176 308 204Z" fill="#3a1f14" stroke="${INK}" stroke-width="10"/>` + front + pot + blooms), { size, over: spark, under: w ? '' : glow(200, 130, 190, 150, '#ff9fb8', 0.4), seed: 5 });
}

/* ---------------- Guardian brooch ---------------- */
function brooch(t, size) {
	const w = t === null, k = w ? 0 : t, turn = w ? 0 : 9 * sin(k);
	const poly = (R, amp, m, ph = 0) => { let d = ''; for (let i = 0; i < 160; i++) { const a = (i / 160) * TAU, r = R + amp * Math.pow(0.5 + 0.5 * Math.cos(a * m + ph), 0.7); d += `${i ? 'L' : 'M'}${n(200 + Math.sin(a) * r)} ${n(200 - Math.cos(a) * r)}`; } return d + 'Z'; };
	const gold = rad([[0, '#fff4c0'], [0.45, '#f4c558'], [0.78, '#c98526'], [1, '#7c4710']], 0.36, 0.3, 0.86);
	let petals = '', pearls = '', beads = '';
	for (let i = 0; i < 8; i++) {
		const shine = w ? 0 : bump(k, (i / 8 + 0.05) % 1, 0.16);
		petals += G(`rotate(${i * 45} 200 200)`, form('M200 146C172 128 166 92 184 66C190 58 196 53 200 50C204 53 210 58 216 66C234 92 228 128 200 146Z', { fill: lin([[0, '#a6ffd0'], [0.35, '#35c583'], [0.75, '#0f7f56'], [1, '#07483a']]), ink: 9.5, stroke: '#7c4710', vol: `s@${i * 45}` }) + line('M200 146C172 128 166 92 184 66C190 58 196 53 200 50C204 53 210 58 216 66C234 92 228 128 200 146Z', 4.4, '#ffd976') + line('M200 134V74M200 108L188 92M200 108L212 92', 3, '#ffe9a6', 0.75) + (shine ? `<path d="M200 140C178 124 174 94 188 72C196 92 198 116 200 140Z" fill="#fff" opacity="${n(0.75 * shine)}" style="mix-blend-mode:screen"/>` : `<path d="M192 126C180 112 178 92 187 76C190 92 191 110 192 126Z" fill="#fff" opacity=".42"/>`));
		const a = ((i + 0.5) / 8) * TAU;
		pearls += form(ell(200 + Math.sin(a) * 137, 200 - Math.cos(a) * 137, 14, 14), { fill: rad([[0, '#ffffff'], [0.5, '#ffe9dc'], [1, '#c79a8a']], 0.36, 0.32, 0.8), ink: 4.5, vol: '' });
	}
	for (let i = 0; i < 18; i++) { const a = (i / 18) * TAU; beads += `<circle cx="${n(200 + Math.sin(a) * 58)}" cy="${n(200 - Math.cos(a) * 58)}" r="6.4" fill="#ffe08a" stroke="#6b3a0c" stroke-width="2.6"/>`; }
	let facets = ''; for (let i = 0; i < 8; i++) { const a = (i / 8) * TAU + 0.39, b2 = a + TAU / 8; const P = (r, q) => `${n(200 + Math.sin(q) * r)} ${n(200 - Math.cos(q) * r)}`; facets += `<path d="M${P(24, a)}L${P(46, a)}L${P(46, b2)}L${P(24, b2)}Z" fill="#fff" opacity="${n(w ? [0.34, 0.12, 0, 0, 0.05, 0.16, 0.4, 0.5][i] : 0.08 + 0.5 * bump(k, i / 8, 0.2))}" stroke="#8a1f14" stroke-width="1.6" stroke-opacity=".5"/>`; }
	const gem = rad([[0, '#fff0a8'], [0.35, '#ffb03a'], [0.7, '#ef5a26'], [1, '#8d1a1c']], 0.42, 0.38, 0.72);
	const pulse = w ? 1 : 1 + 0.06 * sin(k, 2);
	const body = G(`rotate(${n(turn)} 200 200)`, form(poly(150, 26, 8), { fill: gold, ink: 8, vol: 'm', shade: ['M200 380C300 380 380 300 380 200C380 150 360 110 330 80C350 170 290 290 120 330C150 360 175 380 200 380Z'] }) + line(poly(146, 20, 8), 3, '#7c4710', 0.65) + petals + pearls + form(ell(200, 200, 70, 70), { fill: gold, ink: 5.5, vol: 's' }) + beads + G(`translate(200 200) scale(${n(pulse)}) translate(-200 -200)`, form(ell(200, 200, 47, 47), { fill: gem, ink: 5.5, vol: '' }) + facets + `<ellipse cx="184" cy="180" rx="13" ry="8" fill="#fff" opacity=".92" transform="rotate(-35 184 180)"/>`));
	const stars = w ? glint(108, 92, 24, 0.9) : [[96, 88, 0.08], [310, 120, 0.33], [286, 312, 0.6], [104, 296, 0.85], [200, 40, 0.5]].map(([x, y, c]) => glint(x, y, 40 * bump(k, c, 0.17), bump(k, c, 0.17))).join('');
	return svg(body, { size, over: stars, under: w ? '' : glow(200, 200, 200, 200, '#7dffc0', 0.35), seed: 7, fit: 0.98 });
}

/* ---------------- Traveler hammer ---------------- */
function hammer(t, size) {
	const w = t === null, k = w ? 0 : t;
	// lift, strike, small rebound, rest
	const swing = w ? 0 : k < 0.34 ? -34 * (0.5 - 0.5 * Math.cos((Math.PI * k) / 0.34)) : k < 0.46 ? -34 + 48 * Math.pow((k - 0.34) / 0.12, 2) : k < 0.64 ? 14 - 20 * Math.sin((Math.PI * (k - 0.46)) / 0.18) * 0.7 - 14 * ((k - 0.46) / 0.18) : 0;
	const R = 38, r = R + swing;
	const wood = lin([[0, '#d99a5c'], [0.38, '#a2622f'], [1, '#4f2814']], 0, 0, 1, 0);
	const metal = lin([[0, '#fff1b6'], [0.28, '#f7bd4a'], [0.62, '#d07f22'], [1, '#7a3d10']]);
	const steel = lin([[0, '#ffffff'], [0.4, '#c9ced6'], [1, '#6a7180']]);
	const v = (s) => `${s}@${Math.round(r)}`;
	const wraps = [276, 296, 316, 336].map((y) => form(`M178 ${y}L222 ${y - 9}L222 ${y + 6}L178 ${y + 15}Z`, { fill: lin([[0, '#c2503a'], [1, '#6f1f1c']]), ink: 3.6, vol: '' })).join('');
	const body = G(`translate(-34 6) rotate(${n(r)} 200 214)`, `
${form('M184 120H216L221 366C214 376 186 376 179 366Z', { fill: wood, vol: v('m'), lines: ['M194 150C190 190 198 220 193 262', 'M206 146C210 184 203 214 208 258', 'M200 170V200'], shade: ['M208 118L212 372H226V118Z'] })}
${wraps}
${form('M176 354H224C230 354 232 360 230 366L224 384C222 392 178 392 176 384L170 366C168 360 170 354 176 354Z', { fill: metal, vol: v('s') })}
${form('M148 66C176 58 226 58 252 62C292 58 322 40 342 10C352 6 358 14 356 26C350 74 316 112 262 124L250 138H150Z', { fill: metal, vol: v('m'), shade: ['M140 104H262C304 98 334 74 352 30L370 60L300 150H140Z'], light: ['M160 74C190 68 222 68 250 72L248 80C220 76 190 78 160 84Z'], lines: ['M352 16C338 58 306 86 262 92'] })}
${form('M160 60H128C118 60 116 66 108 66H84C76 66 72 72 72 80V122C72 130 76 136 84 136H108C116 136 118 142 128 142H160Z', { fill: metal, vol: v('m'), shade: ['M66 108H164V150H66Z'], lines: ['M112 66V136', 'M128 60V142'] })}
${form('M84 64H66C58 64 54 70 54 78V124C54 132 58 138 66 138H84Z', { fill: steel, vol: v('s'), shade: ['M50 108H90V142H50Z'] })}
${form('M174 50H226C232 50 234 54 234 60V142C234 150 230 154 224 154H176C170 154 166 150 166 142V60C166 54 168 50 174 50Z', { fill: metal, vol: v('m'), shade: ['M208 46V158H240V46Z'] })}
${G('translate(200 102)', [0, 72, 144, 216, 288].map((a) => G(`rotate(${a})`, `<path d="M0 -4C-12 -10 -11 -26 0 -31C11 -26 12 -10 0 -4Z" fill="#7a2a16" stroke="#fff0b4" stroke-width="2.6"/>`)).join('') + '<circle r="7" fill="#fff0b4" stroke="#7a2a16" stroke-width="2.6"/>')}`);
	const hit = w ? 0 : bump(k, 0.48, 0.13);
	const over = hit > 0.03 ? `<g opacity="${n(hit)}"><path d="${star4(34, 172, 62, 0.22)}" fill="#fff3b0" style="mix-blend-mode:screen"/>${[...Array(9)].map((_, i) => { const a = (i / 9) * TAU, q = 34 + 60 * (k - 0.36) * 4; return `<circle cx="${n(34 + Math.cos(a) * q)}" cy="${n(172 + Math.sin(a) * q)}" r="5" fill="#ffd257"/>`; }).join('')}</g>` : w ? glint(112, 40, 20, 0.9) : '';
	return svg(body, { size, over, under: hit > 0.03 ? glow(34, 172, 120, 120, '#ffcf5a', 0.8 * hit) : '', seed: 9, fit: 0.9 });
}

/* ---------------- Traveler hat ---------------- */
function hat(t, size) {
	const w = t === null, k = w ? 0 : t;
	const hop = w ? 0 : -34 * Math.max(0, sin(k, 1, 0)), sq = w ? 0 : 0.07 * sin(k, 1, 0.12), tip = w ? 0 : 26 * sin(k, 1, 0.22);
	const X = (v) => n(v), felt = lin([[0, '#e3c667'], [0.38, '#a88636'], [0.75, '#6a5423'], [1, '#3e3116']], 0.1, 0, 0.8, 1);
	const brim = 'M20 292C28 254 74 238 112 246C160 226 244 226 292 244C334 236 376 252 382 286C388 316 352 330 330 344C286 362 238 350 204 362C160 372 118 352 76 350C42 346 14 324 20 292Z';
	const crown = `M98 286C102 222 134 150 168 108C190 80 ${X(214 + tip * 0.4)} ${X(46 - tip * 0.1)} ${X(262 + tip)} ${X(34 + tip * 0.2)}C${X(300 + tip * 1.2)} ${X(28 + tip * 0.3)} ${X(326 + tip * 1.2)} ${X(56 + tip * 0.5)} ${X(326 + tip * 1.1)} ${X(94 + tip * 0.5)}C${X(312 + tip)} ${X(78 + tip * 0.4)} ${X(292 + tip * 0.7)} ${X(80 + tip * 0.3)} ${X(282 + tip * 0.4)} 98C272 122 286 164 298 206C306 236 312 262 312 288C256 318 152 318 98 286Z`;
	const lf = (x, y, a, s, c = 0) => G(`translate(${x} ${y}) rotate(${n(a + (w ? 0 : 8 * sin(k, 2, x / 400)))}) scale(${s})`, form('M0 0C6 -20 26 -30 46 -22C44 -2 24 12 0 0Z', { fill: lin([[0, c ? '#ffd27a' : '#cdeb82'], [1, c ? '#d2702c' : '#4b8b3b']]), ink: 5.5, vol: `s@${a}`, lines: ['M4 -2C16 -8 28 -14 40 -18'], inkIn: 2.4 }));
	const berry = (x, y, r = 9) => form(ell(x, y, r, r), { fill: rad([[0, '#ffc2c2'], [0.4, '#ee3e4f'], [1, '#7e0f27']], 0.34, 0.3, 0.8), ink: 4.4, vol: '' });
	const body = G(`translate(0 ${n(hop)}) translate(200 340) scale(${n(1 - sq)} ${n(1 + sq)}) translate(-200 -340)`, `
${form(brim, { fill: lin([[0, '#c9a949'], [0.45, '#8f7230'], [1, '#4a3a18']]), vol: 'm', shade: ['M96 292C150 334 262 334 314 290C330 312 306 336 204 342C110 340 76 316 96 292Z', 'M14 312C70 346 150 350 204 346C270 350 344 334 392 296V380H10Z'], light: ['M40 278C62 258 86 254 108 258C80 266 58 276 44 296Z'], lines: ['M52 306C90 332 142 340 180 340', 'M240 340C290 338 330 326 352 308'] })}
${form(crown, { fill: felt, vol: 'l', shade: [`M${X(262 + tip)} 30C236 70 230 140 246 210C254 250 262 290 262 320H330V60Z`, 'M94 262C150 296 262 298 316 262V320H94Z'], light: ['M136 226C146 178 166 142 186 118C176 156 168 196 166 236Z'], lines: [`M${X(250 + tip * 0.6)} 78C258 88 268 94 282 98`, 'M238 104C250 118 266 124 280 122', 'M176 150C190 158 206 160 220 156', 'M150 200C166 210 186 212 200 208'] })}
${tube('M100 270C150 300 262 300 312 268', 13, '#7c4a26', '#dba262', '#0006', 5.5)}${tube('M104 254C158 284 258 284 306 252', 11, '#8f5a2e', '#e8b878', '#0006', 5.5)}
${line('M126 262L138 290M170 276L176 302M226 280L220 304M270 270L260 294', 5, '#4a2a15')}
${lf(112, 262, -30, 0.95)}${lf(118, 272, 18, 0.8, 1)}${lf(250, 276, 14, 1.05)}${lf(262, 268, -34, 0.9)}${lf(176, 288, 24, 0.75)}
${form('M150 262C146 246 158 240 170 242C182 240 192 246 190 262L186 290C180 298 160 298 154 290Z', { fill: lin([[0, '#fff6df'], [1, '#d9b98c']]), ink: 5.5, vol: 's' })}
${form('M122 252C122 212 148 194 170 194C194 194 220 212 220 252C196 264 146 264 122 252Z', { fill: lin([[0, '#ff8d70'], [0.45, '#dd3b31'], [1, '#7f1420']]), ink: 6.5, vol: 'm', extra: [[150, 220, 9], [176, 210, 8], [196, 232, 9], [168, 240, 7], [138, 242, 6]].map(([x, y, r]) => `<ellipse cx="${x}" cy="${y}" rx="${r}" ry="${r * 0.8}" fill="#fff3dd"/>`).join('') })}
${berry(226, 280)}${berry(243, 288, 8)}${berry(236, 268, 8)}`);
	const over = w ? '' : [...Array(7)].map((_, i) => { const p = (k + i / 7) % 1, x = 60 + i * 47, y = 210 - p * 190; return glint(x + 14 * sin(p), y, 24 * bump(p, 0.45, 0.45), bump(p, 0.45, 0.45), i % 2 ? '#ffe9a0' : '#d6ff9e'); }).join('');
	return svg(body, { size, over, under: w ? '' : glow(200, 190, 190, 180, '#ffe07a', 0.4), seed: 12, fit: 0.96 });
}
export const props = { 'bloom-lantern': lantern, 'bloom-flower': flowerpot, 'bloom-key': brooch, 'bloom-book': hammer, 'bloom-mushroom': hat };
