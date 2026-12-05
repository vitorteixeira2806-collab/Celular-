import React from 'react';
import {random} from 'remotion';
import {useQuadro} from '../../components/Cena';
import {COR} from '../../theme';

// Cenário da praia do Rio, desenhado em SVG (ilustração plana, original):
// céu claro, sol, morros no horizonte (com bondinho), mar com ondinhas,
// areia e, embaixo, a faixa de calçadão preto e branco em ondas.

export const LARGURA_CENA = 1080;
export const HORIZONTE = 905;
export const PRAIA = 1290; // linha média onde o mar encontra a areia
export const CALCADA = 1800; // topo do meio-fio do calçadão

const SOL = {x: 808, y: 808, r: 84};

/** Borda de cima da areia (levemente ondulada, fixa). */
export const topoAreia = (x: number) => PRAIA + 9 * Math.sin(x / 165 + 0.6) + 4 * Math.sin(x / 61 + 1.3);

/** Gera um caminho "M x,y L ..." amostrando y(x). */
const linha = (f: (x: number) => number, x0: number, x1: number, passo: number) => {
  const pts: string[] = [];
  for (let x = x0; x <= x1 + 0.01; x += passo) pts.push(`${x.toFixed(1)},${f(x).toFixed(1)}`);
  return pts;
};

/** Faixa fechada entre duas curvas y(x). */
const faixa = (cima: (x: number) => number, baixo: (x: number) => number, x0: number, x1: number, passo: number) => {
  const a = linha(cima, x0, x1, passo);
  const b = linha(baixo, x0, x1, passo).reverse();
  return `M${a.join(' L')} L${b.join(' L')} Z`;
};

// ---------- Partes fixas ----------

const Ceu: React.FC = () => (
  <>
    <defs>
      <linearGradient id="c1-ceu" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stopColor="#CFE4FF" />
        <stop offset="0.38" stopColor="#E4F0FF" />
        <stop offset="0.74" stopColor="#FFF6DE" />
        <stop offset="1" stopColor="#FFE8B4" />
      </linearGradient>
      <radialGradient id="c1-brilho-sol" cx="0.5" cy="0.5" r="0.5">
        <stop offset="0" stopColor={COR.amarelo} stopOpacity="0.55" />
        <stop offset="0.45" stopColor={COR.amarelo} stopOpacity="0.22" />
        <stop offset="1" stopColor={COR.amarelo} stopOpacity="0" />
      </radialGradient>
    </defs>
    <rect x={0} y={0} width={LARGURA_CENA} height={HORIZONTE + 4} fill="url(#c1-ceu)" />
  </>
);

const Morros: React.FC = () => {
  const H = HORIZONTE;
  return (
    <>
      {/* Morros distantes, à direita (bem claros, atrás do sol só embaixo). */}
      <path
        d={`M500 ${H} C560 ${H - 30}, 610 ${H - 52}, 690 ${H - 50} C760 ${H - 48}, 800 ${H - 22}, 860 ${H - 30} C930 ${H - 40}, 990 ${H - 70}, 1090 ${H - 58} L1090 ${H} Z`}
        fill="#C4DAF8"
      />
      <path
        d={`M720 ${H} C780 ${H - 16}, 840 ${H - 22}, 900 ${H - 16} C960 ${H - 10}, 1020 ${H - 26}, 1090 ${H - 20} L1090 ${H} Z`}
        fill="#AFCBF3"
      />
      {/* Pão de Açúcar estilizado: domo alto e inclinado. */}
      <path
        d={`M168 ${H} C176 ${H - 70}, 196 ${H - 150}, 238 ${H - 178} C266 ${H - 196}, 304 ${H - 200}, 330 ${H - 180} C372 ${H - 146}, 410 ${H - 70}, 432 ${H} Z`}
        fill="#2C5FBE"
      />
      {/* face na sombra (lado esquerdo) */}
      <path
        d={`M168 ${H} C176 ${H - 70}, 196 ${H - 150}, 238 ${H - 178} C250 ${H - 186}, 262 ${H - 191}, 276 ${H - 194} C246 ${H - 150}, 232 ${H - 80}, 236 ${H} Z`}
        fill="#2050AA"
      />
      {/* Morro menor (Urca), na frente, à esquerda. */}
      <path
        d={`M-20 ${H} C0 ${H - 50}, 40 ${H - 98}, 98 ${H - 104} C150 ${H - 110}, 196 ${H - 76}, 226 ${H} Z`}
        fill="#1D4797"
      />
      {/* vegetação na base dos morros */}
      <path
        d={`M-20 ${H} C10 ${H - 22}, 46 ${H - 30}, 84 ${H - 22} C116 ${H - 34}, 158 ${H - 30}, 190 ${H - 18} C222 ${H - 30}, 268 ${H - 30}, 300 ${H - 16} C336 ${H - 28}, 392 ${H - 26}, 448 ${H} Z`}
        fill="#00B27F"
      />
      <path
        d={`M30 ${H} C60 ${H - 14}, 96 ${H - 16}, 124 ${H - 8} C160 ${H - 18}, 210 ${H - 14}, 246 ${H - 4} C280 ${H - 14}, 330 ${H - 12}, 370 ${H} Z`}
        fill="#00CC90"
      />
    </>
  );
};

