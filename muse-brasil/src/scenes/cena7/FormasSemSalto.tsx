import React from 'react';
import {interpolate} from 'remotion';
import {useQuadro, useQuadroGlobal} from '../../components/Cena';
import type {Forma} from '../../components/FormasFlutuantes';

// Variante LOCAL de components/FormasFlutuantes (mesma API, mesmo visual).
// Motivo: o componente compartilhado faz `ang = (...) % (2π)` e depois usa
// `cos(ang * 0.8)`. Como 0,8·2π não é múltiplo de 2π, na volta do ângulo o dy
// salta até 0,83·amplitude num único quadro (as formas "tremem").
// Aqui o ângulo é contínuo (sem o módulo): seno e cosseno já são periódicos,
// então o movimento fica liso o tempo todo. O resto é idêntico ao original.

export const FormasSemSalto: React.FC<{
  formas: Forma[];
  opacidade?: number;
  /** Faz as formas surgirem com um pop no começo da cena (quadros locais). */
  surgirEm?: number;
}> = ({formas, opacidade = 1, surgirEm}) => {
  const g = useQuadroGlobal();
  const local = useQuadro();
  return (
    <div style={{position: 'absolute', inset: 0, pointerEvents: 'none'}}>
      {formas.map((fm, i) => {
        const per = fm.periodo ?? 180;
        const amp = fm.amplitude ?? 18;
        const ang = (g / per + (fm.fase ?? 0)) * Math.PI * 2;
        const dx = Math.sin(ang) * amp;
        const dy = Math.cos(ang * 0.8) * amp * 1.2;
        const rot = (fm.giro ?? 0) * g + (fm.tipo === 'quadrado' ? 12 : 0);
        const pop =
          surgirEm === undefined
            ? 1
            : interpolate(local, [surgirEm + i * 2, surgirEm + i * 2 + 10], [0, 1], {
                extrapolateLeft: 'clamp',
                extrapolateRight: 'clamp',
              });
        const s = fm.tamanho;
        const base: React.CSSProperties = {
          position: 'absolute',
          left: fm.x - s / 2,
          top: fm.y - s / 2,
          width: s,
          height: s,
          opacity: (fm.opacidade ?? 1) * opacidade,
          transform: `translate(${dx}px, ${dy}px) rotate(${rot}deg) scale(${pop})`,
        };
        if (fm.tipo === 'quadrado') {
          return <div key={i} style={{...base, background: fm.cor, borderRadius: s * 0.18}} />;
        }
        if (fm.tipo === 'anel') {
          return (
            <div
              key={i}
              style={{...base, borderRadius: '50%', border: `${Math.max(6, s * 0.14)}px solid ${fm.cor}`, boxSizing: 'border-box'}}
            />
          );
        }
        return <div key={i} style={{...base, background: fm.cor, borderRadius: '50%'}} />;
      })}
    </div>
  );
};
