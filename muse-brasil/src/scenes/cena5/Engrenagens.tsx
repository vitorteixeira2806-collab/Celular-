import React from 'react';
import {Easing, interpolate, spring, useVideoConfig} from 'remotion';
import {useQuadro} from '../../components/Cena';
import {Engrenagem} from '../../components/Elementos';
import {COR} from '../../theme';
import {Q_CHECK, Q_ENGRENAGENS, Q_TOQUE} from './tempos';

// Três engrenagens engrenadas (azul, verde, amarela) girando sem parar.
// Para engrenar de verdade:
//  - o número de dentes é proporcional ao raio (mesmo passo de dente);
//  - a distância entre centros é a soma dos raios primitivos (~0,9 do raio externo);
//  - vizinhas giram em sentidos opostos, com velocidade inversamente proporcional
//    ao número de dentes;
//  - a fase inicial de cada uma põe um dente da anterior dentro de um vão dela.

type Def = {raio: number; dentes: number; cor: string};
type Pos = Def & {x: number; y: number; fase: number; velocidade: number};

const PRIMITIVO = 0.9; // raio primitivo / raio externo (Engrenagem: dente de 0,8r a r)

/** Coloca `b` engrenada em `a`, na direção `angulo` (graus, sentido da tela). */
const engrenar = (a: Pos, b: Def, angulo: number): Pos => {
  const d = PRIMITIVO * (a.raio + b.raio);
  const rad = (angulo * Math.PI) / 180;
  const passoA = 360 / a.dentes;
  const passoB = 360 / b.dentes;
  // u = fração de passo em que o dente de A está "depois" da linha de contato.
  const u = (a.fase - angulo) / passoA;
  return {
    ...b,
    x: a.x + Math.cos(rad) * d,
    y: a.y + Math.sin(rad) * d,
    fase: angulo + 180 - passoB / 2 - u * passoB,
    velocidade: (-a.velocidade * a.dentes) / b.dentes,
  };
};

/** Graus por quadro da engrenagem grande (as outras derivam dela). */
const VELOCIDADE_BASE = 1.5;

export const montarEngrenagens = (centro: {x: number; y: number}): Pos[] => {
  const azul: Pos = {raio: 170, dentes: 17, cor: COR.azul, x: centro.x, y: centro.y, fase: 4, velocidade: VELOCIDADE_BASE};
  const verde = engrenar(azul, {raio: 110, dentes: 11, cor: COR.verde}, -60);
  const amarela = engrenar(verde, {raio: 80, dentes: 8, cor: COR.amarelo}, -140);
  return [azul, verde, amarela];
};

/**
 * Tempo "virtual" das engrenagens: aceleram enquanto o formulário é enviado
 * (pico ~1,9x perto do check) e voltam ao ritmo normal. Todas usam o mesmo
 * tempo, então continuam engrenadas.
 */
const tempoVirtual = (frame: number) =>
  frame + 14 * interpolate(frame, [Q_TOQUE - 4, Q_CHECK + 14], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.sin)});

export const Engrenagens: React.FC<{centro: {x: number; y: number}; deslocY?: number}> = ({centro, deslocY = 0}) => {
  const frame = useQuadro();
  const {fps} = useVideoConfig();
  const lista = montarEngrenagens(centro);
  const t = tempoVirtual(frame);
  // Pulinho de todas no check.
  const fC = frame - Q_CHECK;
  const pulo = fC >= 0 && fC < 12 ? 0.05 * Math.sin((fC / 12) * Math.PI) : 0;
  return (
    <div style={{position: 'absolute', inset: 0, transform: `translateY(${deslocY}px)`, pointerEvents: 'none'}}>
      {lista.map((g, i) => {
        const f = frame - Q_ENGRENAGENS[i];
        const s = f < 0 ? 0 : spring({frame: f, fps, config: {damping: 10, stiffness: 160, mass: 0.7}});
        if (s <= 0.001) return null;
        return (
          <div
            key={i}
            style={{
              position: 'absolute',
              left: g.x - g.raio,
              top: g.y - g.raio,
              width: g.raio * 2,
              height: g.raio * 2,
              transform: `scale(${s * (1 + pulo)})`,
            }}
          >
            {/* O quadro é o mesmo para todas: os dentes continuam encaixados. */}
            <Engrenagem raio={g.raio} dentes={g.dentes} cor={g.cor} velocidade={g.velocidade} fase={g.fase} quadro={t} furo={0.26} />
            {/* Cubo: anel discreto em volta do furo (circular, não precisa girar). */}
            <svg
              width={g.raio * 2}
              height={g.raio * 2}
              viewBox={`${-g.raio} ${-g.raio} ${g.raio * 2} ${g.raio * 2}`}
              style={{position: 'absolute', left: 0, top: 0}}
            >
              <circle r={g.raio * 0.47} fill="none" stroke="rgba(11,11,26,0.16)" strokeWidth={g.raio * 0.09} />
            </svg>
          </div>
        );
      })}
    </div>
  );
};
