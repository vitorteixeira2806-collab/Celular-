import React from 'react';
import {AbsoluteFill} from 'remotion';
import type {Forma} from '../components/FormasFlutuantes';
import {Fundo} from '../components/Fundo';
import {PalavraPorPalavra} from '../components/PalavraPorPalavra';
import {Pincel} from '../components/Pincel';
import type {Sfx} from '../sfx';
import {TEXTOS} from '../textos';
import {COR, PESO_APOIO} from '../theme';
import {BalaoTitulo} from './cena7/BalaoTitulo';
import {FormasSemSalto} from './cena7/FormasSemSalto';
import {IconeCelular, IconeConversa, IconeGlobo, IconeRobo} from './cena7/Icones';
import {PilulaApp, type IconeComp} from './cena7/PilulaApp';
import {DURACAO_PINCEL, Q_BALAO, Q_PINCEL, T_APOIO1, T_APOIO2, T_PILULAS, T_TITULO} from './cena7/tempos';

// CENA 7 (6 s, 180 quadros) — "Em português."
// Balão de fala azul com "Em português." (pops em 4 e 11 -> completo em 21).
// Quatro pílulas (WhatsApp, iOS, Android, muse.ai) caem em cascata com bounce,
// uma por colcheia (30, 38, 45, 53), em zigue-zague; os selos dos ícones flutuam
// até o corte. "Grátis para o dia a dia." em colcheias (75 -> completo em 115) com
// destaque amarelo suave (108 -> 120) e "Para maiores de 18 anos." em
// semicolcheias (113 -> completo em 138 = limite). Tudo fica até o corte.

export const sfxCena7: Sfx[] = [
  {quadro: T_TITULO[0], tipo: 'pop'},
  {quadro: T_PILULAS[0], tipo: 'pop', volume: 0.75},
  {quadro: T_PILULAS[2], tipo: 'pop', volume: 0.75},
  {quadro: T_APOIO1[0], tipo: 'pop', volume: 0.7},
  {quadro: T_APOIO2[0], tipo: 'pop', volume: 0.45},
];

// Layout (px). Área segura do texto: x 80..1000, y 120..1760.
const BALAO_TOPO = 340;
const TAM_TITULO = 112;
const PILULAS_Y0 = 762; // centro da 1ª pílula
const PILULAS_PASSO = 158; // folga para o overshoot não encostar na pílula de cima
// Zigue-zague ancorado pela borda: pílulas da esquerda (i par) com a borda esquerda
// em x=216, pílulas da direita (i ímpar) com a borda direita em x=864 (bloco
// centrado em 540). As bordas de cada coluna alinham, em vez de ficarem em escada.
const PILULAS_ESQ = 216;
const PILULAS_DIR = 864;
const TAM_PILULA = 58;
const APOIO1_TOPO = 1400;
const TAM_APOIO1 = 56;
const APOIO2_TOPO = 1498;
const TAM_APOIO2 = 42;
const CINZA_APOIO = '#6F6F7D';

const ICONES: Array<{Icone: IconeComp; selo: string; icone: string}> = [
  // Selo amarelo (não verde): círculo verde + balão lembraria a marca real.
  {Icone: IconeConversa, selo: COR.amarelo, icone: COR.tinta},
  {Icone: IconeCelular, selo: COR.tinta, icone: COR.branco},
  {Icone: IconeRobo, selo: COR.azul, icone: COR.branco},
  {Icone: IconeGlobo, selo: COR.rosa, icone: COR.branco},
];
const ROTACOES = [-3, 2.5, -2, 3];
const FASES = [0, 0.35, 0.7, 0.15];

