// Shared drawing kit: every prop uses the same ink line, light direction (top left) and shading recipe.
export const INK = '#24140d';
let uid = 0;
export const id = (p = 'i') => `${p}${++uid}`;
export const n = (v) => Math.round(v * 100) / 100;
export const TAU = Math.PI * 2;
export const sin = (t, k = 1, p = 0) => Math.sin(TAU * (t * k + p));
export const cos = (t, k = 1, p = 0) => Math.cos(TAU * (t * k + p));
/** 0→1→0 bump centred at c with half width w (loops). */
export const bump = (t, c, w) => { let d = Math.abs(((t - c + 1.5) % 1) - 0.5); return d >= w ? 0 : 0.5 + 0.5 * Math.cos((Math.PI * d) / w); };
export const lin = (stops, x1 = 0, y1 = 0, x2 = 0, y2 = 1) => { const g = id('g'); return [g, `<linearGradient id="${g}" x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}">${stops.map(([o, c, a = 1]) => `<stop offset="${o}" stop-color="${c}" stop-opacity="${a}"/>`).join('')}</linearGradient>`]; };
export const rad = (stops, cx = 0.5, cy = 0.5, r = 0.6, fx = cx, fy = cy) => { const g = id('g'); return [g, `<radialGradient id="${g}" cx="${cx}" cy="${cy}" r="${r}" fx="${fx}" fy="${fy}">${stops.map(([o, c, a = 1]) => `<stop offset="${o}" stop-color="${c}" stop-opacity="${a}"/>`).join('')}</radialGradient>`]; };
/**
 * One painted form: ink contour, gradient body, hard cel shadow and light shapes clipped inside it.
 * shade / light: arrays of path strings; lines: inner ink lines; vol: soft modelling filter size.
 */
export function form(d, { fill, shade = [], light = [], lines = [], ink = 7.4, inkIn = 3, vol = 'm', extra = '', shadeColor = '#1a0a1e', shadeOp = 0.34, lightColor = '#fff2c4', lightOp = 0.5, stroke = INK, tf = '' } = {}) {
	const c = id('c');
	let defs = '', paint = fill, volId = vol;
	if (vol && vol.includes('@')) { const [size, turn] = vol.split('@'); volId = id('v'); defs += VOL[size](volId, Number(turn)); }
	if (Array.isArray(fill)) { defs += fill[1]; paint = `url(#${fill[0]})`; }
	return `<g ${tf ? `transform="${tf}"` : ''}><defs>${defs}<clipPath id="${c}"><path d="${d}"/></clipPath></defs>` +
		(ink ? `<path d="${d}" fill="${stroke}" stroke="${stroke}" stroke-width="${ink * 2}" stroke-linejoin="round" stroke-linecap="round"/>` : '') +
		`<g ${vol ? `filter="url(#vol-${vol})"` : ''}><path d="${d}" fill="${paint}"/></g><g clip-path="url(#${c})">` +
		shade.map((s) => `<path d="${s}" fill="${shadeColor}" opacity="${shadeOp}" style="mix-blend-mode:multiply"/>`).join('') +
		light.map((s) => `<path d="${s}" fill="${lightColor}" opacity="${lightOp}" style="mix-blend-mode:screen"/>`).join('') + extra +
		lines.map((l) => `<path d="${l}" fill="none" stroke="${stroke}" stroke-width="${inkIn}" stroke-linecap="round" stroke-linejoin="round" opacity=".85"/>`).join('') + `</g></g>`;
}
export const line = (d, w, color = INK, op = 1) => `<path d="${d}" fill="none" stroke="${color}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" opacity="${op}"/>`;
/** A tube (handle, ring, cord): ink casing, body colour, light line. */
export const tube = (d, w, col, hi, lo = '#0006', ink = 7) => line(d, w + ink * 2) + line(d, w, col) + `<g transform="translate(${n(w * 0.16)} ${n(w * 0.18)})">${line(d, w * 0.5, lo, 0.35)}</g><g transform="translate(${n(-w * 0.17)} ${n(-w * 0.19)})">${line(d, w * 0.26, hi, 0.85)}</g>`;
export const ell = (cx, cy, rx, ry) => `M${n(cx - rx)} ${n(cy)}a${n(rx)} ${n(ry)} 0 1 0 ${n(rx * 2)} 0a${n(rx)} ${n(ry)} 0 1 0 ${n(-rx * 2)} 0Z`;
export const star4 = (x, y, r, k = 0.16) => { let s = ''; for (let i = 0; i < 8; i++) { const R = i % 2 ? r * k : r, a = (i * Math.PI) / 4 - Math.PI / 2; s += `${i ? 'L' : 'M'}${n(x + Math.cos(a) * R)} ${n(y + Math.sin(a) * R)}`; } return s + 'Z'; };
export const glint = (x, y, r, op = 1, col = '#fffbe6') => op <= 0.02 ? '' : `<g opacity="${n(op)}" style="mix-blend-mode:screen"><circle cx="${x}" cy="${y}" r="${n(r * 0.55)}" fill="${col}" opacity=".35" filter="url(#soft)"/><path d="${star4(x, y, r)}" fill="${col}"/></g>`;
export const glow = (x, y, rx, ry, col, op = 0.7) => { const g = rad([[0, col, op], [0.55, col, op * 0.35], [1, col, 0]], 0.5, 0.5, 0.5); return `<defs>${g[1]}</defs><ellipse cx="${n(x)}" cy="${n(y)}" rx="${n(rx)}" ry="${n(ry)}" fill="url(#${g[0]})" style="mix-blend-mode:screen"/>`; };
export const G = (tf, s, extra = '') => `<g transform="${tf}" ${extra}>${s}</g>`;

