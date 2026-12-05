import React from 'react';
import {COR} from '../../theme';

// Ícones originais em SVG (sem marca de terceiros), só com a paleta.

/**
 * Avião visto de cima, apontando para a DIREITA (gire para seguir a rota).
 * viewBox 120 x 120, centro em (60, 60).
 */
export const AviaoTopo: React.FC<{tamanho?: number}> = ({tamanho = 120}) => (
  <svg width={tamanho} height={tamanho} viewBox="0 0 120 120" style={{overflow: 'visible', display: 'block'}}>
    {/* Asas (enflechadas para trás) */}
    <path d="M79 55 L52 9 Q50.5 6.5 47.5 6.5 L42.5 6.5 Q40 6.5 40.8 9 L56 55 Z" fill="#3D8BFF" />
    <path d="M79 65 L52 111 Q50.5 113.5 47.5 113.5 L42.5 113.5 Q40 113.5 40.8 111 L56 65 Z" fill="#3D8BFF" />
    {/* Motores */}
    <rect x={58} y={27.5} width={18} height={9} rx={4.5} fill={COR.amarelo} />
    <rect x={58} y={83.5} width={18} height={9} rx={4.5} fill={COR.amarelo} />
    {/* Estabilizadores */}
    <path d="M27 56 L15 36 Q14 34 12 34 L9 34 Q7 34 7.6 36 L13 56 Z" fill={COR.rosa} />
    <path d="M27 64 L15 84 Q14 86 12 86 L9 86 Q7 86 7.6 84 L13 64 Z" fill={COR.rosa} />
    {/* Fuselagem */}
    <path
      d="M8 60 C8 54.5 14 51.5 24 51.5 L94 51.5 C107 51.5 116 55.5 116 60 C116 64.5 107 68.5 94 68.5 L24 68.5 C14 68.5 8 65.5 8 60 Z"
      fill={COR.azul}
    />
    {/* Brilho da fuselagem */}
    <path d="M22 55.5 L92 55.5" stroke="#FFFFFF" strokeOpacity={0.35} strokeWidth={2.6} strokeLinecap="round" />
    {/* Para-brisa */}
    <path d="M104 55.2 C108.5 56.4 111 58.2 111 60 C111 61.8 108.5 63.6 104 64.8 Z" fill="#FFFFFF" fillOpacity={0.92} />
  </svg>
);

/** Avião simples (silhueta) para ícones pequenos; aponta para a direita. viewBox 24. */
export const AviaoMini: React.FC<{tamanho?: number; cor?: string; rot?: number}> = ({
  tamanho = 24,
  cor = COR.branco,
  rot = 0,
}) => (
  <svg width={tamanho} height={tamanho} viewBox="0 0 24 24" style={{display: 'block', overflow: 'visible'}}>
    <g transform={`rotate(${rot} 12 12)`} fill={cor}>
      <path d="M2.2 12 C2.2 11.1 3 10.6 4.4 10.6 L19.2 10.6 C21.4 10.6 23 11.2 23 12 C23 12.8 21.4 13.4 19.2 13.4 L4.4 13.4 C3 13.4 2.2 12.9 2.2 12 Z" />
      <path d="M15.6 10.8 L10.2 2.6 Q9.9 2.1 9.3 2.1 L8.3 2.1 Q7.7 2.1 7.9 2.7 L10.6 10.8 Z" />
      <path d="M15.6 13.2 L10.2 21.4 Q9.9 21.9 9.3 21.9 L8.3 21.9 Q7.7 21.9 7.9 21.3 L10.6 13.2 Z" />
      <path d="M5.6 10.8 L3.6 7.4 Q3.4 7 3 7 L2.4 7 Q2 7 2.1 7.4 L3.2 10.8 Z" />
      <path d="M5.6 13.2 L3.6 16.6 Q3.4 17 3 17 L2.4 17 Q2 17 2.1 16.6 L3.2 13.2 Z" />
    </g>
  </svg>
);

/** Cama (hotel). viewBox 24. */
export const IconeCama: React.FC<{tamanho?: number; cor?: string}> = ({tamanho = 24, cor = COR.branco}) => (
  <svg width={tamanho} height={tamanho} viewBox="0 0 24 24" style={{display: 'block'}}>
    <g fill={cor}>
      <rect x={2} y={5} width={2.8} height={15} rx={1.2} />
      <rect x={2} y={13.2} width={20} height={4.2} rx={1.4} />
      <rect x={19.2} y={15} width={2.8} height={5} rx={1.2} />
      <rect x={6} y={9.4} width={5} height={3} rx={1.5} />
      <path d="M12.4 9.2 L19 9.2 C20.7 9.2 22 10.5 22 12.2 L22 12.6 L12.4 12.6 Z" />
    </g>
  </svg>
);

