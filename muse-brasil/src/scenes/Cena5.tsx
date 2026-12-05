import React from 'react';
import {AbsoluteFill, interpolate, spring, useVideoConfig} from 'remotion';
import {useQuadro} from '../components/Cena';
import {Celular, CELULAR_ALTURA_BASE, CELULAR_LARGURA_BASE} from '../components/Celular';
import {FormasFlutuantes, type Forma} from '../components/FormasFlutuantes';
import {Fundo} from '../components/Fundo';
import {PalavraPorPalavra} from '../components/PalavraPorPalavra';
import type {Sfx} from '../sfx';
import {TEXTOS} from '../textos';
import {COR, PESO_APOIO, PESO_TITULO} from '../theme';
import {Engrenagens} from './cena5/Engrenagens';
import {NotificacaoFlutuante} from './cena5/Notificacao';
import {PAPEL_DE_PAREDE, statusClaroEm, TelaFormulario} from './cena5/TelaFormulario';
import {Q_CELULAR, Q_CHECK, Q_FECHA, Q_NOTIF, T_APOIO, T_TITULO} from './cena5/tempos';

// CENA 5 (4 s, 120 quadros) — "Preenche formulários."
// Fundo escuro. O celular sobe com mola; o formulário se preenche sozinho
// (digitação rápida com cursor piscando e contorno azul no campo em foco),
// o "Enviar" é apertado e tudo vira um check verde gigante com "Enviado!".
// Depois o app fecha (a janela encolhe para o ícone na tela inicial) e a
// notificação desce: o Muse seguiu trabalhando. Engrenagens engrenadas giram
// ao lado do celular a cena toda.
//
// Legibilidade: título completo em 21 e fica até o corte; apoio completo em 74
// (<= ultimoQuadroParaCompletar(120) = 78); notificação assentada em ~77.

// Quebras de linha só de layout (o texto visível não muda).
const quebrarDepois = (texto: string, n: number) => {
  const p = texto.split(' ');
  return `${p.slice(0, n).join(' ')}\n${p.slice(n).join(' ')}`;
};
const TITULO = quebrarDepois(TEXTOS.cena5.titulo, 1); // "Preenche" / "formulários."
const APOIO = quebrarDepois(TEXTOS.cena5.apoio, 4); // "E segue trabalhando mesmo" / "com o app fechado."
const N_APOIO = TEXTOS.cena5.apoio.split(' ').length;

// Layout (px da cena). Área segura do texto: x 80..1000, y 120..1760.
const TITULO_TOPO = 146;
const TAM_TITULO = 116;
const FONE = {x: 440, y: 1004, largura: 520};
const ENGRENAGENS = {x: 822, y: 1290};
// Notificação: só um pouco mais larga que o aparelho (~20 px de cada lado), logo abaixo da barra de status.
const NOTIF = {largura: 560, abaixoDoTopo: 92};
const APOIO_TOPO = 1598;
const TAM_APOIO = 50;

// Formas nas bordas, longe do título, do celular, das engrenagens e do apoio.
const FORMAS: Forma[] = [
  {tipo: 'circulo', cor: COR.rosa, x: 52, y: 980, tamanho: 150, amplitude: 18, periodo: 220, fase: 0.15},
  {tipo: 'quadrado', cor: COR.amarelo, x: 990, y: 560, tamanho: 96, amplitude: 16, periodo: 240, fase: 0.4, giro: 0.35},
  {tipo: 'bolinha', cor: COR.verde, x: 118, y: 470, tamanho: 40, amplitude: 14, periodo: 150, fase: 0.7},
  {tipo: 'bolinha', cor: COR.amarelo, x: 104, y: 1420, tamanho: 30, amplitude: 12, periodo: 170, fase: 0.35},
  {tipo: 'bolinha', cor: COR.rosa, x: 1012, y: 1548, tamanho: 34, amplitude: 12, periodo: 180, fase: 0.25},
  {tipo: 'quadrado', cor: COR.amarelo, x: 80, y: 1830, tamanho: 48, amplitude: 10, periodo: 200, fase: 0.55, giro: -0.5},
  {tipo: 'bolinha', cor: COR.verde, x: 1010, y: 1850, tamanho: 26, amplitude: 10, periodo: 160, fase: 0.9},
];

