import React from 'react';
import {AbsoluteFill, interpolate, spring, useVideoConfig} from 'remotion';
import {useQuadro} from '../components/Cena';
import {BARRA_STATUS, Celular, CELULAR_ALTURA_BASE, CELULAR_LARGURA_BASE} from '../components/Celular';
import {FormasFlutuantes, type Forma} from '../components/FormasFlutuantes';
import {Fundo} from '../components/Fundo';
import {PalavraPorPalavra} from '../components/PalavraPorPalavra';
import type {Sfx} from '../sfx';
import {TEXTOS} from '../textos';
import {COR, PESO_APOIO, PESO_TITULO} from '../theme';
import {ConfeteSelo} from './cena3/ConfeteSelo';
import {SeloOk} from './cena3/SeloOk';
import {centroSeloBarato, TelaCompra} from './cena3/TelaCompra';
import {Q_BARATO, Q_CARTOES, Q_CELULAR, Q_PAINEL, Q_SELO, T_APOIO, T_TITULO} from './cena3/tempos';

// CENA 3 (5 s, 150 quadros) — "Compara preços e compra."
// O celular entra inclinado em 3D (de baixo/direita) e endireita com mola; no app,
// o pedido aparece, três ofertas deslizam uma a uma, a mais barata ganha o selo
// verde com um confetinho, o painel de aprovação sobe e o "Aprovar" pulsa.
// Fora do celular, o selo "✓ com o seu OK" estoura no canto de baixo do aparelho.
//
// Legibilidade: título completo em 36 e fica até o corte; apoio completo em 108
// (= ultimoQuadroParaCompletar(150)); selo completo (check desenhado) em ~104.

// Quebras de linha só de layout (o texto visível não muda).
const quebrarDepois = (texto: string, n: number) => {
  const p = texto.split(' ');
  return `${p.slice(0, n).join(' ')}\n${p.slice(n).join(' ')}`;
};
const TITULO = quebrarDepois(TEXTOS.cena3.titulo, 2); // "Compara preços" / "e compra."
const APOIO = quebrarDepois(TEXTOS.cena3.apoio, 7); // "Antes de pagar ou mandar um e-mail," / "ele pede a sua aprovação."
const N_APOIO = TEXTOS.cena3.apoio.split(' ').length;

// Layout (px da cena). Área segura do texto: x 80..1000, y 120..1760.
const TITULO_TOPO = 150;
const TAM_TITULO = 112;
const FONE = {x: 540, y: 1000, largura: 530};
const APOIO_TOPO = 1612;
const TAM_APOIO = 48;
const SELO = {direita: 82, topo: 1464};

// Formas nas bordas, longe do título, do celular e do apoio.
const FORMAS: Forma[] = [
  {tipo: 'circulo', cor: COR.rosa, x: 1000, y: 640, tamanho: 180, amplitude: 22, periodo: 220, fase: 0.1},
  {tipo: 'quadrado', cor: COR.amarelo, x: 112, y: 1330, tamanho: 120, amplitude: 20, periodo: 240, fase: 0.4, giro: 0.35},
  {tipo: 'bolinha', cor: COR.verde, x: 150, y: 560, tamanho: 46, amplitude: 16, periodo: 150, fase: 0.7},
  {tipo: 'bolinha', cor: COR.rosa, x: 70, y: 1840, tamanho: 36, amplitude: 12, periodo: 180, fase: 0.25},
  {tipo: 'quadrado', cor: COR.amarelo, x: 985, y: 1160, tamanho: 50, amplitude: 12, periodo: 200, fase: 0.55, giro: -0.5},
  {tipo: 'bolinha', cor: COR.verde, x: 1010, y: 1830, tamanho: 28, amplitude: 10, periodo: 160, fase: 0.9},
];

export const sfxCena3: Sfx[] = [
  {quadro: 2, tipo: 'whoosh', volume: 0.5}, // celular girando para dentro
  {quadro: T_TITULO[0], tipo: 'pop'},
  {quadro: Q_CARTOES[0], tipo: 'pop', volume: 0.7},
  {quadro: Q_BARATO, tipo: 'ding'},
  {quadro: Q_PAINEL, tipo: 'pop', volume: 0.6},
  {quadro: Q_SELO, tipo: 'ding'},
];

