import React from 'react';
import {AbsoluteFill, Freeze} from 'remotion';
import {useCena} from '../components/Cena';
import {FormasFlutuantes, type Forma} from '../components/FormasFlutuantes';
import {Fundo} from '../components/Fundo';
import {PalavraPorPalavra} from '../components/PalavraPorPalavra';
import type {Sfx} from '../sfx';
import {TEXTOS} from '../textos';
import {COR, PESO_APOIO, PESO_TITULO} from '../theme';
import {BotaoCta} from './cena8/BotaoCta';
import {ConfeteChuva} from './cena8/ConfeteChuva';
import {LogoComBrilho} from './cena8/LogoComBrilho';
import {
  CONFETE_ALTURA,
  CONFETE_ESPALHAR,
  CONFETE_QUEDA,
  CONFETE_VIDA,
  DURACAO_BRILHO,
  DURACAO_EMPURRAO,
  PERIODO_PULSO,
  Q_BOTAO,
  Q_BRILHO,
  Q_CONFETE,
  Q_CONGELA,
  Q_EMPURRAO,
  Q_LOGO,
  Q_PULSO,
  Q_PULSO_FIM,
  Q_SETA,
  T_CHAMADA,
  T_CTA,
  T_FONTE,
} from './cena8/tempos';

// CENA 8 (4 s, 120 quadros) — "Final". Última cena, sem transição de saída.
// Confete em chuva desde a transição, entrando pelo topo aos poucos (some todo até 57).
// Logo da Engrenza entra crescendo de 0,6x com spring (0 -> ~16) e um brilho diagonal passa da esquerda para a direita (14 -> 34).
// "Siga a Engrenza: IA aplicada ao seu negócio." em semicolcheias (11 -> completo em 48).
// Botão azul "Baixe grátis em muse.ai" pula em 30 (palavras 30, 34, 38, 41), a seta
// desliza e empurra, o botão pulsa duas vezes (45 -> 60, termina em escala 1).
// "Fonte e imagens: Meta, dez/2026." em fusas (39 -> completo em 57).
// De 60 até o fim (119) tudo fica CONGELADO: 2 s parados para ler e tocar.

export const sfxCena8: Sfx[] = [
  {quadro: Q_LOGO, tipo: 'whoosh', volume: 0.5},
  {quadro: T_CHAMADA[0], tipo: 'pop', volume: 0.6},
  {quadro: Q_BRILHO + 6, tipo: 'ding', volume: 0.45},
  {quadro: Q_BOTAO, tipo: 'pop'},
];

// Layout (px). Área segura do texto: x 80..1000, y 120..1760.
const LOGO_CY = 628;
const ALTURA_SIMBOLO = 118;
const CHAMADA_TOPO = 808;
const TAM_CHAMADA_1 = 56;
const TAM_CHAMADA_2 = 62;
const BOTAO_CY = 1190;
const TAM_CTA = 54;
const FONTE_CY = 1708;
const TAM_FONTE = 30;

// "Siga a Engrenza:" em cima, "IA aplicada ao seu negócio." embaixo (mesmo texto,
// só a quebra de linha é forçada depois dos dois-pontos).
const CHAMADA = TEXTOS.cena8.chamada.replace(': ', ':\n');
const N_LINHA1 = CHAMADA.split('\n')[0].split(' ').length;
const ESTILOS_CHAMADA = Object.fromEntries(
  CHAMADA.replace('\n', ' ')
    .split(' ')
    .map((_, i) => i)
    .filter((i) => i >= N_LINHA1)
    .map((i) => [
      i,
      {
        peso: PESO_TITULO,
        escala: TAM_CHAMADA_2 / TAM_CHAMADA_1,
        cor: i === N_LINHA1 ? COR.amarelo : COR.branco,
      },
    ]),
);

// Formas no fundo: quase no mesmo lugar da cena 7 (a troca flui), longe do texto.
const FORMAS: Forma[] = [
  {tipo: 'circulo', cor: COR.rosa, x: 965, y: 205, tamanho: 160, amplitude: 18, periodo: 220, fase: 0.15},
  {tipo: 'bolinha', cor: COR.verde, x: 125, y: 265, tamanho: 44, amplitude: 14, periodo: 150, fase: 0.7},
  {tipo: 'quadrado', cor: COR.amarelo, x: 140, y: 1660, tamanho: 118, amplitude: 18, periodo: 240, fase: 0.4, giro: 0.3},
  {tipo: 'bolinha', cor: COR.rosa, x: 950, y: 1650, tamanho: 36, amplitude: 14, periodo: 180, fase: 0.25},
  {tipo: 'quadrado', cor: COR.amarelo, x: 1005, y: 1440, tamanho: 42, amplitude: 10, periodo: 200, fase: 0.55, giro: -0.5},
  {tipo: 'bolinha', cor: COR.verde, x: 66, y: 1420, tamanho: 26, amplitude: 10, periodo: 160, fase: 0.9},
];

