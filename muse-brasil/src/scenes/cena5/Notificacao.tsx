import React from 'react';
import {interpolate, spring, useVideoConfig} from 'remotion';
import {AvatarMuse} from '../../components/Celular';
import {useQuadro} from '../../components/Cena';
import {CheckAnimado} from '../../components/Elementos';
import {TELAS} from '../../textos';
import {COR, FONTE, PESO_APOIO, PESO_TITULO} from '../../theme';
import {Q_NOTIF} from './tempos';

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

/**
 * Notificação que desce sobre o celular fechado. Fica em coordenadas da CENA
 * (um pouco mais larga que a tela, "saltando" do aparelho) para ser lida
 * com folga; acompanha o movimento do celular.
 */
export const NotificacaoFlutuante: React.FC<{x: number; topo: number; largura: number}> = ({x, topo, largura}) => {
  const frame = useQuadro();
  const {fps} = useVideoConfig();
  const f = frame - Q_NOTIF;
  if (f < 0) return null;
  const s = spring({frame: f, fps, config: {damping: 12, stiffness: 170, mass: 0.7}});
  // "Muse:" em negrito (título da notificação), o resto em regular. O texto não muda.
  const [titulo, ...resto] = TELAS.cena5.notificacao.split(' ');
  const respiro = 1 + 0.006 * Math.sin((frame - Q_NOTIF) / 7) * interpolate(f, [10, 18], [0, 1], clamp);
  return (
    <div
      style={{
        position: 'absolute',
        left: x - largura / 2,
        top: topo,
        width: largura,
        display: 'flex',
        alignItems: 'center',
        gap: 20,
        padding: '22px 30px 22px 22px',
        boxSizing: 'border-box',
        borderRadius: 36,
        background: 'rgba(255,255,255,0.97)',
        boxShadow: '0 26px 60px rgba(5,5,13,0.55), 0 0 0 2px rgba(255,255,255,0.5)',
        fontFamily: FONTE,
        transform: `translateY(${interpolate(s, [0, 1], [-110, 0])}px) scale(${interpolate(s, [0, 1], [0.82, 1]) * respiro})`,
        transformOrigin: '50% 0%',
        opacity: interpolate(f, [0, 4], [0, 1], clamp),
      }}
    >
      <div style={{position: 'relative', flexShrink: 0}}>
        <AvatarMuse tamanho={72} />
        <div style={{position: 'absolute', right: -8, bottom: -8}}>
          <CheckAnimado inicio={Q_NOTIF + 5} tamanho={34} onda={false} />
        </div>
      </div>
      <div style={{fontSize: 31, lineHeight: 1.2, color: COR.tinta, letterSpacing: '-0.015em', whiteSpace: 'nowrap'}}>
        <span style={{fontWeight: PESO_TITULO}}>{titulo}</span>
        <span style={{fontWeight: PESO_APOIO}}>{` ${resto.join(' ')}`}</span>
      </div>
    </div>
  );
};