/** Pontinhos de textura da areia (fixos, determinísticos). */
const GRAOS = Array.from({length: 46}).map((_, i) => ({
  x: random(`c1-grao-x-${i}`) * LARGURA_CENA,
  y: PRAIA + 60 + random(`c1-grao-y-${i}`) * (CALCADA - PRAIA - 90),
  r: 2 + random(`c1-grao-r-${i}`) * 2.5,
}));

const Areia: React.FC = () => (
  <>
    <defs>
      <linearGradient id="c1-areia" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stopColor="#FFEDB8" />
        <stop offset="1" stopColor="#F7D58A" />
      </linearGradient>
    </defs>
    <path d={faixa(topoAreia, () => CALCADA + 20, -10, LARGURA_CENA + 10, 18)} fill="url(#c1-areia)" />
    {GRAOS.map((g, i) => (
      <circle key={i} cx={g.x} cy={g.y} r={g.r} fill="#E6BE6A" opacity={0.35} />
    ))}
  </>
);

/** Calçadão em ondas preto e branco (estilo Copacabana). */
const Calcadao: React.FC = () => {
  const topo = CALCADA + 14;
  const onda = (base: number) => (x: number) => base + 13 * Math.sin((x / 190) * Math.PI * 2);
  const preto = COR.escuro;
  return (
    <>
      <rect x={0} y={CALCADA - 6} width={LARGURA_CENA} height={10} fill="rgba(11,11,26,0.08)" />
      <rect x={0} y={CALCADA} width={LARGURA_CENA} height={16} fill="#E4E4EA" />
      <rect x={0} y={topo} width={LARGURA_CENA} height={1920 - topo + 20} fill={COR.branco} />
      <path d={faixa(onda(topo + 20), onda(topo + 46), -10, LARGURA_CENA + 10, 10)} fill={preto} />
      <path d={faixa(onda(topo + 74), onda(topo + 100), -10, LARGURA_CENA + 10, 10)} fill={preto} />
    </>
  );
};

// ---------- Partes animadas ----------

const RaiosDoSol: React.FC<{t: number}> = ({t}) => {
  const raios = 12;
  return (
    <g transform={`translate(${SOL.x} ${SOL.y}) rotate(${t * 0.45})`}>
      {Array.from({length: raios}).map((_, i) => (
        <rect
          key={i}
          x={-6}
          y={-(SOL.r + 46)}
          width={12}
          height={30}
          rx={6}
          fill={COR.amarelo}
          opacity={0.55}
          transform={`rotate(${(360 / raios) * i})`}
        />
      ))}
    </g>
  );
};

const Sol: React.FC<{t: number}> = ({t}) => {
  const pulso = 1 + 0.04 * Math.sin((t / 30) * Math.PI * 2);
  return (
    <>
      <circle cx={SOL.x} cy={SOL.y} r={SOL.r * 2.3 * pulso} fill="url(#c1-brilho-sol)" />
      <RaiosDoSol t={t} />
      <circle cx={SOL.x} cy={SOL.y} r={SOL.r} fill={COR.amarelo} />
      <circle cx={SOL.x - 22} cy={SOL.y - 24} r={SOL.r * 0.42} fill="#FFFFFF" opacity={0.28} />
    </>
  );
};

