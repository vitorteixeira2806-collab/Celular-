import React from 'react';
import {Easing, interpolate, random, spring, useVideoConfig} from 'remotion';
import {useQuadro} from '../../components/Cena';
import {COR} from '../../theme';

// Mascote ORIGINAL da cena 1: uma bolinha azul brilhante (azul Muse) com olhões
// que piscam, bochechas rosa, sorrisão, bracinhos (um dando tchau) e uma
// anteninha com bolinha verde. Entra pulando de baixo com squash & stretch,
// pousa na areia e depois fica dançando no ritmo (balança a cada batida).

/** Quadro local em que o mascote pousa na areia (em cima da batida 1). */
export const POUSO = 15;

const AZUL_BRACO = '#1673EA';
const AZUL_CONTORNO = '#0046A8';
const AZUL_PE = '#003E96';
const ESCURO = COR.escuro;

// Trajetória do salto: parábola que sai de Y0 (cabeça e olhos já aparecendo na
// borda de baixo no quadro 0, gancho imediato), sobe até o pico (PICO, acima do
// ponto de pouso) e cai no chão (0) em POUSO.
const Y0 = 330;
const PICO = -170;
const razao = Math.sqrt((Y0 - PICO) / -PICO);
const T_PICO = (razao * POUSO) / (1 + razao);
const ACEL = (Y0 - PICO) / (T_PICO * T_PICO);

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

/** Bracinho: cápsula com mãozinha, pendurado no ombro (rotação 0 = para baixo). */
const Braco: React.FC<{x: number; y: number; angulo: number}> = ({x, y, angulo}) => (
  <g transform={`translate(${x} ${y}) rotate(${angulo})`}>
    <rect x={-16} y={-12} width={32} height={100} rx={16} fill={AZUL_BRACO} />
    <circle cx={0} cy={92} r={25} fill={AZUL_BRACO} />
    <circle cx={-7} cy={84} r={8} fill="#FFFFFF" opacity={0.32} />
  </g>
);

const Olho: React.FC<{cx: number; cy: number; piscar: number; olharX: number; olharY: number}> = ({
  cx,
  cy,
  piscar,
  olharX,
  olharY,
}) => (
  <g transform={`translate(${cx} ${cy}) scale(1 ${piscar})`}>
    <ellipse cx={0} cy={0} rx={37} ry={45} fill="#FFFFFF" />
    <circle cx={olharX} cy={olharY} r={25} fill={ESCURO} />
    <circle cx={olharX - 9} cy={olharY - 10} r={9} fill="#FFFFFF" />
    <circle cx={olharX + 8} cy={olharY + 9} r={4} fill="#FFFFFF" />
  </g>
);

