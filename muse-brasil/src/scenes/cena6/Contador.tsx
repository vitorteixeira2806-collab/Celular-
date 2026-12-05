import React from 'react';
import {Easing, interpolate, spring, useVideoConfig} from 'remotion';
import {useQuadro} from '../../components/Cena';
import {COR, FONTE, PESO_TITULO} from '../../theme';
import {progressoContagem, Q_CONTA_FIM, Q_CONTADOR, valorContador} from './tempos';

// Contador grande "+N" (0 -> 20) com brilho azul que cresce durante a contagem,
// pop com mola ao chegar em 20 e onda azul de impacto.
// Cada caractere fica numa caixa de largura fixa (em "em"), então o número não
// "pula" de largura; quando passa a ter 2 dígitos, o grupo desliza com mola
// para recentralizar.
//
// Camadas (de trás para a frente): halo azul -> onda -> `children` (o confete
// entra aqui: fica atrás dos dígitos, mas por cima do halo, com as cores puras)
// -> BRILHO (os mesmos caracteres, transparentes, só com text-shadow) -> FRENTE
// (caracteres brancos/amarelo, sem sombra). Assim o brilho de um dígito nunca
// pinta por cima do dígito vizinho: todo glifo fica limpo sobre todos os brilhos.

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

const LARGURA_MAIS = 0.6; // em
const LARGURA_DIGITO = 0.62; // em
// Ajuste óptico (em em): o "+" afasta um pouco do número e o grupo todo vai um
// pouco para a esquerda, para o desenho visível ficar centrado em cx.
const AJUSTE_MAIS = -0.02; // em
const AJUSTE_GRUPO = -0.048; // em

/** Primeiro quadro em que o contador mostra `n` dígitos (procura determinística). */
const primeiroQuadroComDigitos = (n: number, final: number) => {
  for (let f = 0; f < 200; f++) {
    if (String(valorContador(f, final)).length >= n) return f;
  }
  return 0;
};