export const sfxCena5: Sfx[] = [
  {quadro: T_TITULO[0], tipo: 'pop'},
  {quadro: T_APOIO[0], tipo: 'pop', volume: 0.5},
  {quadro: Q_CHECK, tipo: 'ding'},
  {quadro: Q_FECHA, tipo: 'whoosh', volume: 0.55},
  {quadro: Q_NOTIF, tipo: 'pop', volume: 0.8},
];

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

/** Posição e giro do celular em cada quadro. */
const useMovimentoCelular = () => {
  const frame = useQuadro();
  const {fps} = useVideoConfig();
  const f = frame - Q_CELULAR;
  const s = spring({frame: Math.max(0, f), fps, config: {damping: 13, stiffness: 110, mass: 0.9}});
  const ocioso = interpolate(frame, [16, 30], [0, 1], clamp);
  const flutua = Math.sin((frame - 16) / 18) * 6 * ocioso;
  // Pulinho quando vira check e "vibrada" quando chega a notificação.
  const fC = frame - Q_CHECK;
  const pulo = fC >= 0 && fC < 12 ? Math.sin((fC / 12) * Math.PI) : 0;
  const fN = frame - Q_NOTIF;
  const vibra = fN >= 0 && fN < 14 ? Math.sin(fN * 2.4) * (1 - fN / 14) : 0;
  return {
    x: FONE.x + 6 * vibra,
    y: FONE.y + 760 * (1 - s) + flutua - 10 * pulo,
    rotZ: -7 * (1 - s) + Math.sin(frame / 29) * 0.8 * ocioso + 1.4 * vibra,
    escala: interpolate(s, [0, 1], [0.9, 1]) + 0.015 * pulo,
  };
};

export const Cena5: React.FC = () => {
  const frame = useQuadro();
  const fone = useMovimentoCelular();
  const flutuaTitulo = Math.sin((frame - 21) / 20) * 3 * interpolate(frame, [21, 34], [0, 1], clamp);
  const flutuaEngr = Math.sin(frame / 24) * 5;

  return (
    <AbsoluteFill>
      <Fundo variante="escuro" />
      <FormasFlutuantes formas={FORMAS} />

      {/* Brilho azul atrás do celular (separa o aparelho escuro do fundo escuro).
          Faz parte do fundo: já está inteiro desde o início da transição. */}
      <div
        style={{
          position: 'absolute',
          left: FONE.x - 520,
          top: FONE.y - 700,
          width: 1040,
          height: 1400,
          background: 'radial-gradient(closest-side, rgba(0,100,224,0.34) 0%, rgba(0,100,224,0.12) 55%, rgba(0,100,224,0) 100%)',
        }}
      />

      {/* Engrenagens: atrás da borda direita do celular. */}
      <Engrenagens centro={ENGRENAGENS} deslocY={flutuaEngr} />

      {/* Celular */}
      <Celular
        x={fone.x}
        y={fone.y}
        largura={FONE.largura * fone.escala}
        rotZ={fone.rotZ}
        fundoTela={PAPEL_DE_PAREDE}
        statusClaro={statusClaroEm(frame)}
      >
        <TelaFormulario />
      </Celular>

      {/* Notificação "saltando" do celular fechado */}
      <NotificacaoFlutuante
        x={fone.x}
        topo={fone.y - (CELULAR_ALTURA_BASE / 2) * (FONE.largura / CELULAR_LARGURA_BASE) + NOTIF.abaixoDoTopo}
        largura={NOTIF.largura}
      />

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
          cor={COR.branco}
          alturaLinha={1.04}
          estilos={{1: {pincel: COR.azul, pincelAtraso: 3, pincelDuracao: 10}}}
        />
      </div>

      {/* Apoio */}
      <div style={{position: 'absolute', left: 80, right: 80, top: APOIO_TOPO, display: 'flex', justifyContent: 'center'}}>
        <PalavraPorPalavra
          texto={APOIO}
          inicio={T_APOIO[0]}
          tempos={T_APOIO}
          tamanho={TAM_APOIO}
          peso={PESO_APOIO}
          cor={COR.cinzaClaro}
          alturaLinha={1.14}
          espacamentoLetras="-0.01em"
          intensidade={0.75}
          estilos={{[N_APOIO - 1]: {peso: PESO_TITULO, cor: COR.verde}}}
        />
      </div>
    </AbsoluteFill>
  );
};