/** Bondinho cruzando o cabo entre os dois morros. */
const Bondinho: React.FC<{t: number}> = ({t}) => {
  const a = {x: 100, y: HORIZONTE - 103};
  const b = {x: 290, y: HORIZONTE - 197};
  const u = 0.12 + 0.72 * Math.min(1, Math.max(0, t / 120));
  // o cabo faz uma barriguinha
  const meio = {x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 + 14};
  const ponto = (s: number) => ({
    x: (1 - s) ** 2 * a.x + 2 * (1 - s) * s * meio.x + s ** 2 * b.x,
    y: (1 - s) ** 2 * a.y + 2 * (1 - s) * s * meio.y + s ** 2 * b.y,
  });
  const p = ponto(u);
  const balanco = Math.sin(t / 7) * 4;
  return (
    <>
      <path
        d={`M${a.x} ${a.y} Q${meio.x} ${meio.y} ${b.x} ${b.y}`}
        stroke={COR.escuro}
        strokeOpacity={0.45}
        strokeWidth={2}
        fill="none"
      />
      <g transform={`translate(${p.x} ${p.y}) rotate(${balanco})`}>
        <line x1={0} y1={0} x2={0} y2={9} stroke={COR.escuro} strokeOpacity={0.6} strokeWidth={2} />
        <rect x={-11} y={8} width={22} height={15} rx={4} fill={COR.rosa} />
        <rect x={-7} y={11} width={14} height={6} rx={2} fill="#FFFFFF" opacity={0.85} />
      </g>
    </>
  );
};

const Mar: React.FC<{t: number}> = ({t}) => {
  const H = HORIZONTE;
  // Linhas de ondinha (formato ~), em fileiras com perspectiva; cada fileira desliza devagar.
  const fileiras = [
    {y: H + 30, n: 9, w: 26, h: 5, sw: 3, v: 0.22, op: 0.5},
    {y: H + 78, n: 8, w: 36, h: 7, sw: 3.5, v: -0.3, op: 0.55},
    {y: H + 140, n: 7, w: 50, h: 9, sw: 4.5, v: 0.4, op: 0.6},
    {y: H + 218, n: 6, w: 66, h: 11, sw: 5.5, v: -0.5, op: 0.62},
    {y: H + 300, n: 5, w: 82, h: 13, sw: 6.5, v: 0.6, op: 0.62},
  ];
  const margem = 120;
  const vao = LARGURA_CENA + 2 * margem;
  return (
    <>
      <defs>
        <linearGradient id="c1-mar" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#0A58D2" />
          <stop offset="0.55" stopColor="#1C78EE" />
          <stop offset="1" stopColor="#4FB0FF" />
        </linearGradient>
      </defs>
      <rect x={0} y={H} width={LARGURA_CENA} height={PRAIA - H + 40} fill="url(#c1-mar)" />
      {/* brilho do horizonte */}
      <rect x={0} y={H} width={LARGURA_CENA} height={4} fill="#FFFFFF" opacity={0.55} />
      {/* reflexo do sol na água */}
      {[0, 1, 2, 3, 4].map((i) => {
        const w = 120 - i * 18 + 10 * Math.sin(t / 6 + i * 1.7);
        const op = 0.55 + 0.3 * Math.sin(t / 5 + i * 2.1);
        return (
          <rect
            key={i}
            x={SOL.x - w / 2 + 6 * Math.sin(t / 9 + i)}
            y={H + 12 + i * 15}
            width={w}
            height={6}
            rx={3}
            fill={i % 2 === 0 ? COR.amarelo : '#FFFFFF'}
            opacity={op}
          />
        );
      })}
      {fileiras.map((f, r) =>
        Array.from({length: f.n}).map((_, i) => {
          const jit = random(`c1-onda-${r}-${i}`) * 0.6;
          const base = ((i + jit) / f.n) * vao + f.v * t;
          const x = (((base % vao) + vao) % vao) - margem;
          const bob = Math.sin(t / 8 + i * 1.3 + r) * f.h * 0.25;
          const w = f.w;
          return (
            <path
              key={`${r}-${i}`}
              d={`M${-w / 2} 0 Q${-w / 4} ${-f.h} 0 0 T${w / 2} 0`}
              transform={`translate(${x.toFixed(1)} ${(f.y + bob).toFixed(1)})`}
              stroke="#FFFFFF"
              strokeWidth={f.sw}
              strokeLinecap="round"
              fill="none"
              opacity={f.op}
            />
          );
        }),
      )}
    </>
  );
};