export const Mascote: React.FC<{
  /** Posição dos pés na cena (px). */
  x: number;
  y: number;
  /** Altura aproximada final (px), da sola até a bolinha da antena. */
  altura?: number;
}> = ({x, y, altura = 360}) => {
  const t = useQuadro();
  const {fps} = useVideoConfig();
  const k = altura / 400; // o desenho tem ~400 unidades de altura
  const u = t - POUSO; // quadros depois do pouso

  // ---------- Salto e pouso ----------
  let dy = 0;
  let sx = 1;
  let sy = 1;
  let rot = 0;
  let dx = 0;
  if (u < 0) {
    const tt = Math.max(0, t);
    dy = ACEL * (tt - T_PICO) ** 2 + PICO;
    const vel = 2 * ACEL * (tt - T_PICO);
    const estica = Math.min(0.16, Math.abs(vel) / 650);
    sy = 1 + estica;
    sx = 1 - estica * 0.6;
    dx = interpolate(tt, [0, POUSO], [120, 0], {...clamp, easing: Easing.out(Easing.quad)});
    rot = interpolate(tt, [0, POUSO], [16, -3], clamp);
  } else {
    // squash & stretch amortecido (contínuo com o esticão do pouso)
    const A = 0.25;
    const fase0 = Math.asin(-0.1 / A);
    const d = A * Math.exp(-u / 8) * Math.sin(u * 0.62 + fase0);
    sy = 1 - d;
    sx = 1 + d * 0.75;
    dy = -Math.max(0, -d) * 110; // no esticão ele dá um pulinho
    rot = -3 * Math.exp(-u / 6) * Math.cos(u * 0.5);
  }

  // ---------- Dança no ritmo (depois do pouso) ----------
  const entraDanca = interpolate(u, [6, 22], [0, 1], {...clamp, easing: Easing.inOut(Easing.quad)});
  const balanco = 4.5 * Math.sin(((t - POUSO) / 30) * Math.PI * 2) * entraDanca; // ida e volta a cada 2 batidas
  const fb = ((((t - POUSO) % 15) + 15) % 15) / 15; // fase dentro da batida
  const quique = entraDanca * 0.028 * Math.exp(-fb * 6); // abaixadinha em cada batida
  sy *= 1 - quique;
  sx *= 1 + quique * 0.6;

  // ---------- Bracinhos ----------
  const sBraco = spring({frame: Math.max(0, u), fps, config: {damping: 9, stiffness: 150, mass: 0.6}});
  const bracoEsq = u < 0 ? 148 : interpolate(sBraco, [0, 1], [148, 26]) + balanco * 1.5;
  const amplTchau = interpolate(u, [0, 8], [0, 1], clamp);
  const bracoDir = -140 + 22 * Math.sin((Math.max(0, u) / 15) * Math.PI * 2) * amplTchau;

  // ---------- Antena (balança com atraso) ----------
  const chicote = u >= 0 ? 26 * Math.exp(-u / 7) * Math.sin(u * 0.7) : 0;
  const antena = -balanco * 1.8 + chicote + (u < 0 ? -8 : 0);

  // ---------- Olhos ----------
  const piscadas = [52, 96];
  let piscar = 1;
  for (const p of piscadas) {
    piscar = Math.min(piscar, interpolate(t, [p, p + 3, p + 6], [1, 0.08, 1], clamp));
  }
  // olha para o título quando "Brasil." aparece, depois volta para a câmera
  const olhaCima = interpolate(t, [36, 44, 70, 78], [0, 1, 1, 0], clamp);
  const olharX = interpolate(olhaCima, [0, 1], [3, -5]);
  const olharY = interpolate(olhaCima, [0, 1], [6, -13]);

  // ---------- Sombra e poeirinha ----------
  const altitude = Math.max(0, -dy);
  const sombraEsc = interpolate(altitude, [0, 260], [1, 0.45], clamp);
  const sombraOp = u < 0 ? interpolate(t, [4, POUSO], [0, 1], clamp) : 1;

  const larg = 520;
  const alt = 470;
  return (
    <svg
      width={larg * k}
      height={alt * k}
      viewBox={`${-larg / 2} ${-430} ${larg} ${alt}`}
      style={{position: 'absolute', left: x - (larg / 2) * k, top: y - 430 * k, overflow: 'visible'}}
    >
      <defs>
        <radialGradient id="c1-mascote-corpo" cx="0.36" cy="0.28" r="0.78">
          <stop offset="0" stopColor="#62AAFF" />
          <stop offset="0.5" stopColor={COR.azul} />
          <stop offset="1" stopColor="#0044A6" />
        </radialGradient>
        <clipPath id="c1-mascote-boca">
          <path d="M-48 -134 Q0 -124 48 -134 Q44 -82 0 -78 Q-44 -82 -48 -134 Z" />
        </clipPath>
      </defs>

      {/* sombra no chão */}
      <ellipse
        cx={0}
        cy={4}
        rx={128 * sombraEsc}
        ry={20 * sombraEsc}
        fill={ESCURO}
        opacity={0.17 * sombraOp * (0.4 + 0.6 * sombraEsc)}
      />

      {/* poeirinha de areia no pouso */}
      {u >= 0 && u < 18
        ? Array.from({length: 12}).map((_, i) => {
            const r = (s: string) => random(`c1-poeira-${i}-${s}`);
            const lado = i % 2 === 0 ? -1 : 1;
            const p = u / 18;
            const e = 1 - (1 - p) ** 2;
            const px = lado * (60 + r('x') * 50 + e * (60 + r('d') * 90));
            const py = -e * (20 + r('h') * 50) + p * p * 30;
            return (
              <circle
                key={i}
                cx={px}
                cy={py}
                r={(5 + r('r') * 7) * (1 - p * 0.5)}
                fill={i % 3 === 0 ? '#FFFFFF' : '#EFC56E'}
                opacity={1 - p}
              />
            );
          })
        : null}

      <g transform={`translate(${dx} ${dy}) rotate(${rot + balanco}) scale(${sx} ${sy})`}>
        {/* pezinhos */}
        <ellipse cx={-58} cy={-16} rx={46} ry={21} fill={AZUL_PE} />
        <ellipse cx={58} cy={-16} rx={46} ry={21} fill={AZUL_PE} />

        {/* bracinhos (atrás do corpo, saindo dos lados) */}
        <Braco x={-136} y={-156} angulo={bracoEsq} />
        <Braco x={136} y={-156} angulo={bracoDir} />

        {/* antena */}
        <g transform={`rotate(${antena} 0 -298)`}>
          <path d="M0 -296 C-6 -330 12 -352 8 -376" stroke={AZUL_CONTORNO} strokeWidth={10} strokeLinecap="round" fill="none" />
          <circle cx={8} cy={-384} r={21} fill={COR.verde} />
          <circle cx={1} cy={-391} r={7} fill="#FFFFFF" opacity={0.75} />
        </g>

        {/* corpo */}
        <ellipse cx={0} cy={-158} rx={152} ry={148} fill="url(#c1-mascote-corpo)" />
        {/* luz de borda embaixo */}
        <path d="M-118 -70 Q0 20 118 -70" stroke="#7CB9FF" strokeWidth={7} strokeLinecap="round" fill="none" opacity={0.35} />
        {/* brilho */}
        <ellipse cx={-72} cy={-252} rx={48} ry={24} fill="#FFFFFF" opacity={0.5} transform="rotate(-32 -72 -252)" />
        <circle cx={-26} cy={-284} r={9} fill="#FFFFFF" opacity={0.55} />

        {/* olhos */}
        <Olho cx={-54} cy={-186} piscar={piscar} olharX={olharX} olharY={olharY} />
        <Olho cx={54} cy={-186} piscar={piscar} olharX={olharX} olharY={olharY} />

        {/* bochechas */}
        <ellipse cx={-102} cy={-128} rx={25} ry={15} fill={COR.rosa} opacity={0.8} />
        <ellipse cx={102} cy={-128} rx={25} ry={15} fill={COR.rosa} opacity={0.8} />

        {/* sorrisão com linguinha */}
        <path d="M-48 -134 Q0 -124 48 -134 Q44 -82 0 -78 Q-44 -82 -48 -134 Z" fill={ESCURO} />
        <g clipPath="url(#c1-mascote-boca)">
          <ellipse cx={0} cy={-84} rx={28} ry={17} fill={COR.rosa} />
        </g>
      </g>
    </svg>
  );
};
