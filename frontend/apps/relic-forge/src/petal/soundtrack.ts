import type { World } from './types';
import map from './audio-map.json';

/**
 * All of the game's sound on one AudioContext.
 *
 * Music: every world has two layers that run in step, a quiet bed (harp, strings, choir) and the
 * tune over it. The tune joins while someone is playing and steps back after a pause, so a waiting
 * game stays calm. Free Spins have their own, faster version of the same melody.
 * Effects: one file per world, cut into cues by audio-map.json, tuned to the key of its music.
 *
 * Music and effects switch on and off separately. Nothing plays before the first tap or key
 * press (browsers require that), or while the page is hidden.
 */
type Cue = keyof (typeof map.sfx)['bloom'];
type Track = keyof typeof map.music;
type Playing = { sources: AudioBufferSourceNode[]; gain: GainNode; tune?: GainNode };
type Voice = { source: AudioBufferSourceNode; gain: GainNode };

const PLACE: Record<World, 'bloom' | 'blight'> = { BLOOM: 'bloom', BLIGHT: 'blight' };
/** Every music file carries half a second of its own loop before and after the loop itself, so an
 *  exact-length window anywhere inside is seamless whatever delay the decoder adds. */
const LOOP_FROM = 0.25;
/** The effect files start with a click at 0.1 s; finding it cancels the decoder's delay. */
const MARK = 0.1;
const MUSIC_LEVEL = 0.8;
const IDLE_MS = 15000;
// Rising steps for the line run: major pentatonic in Bloom, minor pentatonic in Blight.
const STEPS: Record<World, number[]> = { BLOOM: [0, 2, 4, 7, 9], BLIGHT: [0, 3, 5, 7, 10] };
/** Bloom's Free Spins music is a whole tone higher than its base music, so the tuned cues that play
 *  over it move up with it. The rest are untuned, or play while the music is silent. */
const FEATURE_LIFT: Record<World, number> = { BLOOM: 2 ** (2 / 12), BLIGHT: 1 };
const FIXED = new Set<Cue>(['click', 'roll', 'award', 'count', 'tier', 'finish']);

