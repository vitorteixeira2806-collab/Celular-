import React from 'react';
import {Easing, interpolate} from 'remotion';
import {useQuadro} from '../../components/Cena';
import {COR} from '../../theme';
import {AviaoTopo} from './Icones';
import {criarRota} from './Rota';
import {Q_AVIAO_FIM, Q_AVIAO_INI, Q_RASTRO_SAI_FIM, Q_RASTRO_SAI_INI} from './tempos';

// Avião em arco: entra pela esquerda (embaixo), sobe pelo lado do celular,
// passa no vão entre o título e o celular e sai pela direita.
// O rastro pontilhado usa a MESMA rota e vai aparecendo atrás do avião.

export const ROTA = criarRota([
  {x: -90, y: 1340},
  {x: 92, y: 1030},
  {x: 140, y: 700},
  {x: 320, y: 444},
  {x: 640, y: 388},
  {x: 940, y: 446},
  {x: 1230, y: 600},
]);

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

const ESPACO_PONTOS = 25;
const N_PONTOS = Math.floor(ROTA.comprimento / ESPACO_PONTOS);
const PONTOS = Array.from({length: N_PONTOS}, (_, i) => {
  const s = (i + 0.5) * ESPACO_PONTOS;
  return {s, ...ROTA.ponto(s)};
}).filter((p) => p.x > -30 && p.x < 1110 && p.y > -30 && p.y < 1950);

/** Distância percorrida pelo avião no quadro (px ao longo da rota). */
const distanciaAviao = (frame: number) =>
  interpolate(frame, [Q_AVIAO_INI, Q_AVIAO_FIM], [0, ROTA.comprimento], {
    ...clamp,
    easing: Easing.bezier(0.22, 0.3, 0.6, 0.95),
  });

/** Escala do avião: cresce no alto do arco (mais perto da "câmera"). */
const escalaAviao = (s: number) => 0.86 + 0.26 * Math.sin(Math.PI * Math.min(1, Math.max(0, s / ROTA.comprimento)));

const TAMANHO_AVIAO = 116;

export const RastroAviao: React.FC = () => {
  const frame = useQuadro();
  if (frame < Q_AVIAO_INI) return null;
  const sAviao = distanciaAviao(frame);
  // O rastro "recolhe" do começo para o fim depois que o avião sai.
  const sSaida = interpolate(frame, [Q_RASTRO_SAI_INI, Q_RASTRO_SAI_FIM], [-60, ROTA.comprimento + 60], {
    ...clamp,
    easing: Easing.inOut(Easing.cubic),
  });
  if (frame > Q_RASTRO_SAI_FIM + 2) return null;
  const cauda = (TAMANHO_AVIAO / 2) * escalaAviao(sAviao) * 0.95;
  return (
    <svg
      width={1080}
      height={1920}
      viewBox="0 0 1080 1920"
      style={{position: 'absolute', left: 0, top: 0, overflow: 'visible', pointerEvents: 'none'}}
    >
      {PONTOS.map((p, i) => {
        const entra = interpolate(sAviao - cauda - p.s, [0, 46], [0, 1], clamp);
        const sai = interpolate(p.s - sSaida, [0, 70], [0, 1], clamp);
        const k = Math.min(entra, sai);
        if (k <= 0.01) return null;
        // pop com leve overshoot ao aparecer
        const pop = entra < 1 ? Easing.out(Easing.back(2.2))(entra) : 1;
        const r = 6 * Math.min(pop, sai);
        return <circle key={i} cx={p.x} cy={p.y} r={Math.max(0, r)} fill={COR.azul} fillOpacity={0.5} />;
      })}
    </svg>
  );
};

export const AviaoVoando: React.FC = () => {
  const frame = useQuadro();
  if (frame < Q_AVIAO_INI || frame > Q_AVIAO_FIM + 2) return null;
  const s = distanciaAviao(frame);
  const {x, y, ang} = ROTA.ponto(s);
  const esc = escalaAviao(s);
  // leve "inclinação" nas curvas: balança a asa um pouco (achata a envergadura)
  const giro = ROTA.ponto(s + 40).ang - ang;
  const banco = 1 - Math.min(0.18, Math.abs(giro) / 120);
  return (
    <div
      style={{
        position: 'absolute',
        left: x - TAMANHO_AVIAO / 2,
        top: y - TAMANHO_AVIAO / 2,
        width: TAMANHO_AVIAO,
        height: TAMANHO_AVIAO,
        transform: `scale(${esc})`,
        // sombra no espaço da tela (luz de cima): fica no wrapper que NÃO gira
        filter: 'drop-shadow(10px 26px 10px rgba(11,11,26,0.18))',
        pointerEvents: 'none',
      }}
    >
      <div style={{transform: `rotate(${ang}deg) scaleY(${banco})`}}>
        <AviaoTopo tamanho={TAMANHO_AVIAO} />
      </div>
    </div>
  );
};
