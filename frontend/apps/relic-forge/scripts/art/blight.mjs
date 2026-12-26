import { INK, form, line, tube, ell, star4, glint, glow, svg, lin, rad, G, n, sin, cos, bump, TAU, id } from './kit.mjs';
const D = '#1d0f16', RIM = '#ffdcb4';
const F = (d, o = {}) => form(d, { stroke: D, shadeColor: '#14061c', ...o });
const T = (d, w, a, b, c = '#0008', i = 6) => tube(d, w, a, b, c, i);
const iron = (x2 = 0.7, y2 = 1) => lin([[0, '#d9d2e2'], [0.3, '#8f8799'], [0.68, '#4a4354'], [1, '#231c2b']], 0.1, 0, x2, y2);
const copper = () => lin([[0, '#ffd9a8'], [0.35, '#d98a4e'], [0.75, '#8f4722'], [1, '#4c200f']]);
const hot = '#ff5fc8', ember = '#ff8a3c';

/* ---------------- Rune stone ---------------- */
function stone(t, size) {
	const w = t === null, k = w ? 0 : t, p = w ? 0.72 : 0.55 + 0.45 * sin(k, 2, -0.1), lift = w ? 0 : -9 * (0.5 - 0.5 * cos(k)), shake = w ? 0 : 3 * sin(k, 7) * bump(k, 0.5, 0.36);
	const rock = 'M34 276L52 214L44 184L86 132L118 124L150 78L206 56L262 74L300 70L336 122L332 154L366 206L360 262L372 298L330 344L268 350L214 370L142 356L88 360L48 322Z';
	const crack = (d, wd) => line(d, wd + 8, '#3a0a34') + line(d, wd + 2.5, hot, n(p)) + `<g opacity="${n(p)}">${line(d, wd * 0.45, '#fff0fb')}</g>`;
	const petals = [0, 72, 144, 216, 288].map((a) => G(`rotate(${a})`, `<path d="M0 -10C-29 -26 -28 -64 0 -82C28 -64 29 -26 0 -10Z" fill="#3a0a34" stroke="#3a0a34" stroke-width="13" stroke-linejoin="round"/><path d="M0 -10C-29 -26 -28 -64 0 -82C28 -64 29 -26 0 -10Z" fill="${hot}" fill-opacity="${n(0.34 + 0.4 * p)}" stroke="${hot}" stroke-width="6.5" stroke-linejoin="round" opacity="${n(0.45 + 0.55 * p)}"/><path d="M0 -22V-62M0 -36L-9 -48M0 -36L9 -48" stroke="#fff0fb" stroke-width="3.6" stroke-linecap="round" fill="none" opacity="${n(p)}"/>`)).join('');
	const body = G(`translate(${n(shake)} ${n(lift)})`, `
${F(rock, { fill: lin([[0, '#cfc6da'], [0.4, '#8d819c'], [0.75, '#544864'], [1, '#2a2036']], 0.15, 0, 0.8, 1), vol: 'm', ink: 8.5,
		shade: ['M300 70L336 122L332 154L366 206L360 262L372 298L330 344L268 350L214 370L270 296L312 232L306 166L268 112Z', 'M312 232L366 206V262L372 298L330 344L270 296Z', 'M48 322L108 306L180 330L270 296L268 350L214 370L142 356L88 360Z', 'M34 276L52 214L92 232L108 306L48 322Z'],
		light: ['M150 78L206 56L262 74L268 112L206 104L160 122Z', 'M86 132L118 124L150 78L160 122L118 168L92 232L52 214L44 184Z', 'M206 56L262 74L268 112L206 104Z'],
		lines: ['M150 78L160 122L118 168L92 232L108 306L48 322', 'M160 122L206 104L268 112L300 70', 'M268 112L306 166L332 154', 'M306 166L312 232L366 206', 'M312 232L270 296L268 350', 'M270 296L180 330L142 356', 'M108 306L180 330', 'M92 232L52 214'], inkIn: 3.4 })}
${F('M40 262C36 240 48 222 56 206C66 196 84 200 86 212C80 222 90 232 78 242C78 256 66 252 62 264C58 276 44 276 40 262Z', { fill: lin([[0, '#d3e271'], [1, '#5c6b2a']]), ink: 5, vol: 's' })}
${F('M282 346C292 330 308 334 318 324C332 318 348 306 356 314C348 338 316 356 282 346Z', { fill: lin([[0, '#b4c458'], [1, '#46521f']]), ink: 5, vol: 's' })}
${crack('M200 134L192 112L204 96L196 78', 4.6)}${crack('M286 192L306 184L314 170L338 168', 4.6)}${crack('M254 292L270 302L272 320L290 332', 4.6)}${crack('M146 294L130 304L128 322L110 332', 4.6)}${crack('M112 192L94 186L84 172L66 176', 4.6)}
${G('translate(200 216)', petals + `<circle r="18" fill="#3a0a34"/><circle r="12.5" fill="#ffe3f7" opacity="${n(0.55 + 0.45 * p)}"/>`)}`);
	const chips = w ? '' : [[70, 96, 0.1], [330, 80, 0.35], [360, 220, 0.6], [40, 190, 0.85]].map(([x, y, c]) => { const q = bump(k, c, 0.26); return `<g transform="translate(${x} ${n(y - 22 * q)}) rotate(${n(q * 80)})" opacity="${n(q)}"><path d="M-9 4L-3 -9L9 -5L7 8Z" fill="#9b8fab" stroke="${D}" stroke-width="4" stroke-linejoin="round"/></g>`; }).join('');
	return svg(body, { size, under: glow(198, 220, 200, 190, hot, w ? 0.28 : 0.35 + 0.4 * p), over: `<g opacity="${n(p * 0.55)}" filter="url(#soft)" style="mix-blend-mode:screen"><circle cx="200" cy="${n(216 + lift)}" r="70" fill="${hot}"/></g>` + chips, rim: RIM, seed: 21, fit: 0.93 });
}

