import React from 'react';
import {interpolate} from 'remotion';
import {COR} from '../theme';
import {useQuadro, useQuadroGlobal} from './Cena';

// Formas geométricas flutuando em loop lento no fundo:
// círculo rosa, quadrado amarelo e bolinha verde.
// O movimento usa o quadro GLOBAL, então as formas com o mesmo layout
// continuam no mesmo lugar através das transições.

export type Forma = {
  tipo: 'circulo' | 'quadrado' | 'bolinha' | 'anel';
  cor: string;
  x: number; // centro, px
  y: number; // centro, px
  tamanho: number; // diâmetro / lado, px
  amplitude?: number; // px
  periodo?: number; // quadros por volta
  fase?: number; // 0..1
  giro?: number; // graus por quadro (quadrado)
  opacidade?: number;
};

// Layout padrão: só nas bordas, longe do miolo onde fica o texto.
export const FORMAS_PADRAO: Forma[] = [
  {tipo: 'circulo', cor: COR.rosa, x: 930, y: 250, tamanho: 170, amplitude: 26, periodo: 210, fase: 0.1},
  {tipo: 'quadrado', cor: COR.amarelo, x: 140, y: 1560, tamanho: 130, amplitude: 22, periodo: 240, fase: 0.4, giro: 0.35},
  {tipo: 'bolinha', cor: COR.verde, x: 120, y: 420, tamanho: 46, amplitude: 18, periodo: 150, fase: 0.7},
  {tipo: 'bolinha', cor: COR.rosa, x: 960, y: 1650, tamanho: 40, amplitude: 16, periodo: 180, fase: 0.25},
  {tipo: 'quadrado', cor: COR.amarelo, x: 990, y: 820, tamanho: 52, amplitude: 14, periodo: 200, fase: 0.55, giro: -0.5},
  {tipo: 'bolinha', cor: COR.verde, x: 70, y: 1080, tamanho: 26, amplitude: 12, periodo: 160, fase: 0.9},
];

export const FormasFlutuantes: React.FC<{
  formas?: Forma[];
  opacidade?: number;
  /** Faz as formas surgirem com um pop no começo da cena (quadros locais). */
  surgirEm?: number;
}> = ({formas = FORMAS_PADRAO, opacidade = 1, surgirEm}) => {
  const g = useQuadroGlobal();
  const local = useQuadro();
  return (
    <div style={{position: 'absolute', inset: 0, pointerEvents: 'none'}}>
      {formas.map((fm, i) => {
        const per = fm.periodo ?? 180;
        const amp = fm.amplitude ?? 18;
        // Ângulo contínuo (sem módulo): seno/cosseno já são periódicos, e assim
        // o cos(ang * 0.8) não salta quando o ângulo dá a volta.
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
