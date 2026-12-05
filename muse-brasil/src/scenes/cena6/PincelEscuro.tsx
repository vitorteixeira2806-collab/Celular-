import React from 'react';
import {Easing, interpolate} from 'remotion';
import {useQuadro} from '../../components/Cena';

/**
 * Variante local do Pincel (components/Pincel.tsx) para fundo ESCURO.
 * O Pincel compartilhado tem fiapos semitransparentes (pontas a 0,8 e o risco
 * de baixo a 0,55) pensados para fundo claro: sobre o azul-escuro eles viram um
 * verde-oliva sujo, e o risco de baixo parece um sublinhado separado do corpo.
 * Aqui as pontas ficam opacas (fundem com o corpo, só dão o "fiapo" do pincel)
 * e o risco de baixo sai. Mesma API, mesmo movimento, mesma geometria do corpo.
 */
export const PincelEscuro: React.FC<{
  cor: string;
  inicio: number; // quadro local em que a passada começa
  duracao?: number;
  /** Quanto o pincel sobra para os lados, em em. */
  sobra?: number;
  /** Faixa vertical ocupada (0 = topo da linha, 1 = base). */
  topo?: number;
  base?: number;
  inclinacao?: number; // graus
}> = ({cor, inicio, duracao = 10, sobra = 0.14, topo = 0.18, base = 0.02, inclinacao = -2}) => {
  const frame = useQuadro();
  const p = interpolate(frame, [inicio, inicio + duracao], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });
  if (p <= 0) return null;
  return (
    <svg
      viewBox="0 0 200 60"
      preserveAspectRatio="none"
      style={{
        position: 'absolute',
        left: `-${sobra}em`,
        right: `-${sobra}em`,
        top: `${topo * 100}%`,
        bottom: `${base * 100}%`,
        width: `calc(100% + ${2 * sobra}em)`,
        height: `${(1 - topo - base) * 100}%`,
        overflow: 'visible',
        transform: `rotate(${inclinacao}deg)`,
        clipPath: `inset(-20% ${(1 - p) * 100}% -20% 0)`,
      }}
    >
      {/* Corpo da pincelada, com bordas irregulares. */}
      <path
        d="M6,14 C24,7 52,9 84,7 C118,5 152,4 186,8 C192,9 197,12 196,18 C199,28 197,40 195,48 C190,54 176,53 160,54 C128,56 96,53 64,56 C42,58 22,58 8,54 C2,48 3,38 2,30 C1,24 2,17 6,14 Z"
        fill={cor}
      />
      {/* Fiapos das pontas, opacos (sem mistura com o fundo escuro). */}
      <path d="M186,9 C194,6 199,9 200,14 L196,15 Z" fill={cor} />
      <path d="M0,40 C-3,46 1,53 7,55 L8,50 Z" fill={cor} />
    </svg>
  );
};
