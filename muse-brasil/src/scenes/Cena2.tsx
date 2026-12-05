import React from 'react';
import {AbsoluteFill, Easing, interpolate, spring, useVideoConfig} from 'remotion';
import {useQuadro} from '../components/Cena';
import {FormasFlutuantes, type Forma} from '../components/FormasFlutuantes';
import {Fundo} from '../components/Fundo';
import {PalavraPorPalavra} from '../components/PalavraPorPalavra';
import type {Sfx} from '../sfx';
import {TEXTOS} from '../textos';
import {COR} from '../theme';
import {batida} from '../timing';
import {LogoMuse} from './cena2/LogoMuse';
import {Palavras} from './cena2/Palavras';

// CENA 2 (4 s, 120 quadros) — "Não é só um chatbot."
// O logo do Muse se desenha no topo; a frase cinza entra rápida (semicolcheias),
// é riscada e some; "É um agente:" entra em azul com zoom e a caixa azul
// "você pede, ele faz." gira para -2° e dá um pulinho. Depois o bloco sobe
// para recentralizar e a caixa dá mais um pulinho na batida 6.

/** Semicolcheia (1/16) a 120 BPM: 3,75 quadros. */
const semi = (k: number) => Math.round(k * 3.75);

const T_FRASE1 = [1, 2, 3, 4, 5].map(semi); // 4, 8, 11, 15, 19 -> completa em 29
const T_FRASE2 = [12, 13, 14].map(semi); // 45, 49, 53 -> completa em 63
const T_CAIXA = [15, 16, 17, 18].map(semi); // 56, 60, 64, 68 -> completa em 78
const Q_CAIXA = T_CAIXA[0]; // a caixa entra junto com a primeira palavra
const Q_RISCO = 66; // frase 1 fica inteira e legível até aqui
const Q_SAIDA1 = 68; // frase 1 some entre 68 e 77
// Bloco azul sobe para recentralizar só depois que a caixa pousa (72) e a frase 1
// já quase sumiu: semi(20) = 75.
const Q_SUBIR = semi(20);
const Q_PULO2 = batida(6); // 90
// Legibilidade: frase 1 completa em 29 e fica inteira até 66 (37 quadros);
// frase 2 completa em 63 e a caixa em 78 (<= ultimoQuadroParaCompletar(120) = 78),
// as duas ficam até o corte.

// Layout (px). Área segura do texto: x 80..1000, y 120..1760.
const LOGO_Y = 300;
const FRASE1_TOPO = 660;
const GRUPO_TOPO = 975; // "É um agente:" na fase 1
const SUBIDA = 135; // quanto o bloco sobe depois que a frase 1 sai
// Vão entre "É um agente:" e a caixa: maior enquanto a caixa pula na entrada,
// e aperta um pouco quando o bloco sobe.
const VAO_CAIXA_ENTRADA = 78;
const VAO_CAIXA_FINAL = 56;

const TAM_FRASE1 = 106;
const TAM_FRASE2 = 138;
const TAM_CAIXA = 84;

// Quebra de linha só de layout (o texto visível não muda).
const quebrarDepois = (texto: string, n: number) => {
  const p = texto.split(' ');
  return `${p.slice(0, n).join(' ')}\n${p.slice(n).join(' ')}`;
};
const FRASE1 = quebrarDepois(TEXTOS.cena2.frase1, 4); // "Não é só um" / "chatbot."

// Formas no fundo, longe do logo e do texto.
const FORMAS: Forma[] = [
  {tipo: 'circulo', cor: COR.rosa, x: 990, y: 1640, tamanho: 230, amplitude: 22, periodo: 220, fase: 0.15},
  {tipo: 'quadrado', cor: COR.amarelo, x: 120, y: 1500, tamanho: 118, amplitude: 20, periodo: 240, fase: 0.4, giro: 0.35},
  {tipo: 'bolinha', cor: COR.verde, x: 100, y: 590, tamanho: 46, amplitude: 16, periodo: 150, fase: 0.7},
  {tipo: 'bolinha', cor: COR.rosa, x: 985, y: 540, tamanho: 34, amplitude: 14, periodo: 180, fase: 0.25},
  {tipo: 'quadrado', cor: COR.amarelo, x: 975, y: 150, tamanho: 50, amplitude: 12, periodo: 200, fase: 0.55, giro: -0.5},
  {tipo: 'bolinha', cor: COR.verde, x: 700, y: 1800, tamanho: 30, amplitude: 12, periodo: 160, fase: 0.9},
];

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

export const sfxCena2: Sfx[] = [
  {quadro: T_FRASE1[0], tipo: 'pop'},
  {quadro: T_FRASE2[0], tipo: 'pop'},
  {quadro: Q_CAIXA, tipo: 'pop'},
  {quadro: Q_SAIDA1, tipo: 'whoosh', volume: 0.4},
  {quadro: Q_PULO2, tipo: 'pop', volume: 0.5},
];

/** Pulo em arco: sobe e volta ao chão em `duracao` quadros. */
const arco = (f: number, duracao: number, altura: number) =>
  f <= 0 || f >= duracao ? 0 : -altura * Math.sin((Math.PI * f) / duracao);

/** Amassado de pouso (mola amortecida). */
const pouso = (f: number, forca: number) => (f < 0 ? 0 : forca * Math.exp(-f / 5) * Math.cos(f * 0.85));

