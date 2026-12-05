import React from 'react';
import {AbsoluteFill, Easing, interpolate, spring, useVideoConfig} from 'remotion';
import {useQuadro} from '../components/Cena';
import {Celular} from '../components/Celular';
import {FormasFlutuantes, type Forma} from '../components/FormasFlutuantes';
import {Fundo} from '../components/Fundo';
import {PalavraPorPalavra} from '../components/PalavraPorPalavra';
import type {Sfx} from '../sfx';
import {TEXTOS} from '../textos';
import {COR, PESO_APOIO} from '../theme';
import {AviaoVoando, RastroAviao} from './cena4/Aviao';
import {SeloBilhete, SeloPino} from './cena4/Selos';
import {TelaViagem} from './cena4/TelaViagem';
import {
  Q_AVIAO_INI,
  Q_BILHETE,
  Q_CELULAR,
  Q_CHECKS,
  Q_ITENS,
  Q_PINO,
  T_APOIO,
  T_TITULO,
} from './cena4/tempos';

// CENA 4 (5 s, 150 quadros) — "Planeja viagens."
// Parallax em camadas: formas do fundo andam devagar, o celular desliza e
// gira um pouco (rotY/rotX), e o primeiro plano (avião, bilhete, pino) anda
// mais rápido. O celular sobe de baixo inclinado e assenta com spring; o
// aviãozinho voa em arco deixando rastro pontilhado; os itens entram um por
// batida e o check cai em cima da batida seguinte.
//
// Legibilidade: título completo em 21 e apoio completo em 100
// (<= ultimoQuadroParaCompletar(150) = 108); os dois ficam até o corte.

export const sfxCena4: Sfx[] = [
  {quadro: T_TITULO[0], tipo: 'pop'},
  {quadro: Q_AVIAO_INI + 4, tipo: 'whoosh', volume: 0.55},
  {quadro: Q_ITENS[0], tipo: 'pop'},
  {quadro: Q_ITENS[1], tipo: 'pop', volume: 0.75},
  {quadro: Q_ITENS[2], tipo: 'pop', volume: 0.75},
  {quadro: Q_CHECKS[3], tipo: 'ding'},
];

// Layout (px). Texto na área segura: x 80..1000, y 120..1760.
const TITULO_TOPO = 172;
const TAM_TITULO = 112;
const CEL_X = 540;
const CEL_Y = 1012;
const CEL_LARGURA = 540;
const APOIO_TOPO = 1612;
const TAM_APOIO = 50;

// Quebra de linha só de layout (o texto visível não muda):
// "Voo, hotel, roteiro" / "e até reserva do jantar."
const PALAVRAS_APOIO = TEXTOS.cena4.apoio.split(' ');
const APOIO = `${PALAVRAS_APOIO.slice(0, 3).join(' ')}\n${PALAVRAS_APOIO.slice(3).join(' ')}`;

// Formas nas bordas, longe do título, do apoio e da rota do avião.
const FORMAS: Forma[] = [
  {tipo: 'circulo', cor: COR.rosa, x: 1040, y: 1250, tamanho: 210, amplitude: 20, periodo: 220, fase: 0.15},
  {tipo: 'quadrado', cor: COR.amarelo, x: 70, y: 1800, tamanho: 120, amplitude: 16, periodo: 240, fase: 0.4, giro: 0.3},
  {tipo: 'bolinha', cor: COR.verde, x: 56, y: 520, tamanho: 40, amplitude: 14, periodo: 150, fase: 0.7},
  {tipo: 'bolinha', cor: COR.rosa, x: 1000, y: 1840, tamanho: 36, amplitude: 12, periodo: 180, fase: 0.25},
  {tipo: 'quadrado', cor: COR.amarelo, x: 1000, y: 1520, tamanho: 50, amplitude: 12, periodo: 200, fase: 0.55, giro: -0.5},
  {tipo: 'bolinha', cor: COR.verde, x: 960, y: 90, tamanho: 30, amplitude: 10, periodo: 160, fase: 0.9},
];

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

export const Cena4: React.FC = () => {
  const frame = useQuadro();
  const {fps} = useVideoConfig();

  // "Câmera" que passeia devagar da esquerda para a direita: base do parallax.
  const cam = interpolate(frame, [-6, 155], [-1, 1], {...clamp, easing: Easing.inOut(Easing.sin)});

  // Celular: sobe de baixo inclinado e assenta com spring (pequeno overshoot).
  const sCel = spring({frame: Math.max(0, frame - Q_CELULAR), fps, config: {damping: 15, stiffness: 105, mass: 1}});
  const yEntrada = (1 - sCel) * 1150;
  const respira = Math.sin(frame / 26) * 6;
  const celX = CEL_X - cam * 18;
  const celY = CEL_Y + yEntrada + respira - cam * 8;
  const rotX = interpolate(sCel, [0, 1], [34, 0]) + 3 - cam * 2 + Math.sin(frame / 34) * 0.6;
  const rotY = cam * 7 + (1 - sCel) * -12;
  const rotZ = (1 - sCel) * -9 + Math.sin(frame / 40) * 0.4;
  // vida no texto parado: o título flutua bem de leve
  const flutuaTitulo = Math.sin((frame - 21) / 18) * 3;

  return (
    <AbsoluteFill>
      <Fundo variante="claro" />

      {/* Camada de fundo: formas andam pouco */}
      <AbsoluteFill style={{transform: `translate(${-cam * 12}px, ${-cam * 5}px)`}}>
        <FormasFlutuantes formas={FORMAS} />
      </AbsoluteFill>

      {/* Título */}
      <div
        style={{
          position: 'absolute',
          left: 80,
          right: 80,
          top: TITULO_TOPO,
          display: 'flex',
          justifyContent: 'center',
          transform: `translateY(${flutuaTitulo}px)`,
        }}
      >
        <PalavraPorPalavra texto={TEXTOS.cena4.titulo} inicio={T_TITULO[0]} tempos={T_TITULO} tamanho={TAM_TITULO} estilos={{1: {cor: COR.azul}}} />
      </div>

      {/* Rastro pontilhado (atrás do celular) */}
      <RastroAviao />

      {/* Camada do meio: celular */}
      <Celular x={celX} y={celY} largura={CEL_LARGURA} rotX={rotX} rotY={rotY} rotZ={rotZ}>
        <TelaViagem />
      </Celular>

      {/* Primeiro plano: selos e avião andam mais no parallax */}
      {/* bilhete: parallax mais curto (±26) para não encostar no celular no
          começo nem na borda esquerda do quadro no fim */}
      <SeloBilhete x={138} y={1310} inicio={Q_BILHETE} dx={-cam * 26} dy={-cam * 18} rot={-14} />
      <SeloPino x={930} y={790} inicio={Q_PINO} dx={-cam * 52} dy={-cam * 16} rot={8} />
      <AviaoVoando />

      {/* Apoio */}
      <div style={{position: 'absolute', left: 80, right: 80, top: APOIO_TOPO, display: 'flex', justifyContent: 'center'}}>
        <PalavraPorPalavra
          texto={APOIO}
          inicio={T_APOIO[0]}
          tempos={T_APOIO}
          tamanho={TAM_APOIO}
          peso={PESO_APOIO}
          cor={COR.tinta}
          alturaLinha={1.16}
          espacamentoLetras="-0.01em"
          intensidade={0.8}
          estilos={{7: {pincel: COR.amarelo, pincelAtraso: 4}}}
        />
      </div>
    </AbsoluteFill>
  );
};