/* ---------------- Cursed axe ---------------- */
function axe(t, size) {
	const w = t === null, k = w ? 0 : t;
	const ease = (x) => 0.5 - 0.5 * Math.cos(Math.PI * Math.min(1, Math.max(0, x)));
	// winds up, chops once, settles
	const swing = w ? 0 : k < 0.36 ? -27 * ease(k / 0.36) : k < 0.47 ? -27 + 50 * Math.pow((k - 0.36) / 0.11, 1.7) : k < 0.8 ? 23 * (1 - ease((k - 0.47) / 0.33)) : 0;
	const place = `translate(${n(-37 - swing * (swing < 0 ? 1.5 : 0.6))} 4) rotate(${n(13 + swing)} 200 330)`;
	const p = w ? 0.85 : 0.6 + 0.4 * bump(k, 0.44, 0.34);
	const r = 13 + swing, V = (s) => `${s}@${Math.round(r)}`;
	const wood = lin([[0, '#c98d5c'], [0.4, '#84502f'], [1, '#33170e']], 0, 0, 1, 0);
	const crack = (d, wd) => line(d, wd + 6, '#3a0a34') + line(d, wd + 1.5, hot, n(p)) + `<g opacity="${n(p)}">${line(d, wd * 0.4, '#fff0fb')}</g>`;
	const blade = (m) => {
		const X = (dx) => n(200 + m * dx);
		const edge = `C${X(150)} 74 ${X(170)} 104 ${X(173)} 128L${X(161)} 137L${X(175)} 146C${X(177)} 172 ${X(170)} 200 ${X(158)} 222L${X(147)} 220L${X(151)} 234C${X(140)} 254 ${X(124)} 272 ${X(102)} 290`;
		const inner = `C${X(124)} 226 ${X(140)} 192 ${X(140)} 156C${X(140)} 118 ${X(124)} 84 ${X(98)} 54`;
		const steel = m < 0 ? lin([[0, '#a79db5'], [0.4, '#776c86'], [1, '#3a3147']], 0.2, 0, 0.8, 1) : lin([[0, '#8d829c'], [0.4, '#5a5069'], [1, '#231b2f']], 0.1, 0, 0.9, 1);
		const bright = m < 0 ? lin([[0, '#ffffff'], [0.45, '#e2dbea'], [1, '#9a90a8']], 0, 0, 0.6, 1) : lin([[0, '#fbf8ff'], [0.45, '#bdb4c9'], [1, '#6d6379']], 0, 0, 0.6, 1);
		const lit = rad([[0, hot, 0.75], [0.5, hot, 0.32], [1, hot, 0]], 0.5, 0.5, 0.5);
		return F(`M${X(16)} 108C${X(50)} 106 ${X(86)} 84 ${X(102)} 22${edge}C${X(90)} 232 ${X(52)} 206 ${X(16)} 204Z`, {
			fill: steel, vol: V('m'), ink: 8,
			extra: `<defs>${bright[1]}${lit[1]}</defs>
<path d="M${X(16)} 108C${X(50)} 106 ${X(86)} 84 ${X(102)} 22L${X(98)} 54C${X(84)} 96 ${X(56)} 122 ${X(16)} 128Z" fill="#fff" opacity="${m < 0 ? 0.3 : 0.18}"/>
<path d="M${X(16)} 204C${X(52)} 206 ${X(90)} 232 ${X(102)} 290L${X(98)} 258C${X(84)} 216 ${X(56)} 190 ${X(16)} 184Z" fill="#12061a" opacity=".5"/>
<path d="M${X(102)} 22${edge}L${X(98)} 258${inner}Z" fill="url(#${bright[0]})"/>
<path d="M${X(98)} 258${inner}" fill="none" stroke="${D}" stroke-width="3.4" opacity=".75"/>
${[['M20 128L58 118L74 150L44 164L20 150Z', '#fff', 0.1], ['M58 118L92 78L112 112L74 150Z', '#fff', 0.15], ['M74 150L112 112L134 152L104 176Z', '#000', 0.1], ['M44 164L74 150L104 176L78 200L40 188Z', '#000', 0.16], ['M104 176L134 152L124 206L98 240L78 200Z', '#fff', 0.07]].map(([d, c, o]) => `<path d="${d.replace(/([ML])(\d+)/g, (_, a, b) => a + X(Number(b)))}" fill="${c}" opacity="${o}"/>`).join('')}
<circle cx="200" cy="156" r="104" fill="url(#${lit[0]})" opacity="${n(p)}"/>
<path d="M${X(92)} 246C${X(114)} 220 ${X(129)} 190 ${X(129)} 156C${X(129)} 122 ${X(114)} 92 ${X(92)} 66" fill="none" stroke="#fff" stroke-width="2.6" opacity=".35"/>
${[[150, 92, 142, 100], [160, 116, 150, 122], [163, 172, 150, 170], [156, 196, 146, 190], [132, 250, 126, 240], [128, 58, 122, 68]].map(([a, b, c, d]) => `<path d="M${X(a)} ${b}L${X(c)} ${d}" stroke="${D}" stroke-width="2.6" stroke-linecap="round" opacity=".5"/>`).join('')}
<path d="M${X(112)} 44C${X(142)} 78 ${X(158)} 108 ${X(162)} 126" fill="none" stroke="#fff" stroke-width="4.5" stroke-linecap="round" opacity="${m < 0 ? 0.95 : 0.7}"/>
<path d="M${X(66)} 118C${X(80)} 128 ${X(74)} 142 ${X(88)} 150M${X(60)} 196C${X(74)} 190 ${X(80)} 200 ${X(94)} 204" fill="none" stroke="${D}" stroke-width="3" stroke-linecap="round" opacity=".55"/>`,
			shade: m > 0 ? [`M${X(60)} 200C${X(90)} 190 ${X(120)} 170 ${X(140)} 120L${X(180)} 120V300H${X(60)}Z`] : [],
		}) + crack(`M${X(34)} 142L${X(52)} 136L${X(62)} 146L${X(84)} 136L${X(100)} 142`, 3.8) + crack(`M${X(34)} 172L${X(54)} 178L${X(66)} 170L${X(86)} 182`, 3.8) + crack(`M${X(62)} 146L${X(72)} 158`, 2.6);
	};
	const petals = [0, 72, 144, 216, 288].map((a) => G(`rotate(${a})`, `<path d="M0 -10C-29 -26 -28 -64 0 -82C28 -64 29 -26 0 -10Z" fill="#3a0a34" stroke="#3a0a34" stroke-width="22" stroke-linejoin="round"/><path d="M0 -10C-29 -26 -28 -64 0 -82C28 -64 29 -26 0 -10Z" fill="${hot}" fill-opacity="${n(0.5 + 0.4 * p)}" stroke="#ff9bdd" stroke-width="7" stroke-linejoin="round"/><path d="M0 -24V-60" stroke="#fff0fb" stroke-width="6" stroke-linecap="round" opacity="${n(p)}"/>`)).join('');
	const body = G(place, `
${F('M184 96C188 66 194 36 200 6C206 36 212 66 216 96Z', { fill: lin([[0, '#ffffff'], [0.45, '#b9b1c4'], [1, '#4a4354']], 0, 0, 1, 0.2), ink: 7, vol: '', shade: ['M200 0L224 100H200Z'] })}
${F('M184 80H216L218 352H182Z', { fill: wood, vol: V('m'), ink: 7.5, shade: ['M206 80H226V352H208Z'], lines: ['M192 228C189 262 194 300 190 338', 'M203 236C207 270 201 306 205 340'] })}
${blade(1)}${blade(-1)}
${F('M176 92H224C230 92 233 96 232 102L228 208C228 214 224 218 218 218H182C176 218 172 214 172 208L168 102C167 96 170 92 176 92Z', { fill: iron(1, 0.6), vol: V('s'), ink: 7, shade: ['M208 92H236V218H214Z'] })}
${[[182, 106], [218, 106], [184, 204], [216, 204]].map(([x, y]) => `<circle cx="${x}" cy="${y}" r="5" fill="#f3e3f0" stroke="${D}" stroke-width="2.8"/>`).join('')}
${F(ell(200, 156, 37, 37), { fill: copper(), vol: V('s'), ink: 7 })}
<circle cx="200" cy="156" r="29" fill="#2a0a2c"/><circle cx="200" cy="156" r="29" fill="none" stroke="${D}" stroke-width="3.5"/>
${G('translate(200 158) scale(.33)', petals + `<circle r="19" fill="#3a0a34"/><circle r="14" fill="#fff0fb"/>`)}
${F('M214 300C232 300 240 316 262 314C256 324 264 334 258 346C246 334 232 336 212 326Z', { fill: lin([[0, '#a04a64'], [1, '#3d1228']]), ink: 4.6, vol: 's', lines: ['M222 312C234 318 242 324 252 326'] })}
${[250, 270, 290, 310].map((y) => F(`M178 ${y}L222 ${y - 8}L222 ${y + 8}L178 ${y + 16}Z`, { fill: lin([[0, '#b85a74'], [1, '#4a1730']]), ink: 4.4, vol: '' })).join('')}
${F('M174 334H226C232 334 235 339 233 345L226 366C218 378 182 378 174 366L167 345C165 339 168 334 174 334Z', { fill: copper(), vol: V('s'), ink: 6.5 })}
${F(ell(200, 352, 8, 8), { fill: lin([[0, '#ff9bdd'], [1, '#a01a78']]), vol: '', ink: 3.4 })}`);
	const slash = w ? 0 : bump(k, 0.47, 0.13);
	const trail = slash > 0.03 ? `<g opacity="${n(slash)}" style="mix-blend-mode:screen"><path d="M64 96C130 0 300 -12 372 118C306 40 160 34 64 96Z" fill="#ffd3f1" filter="url(#soft2)"/><path d="M52 112C120 -10 316 -24 392 136C320 34 150 26 52 112Z" fill="${hot}" opacity=".55" filter="url(#soft)"/></g>` : '';
	const halo = `<g transform="${place}" opacity="${n(0.4 * p)}" filter="url(#soft)" style="mix-blend-mode:screen"><circle cx="200" cy="156" r="44" fill="${hot}"/></g>`;
	const spark = w ? glint(52, 88, 27, 0.95) : glint(52, 88, 30 * bump(k, 0.12, 0.12), bump(k, 0.12, 0.12)) + glint(330, 96, 44 * bump(k, 0.56, 0.12), bump(k, 0.56, 0.12));
	return svg(body, { size, under: glow(196, 160, 205, 180, hot, w ? 0.26 : 0.22 + 0.45 * slash), over: halo + trail + spark, rim: RIM, seed: 31, fit: 0.9 });
}

