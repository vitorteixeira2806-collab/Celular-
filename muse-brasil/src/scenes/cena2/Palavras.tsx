import React from 'react';
import {Easing, interpolate, spring, useVideoConfig} from 'remotion';
import {useQuadro} from '../../components/Cena';
import {separarPalavras} from '../../components/PalavraPorPalavra';
import {COR, FONTE, PESO_TITULO} from '../../theme';

// Variante local do PalavraPorPalavra (só para a cena 2), com dois recursos que o
// componente compartilhado não tem:
//  - entrada "zoom": cada palavra inteira desce de ~1,45x até o lugar com spring;
//  - risco: um traço de marcador que corta uma palavra (para "sumir" a frase).
// Continua sendo animação por PALAVRA inteira (nunca letra por letra).
// No modo "pop" a curva é a mesma do componente compartilhado.

export type Risco = {
  inicio: number; // quadro local em que o traço começa
  duracao?: number; // quadros até cobrir a palavra (padrão 6)
  cor: string;
  inclinacao?: number; // graus
};

type Props = {
  texto: string;
  /** Quadro de cada palavra (sem contar "\n"). */
  tempos: number[];
  tamanho: number;
  peso?: number;
  cor?: string;
  alturaLinha?: number;
  espacamentoLetras?: string;
  entrada?: 'pop' | 'zoom';
  /** Escala inicial do modo zoom. */
  zoomDe?: number;
  riscos?: Record<number, Risco>;
  style?: React.CSSProperties;
};

// Mola do modo zoom (quase crítica) e quanto ela é lida à frente, em quadros.
const ZOOM_MOLA = {damping: 24, stiffness: 380, mass: 0.6};
const ZOOM_AVANCO = 1.5;

export const Palavras: React.FC<Props> = ({
  texto,
  tempos,
  tamanho,
  peso = PESO_TITULO,
  cor = COR.tinta,
  alturaLinha = 1.08,
  espacamentoLetras = '-0.03em',
  entrada = 'pop',
  zoomDe = 1.6,
  riscos = {},
  style,
}) => {
  const frame = useQuadro();
  const {fps} = useVideoConfig();
  const tokens = separarPalavras(texto);
  const total = tokens.filter((t) => t !== '\n').length;

  let idx = -1;
  return (
    <div
      style={{
        display: 'flex',
        flexWrap: 'wrap',
        justifyContent: 'center',
        alignItems: 'baseline',
        columnGap: '0.26em',
        rowGap: `${(alturaLinha - 1) * tamanho}px`,
        fontFamily: FONTE,
        fontWeight: peso,
        fontSize: tamanho,
        lineHeight: alturaLinha,
        letterSpacing: espacamentoLetras,
        color: cor,
        ...style,
      }}
    >
      {tokens.map((tok, k) => {
        if (tok === '\n') {
          return <div key={`br${k}`} style={{flexBasis: '100%', height: 0}} />;
        }
        idx += 1;
        const i = idx;
        const quando = tempos[Math.min(i, tempos.length - 1)];
        const f = frame - quando;
        const visivel = f >= 0;

        let transform: string;
        let origem: string;
        let op: number;
        let filtro: string | undefined;
        if (entrada === 'zoom') {
          // Desce do zoom até o lugar numa batida seca: a mola é lida 1,5 quadro à
          // frente (já começa com velocidade) e quase não passa de 1 (~1 %), para a
          // palavra não invadir a vizinha na entrada nem "afundar" e abrir o vão depois.
          const s0 = spring({frame: ZOOM_AVANCO, fps, config: ZOOM_MOLA});
          const s = (spring({frame: Math.max(0, f) + ZOOM_AVANCO, fps, config: ZOOM_MOLA}) - s0) / (1 - s0);
          const esc = zoomDe + (1 - zoomDe) * s;
          transform = `scale(${esc})`;
          // Origem perto da ponta de fora de cada palavra: a da esquerda cresce para a
          // direita e a da direita para a esquerda (rumo ao centro da frase),
          // assim o zoom não vaza para fora da área segura.
          const ox = total <= 1 ? 50 : interpolate(i, [0, total - 1], [18, 82]);
          origem = `${ox}% 60%`;
          op = interpolate(f, [0, 4], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
          const b = interpolate(f, [0, 5], [6, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
          filtro = visivel && b > 0.2 ? `blur(${b.toFixed(2)}px)` : undefined;
        } else {
          const s = spring({frame: Math.max(0, f), fps, config: {damping: 10, stiffness: 190, mass: 0.6}});
          const escala = interpolate(s, [0, 1], [0.3, 1]);
          const y = interpolate(s, [0, 1], [0.45, 0]);
          const rot = interpolate(s, [0, 1], [-7, 0]);
          transform = `translateY(${y}em) scale(${escala}) rotate(${rot}deg)`;
          origem = '50% 85%';
          op = interpolate(f, [0, 3], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
        }

        const risco = riscos[i];
        const pRisco = risco
          ? interpolate(frame, [risco.inicio, risco.inicio + (risco.duracao ?? 6)], [0, 1], {
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
              easing: Easing.out(Easing.cubic),
            })
          : 0;

        return (
          <span
            key={k}
            style={{
              display: 'inline-block',
              position: 'relative',
              whiteSpace: 'pre',
              opacity: visivel ? op : 0,
              transform,
              transformOrigin: origem,
              filter: filtro,
            }}
          >
            <span style={{position: 'relative'}}>{tok}</span>
            {risco && pRisco > 0 ? (
              <span
                style={{
                  position: 'absolute',
                  left: '-0.1em',
                  right: '-0.1em',
                  top: '50%',
                  height: '0.12em',
                  marginTop: '-0.04em',
                  borderRadius: '0.06em',
                  background: risco.cor,
                  transform: `rotate(${risco.inclinacao ?? -4}deg) scaleX(${pRisco})`,
                  transformOrigin: '0% 50%',
                }}
              />
            ) : null}
          </span>
        );
      })}
    </div>
  );
};
