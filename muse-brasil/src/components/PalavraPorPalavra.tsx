import React from 'react';
import {interpolate, spring, useVideoConfig} from 'remotion';
import {COR, FONTE, PESO_TITULO} from '../theme';
import {ASSENTAR, QUADROS_POR_COLCHEIA} from '../timing';
import {useQuadro} from './Cena';
import {Pincel} from './Pincel';

// Animação por PALAVRA inteira com spring (nunca letra por letra).

export type EstiloPalavra = {
  cor?: string;
  /** Cor do destaque de pincel que passa por trás da palavra. */
  pincel?: string;
  /** Quadros depois do pop da palavra até o pincel começar (padrão 3). */
  pincelAtraso?: number;
  /** Duração da passada do pincel (padrão 10). */
  pincelDuracao?: number;
  peso?: number;
  escala?: number; // multiplica o tamanho da fonte da palavra
};

export type SaidaTexto = {
  inicio: number; // quadro local
  duracao?: number; // padrão 8
  tipo?: 'fade' | 'subir' | 'encolher';
};

/** Separa o texto em palavras; "\n" vira quebra de linha forçada. */
export const separarPalavras = (texto: string) =>
  texto
    .replace(/\n/g, ' \n ')
    .split(' ')
    .filter((p) => p.length > 0);

/** Quadro local do pop de cada palavra (arredondado para a grade de 30 fps). */
export const temposDasPalavras = (
  texto: string,
  inicio: number,
  intervalo: number = QUADROS_POR_COLCHEIA,
): number[] => {
  const palavras = separarPalavras(texto).filter((p) => p !== '\n');
  return palavras.map((_, i) => Math.round(inicio + i * intervalo));
};

/** Quadro em que a frase inteira está completa (última palavra assentada). */
export const fimDaFrase = (texto: string, inicio: number, intervalo: number = QUADROS_POR_COLCHEIA) => {
  const t = temposDasPalavras(texto, inicio, intervalo);
  return t[t.length - 1] + ASSENTAR;
};

type Props = {
  texto: string;
  inicio: number;
  /** Quadros entre palavras (padrão 7,5 = uma colcheia a 120 BPM). */
  intervalo?: number;
  /** Alternativa a inicio/intervalo: quadro de cada palavra (sem contar "\n"). */
  tempos?: number[];
  tamanho: number;
  peso?: number;
  cor?: string;
  alinhamento?: 'center' | 'left' | 'right';
  alturaLinha?: number;
  espacamentoLetras?: string; // ex.: '-0.03em'
  /** Estilo por índice da palavra (0 = primeira, sem contar "\n"). */
  estilos?: Record<number, EstiloPalavra>;
  saida?: SaidaTexto;
  larguraMax?: number;
  /** Intensidade do pop (1 = padrão; 0.7 = mais contido). */
  intensidade?: number;
  style?: React.CSSProperties;
};

export const PalavraPorPalavra: React.FC<Props> = ({
  texto,
  inicio,
  intervalo = QUADROS_POR_COLCHEIA,
  tempos,
  tamanho,
  peso = PESO_TITULO,
  cor = COR.tinta,
  alinhamento = 'center',
  alturaLinha = 1.08,
  espacamentoLetras = '-0.03em',
  estilos = {},
  saida,
  larguraMax,
  intensidade = 1,
  style,
}) => {
  const frame = useQuadro();
  const {fps} = useVideoConfig();
  const tokens = separarPalavras(texto);
  const t = tempos ?? temposDasPalavras(texto, inicio, intervalo);

  // Saída da frase inteira (opcional).
  let opSaida = 1;
  let ySaida = 0;
  let escSaida = 1;
  if (saida) {
    const d = saida.duracao ?? 8;
    const p = interpolate(frame, [saida.inicio, saida.inicio + d], [0, 1], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
    });
    opSaida = 1 - p;
    if (saida.tipo === 'subir') ySaida = -60 * p;
    if (saida.tipo === 'encolher') escSaida = 1 - 0.15 * p;
  }

  const justify = alinhamento === 'center' ? 'center' : alinhamento === 'left' ? 'flex-start' : 'flex-end';

  let idx = -1;
  return (
    <div
      style={{
        display: 'flex',
        flexWrap: 'wrap',
        justifyContent: justify,
        alignItems: 'baseline',
        columnGap: '0.26em',
        rowGap: `${(alturaLinha - 1) * tamanho}px`,
        fontFamily: FONTE,
        fontWeight: peso,
        fontSize: tamanho,
        lineHeight: alturaLinha,
        letterSpacing: espacamentoLetras,
        color: cor,
        maxWidth: larguraMax,
        opacity: opSaida,
        transform: `translateY(${ySaida}px) scale(${escSaida})`,
        ...style,
      }}
    >
      {tokens.map((tok, k) => {
        if (tok === '\n') {
          return <div key={`br${k}`} style={{flexBasis: '100%', height: 0}} />;
        }
        idx += 1;
        const i = idx;
        const quando = t[Math.min(i, t.length - 1)];
        const est = estilos[i] ?? {};
        const f = frame - quando;
        const s = spring({
          frame: Math.max(0, f),
          fps,
          config: {damping: 10, stiffness: 190, mass: 0.6},
        });
        const visivel = f >= 0;
        const k1 = intensidade;
        const escala = interpolate(s, [0, 1], [1 - 0.7 * k1, 1]);
        const y = interpolate(s, [0, 1], [0.45 * k1, 0]);
        const rot = interpolate(s, [0, 1], [-7 * k1, 0]);
        const op = interpolate(f, [0, 3], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
        return (
          <span
            key={k}
            style={{
              display: 'inline-block',
              position: 'relative',
              whiteSpace: 'pre',
              color: est.cor ?? cor,
              fontWeight: est.peso ?? peso,
              fontSize: est.escala ? `${est.escala}em` : undefined,
              opacity: visivel ? op : 0,
              transform: `translateY(${y}em) scale(${escala}) rotate(${rot}deg)`,
              transformOrigin: '50% 85%',
            }}
          >
            {est.pincel ? (
              <Pincel
                cor={est.pincel}
                inicio={quando + (est.pincelAtraso ?? 3)}
                duracao={est.pincelDuracao ?? 10}
              />
            ) : null}
            <span style={{position: 'relative'}}>{tok}</span>
          </span>
        );
      })}
    </div>
  );
};