export const Contador: React.FC<{
  prefixo: string;
  final: number;
  cx: number; // centro horizontal (px)
  cy: number; // centro vertical da linha (px)
  tamanho: number; // font-size (px)
  /** Desenhado entre o halo e os dígitos (ex.: confete). */
  children?: React.ReactNode;
}> = ({prefixo, final, cx, cy, tamanho, children}) => {
  const frame = useQuadro();
  const {fps} = useVideoConfig();

  const valor = valorContador(frame, final);
  const digitos = String(valor).split('');
  const p = progressoContagem(frame);

  // Largura "visual" do número: começa com 1 dígito e cresce com mola quando
  // o número ganha o 2º dígito (o grupo desliza, não pula).
  const maxDigitos = String(final).length;
  let nDigitosSuave = 1;
  for (let n = 2; n <= maxDigitos; n++) {
    const q = primeiroQuadroComDigitos(n, final);
    nDigitosSuave += spring({frame: Math.max(0, frame - q), fps, config: {damping: 15, stiffness: 150, mass: 0.6}}) * (frame >= q ? 1 : 0);
  }
  const larguraGrupo = (LARGURA_MAIS + LARGURA_DIGITO * nDigitosSuave) * tamanho;

  // Entrada: pop do "+0".
  const fE = frame - Q_CONTADOR;
  const sE = spring({frame: Math.max(0, fE), fps, config: {damping: 11, stiffness: 170, mass: 0.7}});
  const escEntrada = interpolate(sE, [0, 1], [0.35, 1]);
  const opEntrada = interpolate(fE, [0, 3], [0, 1], clamp);

  // Cresce um pouco enquanto conta.
  const escConta = interpolate(p, [0, 1], [0.9, 1]);

  // Pop ao chegar em 20: sobe, passa um pouco para baixo e assenta.
  const fP = frame - Q_CONTA_FIM;
  const sP = spring({frame: Math.max(0, fP), fps, config: {damping: 9, stiffness: 210, mass: 0.55}});
  const bump = fP < 0 ? 0 : sP <= 1 ? Math.sin(Math.PI * sP) : -0.35 * Math.sin(Math.PI * Math.min(1, sP - 1));
  const escPop = 1 + 0.13 * bump;

  // Brilho azul: cresce com a contagem e dá um flash no 20, depois fica estável.
  const flash = fP < 0 ? 0 : Math.exp(-fP / 5);
  const g = p;
  const sombra = [
    `0 0 ${(10 + 14 * g + 16 * flash).toFixed(1)}px rgba(0,100,224,${(0.55 + 0.35 * g).toFixed(3)})`,
    `0 0 ${(34 + 40 * g + 50 * flash).toFixed(1)}px rgba(0,100,224,${(0.35 + 0.45 * g).toFixed(3)})`,
    `0 0 ${(80 + 60 * g).toFixed(1)}px rgba(0,100,224,${(0.15 + 0.35 * g + 0.2 * flash).toFixed(3)})`,
  ].join(', ');

  // Halo atrás do número.
  const opHalo = Math.min(1, (0.25 + 0.55 * g + 0.35 * flash) * opEntrada);

  // Onda de impacto (anel azul) ao chegar em 20.
  const pOnda = interpolate(fP, [0, 15], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const opOnda = fP < 0 ? 0 : interpolate(fP, [0, 2, 15], [0, 0.55, 0], clamp);

  const escala = escEntrada * escConta * escPop;

  const sombraMais = `0 0 ${(18 + 20 * flash).toFixed(1)}px rgba(255,217,0,${(0.3 + 0.25 * flash).toFixed(3)})`;
  const centro = cx + AJUSTE_GRUPO * tamanho;

  // Mesma caixa nas duas camadas (mesma posição, largura e transform).
  const linha = (camada: 'brilho' | 'frente') => {
    const brilho = camada === 'brilho';
    return (
      <div
        aria-hidden={brilho ? true : undefined}
        style={{
          position: 'absolute',
          left: centro - larguraGrupo / 2,
          top: cy - tamanho / 2,
          width: larguraGrupo,
          height: tamanho,
          display: 'flex',
          alignItems: 'center',
          fontFamily: FONTE,
          fontWeight: PESO_TITULO,
          fontSize: tamanho,
          lineHeight: 1,
          color: brilho ? 'transparent' : COR.branco,
          whiteSpace: 'nowrap',
          opacity: fE >= 0 ? opEntrada : 0,
          transform: `scale(${escala})`,
          transformOrigin: '50% 55%',
        }}
      >
        <span
          style={{
            display: 'inline-block',
            width: `${LARGURA_MAIS}em`,
            textAlign: 'center',
            flexShrink: 0,
            color: brilho ? 'transparent' : COR.amarelo,
            transform: `translate(${AJUSTE_MAIS}em, -0.02em)`,
            textShadow: brilho ? sombraMais : undefined,
          }}
        >
          {prefixo}
        </span>
        {digitos.map((d, i) => (
          <span
            key={`${digitos.length}-${i}`}
            style={{
              display: 'inline-block',
              width: `${LARGURA_DIGITO}em`,
              textAlign: 'center',
              flexShrink: 0,
              textShadow: brilho ? sombra : undefined,
            }}
          >
            {d}
          </span>
        ))}
      </div>
    );
  };

  return (
    <>
      {/* Halo azul (sem filtro de blur: só gradiente radial). */}
      <div
        style={{
          position: 'absolute',
          left: cx - 520,
          top: cy - 340,
          width: 1040,
          height: 680,
          borderRadius: '50%',
          background:
            'radial-gradient(ellipse at center, rgba(0,100,224,0.55) 0%, rgba(0,100,224,0.22) 38%, rgba(0,100,224,0) 70%)',
          opacity: opHalo,
          transform: `scale(${0.8 + 0.2 * escala})`,
        }}
      />

      {opOnda > 0 ? (
        <div
          style={{
            position: 'absolute',
            left: cx - 210,
            top: cy - 210,
            width: 420,
            height: 420,
            borderRadius: '50%',
            border: '7px solid #2F86FF',
            boxShadow: '0 0 34px rgba(0,100,224,0.8), inset 0 0 26px rgba(0,100,224,0.6)',
            boxSizing: 'border-box',
            opacity: opOnda,
            transform: `scale(${0.6 + 1.3 * pOnda})`,
          }}
        />
      ) : null}

      {children}

      {linha('brilho')}
      {linha('frente')}
    </>
  );
};
