import React from 'react';
import {interpolate} from 'remotion';
import {useQuadro} from '../../components/Cena';
import {COR} from '../../theme';

// Bola de praia em gomos coloridos, girando devagar em volta do próprio eixo.
// Os gomos são calculados em 3D (meridianos de uma esfera com o polo inclinado
// para a câmera) e projetados; a luz e a sombra ficam fixas por cima.

type V3 = [number, number, number];
const norm = (v: V3): V3 => {
  const n = Math.hypot(v[0], v[1], v[2]);
  return [v[0] / n, v[1] / n, v[2] / n];
};
const cross = (a: V3, b: V3): V3 => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];

const POLO = norm([-0.36, -0.55, 0.75]);
const U = norm(cross(POLO, [0, 0, 1]));
const V = cross(POLO, U);

const CORES = [COR.rosa, COR.branco, COR.azul, COR.amarelo, COR.branco, COR.verde];

const pontoMeridiano = (phi: number, s: number): V3 => {
  const w: V3 = [
    Math.cos(phi) * U[0] + Math.sin(phi) * V[0],
    Math.cos(phi) * U[1] + Math.sin(phi) * V[1],
    Math.cos(phi) * U[2] + Math.sin(phi) * V[2],
  ];
  return [
    Math.cos(s) * POLO[0] + Math.sin(s) * w[0],
    Math.cos(s) * POLO[1] + Math.sin(s) * w[1],
    Math.cos(s) * POLO[2] + Math.sin(s) * w[2],
  ];
};

/** Pontos visíveis do meridiano (do polo até a borda da esfera). */
const meridianoVisivel = (phi: number, R: number) => {
  const wz = Math.cos(phi) * U[2] + Math.sin(phi) * V[2];
  const sBorda = Math.atan2(POLO[2], -wz);
  const n = 12;
  const pts: Array<[number, number]> = [];
  for (let i = 0; i <= n; i++) {
    const p = pontoMeridiano(phi, (sBorda * i) / n);
    pts.push([p[0] * R, p[1] * R]);
  }
  return pts;
};

export const BolaDePraia: React.FC<{x: number; y: number; raio: number; pulo?: (t: number) => number}> = ({
  x,
  y,
  raio: R,
  pulo,
}) => {
  const t = useQuadro();
  const giro = (t * 1.5 * Math.PI) / 180;
  const altura = pulo ? pulo(t) : 0;
  const n = CORES.length;
  const meridianos = Array.from({length: n}).map((_, i) => meridianoVisivel(giro + (i * Math.PI * 2) / n, R));

  const gomos = meridianos.map((m, i) => {
    const prox = meridianos[(i + 1) % n];
    const a = m[m.length - 1];
    const b = prox[prox.length - 1];
    let delta = Math.atan2(b[1], b[0]) - Math.atan2(a[1], a[0]);
    while (delta > Math.PI) delta -= Math.PI * 2;
    while (delta <= -Math.PI) delta += Math.PI * 2;
    const ida = m.map((p) => `${p[0].toFixed(2)},${p[1].toFixed(2)}`).join(' L');
    const volta = [...prox]
      .reverse()
      .map((p) => `${p[0].toFixed(2)},${p[1].toFixed(2)}`)
      .join(' L');
    return `M${ida} A${R} ${R} 0 0 ${delta > 0 ? 1 : 0} ${b[0].toFixed(2)},${b[1].toFixed(2)} L${volta} Z`;
  });

  // tampinha branca no polo
  const capa = 0.27;
  const tampa = Array.from({length: 24})
    .map((_, i) => {
      const a = (i / 24) * Math.PI * 2;
      const px = Math.cos(capa) * POLO[0] + Math.sin(capa) * (Math.cos(a) * U[0] + Math.sin(a) * V[0]);
      const py = Math.cos(capa) * POLO[1] + Math.sin(capa) * (Math.cos(a) * U[1] + Math.sin(a) * V[1]);
      return `${(px * R).toFixed(2)},${(py * R).toFixed(2)}`;
    })
    .join(' L');

  const sombraEsc = interpolate(altura, [0, 60], [1, 0.7], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const tam = R * 2 + 40;
  return (
    <svg
      width={tam}
      height={tam + 40}
      viewBox={`${-tam / 2} ${-tam / 2} ${tam} ${tam + 40}`}
      style={{position: 'absolute', left: x - tam / 2, top: y - R - tam / 2, overflow: 'visible'}}
    >
      <defs>
        <radialGradient id="c1-bola-luz" cx="0.34" cy="0.3" r="0.7">
          <stop offset="0" stopColor="#FFFFFF" stopOpacity="0.55" />
          <stop offset="0.35" stopColor="#FFFFFF" stopOpacity="0" />
          <stop offset="0.7" stopColor={COR.escuro} stopOpacity="0" />
          <stop offset="1" stopColor={COR.escuro} stopOpacity="0.28" />
        </radialGradient>
        <clipPath id="c1-bola-clip">
          <circle cx={0} cy={0} r={R} />
        </clipPath>
      </defs>
      <ellipse cx={0} cy={R + 2} rx={R * 0.82 * sombraEsc} ry={R * 0.16 * sombraEsc} fill={COR.escuro} opacity={0.16 * sombraEsc} />
      <g transform={`translate(0 ${-altura})`}>
        <g clipPath="url(#c1-bola-clip)">
          <circle cx={0} cy={0} r={R} fill={COR.branco} />
          {gomos.map((d, i) => (
            <path key={i} d={d} fill={CORES[i]} stroke={CORES[i]} strokeWidth={0.8} />
          ))}
          <path d={`M${tampa} Z`} fill={COR.branco} />
        </g>
        <circle cx={0} cy={0} r={R} fill="url(#c1-bola-luz)" />
        <circle cx={0} cy={0} r={R - 1} fill="none" stroke={COR.escuro} strokeOpacity={0.08} strokeWidth={2} />
      </g>
    </svg>
  );
};
