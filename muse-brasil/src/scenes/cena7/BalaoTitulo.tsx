import React from 'react';
import {Easing, interpolate, spring, useVideoConfig} from 'remotion';
import {useQuadro} from '../../components/Cena';
import {PalavraPorPalavra} from '../../components/PalavraPorPalavra';
import {COR} from '../../theme';

// Título dentro de um balão de fala azul (o Muse "fala" português).
// O balão cresce a partir do rabinho (canto inferior esquerdo) com um spring
// com overshoot, depois respira e balança de leve até o corte.

type Props = {
  texto: string;
  tempos: number[];
  inicio: number; // quadro do pop do balão
  topo: number; // y do topo do balão
  tamanho: number; // fonte do título
  estilos?: React.ComponentProps<typeof PalavraPorPalavra>['estilos'];
  /** Quadro em que os risquinhos de "fala" no canto do balão se desenham. */
  riscosEm: number;
};

const ROT_FINAL = -2;

export const BalaoTitulo: React.FC<Props> = ({texto, tempos, inicio, topo, tamanho, estilos, riscosEm}) => {
  const frame = useQuadro();
  const {fps} = useVideoConfig();
  const f = frame - inicio;
  const s = spring({frame: Math.max(0, f), fps, config: {damping: 13, stiffness: 150, mass: 0.7}});
  const escala = interpolate(s, [0, 1], [0.2, 1]);
  const op = interpolate(f, [0, 3], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  // Movimento ocioso: sobe/desce e balança bem pouco, entrando aos poucos.
  const idle = interpolate(f, [10, 30], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const bob = Math.sin((f / 84) * Math.PI * 2) * 5 * idle;
  const giro = ROT_FINAL + interpolate(s, [0, 1], [-10, 0]) + Math.sin((f / 120) * Math.PI * 2 + 0.6) * 0.7 * idle;

  return (
    <div style={{position: 'absolute', left: 0, right: 0, top: topo, display: 'flex', justifyContent: 'center'}}>
      <div
        style={{
          position: 'relative',
          opacity: f < 0 ? 0 : op,
          transform: `translateY(${bob}px) rotate(${giro}deg) scale(${escala})`,
          transformOrigin: '14% 112%',
        }}
      >
        <RiscosFala inicio={riscosEm} />
        {/* Rabinho do balão (fica por trás do corpo). */}
        <svg
          width={96}
          height={70}
          viewBox="0 0 96 70"
          style={{position: 'absolute', left: 78, bottom: -52, overflow: 'visible'}}
        >
          <path d="M6 0 H84 C70 26 44 52 4 68 C20 46 22 22 6 0 Z" fill={COR.azul} />
        </svg>
        <div
          style={{
            position: 'relative',
            background: COR.azul,
            borderRadius: 64,
            padding: `${Math.round(tamanho * 0.36)}px ${Math.round(tamanho * 0.56)}px ${Math.round(tamanho * 0.42)}px`,
            boxShadow: '0 26px 54px rgba(0,100,224,0.30), 0 6px 14px rgba(11,11,26,0.10), inset 0 -8px 0 rgba(0,0,0,0.08)',
          }}
        >
          <PalavraPorPalavra
            texto={texto}
            inicio={tempos[0]}
            tempos={tempos}
            tamanho={tamanho}
            cor={COR.branco}
            estilos={estilos}
            alturaLinha={1.04}
            intensidade={0.7}
            // Um respiro a mais entre as palavras: o overshoot do pop não encosta no vizinho.
            style={{columnGap: '0.33em'}}
          />
        </div>
      </div>
    </div>
  );
};

/**
 * Três risquinhos rosa saindo do canto superior esquerdo do balão (o "falou!").
 * Desenham-se com o pop de "português." e dão um pulinho a cada batida (15 quadros).
 * A fase do pulso vem do quadro LOCAL da cena (não de `f`), para cair em cima da
 * batida: 30, 45, 60, … 165.
 */
const RiscosFala: React.FC<{inicio: number}> = ({inicio}) => {
  const frame = useQuadro();
  const f = frame - inicio;
  if (f < 0) return null;
  const angulos = [200, 235, 270];
  const fase = ((frame % 15) + 15) % 15;
  const pulsoBatida = frame >= 30 ? Math.pow(1 - fase / 15, 3) : 0;
  return (
    <svg
      width={200}
      height={200}
      viewBox="-100 -100 200 200"
      style={{position: 'absolute', left: -88, top: -84, overflow: 'visible', pointerEvents: 'none'}}
    >
      {angulos.map((a, i) => {
        const p = interpolate(f, [i * 1.5, i * 1.5 + 7], [0, 1], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
          easing: Easing.out(Easing.cubic),
        });
        const rad = (a * Math.PI) / 180;
        const r0 = 30 + pulsoBatida * 6;
        const r1 = r0 + 44 * p + pulsoBatida * 5;
        return (
          <line
            key={a}
            x1={Math.cos(rad) * r0}
            y1={Math.sin(rad) * r0}
            x2={Math.cos(rad) * r1}
            y2={Math.sin(rad) * r1}
            stroke={COR.rosa}
            strokeWidth={13}
            strokeLinecap="round"
            opacity={p > 0 ? 1 : 0}
          />
        );
      })}
    </svg>
  );
};