export const Cena2: React.FC = () => {
  const frame = useQuadro();
  const {fps} = useVideoConfig();

  // Frase 1: risco rosa em "chatbot." e depois some (encolhe, sobe, desfoca).
  const pSaida1 = interpolate(frame, [Q_SAIDA1, Q_SAIDA1 + 9], [0, 1], {
    ...clamp,
    easing: Easing.bezier(0.5, 0, 0.75, 0.6),
  });
  const flutua1 = Math.sin(frame / 16) * 3;

  // Bloco azul sobe para recentralizar quando a frase 1 sai.
  const sSubir = spring({frame: Math.max(0, frame - Q_SUBIR), fps, config: {damping: 15, stiffness: 85, mass: 0.9}});
  const yGrupo = -SUBIDA * sSubir;
  const flutua2 = Math.sin((frame - 40) / 18) * 3;

  // Caixa: pop em escala, gira de +7° para -2°, pulinho e pouso com amassado.
  const fC = frame - Q_CAIXA;
  const sCaixa = spring({frame: Math.max(0, fC), fps, config: {damping: 12, stiffness: 170, mass: 0.7}});
  const sGiro = spring({frame: Math.max(0, fC), fps, config: {damping: 14, stiffness: 150, mass: 0.7}});
  const escCaixa = interpolate(sCaixa, [0, 1], [0.35, 1]);
  const opCaixa = interpolate(fC, [0, 3], [0, 1], clamp);
  const f2 = frame - Q_PULO2;
  // No 2º pulinho a caixa endireita um pouco (para -0,5°) e volta a -2°.
  const rotCaixa = interpolate(sGiro, [0, 1], [7, -2]) + 1.5 * Math.sin(Math.PI * Math.min(1, Math.max(0, f2 / 12)));
  // Sobe de baixo (sem passar do lugar) + pulinho em arco; o 2º pulinho é menor.
  const yCaixa = (1 - Math.min(1, sCaixa)) * 80 + arco(fC, 16, 26) + arco(f2, 12, 22);
  const vaoCaixa = interpolate(sSubir, [0, 1], [VAO_CAIXA_ENTRADA, VAO_CAIXA_FINAL]);
  const amassa = pouso(fC - 16, 0.05) + pouso(f2 - 12, 0.045);
  // Vida no "segurar": a caixa respira e flutua de leve depois de pousar.
  const vidaCaixa = interpolate(frame, [Q_PULO2 + 12, Q_PULO2 + 22], [0, 1], clamp);
  const respira = 1 + 0.01 * Math.sin((frame - Q_PULO2 - 12) / 5) * vidaCaixa;
  const flutuaCaixa = Math.sin((frame - Q_PULO2 - 12) / 9) * 3 * vidaCaixa;

  return (
    <AbsoluteFill>
      <Fundo variante="claro" />
      <FormasFlutuantes formas={FORMAS} />

      <LogoMuse x={540} y={LOGO_Y} inicio={0} />

      {/* Frase 1 (cinza) */}
      {pSaida1 < 1 ? (
        <div
          style={{
            position: 'absolute',
            left: 80,
            right: 80,
            top: FRASE1_TOPO,
            display: 'flex',
            justifyContent: 'center',
            opacity: 1 - pSaida1,
            transform: `translateY(${flutua1 - 46 * pSaida1}px) scale(${1 - 0.14 * pSaida1})`,
            filter: pSaida1 > 0.01 ? `blur(${(9 * pSaida1).toFixed(2)}px)` : undefined,
          }}
        >
          <Palavras
            texto={FRASE1}
            tempos={T_FRASE1}
            tamanho={TAM_FRASE1}
            cor={COR.cinza}
            riscos={{4: {inicio: Q_RISCO, duracao: 6, cor: COR.rosa, inclinacao: -5}}}
          />
        </div>
      ) : null}

      {/* Bloco azul: "É um agente:" + caixa */}
      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          top: GRUPO_TOPO,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          transform: `translateY(${yGrupo}px)`,
        }}
      >
        <div style={{transform: `translateY(${flutua2}px)`}}>
          <Palavras
            texto={TEXTOS.cena2.frase2}
            tempos={T_FRASE2}
            tamanho={TAM_FRASE2}
            cor={COR.azul}
            entrada="zoom"
            zoomDe={1.45}
          />
        </div>

        <div
          style={{
            marginTop: vaoCaixa,
            opacity: fC >= 0 ? opCaixa : 0,
            transform: `translateY(${yCaixa + flutuaCaixa}px) rotate(${rotCaixa}deg) scale(${escCaixa * respira})`,
            // Escala a partir de perto da borda de cima: o "estouro" cresce para baixo,
            // longe de "É um agente:".
            transformOrigin: '50% 15%',
          }}
        >
          <div
            style={{
              transform: `scale(${1 + amassa * 0.6}, ${1 - amassa})`,
              transformOrigin: '50% 100%',
              background: COR.azul,
              borderRadius: 28,
              padding: '26px 48px 32px',
              maxWidth: 920,
              boxSizing: 'border-box',
              boxShadow: '0 26px 50px rgba(0,100,224,0.30), 0 8px 18px rgba(11,11,26,0.12)',
            }}
          >
            <PalavraPorPalavra
              texto={TEXTOS.cena2.caixa}
              inicio={T_CAIXA[0]}
              tempos={T_CAIXA}
              tamanho={TAM_CAIXA}
              cor={COR.branco}
              // Pop mais contido e vão um pouco maior: o "estufar" de uma palavra
              // não encosta na vizinha ("vocêpede,").
              intensidade={0.65}
              style={{columnGap: '0.3em'}}
            />
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};