/** Pino de mapa (roteiro). viewBox 24. */
export const IconePino: React.FC<{tamanho?: number; cor?: string}> = ({tamanho = 24, cor = COR.branco}) => (
  <svg width={tamanho} height={tamanho} viewBox="0 0 24 24" style={{display: 'block'}}>
    <path
      fillRule="evenodd"
      fill={cor}
      d="M12 1.8 C7.4 1.8 3.9 5.3 3.9 9.8 C3.9 15.4 12 22.4 12 22.4 C12 22.4 20.1 15.4 20.1 9.8 C20.1 5.3 16.6 1.8 12 1.8 Z M12 6.6 A3.2 3.2 0 1 0 12 13 A3.2 3.2 0 1 0 12 6.6 Z"
    />
  </svg>
);

/** Garfo e faca (jantar). viewBox 24. */
export const IconeTalheres: React.FC<{tamanho?: number; cor?: string}> = ({tamanho = 24, cor = COR.branco}) => (
  <svg width={tamanho} height={tamanho} viewBox="0 0 24 24" style={{display: 'block'}}>
    <g fill="none" stroke={cor} strokeWidth={2} strokeLinecap="round" strokeLinejoin="round">
      {/* garfo */}
      <path d="M5 2.5 V8.2 C5 9.8 6.2 11 7.8 11 C9.4 11 10.6 9.8 10.6 8.2 V2.5" />
      <path d="M7.8 2.5 V21.5" />
    </g>
    {/* faca */}
    <path
      fill={cor}
      d="M17.6 1.8 C15.2 3.2 14 6.8 14 10.6 C14 12 14.8 12.9 16 13.1 L16.4 13.1 L16.4 21 C16.4 21.8 17 22.3 17.6 22.3 C18.2 22.3 18.8 21.8 18.8 21 L18.8 2.6 C18.8 1.9 18.2 1.5 17.6 1.8 Z"
    />
  </svg>
);

/**
 * Bilhete de embarque decorativo (sem texto): recortes laterais, picote,
 * avião e "código de barras" de traços.
 */
export const Bilhete: React.FC<{largura?: number}> = ({largura = 200}) => {
  const h = largura * 0.52;
  return (
    <svg width={largura} height={h} viewBox="0 0 200 104" style={{display: 'block', overflow: 'visible'}}>
      <path
        d="M18 0 H182 A18 18 0 0 1 200 18 V38 A14 14 0 0 0 200 66 V86 A18 18 0 0 1 182 104 H18 A18 18 0 0 1 0 86 V66 A14 14 0 0 0 0 38 V18 A18 18 0 0 1 18 0 Z"
        fill={COR.amarelo}
      />
      {/* picote */}
      <path d="M138 12 V92" stroke={COR.escuro} strokeOpacity={0.28} strokeWidth={3} strokeDasharray="6 7" strokeLinecap="round" />
      {/* avião */}
      <g transform="translate(26 22) scale(2.5)">
        <path
          d="M2.2 12 C2.2 11.1 3 10.6 4.4 10.6 L19.2 10.6 C21.4 10.6 23 11.2 23 12 C23 12.8 21.4 13.4 19.2 13.4 L4.4 13.4 C3 13.4 2.2 12.9 2.2 12 Z M15.6 10.8 L10.2 2.6 Q9.9 2.1 9.3 2.1 L8.3 2.1 Q7.7 2.1 7.9 2.7 L10.6 10.8 Z M15.6 13.2 L10.2 21.4 Q9.9 21.9 9.3 21.9 L8.3 21.9 Q7.7 21.9 7.9 21.3 L10.6 13.2 Z M5.6 10.8 L3.6 7.4 Q3.4 7 3 7 L2.4 7 Q2 7 2.1 7.4 L3.2 10.8 Z M5.6 13.2 L3.6 16.6 Q3.4 17 3 17 L2.4 17 Q2 17 2.1 16.6 L3.2 13.2 Z"
          fill={COR.escuro}
        />
      </g>
      {/* "código de barras" */}
      {[0, 1, 2, 3, 4, 5, 6, 7].map((i) => (
        <rect
          key={i}
          x={152 + i * 4.6}
          y={30}
          width={i % 3 === 0 ? 3 : 1.8}
          height={44}
          rx={0.8}
          fill={COR.escuro}
          fillOpacity={0.75}
        />
      ))}
    </svg>
  );
};

/** Pino de mapa grande (selo em primeiro plano), rosa com miolo branco. */
export const PinoGrande: React.FC<{largura?: number}> = ({largura = 100}) => (
  <svg width={largura} height={largura * 1.3} viewBox="0 0 100 130" style={{display: 'block', overflow: 'visible'}}>
    <path
      d="M50 4 C25 4 6 23 6 48 C6 80 50 124 50 124 C50 124 94 80 94 48 C94 23 75 4 50 4 Z"
      fill={COR.rosa}
    />
    <path
      d="M50 4 C25 4 6 23 6 48 C6 56 9 64 13 72 C12 66 11 60 11 54 C11 30 29 11 52 10 Z"
      fill="#FFFFFF"
      fillOpacity={0.18}
    />
    <circle cx={50} cy={47} r={17} fill="#FFFFFF" />
    <circle cx={50} cy={47} r={7} fill={COR.rosa} />
  </svg>
);