/** Posição e inclinação do celular em cada quadro. */
const useMovimentoCelular = () => {
  const frame = useQuadro();
  const {fps} = useVideoConfig();
  const f = frame - Q_CELULAR;
  const sPos = spring({frame: Math.max(0, f), fps, config: {damping: 14, stiffness: 85, mass: 1}});
  const sRot = spring({frame: Math.max(0, f - 2), fps, config: {damping: 11, stiffness: 50, mass: 1}});
  const ocioso = interpolate(frame, [28, 46], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const flutua = Math.sin((frame - 28) / 21) * 7 * ocioso;
  return {
    x: FONE.x + 340 * (1 - sPos),
    y: FONE.y + 620 * (1 - sPos) + flutua,
    rotX: 18 * (1 - sRot) + Math.sin(frame / 31) * 1.2 * ocioso,
    rotY: 30 * (1 - sRot) + Math.sin(frame / 26) * 2.2 * ocioso,
    rotZ: -8 * (1 - sRot) + Math.sin(frame / 37) * 0.6 * ocioso,
    escala: interpolate(sPos, [0, 1], [0.92, 1]),
  };
};

export const Cena3: React.FC = () => {
  const frame = useQuadro();
  const fone = useMovimentoCelular();
  const e = (FONE.largura * fone.escala) / CELULAR_LARGURA_BASE;

  // Origem do confete: o selo "Mais barato" convertido para px da cena
  // (no quadro 60 o celular já está reto; só a flutuação muda).
  const selo = centroSeloBarato();
  const origemConfete = {
    x: fone.x + (22 + selo.x - CELULAR_LARGURA_BASE / 2) * e,
    y: fone.y + (22 + BARRA_STATUS + selo.y - CELULAR_ALTURA_BASE / 2) * e,
  };

  const flutuaTitulo = Math.sin((frame - 36) / 20) * 3 * interpolate(frame, [36, 50], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});

  return (
    <AbsoluteFill>
      <Fundo variante="claro" />
      <FormasFlutuantes formas={FORMAS} />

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
        <PalavraPorPalavra
          texto={TITULO}
          inicio={T_TITULO[0]}
          tempos={T_TITULO}
          tamanho={TAM_TITULO}
          alturaLinha={1.04}
          estilos={{3: {pincel: COR.amarelo, pincelAtraso: 3, pincelDuracao: 9}}}
        />
      </div>

      {/* Celular */}
      <Celular
        x={fone.x}
        y={fone.y}
        largura={FONE.largura * fone.escala}
        rotX={fone.rotX}
        rotY={fone.rotY}
        rotZ={fone.rotZ}
        perspectiva={1800}
      >
        <TelaCompra />
      </Celular>

      {/* Confetinho saindo do selo "Mais barato" */}
      <ConfeteSelo
        inicio={Q_BARATO + 1}
        origem={origemConfete}
        raioX={100 * e}
        raioY={22 * e}
        quantidade={26}
        forca={21}
        direcao={-45}
        abertura={210}
        tamanho={15}
        vida={30}
        gravidade={0.7}
      />

      {/* Selo "✓ com o seu OK" sobre o canto de baixo à direita do celular */}
      <div style={{position: 'absolute', right: SELO.direita, top: SELO.topo}}>
        <SeloOk inicio={Q_SELO} />
      </div>

      {/* Apoio */}
      <div style={{position: 'absolute', left: 80, right: 80, top: APOIO_TOPO, display: 'flex', justifyContent: 'center'}}>
        <PalavraPorPalavra
          texto={APOIO}
          inicio={T_APOIO[0]}
          tempos={T_APOIO}
          tamanho={TAM_APOIO}
          peso={PESO_APOIO}
          alturaLinha={1.12}
          espacamentoLetras="-0.01em"
          intensidade={0.75}
          estilos={{[N_APOIO - 1]: {peso: PESO_TITULO, cor: COR.azul}}}
        />
      </div>
    </AbsoluteFill>
  );
};
