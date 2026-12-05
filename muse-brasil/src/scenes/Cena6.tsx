import React from 'react';
import {AbsoluteFill} from 'remotion';
import {Confete} from '../components/Confete';
import {FormasFlutuantes, type Forma} from '../components/FormasFlutuantes';
import {Fundo} from '../components/Fundo';
import {PalavraPorPalavra} from '../components/PalavraPorPalavra';
import type {Sfx} from '../sfx';
import {TEXTOS} from '../textos';
import {COR, PESO_APOIO} from '../theme';
import {Contador} from './cena6/Contador';
import {ALTURA_PILULA, FaixaMarcas} from './cena6/Marquee';
import {PincelEscuro} from './cena6/PincelEscuro';
import {Q_CONTA_FIM, Q_CONTADOR, Q_PINCEL, T_APOIO, T_ROTULO} from './cena6/tempos';

// CENA 6 (3 s, 90 quadros) — "Parceiros".
// Contador "+0 -> +20" com brilho azul (conta de 4 a 30, sem passar de 20), pop e
// confete leve ao chegar em +20. "parceiros no Brasil" entra quase em semicolcheias
// (8, 12, 15 -> completo em 25), duas faixas de marcas andam em sentidos opostos
// e "E mais marcas em breve." entra de 23 a 38 (completo em 48 = limite).
// De 48 até o corte tudo fica parado: só as faixas e as formas seguem andando.

export const sfxCena6: Sfx[] = [
  {quadro: Q_CONTADOR, tipo: 'pop'},
  {quadro: T_ROTULO[0], tipo: 'pop', volume: 0.5},
  {quadro: T_APOIO[0], tipo: 'pop', volume: 0.7},
  {quadro: Q_CONTA_FIM, tipo: 'ding'},
];

// Layout (px). Área segura do texto: x 80..1000, y 120..1760.
const CONTADOR_CY = 575;
const TAM_CONTADOR = 260;
const ROTULO_TOPO = 772;
const TAM_ROTULO = 80;
const FAIXA1_TOPO = 1022;
const FAIXA2_TOPO = FAIXA1_TOPO + ALTURA_PILULA + 26;
const APOIO_TOPO = 1404;
const TAM_APOIO = 54;

// "parceiros no" + "Brasil" (a última palavra ganha o pincel amarelo, mais alto que
// o padrão para cobrir as ascendentes do "B" e do "l"). O texto visível é o mesmo.
const PALAVRAS_ROTULO = TEXTOS.cena6.contadorRotulo.split(' ');
const ROTULO_INICIO = PALAVRAS_ROTULO.slice(0, -1).join(' ');
const ROTULO_FIM = PALAVRAS_ROTULO[PALAVRAS_ROTULO.length - 1];

// Marcas (texto exato de TEXTOS, só a ORDEM muda). As faixas entram com um
// deslize curto (300 px, assenta em ~0,6 s) e seguem a ~4 px/quadro, então cada
// fileira mostra no máximo 4 nomes inteiros nos 3 s. A fase de cada fileira foi
// escolhida (simulação quadro a quadro com as larguras reais das pílulas) para
// que as 7 do varejo fiquem inteiras e nítidas (texto todo dentro da área opaca
// 150..930 da máscara) por 0,75 s ou mais entre 6 e 84, com 6 delas no trecho
// parado (48–84): Renner, Avon, Magalu / Boticário, Natura, Carrefour. As outras
// marcas aparecem só em parte, nas bordas.
// Índices em TEXTOS.cena6.marcas:
//  0 Shopee, 1 Renner, 2 Boticário, 3 Natura, 4 Avon, 5 Carrefour, 6 Magalu,
//  7 Decolar, 8 CVC, 9 Localiza, 10 Movida, 11 Kavak, 12 Ticketmaster.
const MARCAS = TEXTOS.cena6.marcas;
const FILEIRA1 = [0, 1, 4, 6, 8, 9, 11].map((i) => MARCAS[i]);
const FILEIRA2 = [2, 3, 5, 7, 12, 10].map((i) => MARCAS[i]);
// Largura estimada de uma cópia de cada fileira (Inter 800, 42 px, pílula + vão).
const LARGURA_FILEIRA1 = 1676;
const LARGURA_FILEIRA2 = 1726;

