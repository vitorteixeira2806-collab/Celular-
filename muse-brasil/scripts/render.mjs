// Render final: 1080x1920, 30 fps, H.264 a 8 Mbps, áudio AAC 48 kHz.
// Uso: node scripts/render.mjs [saida.mp4]   (padrão: output/muse-brasil-final.mp4)
import {bundle} from '@remotion/bundler';
import {renderMedia, selectComposition} from '@remotion/renderer';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const raiz = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const saida = path.resolve(raiz, process.argv[2] ?? 'output/muse-brasil-final.mp4');
fs.mkdirSync(path.dirname(saida), {recursive: true});
const browserExecutable =
  process.env.REMOTION_CHROME ?? '/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell';

const serveUrl = await bundle({entryPoint: path.join(raiz, 'src/index.ts'), publicDir: path.join(raiz, 'public')});
const composition = await selectComposition({serveUrl, id: 'MuseBrasil', browserExecutable});
let ultimo = -1;
await renderMedia({
  composition,
  serveUrl,
  codec: 'h264',
  outputLocation: saida,
  browserExecutable,
  videoBitrate: '8M',
  x264Preset: 'slow',
  pixelFormat: 'yuv420p',
  audioCodec: 'aac',
  audioBitrate: '192k',
  imageFormat: 'jpeg',
  jpegQuality: 95,
  concurrency: Math.max(1, os.cpus().length),
  overwrite: true,
  onProgress: ({progress}) => {
    const p = Math.floor(progress * 20);
    if (p !== ultimo) {
      ultimo = p;
      console.log(`render ${Math.round(progress * 100)}%`);
    }
  },
});
console.log(saida);
