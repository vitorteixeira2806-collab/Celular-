import React from 'react';
import {useQuadro} from '../../components/Cena';
import {COR} from '../../theme';

// Bandeira do Brasil simplificada (verde, losango amarelo, círculo azul com a
// faixa branca; sem lema e sem estrelas) num mastrinho fincado na areia.
// Ela tremula como onda: cada ponto do desenho desce/sobe conforme uma senoide
// que viaja do mastro para a ponta (é o mesmo que fatiar em tiras verticais,
// só que com "fatias" infinitamente finas: sem emendas visíveis), com
// sombreado suave onde o pano inclina.

type P = [number, number];

/** Subdivide os lados de um polígono (passo em px) para ele poder ondular. */
const subdividir = (pts: P[], passo = 7): P[] => {
  const out: P[] = [];
  const n = pts.length;
  for (let i = 0; i < n; i++) {
    const a = pts[i];
    const b = pts[(i + 1) % n];
    const partes = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / passo));
    for (let k = 0; k < partes; k++) {
      const s = k / partes;
      out.push([a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s]);
    }
  }
  return out;
};

export const Bandeira: React.FC<{
  /** Pé do mastro na areia (px). */
  x: number;
  y: number;
  alturaMastro?: number;
  largura?: number;
}> = ({x, y, alturaMastro = 360, largura: W = 236}) => {
  const t = useQuadro();
  const H = Math.round(W * 0.7);
  const topoMastro = y - alturaMastro;
  const fy = topoMastro + 16; // topo da bandeira
  const fx = x + 6; // borda presa ao mastro

  const k = (Math.PI * 2) / 175; // comprimento de onda ~175 px
  const w = (Math.PI * 2) / 26; // uma onda a cada 26 quadros
  const desloc = (px: number) => {
    const a = Math.max(0, px) / W;
    return (3 + 16 * a) * a ** 0.6 * Math.sin(k * px - w * t) + 7 * a * a;
  };
  const caminho = (pts: P[]) =>
    `M${pts.map(([px, py]) => `${px.toFixed(1)},${(py + desloc(px)).toFixed(1)}`).join(' L')} Z`;

  const cx = W / 2;
  const cy = H / 2;
  const rc = H * 0.245;

  const pano = subdividir([
    [0, 0],
    [W, 0],
    [W, H],
    [0, H],
  ]);
  const losango = subdividir([
    [W * 0.085, cy],
    [cx, H * 0.11],
    [W * 0.915, cy],
    [cx, H * 0.89],
  ]);
  const globo: P[] = Array.from({length: 56}).map((_, i) => {
    const a = (i / 56) * Math.PI * 2;
    return [cx + Math.cos(a) * rc, cy + Math.sin(a) * rc];
  });
  // faixa branca: curva que sobe da esquerda para a direita, cortada pelo globo
  const esp = rc * 0.22;
  const p0: P = [cx - rc * 1.15, cy + rc * 0.18];
  const p1: P = [cx - rc * 0.05, cy - rc * 0.5];
  const p2: P = [cx + rc * 1.15, cy - rc * 0.02];
  const centro: P[] = Array.from({length: 25}).map((_, i) => {
    const s = i / 24;
    return [
      (1 - s) ** 2 * p0[0] + 2 * (1 - s) * s * p1[0] + s * s * p2[0],
      (1 - s) ** 2 * p0[1] + 2 * (1 - s) * s * p1[1] + s * s * p2[1],
    ];
  });
  const faixa: P[] = [
    ...centro.map(([px, py]): P => [px, py - esp / 2]),
    ...[...centro].reverse().map(([px, py]): P => [px, py + esp / 2]),
  ];

  // Sombreado: inclinação do pano amostrada ao longo da largura, virando dois
  // gradientes horizontais (escuro onde o pano "desce", claro onde "sobe").
  const AMOSTRAS = 30;
  const paradas = Array.from({length: AMOSTRAS + 1}).map((_, i) => {
    const px = (i * W) / AMOSTRAS;
    const e = 1.5;
    const incl = (desloc(px + e) - desloc(px)) / e;
    return {o: i / AMOSTRAS, s: Math.max(-0.26, Math.min(0.26, incl * 1.6))};
  });

  return (
    <svg
      width={W + 60}
      height={alturaMastro + 40}
      viewBox={`${-30} ${-20} ${W + 60} ${alturaMastro + 40}`}
      style={{position: 'absolute', left: fx - 30, top: topoMastro - 20, overflow: 'visible'}}
    >
      <defs>
        <linearGradient id="c1-bandeira-escuro" gradientUnits="userSpaceOnUse" x1={0} y1={0} x2={W} y2={0}>
          {paradas.map((p, i) => (
            <stop key={i} offset={p.o} stopColor={COR.escuro} stopOpacity={Math.max(0, p.s)} />
          ))}
        </linearGradient>
        <linearGradient id="c1-bandeira-claro" gradientUnits="userSpaceOnUse" x1={0} y1={0} x2={W} y2={0}>
          {paradas.map((p, i) => (
            <stop key={i} offset={p.o} stopColor="#FFFFFF" stopOpacity={Math.max(0, -p.s) * 0.85} />
          ))}
        </linearGradient>
      </defs>

      {/* mastro (coordenadas relativas ao topo do mastro; a bandeira começa em fx) */}
      <g transform={`translate(${x - fx} 0)`}>
        <rect x={-6} y={4} width={12} height={alturaMastro - 4} rx={6} fill="#ECECF1" />
        <rect x={1} y={4} width={5} height={alturaMastro - 4} rx={2.5} fill="#C9C9D4" />
        <circle cx={0} cy={4} r={11} fill={COR.amarelo} />
        <circle cx={-3} cy={1} r={4} fill="#FFFFFF" opacity={0.7} />
        {/* montinho de areia no pé do mastro */}
        <ellipse cx={0} cy={alturaMastro} rx={34} ry={9} fill="#EBC676" />
      </g>

      {/* pano ondulando */}
      <g transform={`translate(0 ${fy - topoMastro})`}>
        <clipPath id="c1-bandeira-globo">
          <path d={caminho(globo)} />
        </clipPath>
        <path d={caminho(pano)} fill={COR.verde} />
        <path d={caminho(losango)} fill={COR.amarelo} />
        <path d={caminho(globo)} fill={COR.azul} />
        <path d={caminho(faixa)} fill={COR.branco} clipPath="url(#c1-bandeira-globo)" />
        <path d={caminho(pano)} fill="url(#c1-bandeira-escuro)" />
        <path d={caminho(pano)} fill="url(#c1-bandeira-claro)" />
      </g>
    </svg>
  );
};
