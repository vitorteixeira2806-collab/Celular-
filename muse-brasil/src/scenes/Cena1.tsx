import React from 'react';
import {AbsoluteFill, Easing, interpolate} from 'remotion';
import {useQuadro} from '../components/Cena';
import {FormasFlutuantes, type Forma} from '../components/FormasFlutuantes';
import {PalavraPorPalavra} from '../components/PalavraPorPalavra';
import type {Sfx} from '../sfx';
import {TEXTOS} from '../textos';
import {COR} from '../theme';
import {batida, colcheia} from '../timing';
import {Bandeira} from './cena1/Bandeira';
import {BolaDePraia} from './cena1/BolaDePraia';
import {Cenario, PRAIA} from './cena1/Cenario';
import {Mascote, POUSO} from './cena1/Mascote';
import {ParticulasAreia} from './cena1/ParticulasAreia';
import {PilulaMeta} from './cena1/PilulaMeta';

// CENA 1 (4 s, 120 quadros) — "Praia, Rio".
// Cenário de praia desenhado (céu, sol, morros com bondinho, mar, areia e
// calçadão em ondas). O mascote pula de baixo e pousa na areia na batida 1,
// depois dança no ritmo. Bola de praia gira, bandeira tremula, areia sobe.
// Título palavra por palavra nas colcheias 1..5, pincel amarelo atrás de
// "Brasil." e a pílula na batida 4. Tudo fica até o corte.

// Quebra de linha só de layout (o texto visível não muda):
// "O Muse chegou" / "ao Brasil."
const PALAVRAS = TEXTOS.cena1.titulo.split(' ');
const TITULO = `${PALAVRAS.slice(0, 3).join(' ')}\n${PALAVRAS.slice(3).join(' ')}`;
const IDX_DESTAQUE = PALAVRAS.indexOf(TEXTOS.cena1.palavraDestaque);
const IDX_MARCA = 1; // "Muse"

const T_TITULO = [1, 2, 3, 4, 5].map(colcheia); // 8, 15, 23, 30, 38 -> completo em 48
const T_PILULA = batida(4); // 60 -> completa em ~70

export const sfxCena1: Sfx[] = [
  {quadro: T_TITULO[0], tipo: 'pop'},
  {quadro: POUSO, tipo: 'pop', volume: 0.75},
  {quadro: T_TITULO[4], tipo: 'pop'},
  {quadro: T_PILULA, tipo: 'pop'},
];

// Layout (px). Texto na área segura: x 80..1000, y 120..1760.
const TITULO_TOPO = 196;
const TAM_TITULO = 116;
// Espaço entre palavras um pouco maior que o padrão (0,26em): no pico do
// overshoot de "Brasil." o pincel não encosta no "ao".
const ESPACO_PALAVRAS = '0.32em';
// O pincel começa na batida 3 (45), depois do pico do overshoot do pop (44).
const PINCEL_ATRASO = batida(3) - T_TITULO[4]; // 7
const PILULA_TOPO = 548;

// Formas no céu, nas bordas, longe do título e da pílula.
const FORMAS: Forma[] = [
  {tipo: 'circulo', cor: COR.rosa, x: 1012, y: 92, tamanho: 120, amplitude: 12, periodo: 210, fase: 0.1},
  {tipo: 'quadrado', cor: COR.amarelo, x: 74, y: 118, tamanho: 58, amplitude: 10, periodo: 240, fase: 0.4, giro: 0.35},
  {tipo: 'bolinha', cor: COR.verde, x: 96, y: 716, tamanho: 32, amplitude: 10, periodo: 150, fase: 0.7},
  // no céu livre à direita, entre o título e o sol (longe da nuvem e da pílula)
  {tipo: 'bolinha', cor: COR.rosa, x: 1000, y: 500, tamanho: 24, amplitude: 9, periodo: 180, fase: 0.25},
];

export const Cena1: React.FC = () => {
  const t = useQuadro();
  // "Câmera": começa um pouco mais perto e assenta (gancho no quadro 0),
  // depois aproxima bem devagar até o corte.
  const assenta = interpolate(t, [0, 20], [0.07, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });
  const aproxima = interpolate(t, [0, 120], [0, 0.025], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const camera = 1 + assenta + aproxima;

  // A bola dá um pulinho quando o mascote pousa.
  const puloBola = (q: number) => {
    const u = q - POUSO - 1;
    if (u < 0) return 0;
    if (u < 12) return 34 * Math.sin((u / 12) * Math.PI);
    if (u < 19) return 9 * Math.sin(((u - 12) / 7) * Math.PI);
    return 0;
  };

  return (
    <AbsoluteFill style={{backgroundColor: '#DCEBFF', overflow: 'hidden'}}>
      <AbsoluteFill style={{transform: `scale(${camera})`, transformOrigin: '50% 64%'}}>
        <Cenario />
        <Bandeira x={176} y={1528} alturaMastro={372} largura={236} />
        <ParticulasAreia
          quantidade={30}
          semente="c1-areia-tras"
          yMin={1420}
          yMax={1640}
          tamanho={1.2}
          subida={0.8}
          teto={PRAIA + 40}
        />
        <BolaDePraia x={862} y={1702} raio={88} pulo={puloBola} />
        <Mascote x={530} y={1708} altura={370} />
        <ParticulasAreia
          quantidade={14}
          semente="c1-areia-frente"
          yMin={1640}
          yMax={1785}
          tamanho={1.5}
          subida={1.1}
          teto={PRAIA + 40}
          evitar={[350, 720]}
        />
      </AbsoluteFill>

      <FormasFlutuantes formas={FORMAS} />

      <div style={{position: 'absolute', left: 80, width: 912, top: TITULO_TOPO}}>
        <PalavraPorPalavra
          texto={TITULO}
          inicio={T_TITULO[0]}
          tempos={T_TITULO}
          tamanho={TAM_TITULO}
          alturaLinha={1.1}
          style={{width: '100%', columnGap: ESPACO_PALAVRAS}}
          estilos={{
            [IDX_MARCA]: {cor: COR.azul},
            [IDX_DESTAQUE]: {pincel: COR.amarelo, pincelAtraso: PINCEL_ATRASO},
          }}
        />
      </div>

      <div style={{position: 'absolute', left: 80, width: 920, top: PILULA_TOPO, display: 'flex', justifyContent: 'center'}}>
        <PilulaMeta texto={TEXTOS.cena1.pilula} inicio={T_PILULA} />
      </div>
    </AbsoluteFill>
  );
};
