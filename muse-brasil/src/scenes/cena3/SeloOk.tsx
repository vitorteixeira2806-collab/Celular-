import React from 'react';
import {Easing, interpolate, spring, useVideoConfig} from 'remotion';
import {useQuadro} from '../../components/Cena';
import {CheckAnimado} from '../../components/Elementos';
import {TEXTOS} from '../../textos';
import {COR, FONTE, PESO_TITULO} from '../../theme';

// Selo verde "✓ com o seu OK": o ✓ é o CheckAnimado (SVG), o texto é
// TEXTOS.cena3.seloTexto. Entra com pop + pulinho, o check se desenha,
// um brilho atravessa uma vez e depois ele flutua de leve.

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

export const SeloOk: React.FC<{inicio: number; tamanho?: number}> = ({inicio, tamanho = 46}) => {
  const frame = useQuadro();
  const {fps} = useVideoConfig();
  const f = frame - inicio;
  if (f < 0) return null;
  const s = spring({frame: f, fps, config: {damping: 9, stiffness: 190, mass: 0.7}});
  const escala = interpolate(s, [0, 1], [0.3, 1]);
  const rot = interpolate(s, [0, 1], [10, -5]);
  const op = interpolate(f, [0, 3], [0, 1], clamp);
  const vida = interpolate(f, [14, 26], [0, 1], clamp);
  const flutua = Math.sin((frame - inicio - 14) / 13) * 4 * vida;
  const balanco = Math.sin((frame - inicio - 14) / 19) * 1.2 * vida;
  const brilhoP = interpolate(f, [12, 28], [-0.3, 1.3], {...clamp, easing: Easing.inOut(Easing.quad)});
  const check = tamanho * 1.3;

  return (
    <div
      style={{
        opacity: op,
        transform: `translateY(${flutua}px) rotate(${rot + balanco}deg) scale(${escala})`,
        transformOrigin: '40% 60%',
      }}
    >
      <div
        style={{
          position: 'relative',
          display: 'inline-flex',
          alignItems: 'center',
          gap: '0.36em',
          padding: `0.26em 0.86em 0.26em 0.26em`,
          borderRadius: 999,
          background: COR.verde,
          color: COR.tinta,
          fontFamily: FONTE,
          fontWeight: PESO_TITULO,
          fontSize: tamanho,
          lineHeight: 1,
          letterSpacing: '-0.015em',
          whiteSpace: 'nowrap',
          boxShadow: '0 20px 40px rgba(0,150,105,0.30), 0 6px 14px rgba(11,11,26,0.12)',
          overflow: 'hidden',
        }}
      >
        <CheckAnimado inicio={inicio} tamanho={check} corFundo={COR.tinta} corCheck={COR.verde} onda={false} />
        <span>{TEXTOS.cena3.seloTexto}</span>
        {brilhoP > -0.3 && brilhoP < 1.3 ? (
          <div
            style={{
              position: 'absolute',
              top: 0,
              bottom: 0,
              width: '26%',
              left: `${brilhoP * 100}%`,
              transform: 'translateX(-50%) skewX(-20deg)',
              background: 'linear-gradient(90deg, rgba(255,255,255,0) 0%, rgba(255,255,255,0.5) 50%, rgba(255,255,255,0) 100%)',
              pointerEvents: 'none',
            }}
          />
        ) : null}
      </div>
    </div>
  );
};