// Formas no fundo, longe do texto (quase no mesmo lugar da cena 6, para a troca fluir).
// O círculo rosa fica alto e um pouco menor: mesmo no ponto mais baixo da
// flutuação sobra folga (≥35 px) até o canto do balão azul.
const FORMAS: Forma[] = [
  {tipo: 'circulo', cor: COR.rosa, x: 968, y: 176, tamanho: 150, amplitude: 18, periodo: 220, fase: 0.15},
  {tipo: 'bolinha', cor: COR.verde, x: 300, y: 215, tamanho: 44, amplitude: 14, periodo: 150, fase: 0.7},
  {tipo: 'quadrado', cor: COR.amarelo, x: 140, y: 1660, tamanho: 118, amplitude: 18, periodo: 240, fase: 0.4, giro: 0.3},
  {tipo: 'bolinha', cor: COR.rosa, x: 950, y: 1650, tamanho: 36, amplitude: 14, periodo: 180, fase: 0.25},
  {tipo: 'quadrado', cor: COR.amarelo, x: 1000, y: 935, tamanho: 42, amplitude: 10, periodo: 200, fase: 0.55, giro: -0.5},
  {tipo: 'bolinha', cor: COR.verde, x: 70, y: 1180, tamanho: 26, amplitude: 10, periodo: 160, fase: 0.9},
];

export const Cena7: React.FC = () => {
  const t = TEXTOS.cena7;
  return (
    <AbsoluteFill>
      <Fundo variante="claro" />
      {/* Variante local sem o salto de um quadro do FormasFlutuantes compartilhado. */}
      <FormasSemSalto formas={FORMAS} />

      {/* "Em português." num balão de fala azul. */}
      <BalaoTitulo
        texto={t.titulo}
        tempos={T_TITULO}
        inicio={Q_BALAO}
        topo={BALAO_TOPO}
        tamanho={TAM_TITULO}
        estilos={{1: {cor: COR.amarelo}}}
        riscosEm={T_TITULO[1] + 1}
      />

      {/* Pílulas em cascata (zigue-zague). */}
      {t.pilulas.map((nome, i) => {
        const lado = i % 2 === 0 ? -1 : 1;
        const ic = ICONES[i];
        return (
          <PilulaApp
            key={nome}
            texto={nome}
            inicio={T_PILULAS[i]}
            x={lado === -1 ? PILULAS_ESQ : PILULAS_DIR}
            ancora={lado === -1 ? 'esquerda' : 'direita'}
            cy={PILULAS_Y0 + i * PILULAS_PASSO}
            rotacao={ROTACOES[i]}
            lado={lado}
            corSelo={ic.selo}
            corIcone={ic.icone}
            Icone={ic.Icone}
            fase={FASES[i]}
            tamanho={TAM_PILULA}
          />
        );
      })}

      {/* "Grátis para o dia a dia." com destaque amarelo suave atrás da frase inteira. */}
      <div style={{position: 'absolute', left: 80, right: 80, top: APOIO1_TOPO, display: 'flex', justifyContent: 'center'}}>
        <div style={{position: 'relative', fontSize: TAM_APOIO1, lineHeight: 1.08}}>
          <Pincel
            cor={COR.amarelo}
            inicio={Q_PINCEL}
            duracao={DURACAO_PINCEL}
            opacidade={0.5}
            sobra={0.32}
            topo={0.12}
            base={-0.06}
            inclinacao={-1.2}
          />
          <div style={{position: 'relative'}}>
            <PalavraPorPalavra
              texto={t.apoio1}
              inicio={T_APOIO1[0]}
              tempos={T_APOIO1}
              tamanho={TAM_APOIO1}
              peso={PESO_APOIO}
              cor={COR.tinta}
              espacamentoLetras="-0.01em"
              intensidade={0.8}
            />
          </div>
        </div>
      </div>

      {/* "Para maiores de 18 anos." menor, em cinza. */}
      <div style={{position: 'absolute', left: 80, right: 80, top: APOIO2_TOPO, display: 'flex', justifyContent: 'center'}}>
        <PalavraPorPalavra
          texto={t.apoio2}
          inicio={T_APOIO2[0]}
          tempos={T_APOIO2}
          tamanho={TAM_APOIO2}
          peso={PESO_APOIO}
          cor={CINZA_APOIO}
          espacamentoLetras="-0.005em"
          intensidade={0.6}
        />
      </div>
    </AbsoluteFill>
  );
};
