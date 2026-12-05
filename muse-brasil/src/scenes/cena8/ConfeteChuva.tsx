import React from 'react';
import {interpolate, random} from 'remotion';
import {useQuadro} from '../../components/Cena';
import {COR, LARGURA} from '../../theme';

// Variante local do Confete (só o modo "chuva") para o final da cena 8.
// Diferenças em relação ao componente compartilhado:
// - os pedaços nascem espalhados numa faixa ALTA acima do quadro (0..alturaEspalhar px),
//   então entram pelo topo aos poucos em vez de descer como uma faixa única;
// - a queda é mais calma (velocidade 0,8..1,2 x queda);
// - o fade de saída é curto (6 quadros), sem pontinhos apagados sobrando na tela;
// - sem amarelo por padrão, para não se misturar com o "IA" amarelo da chamada.

type Props = {
  inicio: number; // quadro local
  quantidade?: number;
  cores?: string[];
  semente?: string;
  /** Quadros de vida de cada pedaço. */
  vida?: number;
  /** Tamanho médio (px). */
  tamanho?: number;
  /** Quadros ao longo dos quais os pedaços vão sendo soltos. */
  espalharEm?: number;
  /** Velocidade média de queda (px/quadro). */
  queda?: number;
  /** Altura da faixa, acima do quadro, em que os pedaços nascem (px). */
  alturaEspalhar?: number;
  /** Quadros do fade de saída de cada pedaço. */
  fadeSaida?: number;
};

export const ConfeteChuva: React.FC<Props> = ({
  inicio,
  quantidade = 70,
  cores = [COR.azul, COR.rosa, COR.verde],
  semente = 'confete-chuva',
  vida = 56,
  tamanho = 22,
  espalharEm = 8,
  queda = 24,
  alturaEspalhar = 700,
  fadeSaida = 6,
}) => {
  const frame = useQuadro();
  const t0 = frame - inicio;
  if (t0 < 0) return null;

  return (
    <div style={{position: 'absolute', inset: 0, pointerEvents: 'none', overflow: 'hidden'}}>
      {Array.from({length: quantidade}).map((_, i) => {
        const r = (k: string) => random(`${semente}-${i}-${k}`);
        const atraso = Math.floor(r('d') * espalharEm);
        const t = t0 - atraso;
        if (t < 0 || t > vida) return null;
        const w = tamanho * (0.6 + r('w') * 0.8);
        const h = w * (r('forma') < 0.35 ? 1 : 0.45);
        const redondo = r('forma') < 0.18;
        const cor = cores[Math.floor(r('c') * cores.length)];
        const x = r('x') * LARGURA + Math.sin(t / (8 + r('s') * 6) + r('p') * 6) * (20 + r('a') * 30);
        const y = -40 - r('y') * alturaEspalhar + t * queda * (0.8 + r('v') * 0.4);
        const giro = (r('rot') - 0.5) * 30 * t + r('r0') * 360;
        const vira = Math.cos(t / (3 + r('f') * 4) + r('p') * 6);
        const op = interpolate(t, [0, 2, vida - fadeSaida, vida], [0, 1, 1, 0], {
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
