// Renderiza quadros de conferência.
//
//   Uma cena isolada (só importa a cena pedida; erros em outras cenas não atrapalham):
//     node scripts/stills.mjs --cena 3 --quadros -3,0,30,60,143 [--escala 0.5] [--folha]
//   Vídeo inteiro (quadros globais):
//     node scripts/stills.mjs --global 100,200 [--escala 0.5] [--folha]
//
// Quadro local 0 = corte nominal de entrada da cena (veja src/cenas.json). A cena é
// renderizada de -6 até duracao+5 (meia transição de cada lado; a 1 começa em 0 e a 8 não tem saída).
// --folha monta também uma folha de contato com todos os quadros (output/qa/folha-*.png).
import {bundle} from '@remotion/bundler';
import {renderStill, selectComposition} from '@remotion/renderer';
import {execFileSync} from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const raiz = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const argv = process.argv.slice(2);
const args = {};
for (let i = 0; i < argv.length; i++) {
  if (argv[i].startsWith('--')) {
    const k = argv[i].slice(2);
    const v = argv[i + 1] !== undefined && !argv[i + 1].startsWith('--') ? argv[++i] : 'true';
    args[k] = v;
  }
}
const cenas = JSON.parse(fs.readFileSync(path.join(raiz, 'src/cenas.json'), 'utf8'));
const escala = Number(args.escala ?? 0.5);
const saida = path.resolve(raiz, args.saida ?? 'output/qa');
fs.mkdirSync(saida, {recursive: true});
const browserExecutable =
  process.env.REMOTION_CHROME ?? '/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell';

let entryPoint = path.join(raiz, 'src/index.ts');
let compId = 'MuseBrasil';
let alvos = [];
let prefixo;

if (args.cena) {
  const id = Number(args.cena);
  const idx = cenas.findIndex((x) => x.id === id);
  const c = cenas[idx];
  const antes = idx === 0 ? 0 : 6;
  const depois = idx === cenas.length - 1 ? 0 : 6;
  // Entrada temporária que importa SÓ esta cena.
  const dirQa = path.join(raiz, 'src/qa');
  fs.mkdirSync(dirQa, {recursive: true});
  entryPoint = path.join(dirQa, `entrada-cena${id}.tsx`);
  fs.writeFileSync(
    entryPoint,
    `// Gerado por scripts/stills.mjs — não edite.
import React from 'react';
import {Composition, registerRoot} from 'remotion';
import '../fonts';
import {CenaShell} from '../components/Cena';
import {Cena${id}} from '../scenes/Cena${id}';
const Comp: React.FC = () => (
  <CenaShell info={{antes: ${antes}, depois: ${depois}, duracao: ${c.duracao}, inicioGlobal: ${c.inicio}}}>
    <Cena${id} />
  </CenaShell>
);
registerRoot(() => (
  <Composition id="Cena" component={Comp} durationInFrames={${antes + c.duracao + depois}} fps={30} width={1080} height={1920} />
));
`,
  );
  compId = 'Cena';
  const qs = (args.quadros ?? `0,30,60,${c.duracao - 7}`).split(',').map(Number);
  alvos = qs.map((q) => {
    const f = Math.max(0, Math.min(antes + c.duracao + depois - 1, q + antes));
    return {frame: f, nome: `cena${id}-q${q < 0 ? 'm' + String(-q).padStart(3, '0') : String(q).padStart(3, '0')}`, rotulo: `cena ${id} · q ${q}`};
  });
  prefixo = `cena${id}`;
} else {
  alvos = (args.global ?? '0').split(',').map((g) => ({frame: Number(g), nome: `global-${String(g).padStart(4, '0')}`, rotulo: `global ${g}`}));
  prefixo = 'global';
}

const serveUrl = await bundle({entryPoint, publicDir: path.join(raiz, 'public'), outDir: fs.mkdtempSync('/tmp/remotion-qa-')});
const composition = await selectComposition({serveUrl, id: compId, browserExecutable});
const arquivos = [];
for (const a of alvos) {
  const out = path.join(saida, `${a.nome}.png`);
  await renderStill({composition, serveUrl, frame: a.frame, output: out, scale: escala, browserExecutable, overwrite: true});
  arquivos.push([out, a.rotulo]);
  console.log(out);
}
if (args.folha) {
  const folha = path.join(saida, `folha-${prefixo}.png`);
  execFileSync('python3', [path.join(raiz, 'scripts/folha.py'), folha, ...arquivos.flatMap(([f, r]) => [f, r])], {stdio: 'inherit'});
  console.log(folha);
}