export const Cena8: React.FC = () => {
  const {antes} = useCena();
  // Quadro da Sequence (relativo) em que a cena congela: local 60 + 6 da transição.
  const congela = Q_CONGELA + antes;
  const t = TEXTOS.cena8;

  return (
    <Freeze frame={congela} active={(f) => f >= congela}>
      <AbsoluteFill>
        <Fundo variante="escuro" />
        {/* Brilho azul suave atrás do logo, dá profundidade ao fundo escuro. */}
        <AbsoluteFill
          style={{
            background: `radial-gradient(ellipse 52% 18% at 50% ${LOGO_CY}px, rgba(0,100,224,0.28) 0%, rgba(0,100,224,0) 100%)`,
          }}
        />
        <FormasFlutuantes formas={FORMAS} />

        {/* Confete em chuva (variante local), por trás dos textos. */}
        <ConfeteChuva
          inicio={Q_CONFETE}
          quantidade={70}
          espalharEm={CONFETE_ESPALHAR}
          vida={CONFETE_VIDA}
          queda={CONFETE_QUEDA}
          alturaEspalhar={CONFETE_ALTURA}
          tamanho={22}
          semente="cena8-chuva"
        />

        {/* Logo com zoom + brilho. */}
        <div
          style={{
            position: 'absolute',
            left: 0,
            right: 0,
            top: LOGO_CY - ALTURA_SIMBOLO / 2,
            display: 'flex',
            justifyContent: 'center',
          }}
        >
          <LogoComBrilho
            inicio={Q_LOGO}
            inicioBrilho={Q_BRILHO}
            duracaoBrilho={DURACAO_BRILHO}
            altura={ALTURA_SIMBOLO}
          />
        </div>

        {/* Chamada. */}
        <div style={{position: 'absolute', left: 80, right: 80, top: CHAMADA_TOPO, display: 'flex', justifyContent: 'center'}}>
          <PalavraPorPalavra
            texto={CHAMADA}
            inicio={T_CHAMADA[0]}
            tempos={T_CHAMADA}
            tamanho={TAM_CHAMADA_1}
            peso={PESO_APOIO}
            cor="rgba(255,255,255,0.86)"
            alturaLinha={1.3}
            espacamentoLetras="-0.015em"
            estilos={ESTILOS_CHAMADA}
            larguraMax={920}
            intensidade={0.7}
            style={{columnGap: '0.32em'}}
          />
        </div>

        {/* Botão CTA. */}
        <div
          style={{
            position: 'absolute',
            left: 0,
            right: 0,
            top: BOTAO_CY,
            height: 0,
            display: 'flex',
            justifyContent: 'center',
            alignItems: 'center',
          }}
        >
          <BotaoCta
            texto={t.cta}
            inicio={Q_BOTAO}
            tempos={T_CTA}
            inicioSeta={Q_SETA}
            inicioEmpurrao={Q_EMPURRAO}
            duracaoEmpurrao={DURACAO_EMPURRAO}
            inicioPulso={Q_PULSO}
            periodoPulso={PERIODO_PULSO}
            fimPulso={Q_PULSO_FIM}
            tamanho={TAM_CTA}
          />
        </div>

        {/* Fonte. */}
        <div
          style={{
            position: 'absolute',
            left: 80,
            right: 80,
            top: FONTE_CY - TAM_FONTE * 0.6,
            display: 'flex',
            justifyContent: 'center',
          }}
        >
          <PalavraPorPalavra
            texto={t.fonte}
            inicio={T_FONTE[0]}
            tempos={T_FONTE}
            tamanho={TAM_FONTE}
            peso={PESO_APOIO}
            cor={COR.cinza}
            alturaLinha={1.2}
            espacamentoLetras="0"
            intensidade={0.5}
            style={{columnGap: '0.32em'}}
          />
        </div>
      </AbsoluteFill>
    </Freeze>
  );
};