/* ---------------- Belt pouch ---------------- */
function pouch(t, size) {
	const w = t === null, k = w ? 0 : t, puff = w ? 0 : sin(k, 2), open = w ? 0.35 : 0.5 + 0.5 * bump(k, 0.5, 0.45);
	const lea = lin([[0, '#eab07a'], [0.35, '#b06a3c'], [0.75, '#6b3420'], [1, '#331410']], 0.15, 0, 0.8, 1);
	const body = G(`translate(200 370) scale(${n(1 + 0.045 * puff)} ${n(1 - 0.045 * puff)}) translate(-200 -370)`, `
${F('M112 178C78 206 48 262 54 312C60 356 112 374 200 374C290 374 342 354 346 308C350 258 322 206 288 178C246 160 154 160 112 178Z', { fill: lea, vol: 'l', ink: 8.5, shade: ['M288 178C330 216 352 266 346 310C340 356 290 374 200 374C262 350 304 306 300 250C298 220 296 196 288 178Z', 'M106 182C160 204 240 204 296 182L300 214C240 234 160 234 100 214Z'], light: ['M104 206C80 238 70 278 78 316C96 300 98 250 122 214Z'], lines: ['M132 214C120 260 118 310 136 358', 'M172 222C168 250 168 268 172 286', 'M262 220C274 262 274 312 262 356'] })}
${F('M214 262L292 248C300 247 304 251 305 258L312 318C313 326 309 330 302 331L230 342C222 343 218 339 217 332L208 272C207 266 209 263 214 262Z', { fill: lin([[0, '#a48bb8'], [1, '#4b3560']]), ink: 6, vol: 's' })}
${line('M220 272L296 258M226 332L302 320M218 278L226 328M298 262L305 314', 4.2, '#ffd9a8', 0.95).replace('stroke-linejoin', 'stroke-dasharray="9 9" stroke-linejoin')}
${G('translate(260 295) rotate(-8) scale(.52)', [0, 72, 144, 216, 288].map((r) => G(`rotate(${r})`, `<path d="M0 -8C-20 -20 -20 -46 0 -58C20 -46 20 -20 0 -8Z" fill="${hot}" stroke="${D}" stroke-width="8" stroke-linejoin="round"/>`)).join('') + `<circle r="12" fill="#ffe3f7" stroke="${D}" stroke-width="7"/>`)}
<g><path d="M120 176C108 146 96 122 78 104C108 108 128 96 146 74C160 96 178 98 198 72C216 98 236 98 252 74C268 98 292 108 322 104C304 124 292 148 282 176C240 196 160 196 120 176Z" fill="${D}" stroke="${D}" stroke-width="17" stroke-linejoin="round"/></g>
<path d="M112 116C150 134 250 134 288 116L272 164H128Z" fill="#3a0a34"/><g opacity="${n(open)}"><ellipse cx="200" cy="126" rx="78" ry="22" fill="${hot}" filter="url(#soft)"/><ellipse cx="200" cy="122" rx="52" ry="11" fill="#fff0fb" filter="url(#soft2)"/></g>
${F('M120 176C108 146 96 122 78 104C108 116 132 126 152 128C176 134 224 134 248 128C270 126 294 116 322 104C304 124 292 148 282 176C240 196 160 196 120 176Z', { fill: lea, vol: 'm', ink: 0, shade: ['M248 128C270 126 294 116 322 104C304 124 292 148 282 176L240 190Z'], lines: ['M136 176C134 158 128 142 118 128', 'M168 184C168 164 164 146 158 132', 'M200 186V136', 'M232 184C234 164 238 148 244 132', 'M264 176C268 158 276 142 286 128'] })}
${T('M112 176C160 200 240 200 290 176', 13, '#d9ad72', '#fff0cc', '#0006', 5.5)}
${T('M200 192C190 214 164 214 158 238', 8, '#d9ad72', '#fff0cc', '#0006', 5)}${T('M204 192C216 210 206 226 214 240', 8, '#d9ad72', '#fff0cc', '#0006', 5)}
${F('M186 178H218C226 178 230 184 228 192L222 206C216 214 190 214 184 206L176 192C174 184 178 178 186 178Z', { fill: copper(), ink: 5.5, vol: 's' })}
${G('translate(154 252)', F('M-19 -8C-19 -26 19 -26 19 -8C19 2 14 6 12 10V20H-12V10C-14 6 -19 2 -19 -8Z', { fill: lin([[0, '#fff8ec'], [1, '#c4a88c']]), ink: 5.5, vol: 's' }) + `<circle cx="-7" cy="-6" r="5" fill="${D}"/><circle cx="8" cy="-6" r="5" fill="${D}"/><path d="M-5 13V19M1 13V19M6 13V19" stroke="${D}" stroke-width="2.6"/>`)}
${G('translate(214 250)', F(ell(0, 0, 11, 13), { fill: copper(), ink: 5, vol: 's' }))}`);
	const N = w ? 5 : 11;
	const dust = [...Array(N)].map((_, i) => { const p = w ? 0.2 + i * 0.14 : (k + i / N) % 1, x = 200 + (i - (N - 1) / 2) * (w ? 26 : 17) * (0.6 + p) + 10 * Math.sin(i * 2 + p * 6), y = 112 - p * 118; const o = w ? 0.85 - i * 0.08 : bump(p, 0.4, 0.42); return o < 0.04 ? '' : `<g opacity="${n(o)}"><circle cx="${n(x)}" cy="${n(y)}" r="${n(9 - 4 * p)}" fill="${hot}" filter="url(#soft2)"/><circle cx="${n(x)}" cy="${n(y)}" r="${n(4.4 - 2 * p)}" fill="#fff0fb"/></g>`; }).join('');
	return svg(body, { size, under: glow(200, 110, 150, 130, hot, 0.25 + 0.4 * open), over: dust, rim: RIM, seed: 25, fit: 0.93 });
}

