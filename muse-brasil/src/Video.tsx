import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile} from 'remotion';
import audioGerado from './audio.gerado.json';
import {CenaShell} from './components/Cena';
import {Cena1, sfxCena1} from './scenes/Cena1';
import {Cena2, sfxCena2} from './scenes/Cena2';
import {Cena3, sfxCena3} from './scenes/Cena3';
import {Cena4, sfxCena4} from './scenes/Cena4';
import {Cena5, sfxCena5} from './scenes/Cena5';
import {Cena6, sfxCena6} from './scenes/Cena6';
import {Cena7, sfxCena7} from './scenes/Cena7';
import {Cena8, sfxCena8} from './scenes/Cena8';
import type {Sfx, TipoSfx} from './sfx';
import {COR} from './theme';
import {CENAS, DURACAO_TOTAL, MEIA_TRANSICAO} from './timing';

const COMPONENTES: React.FC[] = [Cena1, Cena2, Cena3, Cena4, Cena5, Cena6, Cena7, Cena8];
const SFX: Sfx[][] = [sfxCena1, sfxCena2, sfxCena3, sfxCena4, sfxCena5, sfxCena6, sfxCena7, sfxCena8];

// Volume padrão de cada efeito (os arquivos já saem baixos: efeitos "leves").
// ding mais baixo: a cauda tonal (1,3 kHz) cai sobre a narração.
const VOLUME_SFX: Record<TipoSfx, number> = {pop: 0.9, whoosh: 0.8, ding: 0.5};
const DURACAO_SFX: Record<TipoSfx, number> = {pop: 6, whoosh: 18, ding: 30};

/** Lista global de efeitos: os das cenas + um whoosh em cada transição. */
export const listaDeEfeitos = (): Array<Sfx & {global: number}> => {
  const lista: Array<Sfx & {global: number}> = [];
  CENAS.forEach((c, i) => {
    if (i > 0) lista.push({tipo: 'whoosh', quadro: -MEIA_TRANSICAO, global: c.inicio - MEIA_TRANSICAO});
    for (const s of SFX[i]) lista.push({...s, global: c.inicio + s.quadro});
  });
  return lista.filter((s) => s.global >= 0 && s.global < DURACAO_TOTAL).sort((a, b) => a.global - b.global);
};

export const Video: React.FC = () => {
  const efeitos = listaDeEfeitos();
  return (
    <AbsoluteFill style={{backgroundColor: COR.claro}}>
      {CENAS.map((c, i) => {
        const antes = i === 0 ? 0 : MEIA_TRANSICAO;
        const depois = i === CENAS.length - 1 ? 0 : MEIA_TRANSICAO;
        const Comp = COMPONENTES[i];
        return (
          <Sequence key={c.id} name={`Cena ${c.id}: ${c.nome}`} from={c.inicio - antes} durationInFrames={c.duracao + antes + depois}>
            <CenaShell info={{antes, depois, duracao: c.duracao, inicioGlobal: c.inicio}}>
              <Comp />
            </CenaShell>
          </Sequence>
        );
      })}

      {/* Música: já sai do gerador 30% abaixo da narração (loudness). */}
      <Audio src={staticFile(audioGerado.musica)} volume={1} />

      {audioGerado.narracao.map((n) => {
        const c = CENAS.find((x) => x.id === n.cena)!;
        return (
          <Sequence key={`narr${n.cena}`} name={`Narração ${n.cena}`} from={c.inicio + n.inicioLocal} durationInFrames={n.quadros + 2}>
            <Audio src={staticFile(n.arquivo)} />
          </Sequence>
        );
      })}

      {efeitos.map((s, k) => (
        <Sequence key={`sfx${k}`} name={`sfx ${s.tipo}`} from={s.global} durationInFrames={DURACAO_SFX[s.tipo]}>
          <Audio src={staticFile(audioGerado.sfx[s.tipo])} volume={s.volume ?? VOLUME_SFX[s.tipo]} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
