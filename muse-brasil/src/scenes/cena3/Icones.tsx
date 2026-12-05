import React from 'react';
import {COR} from '../../theme';

// Ícones genéricos (sem texto, sem marca) das lojas fictícias e do produto.

/** Quadradinho colorido com um desenho simples: sol, mar (onda) ou céu (nuvem). */
export const IconeLoja: React.FC<{indice: number; tamanho?: number}> = ({indice, tamanho = 66}) => {
  const fundo = [COR.amarelo, COR.azul, COR.rosa][indice % 3];
  return (
    <div
      style={{
        width: tamanho,
        height: tamanho,
        borderRadius: tamanho * 0.3,
        background: fundo,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        flexShrink: 0,
      }}
    >
      <svg width={tamanho * 0.64} height={tamanho * 0.64} viewBox="0 0 24 24">
        {indice % 3 === 0 ? (
          // sol
          <g stroke={COR.tinta} strokeWidth={2.4} strokeLinecap="round" fill="none">
            <circle cx={12} cy={12} r={4.6} fill={COR.tinta} stroke="none" />
            {Array.from({length: 8}).map((_, k) => {
              const a = (k * Math.PI) / 4;
              return (
                <line
                  key={k}
                  x1={12 + Math.cos(a) * 7.6}
                  y1={12 + Math.sin(a) * 7.6}
                  x2={12 + Math.cos(a) * 10.4}
                  y2={12 + Math.sin(a) * 10.4}
                />
              );
            })}
          </g>
        ) : indice % 3 === 1 ? (
          // mar: duas ondas
          <g stroke={COR.branco} strokeWidth={2.6} strokeLinecap="round" fill="none">
            <path d="M2 9.5 C4.5 6.5 7 6.5 9.5 9.5 S14.5 12.5 17 9.5 S20.5 7 22 8.5" />
            <path d="M2 16 C4.5 13 7 13 9.5 16 S14.5 19 17 16 S20.5 13.5 22 15" />
          </g>
        ) : (
          // céu: nuvem
          <path
            d="M7 18.5 C3.9 18.5 2 16.6 2 14.2 C2 11.9 3.8 10.2 6 10.1 C6.6 7 9.1 5 12.1 5 C15.2 5 17.6 7.1 18.1 10 C20.4 10.3 22 12.1 22 14.3 C22 16.7 20.1 18.5 17.6 18.5 Z"
            fill={COR.branco}
          />
        )}
      </svg>
    </div>
  );
};

/** Fone de ouvido (traço). */
export const IconeFone: React.FC<{tamanho?: number; cor?: string}> = ({tamanho = 34, cor = COR.azul}) => (
  <svg width={tamanho} height={tamanho} viewBox="0 0 24 24" style={{flexShrink: 0}}>
    <path d="M4 15 V12 A8 8 0 0 1 20 12 V15" fill="none" stroke={cor} strokeWidth={2.4} strokeLinecap="round" />
    <rect x={2.5} y={13} width={5.5} height={8} rx={2.4} fill={cor} />
    <rect x={16} y={13} width={5.5} height={8} rx={2.4} fill={cor} />
  </svg>
);