/* ---------------- Garden shears ---------------- */
function shears(t, size) {
	const w = t === null, k = w ? 0 : t;
	// two quick snips, then rest
	const a = w ? 21 : 21 + 9 * bump(k, 0.14, 0.13) - 17 * bump(k, 0.3, 0.09) + 9 * bump(k, 0.44, 0.1) - 17 * bump(k, 0.58, 0.09);
	const arm = (dir) => {
		const r = dir * a, V = (s) => `${s}@${Math.round(r)}`, m = dir;
		const steel = lin([[0, '#ffffff'], [0.3, '#cfc8d8'], [0.7, '#80778e'], [1, '#3b3248']], m > 0 ? 0 : 1, 0, m > 0 ? 1 : 0, 0.5);
		const grip = lin([[0, '#c9566e'], [0.45, '#8c2742'], [1, '#3d0d22']], 0, 0, 1, 0);
		return G(`rotate(${n(r)} 200 212)`, `
${F(`M184 224C${n(200 - 30 * m)} 170 ${n(200 - 28 * m)} 92 ${n(200 + 6 * m)} 14C${n(200 + 16 * m)} 60 ${n(200 + 28 * m)} 150 ${n(200 + 20 * m)} 226Z`, { fill: steel, vol: V('s'), ink: 7.5, shade: [`M200 230L${n(200 + 6 * m)} 14L${n(200 + 40 * m)} 100V240Z`], lines: [`M${n(200 + 3 * m)} 50C${n(200 - 6 * m)} 110 ${n(200 - 4 * m)} 160 200 196`],
			extra: `<path d="M${n(200 - 24 * m)} 168C${n(200 - 10 * m)} 160 ${n(200 - 6 * m)} 176 ${n(200 + 4 * m)} 172C${n(200 + 10 * m)} 186 ${n(200 - 4 * m)} 200 ${n(200 - 24 * m)} 206Z" fill="#b5562a" opacity=".72"/><path d="M${n(200 + 2 * m)} 74C${n(200 + 10 * m)} 84 ${n(200 + 6 * m)} 98 ${n(200 + 16 * m)} 104L${n(200 + 12 * m)} 70Z" fill="#b5562a" opacity=".6"/><path d="M${n(200 - 20 * m)} 150C${n(200 - 20 * m)} 100 ${n(200 - 10 * m)} 60 ${n(200 + 4 * m)} 26" stroke="#fff" stroke-width="5" fill="none" opacity=".9"/>` })}
${F('M186 212H214L217 262H183Z', { fill: iron(1, 0.4), vol: V('s'), ink: 7 })}
${F('M176 258H224C230 258 232 263 231 269L226 366C224 384 176 384 174 366L169 269C168 263 170 258 176 258Z', { fill: grip, vol: V('m'), ink: 7.5, shade: ['M212 254V390H240V254Z'], lines: ['M173 288L227 278', 'M174 310L227 300', 'M175 332L226 322', 'M176 354L225 344'], inkIn: 4 })}
${F('M172 250H228C233 250 235 254 234 259L232 268H168L166 259C165 254 167 250 172 250Z', { fill: copper(), vol: V('s'), ink: 5.5 })}`);
	};
	const cut = w ? 0 : Math.max(bump(k, 0.3, 0.07), bump(k, 0.58, 0.07));
	const body = arm(1) + arm(-1) + F(ell(200, 212, 25, 25), { fill: copper(), vol: 's', ink: 7 }) + F(ell(200, 212, 10, 10), { fill: iron(), vol: '', ink: 4 });
	const over = cut > 0.03 ? `<g opacity="${n(cut)}"><path d="${star4(200, 74, 78, 0.12)}" fill="#fff" style="mix-blend-mode:screen"/></g>` : w ? glint(136, 62, 26, 0.95) : '';
	return svg(body, { size, over, under: glow(200, 120, 130, 150, hot, w ? 0.16 : 0.18 + 0.5 * cut), rim: RIM, seed: 27, fit: 0.93 });
}

