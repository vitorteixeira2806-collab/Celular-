import React from 'react';
import {interpolate, random} from 'remotion';
import {useQuadro} from '../../components/Cena';
import {COR} from '../../theme';

// Confetinho que estoura a partir do CONTORNO do selo "Mais barato"
// (variante local do Confete compartilhado, que solta tudo de um ponto só e
// por isso cobria o texto do selo nos primeiros quadros).

type Props = {
  inicio: number;
  /** Centro do selo, em px da cena. */
  origem: {x: number; y: number};
  /** Meia largura / meia altura do selo (px da cena): os pedaços nascem nesse contorno. */
  raioX: number;
  raioY: number;
  quantidade?: number;
  forca?: number;
  direcao?: number; // graus, -90 = para cima
  abertura?: number; // graus
  tamanho?: number;
  vida?: number;
  gravidade?: number;
  semente?: string;
};

export const ConfeteSelo: React.FC<Props> = ({
  inicio,
  origem,
  raioX,
  raioY,
  quantidade = 26,
  forca = 13,
  direcao = -70,
  abertura = 260,
  tamanho = 14,
  vida = 34,
  gravidade = 0.55,
  semente = 'cena3-selo',
}) => {
  const frame = useQuadro();
  const t0 = frame - inicio;
  if (t0 < 0 || t0 > vida + 3) return null;
  const cores = [COR.verde, COR.amarelo, COR.rosa, COR.azul];
  return (
    <div style={{position: 'absolute', inset: 0, pointerEvents: 'none'}}>
      {Array.from({length: quantidade}).map((_, i) => {
        const r = (k: string) => random(`${semente}-${i}-${k}`);
        const t = t0 - Math.floor(r('d') * 3);
        if (t < 0 || t > vida) return null;
        const ang = ((direcao + (r('ang') - 0.5) * abertura) * Math.PI) / 180;
        const cx = Math.cos(ang);
        const cy = Math.sin(ang);
        const v = forca * (0.55 + r('v') * 0.7);
        const k = 0.1; // arrasto
        const e = 1 - Math.exp(-k * t);
        const g = gravidade * (0.7 + r('g') * 0.6);
        const x = origem.x + cx * raioX + (cx * v * e) / k + Math.sin(t / 6 + r('p') * 6) * 4;
        const y = origem.y + cy * raioY + (cy * v * e) / k + (g * t) / k - (g * e) / (k * k);
        const w = tamanho * (0.6 + r('w') * 0.7);
        const forma = r('forma');
        const redondo = forma < 0.25;
        const h = redondo ? w : w * (forma < 0.55 ? 1 : 0.45);
        const giro = (r('rot') - 0.5) * 28 * t + r('r0') * 360;
        const vira = Math.cos(t / (3 + r('f') * 4) + r('p') * 6);
        const op = interpolate(t, [0, 2, vida - 10, vida], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
        return (
          <div
            key={i}
            style={{
              position: 'absolute',
              left: x - w / 2,
              top: y - h / 2,
              width: w,
              height: h,
              background: cores[Math.floor(r('c') * cores.length)],
              borderRadius: redondo ? '50%' : 2,
              opacity: op,
              transform: `rotate(${giro}deg) scaleY(${redondo ? 1 : vira})`,
            }}
          />
        );
      })}
    </div>
  );
};
