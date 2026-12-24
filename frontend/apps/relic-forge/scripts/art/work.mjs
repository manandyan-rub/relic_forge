import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
/** Everything is drawn in one scratch folder; pack.py then writes the finished files into static/art. */
export const workdir = process.env.ART_OUT ?? path.join(os.tmpdir(), 'last-petal-art');
fs.mkdirSync(workdir, { recursive: true });
export const chromePath = process.env.CHROME_PATH ?? '/usr/bin/google-chrome';