/* ---------------- Spiked club ---------------- */
function club(t, size) {
	const w = t === null, k = w ? 0 : t;
	const swing = w ? 0 : k < 0.36 ? -30 * (0.5 - 0.5 * Math.cos((Math.PI * k) / 0.36)) : k < 0.47 ? -30 + 46 * Math.pow((k - 0.36) / 0.11, 2) : k < 0.68 ? 16 * (1 - (k - 0.47) / 0.21) - 6 * Math.sin((Math.PI * (k - 0.47)) / 0.21) : 0;
	const R = 40, r = R + swing, V = (s) => `${s}@${Math.round(r)}`;
	const wood = lin([[0, '#d79a64'], [0.36, '#95572f'], [0.75, '#552a18'], [1, '#2a120c']], 0, 0, 1, 0.12);
	const spike = (x, y, a, s = 1) => G(`translate(${x} ${y}) rotate(${a}) scale(${s})`, F('M-15 10C-13 -4 -6 -34 2 -52C8 -34 15 -4 16 10C8 18 -8 18 -15 10Z', { fill: lin([[0, '#ffffff'], [0.45, '#b9b1c4'], [1, '#4a4354']]), ink: 6, vol: '', shade: ['M2 -56L22 12L4 20Z'] }));
	const body = G(`translate(-14 8) rotate(${n(r)} 200 214)`, `
${spike(140, 78, -78)}${spike(262, 70, 74)}${spike(200, 18, 0, 1.05)}${spike(150, 34, -42, 0.95)}${spike(250, 30, 40, 0.95)}${spike(146, 136, -92, 0.95)}${spike(256, 130, 88, 0.95)}
${F('M178 372C184 320 174 268 160 218C142 176 128 124 136 80C144 34 170 14 202 14C236 14 262 38 266 82C270 128 256 178 240 220C228 268 218 320 224 372C214 382 188 382 178 372Z', { fill: wood, vol: V('l'), ink: 8.5, shade: ['M224 16C250 60 246 130 226 190C214 250 206 310 208 380H250L280 60Z'], light: ['M152 72C156 48 170 34 184 28C170 60 162 110 172 160C154 134 148 100 152 72Z'], lines: ['M176 52C168 86 172 118 180 150', 'M206 40C202 74 214 100 208 140', 'M236 62C240 96 230 122 226 150', 'M186 176C190 200 188 220 192 238', 'M196 96C188 92 184 102 192 106C200 108 204 98 196 96', 'M216 168C208 164 206 176 214 178'] })}
${spike(178, 78, -10, 0.78)}${spike(222, 64, 14, 0.76)}${spike(202, 122, 2, 0.8)}${spike(172, 142, -14, 0.66)}${spike(234, 128, 16, 0.68)}
${F('M158 196C184 208 220 208 244 196L240 226C220 236 184 236 164 226Z', { fill: iron(1, 0.5), vol: V('s'), ink: 6.5 })}${[[178, 215], [202, 219], [226, 215]].map(([x, y]) => `<circle cx="${x}" cy="${y}" r="5.4" fill="#f3e3f0" stroke="${D}" stroke-width="2.8"/>`).join('')}
${[288, 306, 324, 342].map((y) => F(`M177 ${y}L223 ${y - 8}L223 ${y + 7}L177 ${y + 15}Z`, { fill: lin([[0, '#a9546c'], [1, '#4a1730']]), ink: 4, vol: '' })).join('')}
${F('M172 358H230C236 358 238 364 236 370L230 386C224 396 178 396 172 386L166 370C164 364 166 358 172 358Z', { fill: copper(), vol: V('s'), ink: 6.5 })}`);
	const hit = w ? 0 : bump(k, 0.49, 0.12);
	const over = hit > 0.03 ? `<g opacity="${n(hit)}">${[...Array(10)].map((_, i) => { const an = (i / 10) * TAU, q = 40 + 230 * (k - 0.38); return `<path d="M${n(312 + Math.cos(an) * q)} ${n(118 + Math.sin(an) * q)}l7 -4l3 9l-9 4Z" fill="${i % 2 ? hot : '#ffd29a'}" stroke="${D}" stroke-width="2"/>`; }).join('')}<path d="${star4(312, 118, 66, 0.2)}" fill="#fff" style="mix-blend-mode:screen"/></g>` : '';
	return svg(body, { size, over, under: hit > 0.03 ? glow(312, 118, 130, 130, ember, 0.85 * hit) : '', rim: RIM, seed: 29, fit: 0.9 });
}
export const props = { 'blight-flower': stone, 'blight-lantern': axe, 'blight-key': pouch, 'blight-book': shears, 'blight-mushroom': club };
