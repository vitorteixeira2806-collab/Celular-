import React from 'react';
import {Easing, interpolate, spring, useVideoConfig} from 'remotion';
import {useQuadro} from '../../components/Cena';
import {Pilula} from '../../components/Elementos';
import {COR} from '../../theme';

// Pílula azul "Novo agente de IA da Meta": entra com pop (spring com leve
// overshoot), ganha um brilho que atravessa uma vez e depois flutua de leve.

/** Brilhinho de 4 pontas (ícone, sem texto). */
const Brilho: React.FC<{tamanho: number; giro: number}> = ({tamanho, giro}) => (
  <svg width={tamanho} height={tamanho} viewBox="-12 -12 24 24" style={{flexShrink: 0, transform: `rotate(${giro}deg)`}}>
    <path d="M0 -11 C1.2 -3.5 3.5 -1.2 11 0 C3.5 1.2 1.2 3.5 0 11 C-1.2 3.5 -3.5 1.2 -11 0 C-3.5 -1.2 -1.2 -3.5 0 -11 Z" fill={COR.amarelo} />
  </svg>
);

export const PilulaMeta: React.FC<{texto: string; inicio: number; tamanho?: number}> = ({texto, inicio, tamanho = 46}) => {
  const t = useQuadro();
  const {fps} = useVideoConfig();
  const f = t - inicio;
  if (f < 0) return null;
  const s = spring({frame: f, fps, config: {damping: 10, stiffness: 170, mass: 0.7}});
  const escala = interpolate(s, [0, 1], [0.35, 1]);
  const rot = interpolate(s, [0, 1], [-9, -1.5]);
  const op = interpolate(f, [0, 3], [0, 1], {extrapolateRight: 'clamp'});
  const flutua = Math.sin(((t - inicio) / 30) * Math.PI * 2) * 4 * interpolate(f, [8, 20], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const brilhoP = interpolate(f, [9, 24], [-0.3, 1.3], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.inOut(Easing.quad),
  });
  const giroIcone = interpolate(s, [0, 1], [-120, 0]) + Math.sin(t / 10) * 8;

  return (
    <div
      style={{
        position: 'relative',
        display: 'inline-block',
        opacity: op,
        transform: `translateY(${flutua}px) rotate(${rot}deg) scale(${escala})`,
        transformOrigin: '50% 60%',
      }}
    >
      <Pilula
        fundo={COR.azul}
        cor={COR.branco}
        tamanho={tamanho}
        icone={<Brilho tamanho={tamanho * 0.9} giro={giroIcone} />}
        style={{boxShadow: '0 16px 34px rgba(0,100,224,0.30), 0 4px 10px rgba(11,11,26,0.10)'}}
      >
        {texto}
      </Pilula>
      {/* brilho que atravessa a pílula uma vez */}
      {brilhoP > -0.3 && brilhoP < 1.3 ? (
        <div style={{position: 'absolute', inset: 0, borderRadius: 999, overflow: 'hidden', pointerEvents: 'none'}}>
          <div
            style={{
              position: 'absolute',
              top: 0,
              bottom: 0,
              width: '28%',
              left: `${brilhoP * 100}%`,
              transform: 'translateX(-50%) skewX(-20deg)',
              background: 'linear-gradient(90deg, rgba(255,255,255,0) 0%, rgba(255,255,255,0.45) 50%, rgba(255,255,255,0) 100%)',
            }}
          />
        </div>
      ) : null}
    </div>
  );
};