const vol = (name, blur, scale, spec, exp, turn = 0) => `<filter id="vol-${name}" x="-10%" y="-10%" width="120%" height="120%" color-interpolation-filters="sRGB">
<feGaussianBlur in="SourceAlpha" stdDeviation="${blur}" result="b"/>
<feDiffuseLighting in="b" surfaceScale="${scale}" diffuseConstant="1.02" lighting-color="#fff6e8" result="d"><feDistantLight azimuth="${235 - turn}" elevation="52"/></feDiffuseLighting>
<feComposite in="d" in2="SourceGraphic" operator="arithmetic" k1="1.22" k2="0" k3="0.02" k4="0" result="lit"/>
<feSpecularLighting in="b" surfaceScale="${scale}" specularConstant="${spec}" specularExponent="${exp}" lighting-color="#fff3cf" result="s"><feDistantLight azimuth="${235 - turn}" elevation="44"/></feSpecularLighting>
<feComposite in="s" in2="SourceAlpha" operator="in" result="s2"/>
<feComposite in="lit" in2="SourceAlpha" operator="in" result="l2"/>
<feMerge><feMergeNode in="l2"/><feMergeNode in="s2"/></feMerge></filter>`;

const VOL = { s: (i, r) => vol(i, 3, 3, 0.35, 22, r), m: (i, r) => vol(i, 7, 6, 0.42, 20, r), l: (i, r) => vol(i, 13, 10, 0.42, 18, r) };

/** Whole drawing: soft contact shadow, thin light rim outside the ink so it reads on any tile. */
export function svg(body, { size = 400, rim = '#fff3d0', rimOp = 0.75, under = '', over = '', shadow = true, seed = 3, fit = 0.92 } = {}) {
	const box = globalThis.WIDE ? '-40 -40 480 480' : '0 0 400 400';
	return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${box}" width="${size}" height="${size}"><defs>
${vol('s', 3, 3, 0.35, 22)}${vol('m', 7, 6, 0.42, 20)}${vol('l', 13, 10, 0.42, 18)}
<filter id="soft" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="7"/></filter>
<filter id="soft2" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="3"/></filter>
<filter id="hand" x="-5%" y="-5%" width="110%" height="110%" color-interpolation-filters="sRGB">
<feTurbulence type="fractalNoise" baseFrequency=".022" numOctaves="2" seed="${seed}" result="w"/><feDisplacementMap in="SourceGraphic" in2="w" scale="5" xChannelSelector="R" yChannelSelector="G" result="h"/>
<feTurbulence type="fractalNoise" baseFrequency=".5 .34" numOctaves="3" seed="${seed + 4}" result="grain"/>
<feColorMatrix in="grain" values="0 0 0 0 .5  0 0 0 0 .5  0 0 0 0 .5  .9 0 0 0 -.33" result="g1"/><feComposite in="g1" in2="h" operator="in" result="g2"/><feBlend in="g2" in2="h" mode="overlay" result="o"/><feComposite in="o" in2="h" operator="in"/></filter>
<filter id="rim" x="-10%" y="-10%" width="120%" height="120%" color-interpolation-filters="sRGB"><feMorphology in="SourceAlpha" operator="dilate" radius="2.8" result="m"/><feGaussianBlur in="m" stdDeviation="1" result="mb"/><feFlood flood-color="${rim}" flood-opacity="${rimOp}"/><feComposite in2="mb" operator="in" result="r"/>
${shadow ? '<feGaussianBlur in="SourceAlpha" stdDeviation="7" result="sb"/><feOffset in="sb" dx="5" dy="11" result="so"/><feFlood flood-color="#1d0d08" flood-opacity=".42"/><feComposite in2="so" operator="in" result="sh"/>' : '<feFlood flood-opacity="0" result="sh"/>'}
<feMerge><feMergeNode in="sh"/><feMergeNode in="r"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>
<g transform="translate(200 196) scale(${fit}) translate(-200 -200)">${under}</g><g transform="translate(200 196) scale(${fit}) translate(-200 -200)"><g filter="url(#rim)"><g filter="url(#hand)">${body}</g></g></g><g transform="translate(200 196) scale(${fit}) translate(-200 -200)">${over}</g></svg>`;
}
