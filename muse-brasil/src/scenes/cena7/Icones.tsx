import React from 'react';

// Ícones GENÉRICOS e originais das pílulas (nada de logotipo de terceiros):
// balão de conversa, celular, robozinho e globo. Traço arredondado, viewBox 48x48.

type PropsIcone = {tamanho?: number; cor: string};

const Svg: React.FC<{tamanho: number; children: React.ReactNode}> = ({tamanho, children}) => (
  <svg width={tamanho} height={tamanho} viewBox="0 0 48 48" style={{display: 'block', overflow: 'visible'}}>
    {children}
  </svg>
);

/** Balão de conversa com reticências. */
export const IconeConversa: React.FC<PropsIcone> = ({tamanho = 48, cor}) => (
  <Svg tamanho={tamanho}>
    <path
      d="M11 8.5 H37 A7 7 0 0 1 44 15.5 V27.5 A7 7 0 0 1 37 34.5 H23 L13.5 41.5 V34.5 H11 A7 7 0 0 1 4 27.5 V15.5 A7 7 0 0 1 11 8.5 Z"
      fill="none"
      stroke={cor}
      strokeWidth={4}
      strokeLinejoin="round"
    />
    <circle cx={16} cy={21.5} r={2.9} fill={cor} />
    <circle cx={24} cy={21.5} r={2.9} fill={cor} />
    <circle cx={32} cy={21.5} r={2.9} fill={cor} />
  </Svg>
);

/** Celular simples (contorno, alto-falante e barrinha). */
export const IconeCelular: React.FC<PropsIcone> = ({tamanho = 48, cor}) => (
  <Svg tamanho={tamanho}>
    <rect x={13} y={4.5} width={22} height={39} rx={6.5} fill="none" stroke={cor} strokeWidth={4} />
    <line x1={21} y1={10.5} x2={27} y2={10.5} stroke={cor} strokeWidth={3.4} strokeLinecap="round" />
    <line x1={20} y1={37} x2={28} y2={37} stroke={cor} strokeWidth={3.4} strokeLinecap="round" />
  </Svg>
);

/** Robozinho genérico: cabeça quadrada, uma antena, olhos e sorriso. */
export const IconeRobo: React.FC<PropsIcone> = ({tamanho = 48, cor}) => (
  <Svg tamanho={tamanho}>
    <line x1={24} y1={15} x2={24} y2={9} stroke={cor} strokeWidth={3.6} strokeLinecap="round" />
    <circle cx={24} cy={6.5} r={3.4} fill={cor} />
    <rect x={9} y={15} width={30} height={25} rx={8} fill="none" stroke={cor} strokeWidth={4} />
    <circle cx={18} cy={26} r={3.2} fill={cor} />
    <circle cx={30} cy={26} r={3.2} fill={cor} />
    <path d="M19.5 33 Q24 35.6 28.5 33" fill="none" stroke={cor} strokeWidth={3.2} strokeLinecap="round" />
    <line x1={4.5} y1={24} x2={4.5} y2={31} stroke={cor} strokeWidth={3.6} strokeLinecap="round" />
    <line x1={43.5} y1={24} x2={43.5} y2={31} stroke={cor} strokeWidth={3.6} strokeLinecap="round" />
  </Svg>
);

/** Globo (site): círculo, meridiano e paralelos. */
export const IconeGlobo: React.FC<PropsIcone> = ({tamanho = 48, cor}) => (
  <Svg tamanho={tamanho}>
    <circle cx={24} cy={24} r={18} fill="none" stroke={cor} strokeWidth={4} />
    <ellipse cx={24} cy={24} rx={8} ry={18} fill="none" stroke={cor} strokeWidth={3.4} />
    <line x1={6.5} y1={24} x2={41.5} y2={24} stroke={cor} strokeWidth={3.4} strokeLinecap="round" />
    <path d="M10 15 Q24 19 38 15" fill="none" stroke={cor} strokeWidth={3} strokeLinecap="round" />
    <path d="M10 33 Q24 29 38 33" fill="none" stroke={cor} strokeWidth={3} strokeLinecap="round" />
  </Svg>
);
