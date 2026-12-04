import React from 'react';
import {AbsoluteFill} from 'remotion';
import {Fundo} from '../components/Fundo';
import {FormasFlutuantes} from '../components/FormasFlutuantes';
import {PalavraPorPalavra} from '../components/PalavraPorPalavra';
import type {Sfx} from '../sfx';

// RASCUNHO: será substituído pela cena final.
export const sfxCena6: Sfx[] = [];

export const Cena6: React.FC = () => (
  <AbsoluteFill>
    <Fundo variante="claro" />
    <FormasFlutuantes />
    <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center'}}>
      <PalavraPorPalavra texto="Cena 6" inicio={4} tamanho={120} />
    </AbsoluteFill>
  </AbsoluteFill>
);
