import React from 'react';
import {Easing, interpolate, spring, useVideoConfig} from 'remotion';
import {useQuadro} from '../../components/Cena';
import {Seta, usePulso} from '../../components/Elementos';
import {PalavraPorPalavra} from '../../components/PalavraPorPalavra';
import {COR, PESO_TITULO} from '../../theme';

// Botão CTA azul: pula com bounce, as palavras entram por dentro (pop), a seta
// desliza e dá dois empurrõezinhos para a direita, e o botão pulsa duas vezes
// com uma onda suave em volta. Tudo termina exatamente em repouso no fim do pulso.

type Props = {
  texto: string;
  inicio: number; // pop do botão
  tempos: number[]; // pop de cada palavra
  inicioSeta: number;
  inicioEmpurrao: number;
  duracaoEmpurrao: number;
  inicioPulso: number;
  periodoPulso: number;
  fimPulso: number;
  tamanho: number; // font-size do texto
};

export const BotaoCta: React.FC<Props> = ({
  texto,
  inicio,
  tempos,
  inicioSeta,
  inicioEmpurrao,
  duracaoEmpurrao,
  inicioPulso,
  periodoPulso,
  fimPulso,
  tamanho,
}) => {
  const frame = useQuadro();
  const {fps} = useVideoConfig();
  const f = frame - inicio;

  // Pop com bounce.
  const s = spring({frame: Math.max(0, f), fps, config: {damping: 11, stiffness: 170, mass: 0.7}});
  const escalaPop = interpolate(s, [0, 1], [0.45, 1]);
  const yPop = interpolate(s, [0, 1], [70, 0]);
  const rotPop = interpolate(s, [0, 1], [-3, 0]);
  const opPop = interpolate(f, [0, 4], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});

  // Pulso (duas batidas de colcheia), termina em 1 exatamente em fimPulso.
  const pulso = usePulso(inicioPulso, periodoPulso, 0.055, fimPulso);

  // Uma onda suave em volta do botão durante o pulso; some antes do fim do pulso.
  const ondaP = interpolate(frame, [inicioPulso + 1, fimPulso - 1], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });
  const ondaAtiva = frame > inicioPulso && ondaP < 1;

  // Seta: desliza da esquerda com spring; depois dois empurrões para a direita.
  const fs = frame - inicioSeta;
  const ss = spring({frame: Math.max(0, fs), fps, config: {damping: 12, stiffness: 200, mass: 0.6}});
  const xSeta = interpolate(ss, [0, 1], [-28, 0]);
  const opSeta = interpolate(fs, [0, 3], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  let empurrao = 0;
  for (let k = 0; k < 2; k++) {
    const q0 = inicioEmpurrao + k * duracaoEmpurrao;
    if (frame >= q0 && frame < q0 + duracaoEmpurrao) {
      empurrao = Math.sin(((frame - q0) / duracaoEmpurrao) * Math.PI) ** 2 * 12;
    }
  }

  if (f < 0) return null;

  return (
    <div
      style={{
        position: 'relative',
        display: 'inline-block',
        opacity: opPop,
        transform: `translateY(${yPop}px) rotate(${rotPop}deg) scale(${escalaPop * pulso})`,
      }}
    >
      {ondaAtiva ? (
        <div
          style={{
            position: 'absolute',
            inset: 0,
            borderRadius: 999,
            border: `4px solid ${COR.azul}`,
            transform: `scale(${1 + 0.08 * ondaP}, ${1 + 0.3 * ondaP})`,
            opacity: 0.75 * (1 - ondaP),
          }}
        />
      ) : null}
      <div
        style={{
          position: 'relative',
          display: 'flex',
          alignItems: 'center',
          gap: tamanho * 0.42,
          padding: `${tamanho * 0.56}px ${tamanho * 1.04}px ${tamanho * 0.56}px ${tamanho * 1.12}px`,
          borderRadius: 999,
          background: COR.azul,
          boxShadow: `0 22px 54px rgba(0,100,224,0.5), 0 6px 16px rgba(0,0,0,0.35), inset 0 2px 0 rgba(255,255,255,0.22)`,
        }}
      >
        <PalavraPorPalavra
          texto={texto}
          inicio={tempos[0]}
          tempos={tempos}
          tamanho={tamanho}
          peso={PESO_TITULO}
          cor={COR.branco}
          alturaLinha={1.1}
          espacamentoLetras="-0.02em"
          intensidade={0.6}
          style={{flexWrap: 'nowrap', whiteSpace: 'nowrap', columnGap: '0.32em'}}
        />
        <div
          style={{
            display: 'flex',
            opacity: fs >= 0 ? opSeta : 0,
            transform: `translateX(${xSeta + empurrao}px)`,
          }}
        >
          <Seta tamanho={tamanho * 1.04} cor={COR.branco} espessura={3} />
        </div>
      </div>
    </div>
  );
};
