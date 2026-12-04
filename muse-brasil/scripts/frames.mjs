// Extrai 8 quadros de conferência (um por cena, com o texto já completo) do vídeo final.
// Uso: node scripts/frames.mjs [video.mp4] [pasta]
import {execFileSync} from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const raiz = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const video = path.resolve(raiz, process.argv[2] ?? 'output/muse-brasil-final.mp4');
const pasta = path.resolve(raiz, process.argv[3] ?? 'output/frames');
fs.mkdirSync(pasta, {recursive: true});
const cenas = JSON.parse(fs.readFileSync(path.join(raiz, 'src/cenas.json'), 'utf8'));
const slug = (s) =>
  s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/(^-|-$)/g, '');
cenas.forEach((c, i) => {
  // último quadro antes da transição de saída (texto completo); na última cena, o quadro final parado
  const quadro = i === cenas.length - 1 ? c.inicio + c.duracao - 1 : c.inicio + c.duracao - 8;
  const seg = (quadro / 30).toFixed(4);
  const out = path.join(pasta, `${String(c.id).padStart(2, '0')}-${slug(c.nome)}-q${quadro}.jpg`);
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-ss', seg, '-i', video, '-frames:v', '1', '-q:v', '2', out]);
  console.log(out);
});
