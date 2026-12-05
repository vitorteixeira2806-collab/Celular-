import React from 'react';
import {random} from 'remotion';
import {useQuadro} from '../../components/Cena';

// Grãozinhos de areia subindo devagar da areia e sumindo (determinístico).
// Os claros (branco / creme) ganham contorno dourado e brilho, para se
// destacarem da textura fixa da areia.

const CORES = ['#E6A833', '#FFF4CC', '#F2BE45', '#FFFFFF', '#E9B040'];
const CLARAS = new Set(['#FFF4CC', '#FFFFFF']);
const BRILHO = '0 0 0 1.5px rgba(214,146,34,0.55), 0 0 7px 2px rgba(255,255,255,0.85)';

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
  /** Altura (px) acima da qual o grão já sumiu (ex.: para não subir sobre o mar). */
  teto?: number;
}> = ({quantidade, semente, yMin, yMax, tamanho = 1, subida = 1, evitar, teto}) => {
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
        // some suavemente nos últimos 60 px antes do teto
        const sobTeto = teto === undefined ? 1 : Math.min(1, Math.max(0, (y - teto) / 60));
        const op = Math.sin(fase * Math.PI) ** 1.2 * (0.7 + r('o2') * 0.3) * sobTeto;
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
              boxShadow: CLARAS.has(cor) ? BRILHO : undefined,
            }}
          />
        );
      })}
    </div>
  );
};
