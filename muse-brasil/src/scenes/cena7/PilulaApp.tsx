import React from 'react';
import {interpolate, spring, useVideoConfig} from 'remotion';
import {useQuadro} from '../../components/Cena';
import {PalavraPorPalavra} from '../../components/PalavraPorPalavra';
import {COR, PESO_TITULO} from '../../theme';
import {ATRASO_ICONE} from './tempos';

// Pílula branca com selo colorido + ícone genérico à esquerda.
// Entra com spring de overshoot (bounce), girando de leve; depois respira
// e o selo do ícone flutua para cima e para baixo.

export type IconeComp = React.FC<{tamanho?: number; cor: string}>;

type Props = {
  texto: string;
  inicio: number; // quadro local do pop
  /** x da borda de ancoragem: esquerda da pílula ('esquerda') ou direita ('direita'). */
  x: number;
  ancora: 'esquerda' | 'direita';
  cy: number;
  rotacao: number; // graus (pose final)
  lado: 1 | -1; // de que lado ela "chega"
  corSelo: string;
  corIcone: string;
  Icone: IconeComp;
  fase: number; // 0..1, fase da flutuação
  tamanho?: number; // fonte do rótulo
};

export const PilulaApp: React.FC<Props> = ({
  texto,
  inicio,
  x,
  ancora,
  cy,
  rotacao,
  lado,
  corSelo,
  corIcone,
  Icone,
  fase,
  tamanho = 54,
}) => {
  const frame = useQuadro();
  const {fps} = useVideoConfig();
  const f = frame - inicio;

  // Corpo: bounce com overshoot (~18%, sem exagero para não embolar com a vizinha).
  const s = spring({frame: Math.max(0, f), fps, config: {damping: 10.5, stiffness: 165, mass: 0.7}});
  const escalaEntrada = interpolate(s, [0, 1], [0.45, 1]);
  // Só vem de baixo: no overshoot não sobe na pílula de cima.
  const dy = Math.max(0, 1 - s) * 70;
  const dx = (1 - s) * -lado * 90;
  const giroEntrada = (1 - s) * lado * 14;
  const op = interpolate(f, [0, 4], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});

  // Respiração sutil depois de assentar.
  const idle = interpolate(f, [12, 30], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const respira = 1 + 0.012 * Math.sin(((f - 12) / 72) * Math.PI * 2 + fase * Math.PI * 2) * idle;

  // Selo do ícone: pop próprio e flutuação.
  const fi = f - ATRASO_ICONE;
  const si = spring({frame: Math.max(0, fi), fps, config: {damping: 11, stiffness: 200, mass: 0.6}});
  const escalaSelo = fi < 0 ? 0 : si;
  const giroSelo = interpolate(si, [0, 1], [-35, 0]);
  const idleSelo = interpolate(fi, [8, 24], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const ang = (fi / 58) * Math.PI * 2 + fase * Math.PI * 2;
  const flutua = Math.sin(ang) * 7 * idleSelo;
  const balanca = Math.sin(ang + 1.1) * 5 * idleSelo;

  const alturaPilula = Math.round(tamanho * 2.25);
  const selo = Math.round(alturaPilula - 28);

  return (
    <div
      style={{
        position: 'absolute',
        left: x,
        top: cy,
        opacity: f < 0 ? 0 : op,
        // Ancorada pela borda (não pelo centro): as bordas de cada coluna do zigue-zague
        // alinham. Giro e escala continuam em torno do centro da pílula.
        transform: `translate(${ancora === 'esquerda' ? '0%' : '-100%'}, -50%) translate(${dx}px, ${dy}px) rotate(${rotacao + giroEntrada}deg) scale(${escalaEntrada * respira})`,
      }}
    >
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: Math.round(tamanho * 0.5),
          height: alturaPilula,
          padding: `0 ${Math.round(tamanho * 0.9)}px 0 14px`,
          borderRadius: 999,
          background: COR.branco,
          boxShadow: '0 18px 40px rgba(11,11,26,0.12), 0 3px 10px rgba(11,11,26,0.06)',
          whiteSpace: 'nowrap',
        }}
      >
        <div
          style={{
            width: selo,
            height: selo,
            borderRadius: '50%',
            background: corSelo,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            flexShrink: 0,
            transform: `translateY(${flutua}px) rotate(${giroSelo + balanca}deg) scale(${escalaSelo})`,
            boxShadow: `0 ${8 - flutua * 0.4}px 16px rgba(11,11,26,${0.16 - flutua * 0.006})`,
          }}
        >
          <Icone tamanho={Math.round(selo * 0.56)} cor={corIcone} />
        </div>
        <PalavraPorPalavra
          texto={texto}
          inicio={inicio}
          tamanho={tamanho}
          peso={PESO_TITULO}
          cor={COR.tinta}
          espacamentoLetras="-0.02em"
          intensidade={0.55}
        />
      </div>
    </div>
  );
};
