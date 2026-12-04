import React from 'react';
import {Composition} from 'remotion';
import './fonts';
import {ALTURA, FPS, LARGURA} from './theme';
import {DURACAO_TOTAL} from './timing';
import {Video} from './Video';

export const Root: React.FC = () => (
  <Composition
    id="MuseBrasil"
    component={Video}
    durationInFrames={DURACAO_TOTAL}
    fps={FPS}
    width={LARGURA}
    height={ALTURA}
  />
);
