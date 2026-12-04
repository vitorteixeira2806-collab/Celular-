import React from 'react';
import {interpolate, random} from 'remotion';
import {ALTURA, COR, LARGURA} from '../theme';
import {useQuadro} from './Cena';

// Confete determinístico (mesmo resultado em todo render).
// modo "explosao": sai de um ponto; modo "chuva": cai do topo.

type Props = {
  inicio: number; // quadro local
  quantidade?: number;
  modo?: 'explosao' | 'chuva';
  origem?: {x: number; y: number};
  /** Velocidade inicial da explosão (px/quadro). */
  forca?: number;
  /** Ângulo de abertura da explosão, em graus (360 = todas as direções). */
  abertura?: number;
  /** Direção central da explosão, em graus (-90 = para cima). */
  direcao?: number;
  cores?: string[];
  semente?: string;
  /** Quadros de vida de cada pedaço. */
  vida?: number;
  /** Tamanho médio (px). */
  tamanho?: number;
  gravidade?: number;
  /** Chuva: quadros ao longo dos quais os pedaços vão sendo soltos. */
  espalharEm?: number;
  /** Chuva: velocidade de queda (px/quadro). */
  queda?: number;
};

export const Confete: React.FC<Props> = ({
  inicio,
  quantidade = 60,
  modo = 'explosao',
  origem = {x: LARGURA / 2, y: ALTURA / 2},
  forca = 26,
  abertura = 360,
  direcao = -90,
  cores = [COR.azul, COR.amarelo, COR.rosa, COR.verde],
  semente = 'confete',
  vida = 60,
  tamanho = 18,
  gravidade = 0.9,
  espalharEm = 30,
  queda = 9,
}) => {
  const frame = useQuadro();
  const t0 = frame - inicio;
  if (t0 < 0) return null;

  return (
    <div style={{position: 'absolute', inset: 0, pointerEvents: 'none', overflow: 'hidden'}}>
      {Array.from({length: quantidade}).map((_, i) => {
        const r = (k: string) => random(`${semente}-${i}-${k}`);
        const atraso = modo === 'chuva' ? Math.floor(r('d') * espalharEm) : Math.floor(r('d') * 3);
        const t = t0 - atraso;
        if (t < 0 || t > vida) return null;
        const w = tamanho * (0.6 + r('w') * 0.8);
        const h = w * (r('forma') < 0.35 ? 1 : 0.45);
        const redondo = r('forma') < 0.18;
        const cor = cores[Math.floor(r('c') * cores.length)];
        let x: number;
        let y: number;
        if (modo === 'chuva') {
          x = r('x') * LARGURA + Math.sin(t / (8 + r('s') * 6) + r('p') * 6) * (20 + r('a') * 30);
          y = -40 - r('y') * 120 + t * queda * (0.75 + r('v') * 0.5);
        } else {
          const ang = ((direcao + (r('ang') - 0.5) * abertura) * Math.PI) / 180;
          const v = forca * (0.45 + r('v') * 0.75);
          const k = 0.08; // arrasto do ar
          const e = 1 - Math.exp(-k * t);
          const g = gravidade * (0.7 + r('g') * 0.6);
          x = origem.x + (Math.cos(ang) * v * e) / k + Math.sin(t / 7 + r('p') * 6) * 8;
          y = origem.y + (Math.sin(ang) * v * e) / k + (g * t) / k - (g * e) / (k * k);
        }
        const giro = (r('rot') - 0.5) * 30 * t + r('r0') * 360;
        const vira = Math.cos(t / (3 + r('f') * 4) + r('p') * 6);
        const op = interpolate(t, [0, 2, vida - 12, vida], [0, 1, 1, 0], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
        });
        return (
          <div
            key={i}
            style={{
              position: 'absolute',
              left: x - w / 2,
              top: y - h / 2,
              width: w,
              height: redondo ? w : h,
              background: cor,
              borderRadius: redondo ? '50%' : 3,
              opacity: op,
              transform: `rotate(${giro}deg) scaleY(${redondo ? 1 : vira})`,
            }}
          />
        );
      })}
    </div>
  );
};
