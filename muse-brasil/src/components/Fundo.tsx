import React from 'react';
import {AbsoluteFill} from 'remotion';
import {COR} from '../theme';

/** Fundo das cenas: claro (#F7F7F5), escuro (#0B0B1A) ou azul Muse. */
export const Fundo: React.FC<{variante: 'claro' | 'escuro' | 'azul'}> = ({variante}) => {
  if (variante === 'escuro') {
    return (
      <AbsoluteFill
        style={{
          background: `radial-gradient(ellipse 90% 60% at 50% 38%, #1A1B3D 0%, ${COR.escuro} 70%)`,
        }}
      />
    );
  }
  if (variante === 'azul') {
    return (
      <AbsoluteFill
        style={{
          background: `radial-gradient(ellipse 90% 70% at 50% 35%, #2A85FF 0%, ${COR.azul} 55%, #0047A3 100%)`,
        }}
      />
    );
  }
  return (
    <AbsoluteFill
      style={{
        background: `radial-gradient(ellipse 85% 55% at 50% 40%, #FFFFFF 0%, ${COR.claro} 65%, #EFEFEA 100%)`,
      }}
    />
  );
};
