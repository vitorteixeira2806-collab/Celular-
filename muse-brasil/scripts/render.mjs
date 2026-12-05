// Render final: 1080x1920, 30 fps, H.264 a 8 Mbps (CBR, BT.709), áudio AAC 48 kHz (~-14,5 LUFS, pico <= -1 dBTP).
// Uso: node scripts/render.mjs [saida.mp4]   (padrão: output/muse-brasil-final.mp4)
import {bundle} from '@remotion/bundler';
import {renderMedia, selectComposition} from '@remotion/renderer';
import {execFileSync} from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const raiz = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const saida = path.resolve(raiz, process.argv[2] ?? 'output/muse-brasil-final.mp4');
fs.mkdirSync(path.dirname(saida), {recursive: true});
const bruto = saida.replace(/\.mp4$/, '.bruto.mp4');
const browserExecutable =
  process.env.REMOTION_CHROME ?? '/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell';

const serveUrl = await bundle({entryPoint: path.join(raiz, 'src/index.ts'), publicDir: path.join(raiz, 'public')});
const composition = await selectComposition({serveUrl, id: 'MuseBrasil', browserExecutable});
let ultimo = -1;
await renderMedia({
  composition,
  serveUrl,
  codec: 'h264',
  outputLocation: bruto,
  browserExecutable,
  videoBitrate: '8M',
  x264Preset: 'slow',
  pixelFormat: 'yuv420p',
  audioCodec: 'aac',
  audioBitrate: '192k',
  imageFormat: 'jpeg',
  jpegQuality: 95,
  concurrency: Math.max(1, os.cpus().length),
  // Cores: BT.709 com faixa limitada (padrão de vídeo web/celular), em vez de yuvj420p/faixa cheia.
  colorSpace: 'bt709',
  // 8 Mbps de fato: CBR no x264 (sem isso o ABR fica em ~7,3 Mbps neste conteúdo).
  ffmpegOverride: ({args}) => {
    if (!args.includes('libx264')) return args;
    const saidaArg = args[args.length - 1];
    return [
      ...args.slice(0, -1),
      '-minrate', '8M', '-maxrate', '8M', '-bufsize', '8M',
      '-x264-params', 'nal-hrd=cbr:force-cfr=1',
      saidaArg,
    ];
  },
  overwrite: true,
  onProgress: ({progress}) => {
    const p = Math.floor(progress * 20);
    if (p !== ultimo) {
      ultimo = p;
      console.log(`render ${Math.round(progress * 100)}%`);
    }
  },
});
// Pós: só o áudio é reprocessado (vídeo copiado bit a bit). +2 dB e limitador com
// compensação de atraso (sem perder sincronia): ~-14,5 LUFS e pico real <= -1 dBTP,
// o padrão de volume para Reels. AAC 48 kHz, 192 kbps.
execFileSync('ffmpeg', [
  '-v', 'error', '-y', '-i', bruto,
  '-map', '0:v', '-map', '0:a', '-c:v', 'copy',
  '-af', 'volume=2dB,alimiter=limit=0.84:attack=3:release=60:level=0:latency=1',
  '-c:a', 'aac', '-b:a', '192k', '-ar', '48000',
  '-movflags', '+faststart', saida,
], {stdio: 'inherit'});
fs.rmSync(bruto);
console.log(saida);
