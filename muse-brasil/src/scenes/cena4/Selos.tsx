import React from 'react';
import {interpolate, spring, useVideoConfig} from 'remotion';
import {useQuadro} from '../../components/Cena';
import {Bilhete, PinoGrande} from './Icones';

// Selos decorativos (sem texto) em PRIMEIRO plano, fora do celular.
// Andam mais que o celular no parallax e flutuam com mais amplitude.

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

type Props = {
  x: number; // centro
  y: number;
  inicio: number;
  /** Deslocamento do parallax (px), já calculado pela cena. */
  dx: number;
  dy: number;
  rot: number;
  periodo: number;
  fase: number;
  children: React.ReactNode;
  /** Sombra projetada embaixo (pino). */
  sombraChao?: boolean;
  /** Ponto de onde a escala do pop cresce (padrão: centro). */
  origemEscala?: string;
};

const Selo: React.FC<Props> = ({x, y, inicio, dx, dy, rot, periodo, fase, children, sombraChao, origemEscala = '50% 50%'}) => {
  const frame = useQuadro();
  const {fps} = useVideoConfig();
  const f = frame - inicio;
  if (f < 0) return null;
  const s = spring({frame: f, fps, config: {damping: 9, stiffness: 170, mass: 0.7}});
  const op = interpolate(f, [0, 3], [0, 1], clamp);
  const ang = (frame / periodo + fase) * Math.PI * 2; // contínuo: sin(ang * 0.5) não salta na volta
  const boia = Math.sin(ang) * 14;
  const balanco = Math.sin(ang * 0.5 + 1) * 4;
  return (
    <div
      style={{
        position: 'absolute',
        left: x + dx,
        top: y + dy,
        width: 0,
        height: 0,
        opacity: op,
      }}
    >
      {sombraChao ? (
        <div
          style={{
            position: 'absolute',
            left: -40,
            top: 64,
            width: 80,
            height: 18,
            borderRadius: '50%',
            background: 'rgba(11,11,26,0.16)',
            transform: `scale(${(0.85 - boia / 100) * s})`,
          }}
        />
      ) : null}
      <div
        style={{
          position: 'absolute',
          left: 0,
          top: 0,
          transform: `translate(-50%, -50%) translateY(${boia}px) rotate(${rot + balanco + (1 - s) * -25}deg)`,
          filter: 'drop-shadow(0 14px 18px rgba(11,11,26,0.20))',
        }}
      >
        <div style={{transform: `scale(${s})`, transformOrigin: origemEscala}}>{children}</div>
      </div>
    </div>
  );
};

// O bilhete cresce a partir da ponta direita (lado do celular): o overshoot
// do pop vai para longe do celular em vez de encostar no bisel.
export const SeloBilhete: React.FC<Omit<Props, 'children' | 'periodo' | 'fase' | 'origemEscala'>> = (p) => (
  <Selo {...p} periodo={64} fase={0.1} origemEscala="88% 50%">
    <Bilhete largura={196} />
  </Selo>
);

export const SeloPino: React.FC<Omit<Props, 'children' | 'periodo' | 'fase' | 'origemEscala'>> = (p) => (
  <Selo {...p} periodo={56} fase={0.55} sombraChao>
    <PinoGrande largura={92} />
  </Selo>
);
