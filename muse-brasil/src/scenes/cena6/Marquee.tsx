import React from 'react';
import {spring, useVideoConfig} from 'remotion';
import {useQuadro} from '../../components/Cena';
import {COR, FONTE, LARGURA, PESO_TITULO} from '../../theme';

// Faixa infinita de pílulas com os nomes das marcas (texto simples, sem logotipos).
// A faixa tem 4 cópias idênticas do conteúdo e anda em porcentagem da própria
// largura (1 cópia = 25%), então o laço é perfeito, sem salto nem buraco,
// qualquer que seja a largura real do texto. Máscaras suaves nas bordas: as
// pílulas nunca aparecem cortadas e nenhum texto fica fora de x 80..1000.
//
// A ordem das marcas em cada fileira e a fase inicial (faseInicial) foram
// escolhidas para que a passada de 3 s de cada fileira mostre marcas diferentes
// (veja Cena6.tsx). Velocidade e fase usam a largura estimada de uma cópia.

const CORES_PONTO = [COR.azul, COR.amarelo, COR.rosa, COR.verde];
const COPIAS = 4;

export const ALTURA_PILULA = 86;
export const TAM_MARCA = 42;
const VAO = 16;
const PONTO = 14;

// Transparente 0–80 px, rampa 80→150, opaco 150–930, rampa 930→1000.
const MASCARA =
  'linear-gradient(90deg, rgba(0,0,0,0) 0px, rgba(0,0,0,0) 80px, #000 150px, #000 930px, rgba(0,0,0,0) 1000px, rgba(0,0,0,0) 1080px)';

const PilulaMarca: React.FC<{nome: string; cor: string}> = ({nome, cor}) => (
  <div
    style={{
      display: 'inline-flex',
      alignItems: 'center',
      gap: 14,
      height: ALTURA_PILULA,
      padding: '0 30px 0 26px',
      marginRight: VAO,
      boxSizing: 'border-box',
      borderRadius: 999,
      background: '#1A1B33',
      border: '2px solid rgba(255,255,255,0.13)',
      boxShadow: '0 12px 26px rgba(0,0,0,0.28)',
      fontFamily: FONTE,
      fontWeight: PESO_TITULO,
      fontSize: TAM_MARCA,
      lineHeight: 1,
      letterSpacing: '-0.01em',
      color: COR.branco,
      whiteSpace: 'nowrap',
      flexShrink: 0,
    }}
  >
    <div style={{width: PONTO, height: PONTO, borderRadius: '50%', background: cor, flexShrink: 0}} />
    <span>{nome}</span>
  </div>
);

export const FaixaMarcas: React.FC<{
  marcas: readonly string[];
  top: number;
  /** 1 = anda para a esquerda, -1 = anda para a direita. */
  sentido: 1 | -1;
  /** Velocidade de cruzeiro em px por quadro. */
  velocidade?: number;
  /** Largura estimada de UMA cópia (px): converte velocidade e fase em %. */
  larguraEstimada: number;
  /** Deslocamento inicial do laço (px, no sentido do movimento). */
  faseInicial?: number;
  /** Quadro local em que a faixa começa a entrar (desliza a partir do lado de onde vem). */
  entradaEm?: number;
  /** Deslocamento inicial da entrada (px). */
  entradaDistancia?: number;
  /** Desloca o padrão de cores dos pontos. */
  corInicial?: number;
}> = ({
  marcas,
  top,
  sentido,
  velocidade = 3.8,
  larguraEstimada,
  faseInicial = 0,
  entradaEm = -6,
  entradaDistancia = 300,
  corInicial = 0,
}) => {
  const frame = useQuadro();
  const {fps} = useVideoConfig();

  // Movimento contínuo: fração de uma cópia, sempre em 0..1.
  const bruto = (frame * velocidade + faseInicial) / larguraEstimada;
  const frac = ((bruto % 1) + 1) % 1;
  // Para a esquerda: -1 -> -2 cópias; para a direita: -2 -> -1 cópia (em % da faixa).
  const pct = sentido === 1 ? -((1 + frac) / COPIAS) * 100 : -((2 - frac) / COPIAS) * 100;

  // Entrada: deslize curto do lado de onde a faixa vem, com mola sem overshoot.
  // Já está andando no quadro 0 (~26 px/quadro, ainda sob a transição), cai para
  // ~11 em 10, ~5 em 20 e fica na velocidade de cruzeiro (~4) a partir de ~30:
  // as faixas não disputam a atenção com o contador.
  const sEnt = spring({frame: Math.max(0, frame - entradaEm), fps, config: {damping: 22, stiffness: 40, mass: 1}});
  const desloc = sentido * entradaDistancia * (1 - sEnt);

  const copia = (k: number) =>
    marcas.map((m, i) => (
      <PilulaMarca key={`${k}-${i}`} nome={m} cor={CORES_PONTO[(i + corInicial) % CORES_PONTO.length]} />
    ));

  return (
    <div
      style={{
        position: 'absolute',
        left: 0,
        top: top - 24,
        width: LARGURA,
        height: ALTURA_PILULA + 72,
        overflow: 'hidden',
        WebkitMaskImage: MASCARA,
        maskImage: MASCARA,
      }}
    >
      <div
        style={{
          position: 'absolute',
          left: 0,
          top: 24,
          display: 'flex',
          width: 'max-content',
          transform: `translateX(calc(${pct.toFixed(4)}% + ${desloc.toFixed(2)}px))`,
        }}
      >
        {Array.from({length: COPIAS}).map((_, k) => (
          <React.Fragment key={k}>{copia(k)}</React.Fragment>
        ))}
      </div>
    </div>
  );
};