export function createSoundtrack() {
	let context: AudioContext | undefined;
	let master: DynamicsCompressorNode;
	let musicBus: GainNode;
	let duckBus: GainNode;
	let effectBus: GainNode;
	let disposed = false;
	let musicOn = true;
	let effectsOn = true;
	let world: World = 'BLOOM';
	let feature = false;
	let current: { name: string; playing: Playing } | undefined;
	let starting = '';
	let idleTimer: ReturnType<typeof setTimeout> | undefined;
	let lively = false;
	const files = new Map<string, Promise<ArrayBuffer>>();
	const buffers = new Map<string, Promise<AudioBuffer>>();
	const sprites = new Map<World, { buffer: AudioBuffer; shift: number }>();
	const loops = new Map<string, Voice>();
	const ringing = new Map<Cue, Voice>();
	let dippedUntil = 0;
	const loopBuffers = new Map<string, AudioBuffer>();

	function file(name: string) {
		let pending = files.get(name);
		if (!pending) {
			pending = fetch(`./audio/${name}.mp3?v=1`).then((response) => {
				if (!response.ok) throw new Error(`Sound ${name} unavailable`);
				return response.arrayBuffer();
			});
			files.set(name, pending);
			pending.catch(() => files.delete(name));
		}
		return pending;
	}
	function decode(name: string) {
		let pending = buffers.get(name);
		if (!pending) {
			// Decoding empties the downloaded bytes, so a second decode would fetch them again.
			pending = file(name).then((bytes) => { files.delete(name); return context!.decodeAudioData(bytes); });
			buffers.set(name, pending);
			pending.catch(() => buffers.delete(name));
		}
		return pending;
	}
	async function loadEffects(of: World) {
		if (sprites.has(of)) return;
		const buffer = await decode(`sfx-${PLACE[of]}`);
		const samples = buffer.getChannelData(0);
		let peak = 0, at = Math.round(MARK * buffer.sampleRate);
		for (let i = 0; i < 0.24 * buffer.sampleRate; i++) if (Math.abs(samples[i]) > peak) { peak = Math.abs(samples[i]); at = i; }
		sprites.set(of, { buffer, shift: peak > 0.2 ? at / buffer.sampleRate - MARK : 0 });
	}

	/** Decoded sound is large, so only the world on screen keeps its own in memory. */
	function forget(keep: World) {
		const mine = PLACE[keep];
		for (const name of [...buffers.keys()]) if (!name.includes(mine)) buffers.delete(name);
		for (const of of [...sprites.keys()]) if (of !== keep) sprites.delete(of);
		for (const key of [...loopBuffers.keys()]) if (!key.startsWith(keep)) loopBuffers.delete(key);
	}

	/** Call on every tap, click and key press: browsers only let sound start from one of those. */
	function unlock() {
		if (disposed || (!musicOn && !effectsOn)) return;
		if (navigator.userActivation && !navigator.userActivation.hasBeenActive) return;
		if (!context) {
			try { context = new AudioContext({ latencyHint: 'interactive' }); } catch { return; }
			master = context.createDynamicsCompressor();
			master.threshold.value = -7;
			master.knee.value = 6;
			master.ratio.value = 9;
			master.attack.value = 0.003;
			master.release.value = 0.18;
			musicBus = context.createGain();
			duckBus = context.createGain();
			effectBus = context.createGain();
			musicBus.gain.value = musicOn ? MUSIC_LEVEL : 0;
			effectBus.gain.value = effectsOn ? 1 : 0;
			musicBus.connect(duckBus).connect(master);
			effectBus.connect(master).connect(context.destination);
		}
		if (context.state !== 'running' && !document.hidden) void context.resume().catch(() => {});
		void loadEffects(world).catch(() => {});
		void playMusic();
	}

	const ready = () => !disposed && !!context && context.state === 'running' && !document.hidden;

	/* ---------- Music ---------- */
	function track(name: Track, buffer: AudioBuffer, out: AudioNode) {
		const source = context!.createBufferSource();
		source.buffer = buffer;
		source.loop = true;
		source.loopStart = LOOP_FROM;
		source.loopEnd = LOOP_FROM + map.music[name];
		source.connect(out);
		return source;
	}
	async function playMusic() {
		if (!context || disposed || !musicOn) return;
		const name = `${PLACE[world]}${feature ? '-feature' : ''}`;
		if (current?.name === name || starting === name) return;
		starting = name;
		try {
			const names = (feature ? [`${name}`] : [`${name}-bed`, `${name}-tune`]) as Track[];
			const loaded = await Promise.all(names.map(decode));
			if (disposed || !musicOn || starting !== name) return;
			const gain = context.createGain();
			const now = context.currentTime;
			gain.gain.setValueAtTime(0, now);
			gain.gain.linearRampToValueAtTime(1, now + (feature ? 0.25 : 1.4));
			gain.connect(musicBus);
			const playing: Playing = { sources: [], gain };
			const when = now + 0.06;
			names.forEach((n, i) => {
				let out: AudioNode = gain;
				if (i === 1) {
					playing.tune = context!.createGain();
					playing.tune.gain.value = lively ? 1 : 0;
					playing.tune.connect(gain);
					out = playing.tune;
				}
				const source = track(n, loaded[i], out);
				source.start(when, LOOP_FROM);
				playing.sources.push(source);
			});
			fadeOut(current?.playing, feature ? 0.35 : 1.2);
			current = { name, playing };
			if (feature) return;
			buffers.delete(`${name}-feature`);
			// With the world's own music running, fetch its Free Spins music ahead of time.
			setTimeout(() => { if (!disposed && current?.name === name) void file(`${name}-feature`).catch(() => {}); }, 6000);
		} catch { /* The game plays on without music. */ } finally { if (starting === name) starting = ''; }
	}
	function fadeOut(playing: Playing | undefined, seconds: number) {
		if (!playing || !context) return;
		const now = context.currentTime;
		playing.gain.gain.cancelScheduledValues(now);
		playing.gain.gain.setTargetAtTime(0, now, seconds / 4);
		for (const source of playing.sources) {
			source.stop(now + seconds + 0.3);
			source.onended = () => { source.disconnect(); playing.gain.disconnect(); };
		}
	}
	/** Someone is playing: the tune joins the bed, and leaves again after a while without a spin. */
	function play() {
		lively = true;
		clearTimeout(idleTimer);
		idleTimer = setTimeout(() => {
			lively = false;
			const tune = current?.playing.tune;
			if (tune && context) tune.gain.setTargetAtTime(0, context.currentTime, 1.8);
		}, IDLE_MS);
		const tune = current?.playing.tune;
		if (tune && context) { tune.gain.cancelScheduledValues(context.currentTime); tune.gain.setTargetAtTime(1, context.currentTime, 0.28); }
	}
	/** Lower the music under something important (1 = normal). */
	function duck(level: number, seconds = 0.12) {
		if (!context) return;
		duckBus.gain.cancelScheduledValues(context.currentTime);
		duckBus.gain.setTargetAtTime(level, context.currentTime, seconds);
	}
	function dip(level: number, hold: number) {
		if (!context) return;
		duck(level, 0.04);
		dippedUntil = context.currentTime + hold;
		duckBus.gain.setTargetAtTime(1, context.currentTime + hold, 0.35);
	}

	/* ---------- Effects ---------- */
	const lift = (name: Cue) => (feature && !FIXED.has(name) ? FEATURE_LIFT[world] : 1);
	function cue(name: Cue, { gain = 1, rate = 1, pan = 0, delay = 0, from = 0 }: { gain?: number; rate?: number; pan?: number; delay?: number; from?: number } = {}) {
		if (!ready() || !effectsOn) return;
		const sprite = sprites.get(world);
		if (!sprite) return;
		const [start, length] = map.sfx[PLACE[world]][name];
		const source = context!.createBufferSource();
		const level = context!.createGain();
		source.buffer = sprite.buffer;
		source.playbackRate.value = rate * lift(name);
		level.gain.value = gain;
		let out: AudioNode = level;
		if (pan && context!.createStereoPanner) {
			const side = context!.createStereoPanner();
			side.pan.value = pan;
			level.connect(side);
			out = side;
		}
		source.connect(level);
		out.connect(effectBus);
		source.start(context!.currentTime + delay, start + sprite.shift + from, length - from);
		const voice = { source, gain: level };
		ringing.set(name, voice);
		source.onended = () => {
			if (ringing.get(name) === voice) ringing.delete(name);
			source.disconnect(); level.disconnect(); out.disconnect();
		};
	}
	/** Let a long cue go quietly when its screen closes early. */
	function release(name: Cue, seconds: number) {
		const voice = ringing.get(name);
		if (!voice || !context) return;
		ringing.delete(name);
		voice.gain.gain.setTargetAtTime(0, context.currentTime, seconds / 4);
		voice.source.stop(context.currentTime + seconds);
	}
	function loop(name: Cue, { gain = 1, rate = 1, fade = 0.05 } = {}) {
		if (!ready() || !effectsOn || loops.has(name)) return;
		const sprite = sprites.get(world);
		if (!sprite) return;
		const key = `${world}-${name}`;
		let buffer = loopBuffers.get(key);
		if (!buffer) {
			const [start, length] = map.sfx[PLACE[world]][name], { sampleRate, numberOfChannels } = sprite.buffer;
			const from = Math.round((start + sprite.shift) * sampleRate), count = Math.round(length * sampleRate);
			buffer = context!.createBuffer(numberOfChannels, count, sampleRate);
			for (let c = 0; c < numberOfChannels; c++) buffer.copyToChannel(sprite.buffer.getChannelData(c).subarray(from, from + count), c);
			loopBuffers.set(key, buffer);
		}
		const source = context!.createBufferSource();
		const level = context!.createGain();
		source.buffer = buffer;
		source.loop = true;
		source.playbackRate.value = rate * lift(name);
		level.gain.setValueAtTime(0.0001, context!.currentTime);
		level.gain.linearRampToValueAtTime(gain, context!.currentTime + fade);
		source.connect(level).connect(effectBus);
		source.start();
		loops.set(name, { source, gain: level });
	}
	function endLoop(name: Cue, fade = 0.06) {
		const running = loops.get(name);
		if (!running || !context) return;
		loops.delete(name);
		running.gain.gain.cancelScheduledValues(context.currentTime);
		running.gain.gain.setTargetAtTime(0, context.currentTime, fade / 3);
		running.source.stop(context.currentTime + fade + 0.05);
		running.source.onended = () => { running.source.disconnect(); running.gain.disconnect(); };
	}
	function silence() {
		for (const name of [...loops.keys()]) endLoop(name as Cue);
	}

	function visibility() {
		if (!context || disposed) return;
		if (document.hidden) { silence(); void context.suspend().catch(() => {}); }
		else void context.resume().catch(() => {});
	}
	document.addEventListener('visibilitychange', visibility);

	return {
		/** Download the first sounds early, so they are there at the first tap. */
		preload(of: World) {
			world = of;
			void file(`sfx-${PLACE[of]}`).catch(() => {});
			void file(`${PLACE[of]}-bed`).catch(() => {});
		},
		unlock,
		setMusic(on: boolean) {
			musicOn = on;
			if (!context) return;
			musicBus.gain.setTargetAtTime(on ? MUSIC_LEVEL : 0, context.currentTime, 0.12);
			if (on) void playMusic();
			else { fadeOut(current?.playing, 0.5); current = undefined; }
		},
		setEffects(on: boolean) {
			effectsOn = on;
			if (!on) silence();
			if (context) effectBus.gain.setTargetAtTime(on ? 1 : 0, context.currentTime, 0.02);
		},
		/** The world on screen, and whether its Free Spins are being played. */
		scene(of: World, inFeature: boolean) {
			if (of === world && inFeature === feature && current) return;
			const moved = of !== world;
			world = of;
			feature = inFeature;
			if (!context) return;
			if (moved) { silence(); forget(of); }
			void loadEffects(of).catch(() => {});
			void playMusic();
		},
		play,
		duck,

		click() { cue('click'); },
		bet(up: boolean) { cue(up ? 'up' : 'down'); },
		panel(open: boolean) { cue(open ? 'open' : 'close'); },
		buy() { cue('buy'); dip(0.45, 0.9); },
		spin(quiet = false) {
			play();
			cue('spin', { gain: quiet ? 0.55 : 1 });
			loop('roll', { gain: quiet ? 0.6 : 1, fade: 0.16 });
		},
		reelStop(reel: number, quiet = false) { cue(`stop${reel + 1}` as Cue, { gain: quiet ? 0.5 : 1, pan: (reel - 2) * 0.2 }); },
		/** All reels are down (or the round broke off). */
		reelsDown() {
			endLoop('roll', 0.09);
			if (!loops.has('suspense')) return;
			endLoop('suspense', 0.1);
			if (context && context.currentTime >= dippedUntil) duck(1, 0.3);
		},
		scatter(count: number) {
			cue(`scatter${Math.min(3, Math.max(1, count))}` as Cue, { delay: 0.03 });
			if (count >= 3) dip(0.25, 1.6);
		},
		/** `step` 0, 1, 2...: each further reel that is waited for sounds a little higher. */
		suspense(step: number) { endLoop('suspense', 0.05); loop('suspense', { rate: 1 + step * 0.06, fade: 0.12 }); duck(0.35, 0.2); },
		wild() { cue('wild'); dip(0.5, 0.9); },
		win(ratio: number) { cue(ratio >= 8 ? 'win3' : ratio >= 2 ? 'win2' : 'win1'); dip(ratio >= 8 ? 0.4 : 0.65, ratio >= 8 ? 1.4 : 0.6); },
		/** The line run: a few lines climb the scale straight up; many climb it in little turns
		 *  (1 2 3, 2 3 4, 3 4 5...), so twenty lines still end within two octaves. */
		line(index: number, count: number, big = false) {
			const steps = STEPS[world], at = count > 9 ? Math.floor(index / 3) + (index % 3) : index;
			const semitones = steps[at % steps.length] + 12 * Math.floor(at / steps.length);
			cue('line', { rate: 2 ** (semitones / 12), gain: big ? 0.95 : 0.7 });
		},
		/** The gift: ribbon and lid, light, and the number of spins landing 2.1 s in. */
		award(landed = false) {
			duck(0.0001, 0.12);
			cue('award', { from: landed ? 2.05 : 0 });
			if (context && musicOn) void decode(`${PLACE[world]}-feature`).catch(() => {});
		},
		/** The screen has closed; `early` when the player did not wait for the number. */
		awardDone(early: boolean) { if (early) release('award', 0.5); duck(1, 0.12); },
		/** The big-win count and the Free Spins total. */
		count: {
			start() { duck(0.0001, 0.1); loop('count', { fade: 0.03 }); },
			tier() { cue('tier'); },
			finish() { duck(0.0001, 0.1); endLoop('count', 0.05); cue('finish'); },
			stop() { endLoop('count', 0.08); },
			done() { endLoop('count', 0.08); release('finish', 1.6); duck(1, 0.5); },
		},
		silence,
		dispose() {
			disposed = true;
			clearTimeout(idleTimer);
			document.removeEventListener('visibilitychange', visibility);
			void context?.close().catch(() => {});
			context = undefined;
		},
	};
}
export type Soundtrack = ReturnType<typeof createSoundtrack>;
