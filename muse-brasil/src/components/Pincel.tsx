import React from 'react';
import {Easing, interpolate} from 'remotion';
import {useQuadro} from './Cena';

/**
 * Destaque de pincel por trás de uma palavra: passa da esquerda para a direita.
 * Use dentro de um elemento com position: relative (o PalavraPorPalavra já faz isso)
 * e coloque o texto DEPOIS dele, com position: relative, para ficar por cima.
 */
export const Pincel: React.FC<{
  cor: string;
  inicio: number; // quadro local em que a passada começa
  duracao?: number;
  opacidade?: number;
  /** Quanto o pincel sobra para os lados, em em. */
  sobra?: number;
  /** Faixa vertical ocupada (0 = topo da linha, 1 = base). */
  topo?: number;
  base?: number;
  inclinacao?: number; // graus
}> = ({cor, inicio, duracao = 10, opacidade = 1, sobra = 0.14, topo = 0.18, base = 0.02, inclinacao = -2}) => {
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
        opacity: opacidade,
      }}
    >
      {/* Corpo da pincelada, com bordas irregulares e fiapos nas pontas. */}
      <path
        d="M6,14 C24,7 52,9 84,7 C118,5 152,4 186,8 C192,9 197,12 196,18 C199,28 197,40 195,48 C190,54 176,53 160,54 C128,56 96,53 64,56 C42,58 22,58 8,54 C2,48 3,38 2,30 C1,24 2,17 6,14 Z"
        fill={cor}
      />
      <path d="M186,9 C194,6 199,9 200,14 L196,15 Z" fill={cor} opacity={0.8} />
      <path d="M0,40 C-3,46 1,53 7,55 L8,50 Z" fill={cor} opacity={0.8} />
      <path d="M30,57 C60,60 100,58 140,59 L140,56 C100,55 60,57 30,55 Z" fill={cor} opacity={0.55} />
    </svg>
  );
};