// Formas no fundo, longe do texto. As grandes ficam menores e mais opacas (0,7)
// para a cor continuar limpa sobre o escuro; as pequenas ficam em 0,5.
const FORMAS: Forma[] = [
  {tipo: 'circulo', cor: COR.rosa, x: 960, y: 240, tamanho: 120, amplitude: 20, periodo: 220, fase: 0.15, opacidade: 0.7},
  {tipo: 'bolinha', cor: COR.verde, x: 130, y: 300, tamanho: 44, amplitude: 14, periodo: 150, fase: 0.7, opacidade: 0.5},
  {tipo: 'quadrado', cor: COR.amarelo, x: 140, y: 1650, tamanho: 84, amplitude: 18, periodo: 240, fase: 0.4, giro: 0.3, opacidade: 0.7},
  {tipo: 'bolinha', cor: COR.rosa, x: 950, y: 1640, tamanho: 36, amplitude: 14, periodo: 180, fase: 0.25, opacidade: 0.5},
  {tipo: 'quadrado', cor: COR.amarelo, x: 1010, y: 935, tamanho: 40, amplitude: 10, periodo: 200, fase: 0.55, giro: -0.5, opacidade: 0.5},
  {tipo: 'bolinha', cor: COR.verde, x: 62, y: 1340, tamanho: 26, amplitude: 10, periodo: 160, fase: 0.9, opacidade: 0.5},
];

export const Cena6: React.FC = () => {
  return (
    <AbsoluteFill>
      <Fundo variante="escuro" />
      <FormasFlutuantes formas={FORMAS} />

      <Contador
        prefixo={TEXTOS.cena6.contadorPrefixo}
        final={TEXTOS.cena6.contadorFinal}
        cx={540}
        cy={CONTADOR_CY}
        tamanho={TAM_CONTADOR}
      >
        {/* Confete leve saindo de trás do número quando chega em +20: por cima do
            halo azul (cores puras), por baixo dos dígitos. */}
        <Confete
          inicio={Q_CONTA_FIM}
          quantidade={40}
          origem={{x: 540, y: CONTADOR_CY}}
          forca={40}
          tamanho={22}
          vida={24}
          gravidade={0.8}
          semente="cena6"
        />
      </Contador>

      {/* "parceiros no Brasil" */}
      <div
        style={{
          position: 'absolute',
          left: 80,
          right: 80,
          top: ROTULO_TOPO,
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'flex-start',
          columnGap: Math.round(TAM_ROTULO * 0.42),
        }}
      >
        <PalavraPorPalavra
          texto={ROTULO_INICIO}
          inicio={T_ROTULO[0]}
          tempos={T_ROTULO.slice(0, -1)}
          tamanho={TAM_ROTULO}
          cor={COR.branco}
          // Pop um pouco mais contido e mais espaço entre as palavras: no
          // overshoot, "parceiros" (palavra longa) cresce e encostaria em "no".
          intensidade={0.75}
          style={{columnGap: '0.34em'}}
        />
        <div style={{position: 'relative', fontSize: TAM_ROTULO}}>
          {/* Variante local para fundo escuro: sem fiapos semitransparentes. */}
          {/* Pincel um pouco maior e pop mais contido: no overshoot, "Brasil" (escuro)
              não pode sair do amarelo, senão some no fundo escuro. */}
          <PincelEscuro cor={COR.amarelo} inicio={Q_PINCEL} duracao={8} topo={-0.2} base={-0.08} sobra={0.3} />
          <PalavraPorPalavra
            texto={ROTULO_FIM}
            inicio={T_ROTULO[T_ROTULO.length - 1]}
            tempos={T_ROTULO.slice(-1)}
            tamanho={TAM_ROTULO}
            cor={COR.escuro}
            intensidade={0.4}
            style={{position: 'relative'}}
          />
        </div>
      </div>

      {/* Marcas: duas faixas em sentidos opostos. */}
      <FaixaMarcas
        marcas={FILEIRA1}
        top={FAIXA1_TOPO}
        sentido={1}
        velocidade={4}
        larguraEstimada={LARGURA_FILEIRA1}
        faseInicial={-228}
      />
      <FaixaMarcas
        marcas={FILEIRA2}
        top={FAIXA2_TOPO}
        sentido={-1}
        velocidade={3.8}
        larguraEstimada={LARGURA_FILEIRA2}
        faseInicial={-114}
        corInicial={2}
      />

      {/* "E mais marcas em breve." */}
      <div style={{position: 'absolute', left: 80, right: 80, top: APOIO_TOPO, display: 'flex', justifyContent: 'center'}}>
        <PalavraPorPalavra
          texto={TEXTOS.cena6.apoio}
          inicio={T_APOIO[0]}
          tempos={T_APOIO}
          tamanho={TAM_APOIO}
          peso={PESO_APOIO}
          cor="#E4E4EE"
          espacamentoLetras="-0.01em"
          intensidade={0.8}
          style={{columnGap: '0.3em'}}
        />
      </div>
    </AbsoluteFill>
  );
};
