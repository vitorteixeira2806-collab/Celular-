import React from 'react';
import {random} from 'remotion';
import {useQuadro} from '../../components/Cena';

// Grãozinhos de areia subindo devagar da areia e sumindo (determinístico).

const CORES = ['#E6A833', '#FFF4CC', '#F2BE45', '#FFFFFF', '#E9B040'];

export const ParticulasAreia: React.FC<{
  quantidade: number;
  semente: string;
  /** Faixa vertical onde os grãos nascem (px). */
  yMin: number;
  yMax: number;
  tamanho?: number;
  subida?: number;
  /** Faixa horizontal (px) onde NÃO nascem grãos (ex.: na frente do mascote). */
  evitar?: [number, number];
}> = ({quantidade, semente, yMin, yMax, tamanho = 1, subida = 1, evitar}) => {
  const t = useQuadro();
  return (
    <div style={{position: 'absolute', inset: 0, pointerEvents: 'none'}}>
      {Array.from({length: quantidade}).map((_, i) => {
        const r = (k: string) => random(`${semente}-${i}-${k}`);
        const periodo = 64 + r('p') * 56;
        const fase = ((((t + r('o') * periodo) % periodo) + periodo) % periodo) / periodo;
        let x0 = 30 + r('x') * 1020;
        if (evitar && x0 > evitar[0] && x0 < evitar[1]) {
          // empurra para o lado mais próximo, fora da faixa
          x0 = x0 - evitar[0] < evitar[1] - x0 ? evitar[0] - (x0 - evitar[0]) * 0.8 : evitar[1] + (evitar[1] - x0) * 0.8;
        }
        const y0 = yMin + r('y') * (yMax - yMin);
        const sobe = (110 + r('h') * 170) * subida;
        const y = y0 - fase * sobe;
        const x = x0 + Math.sin(fase * Math.PI * 1.6 + r('f') * 6) * (10 + r('a') * 14);
        const d = (6 + r('s') * 6) * tamanho * (1 - fase * 0.35);
        const op = Math.sin(fase * Math.PI) ** 1.2 * (0.55 + r('o2') * 0.4);
        const cor = CORES[Math.floor(r('c') * CORES.length)];
        return (
          <div
            key={i}
            style={{
              position: 'absolute',
              left: x - d / 2,
              top: y - d / 2,
              width: d,
              height: d,
              borderRadius: '50%',
              background: cor,
              opacity: op,
              boxShadow: cor === '#FFFFFF' || cor === '#FFF4CC' ? '0 0 0 1.5px rgba(226,160,50,0.35)' : undefined,
            }}
          />
        );
      })}
    </div>
  );
};