/** Veleirinho navegando devagar no meio do mar. */
const Veleiro: React.FC<{t: number}> = ({t}) => {
  const x = 640 - t * 0.55;
  const y = HORIZONTE + 112 + Math.sin(t / 11) * 2.5;
  const inclina = Math.sin(t / 13) * 3;
  return (
    <g transform={`translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${inclina.toFixed(2)})`}>
      <path d="M-36 -2 L38 -2 L26 13 L-26 13 Z" fill={COR.rosa} />
      <rect x={-1.5} y={-70} width={3} height={68} rx={1.5} fill={COR.escuro} opacity={0.7} />
      <path d="M3 -68 C22 -46 34 -24 38 -8 L3 -8 Z" fill="#FFFFFF" />
      <path d="M3 -40 C14 -30 22 -20 26 -8 L3 -8 Z" fill={COR.amarelo} opacity={0.9} />
      <path d="M-3 -58 C-14 -40 -24 -22 -30 -8 L-3 -8 Z" fill="#FFFFFF" opacity={0.92} />
      <path d="M-30 16 Q-15 12 0 16 T30 16" stroke="#FFFFFF" strokeWidth={3} strokeLinecap="round" fill="none" opacity={0.6} />
    </g>
  );
};

/** Espuma na beira da água: vai e volta devagar. */
const Espuma: React.FC<{t: number}> = ({t}) => {
  const vai = 0.5 + 0.5 * Math.sin((t / 72) * Math.PI * 2 - 0.6);
  const vaiAtrasado = 0.5 + 0.5 * Math.sin((t / 72) * Math.PI * 2 - 1.5);
  const molhada = (x: number) => topoAreia(x) + 18 + 22 * vaiAtrasado + 3 * Math.sin(x / 50);
  const cimaEspuma = (x: number) => topoAreia(x) - 10 + 3 * Math.sin(x / 40 + t / 9);
  const baixoEspuma = (x: number) =>
    topoAreia(x) + 6 + 16 * vai + 6 * Math.sin(x / 34 + t / 10) + 3 * Math.sin(x / 13 - t / 6);
  // segunda linha de espuma, um pouco dentro do mar
  const linha2 = (x: number) => topoAreia(x) - 34 - 10 * vai + 4 * Math.sin(x / 45 - t / 8);
  return (
    <>
      <path d={faixa(topoAreia, molhada, -10, LARGURA_CENA + 10, 12)} fill="#EDC878" opacity={0.55} />
      <path d={faixa(cimaEspuma, baixoEspuma, -10, LARGURA_CENA + 10, 8)} fill="#FFFFFF" opacity={0.95} />
      <path
        d={`M${linha(linha2, -10, LARGURA_CENA + 10, 12).join(' L')}`}
        stroke="#FFFFFF"
        strokeWidth={5}
        strokeLinecap="round"
        fill="none"
        opacity={0.55}
        strokeDasharray="90 46"
        strokeDashoffset={-t * 1.2}
      />
    </>
  );
};

/** Nuvenzinha fofa. */
const Nuvem: React.FC<{x: number; y: number; s: number; op?: number}> = ({x, y, s, op = 0.9}) => (
  <g transform={`translate(${x} ${y}) scale(${s})`} opacity={op}>
    <path
      d="M-70 20 C-92 20 -96 -6 -74 -10 C-74 -34 -42 -42 -28 -24 C-20 -48 22 -50 30 -22 C48 -34 76 -22 70 0 C90 2 92 20 72 20 Z"
      fill="#FFFFFF"
    />
  </g>
);

export const Cenario: React.FC = () => {
  const t = useQuadro();
  return (
    <svg
      width={LARGURA_CENA}
      height={1920}
      viewBox={`0 0 ${LARGURA_CENA} 1920`}
      style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}
    >
      <Ceu />
      <Sol t={t} />
      <Nuvem x={560 + t * 0.25} y={778} s={0.75} op={0.85} />
      <Nuvem x={990 - t * 0.18} y={700} s={0.55} op={0.8} />
      <Morros />
      <Bondinho t={t} />
      <Mar t={t} />
      <Veleiro t={t} />
      <Areia />
      <Espuma t={t} />
      <Calcadao />
    </svg>
  );
};
