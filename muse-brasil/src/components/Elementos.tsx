import React from 'react';
import {Easing, interpolate, spring, useVideoConfig} from 'remotion';
import {COR, FONTE, PESO_TITULO} from '../theme';
import {useQuadro} from './Cena';

/** Pílula arredondada (com ícone opcional à esquerda). */
export const Pilula: React.FC<{
  children: React.ReactNode;
  fundo?: string;
  cor?: string;
  tamanho?: number; // font-size
  peso?: number;
  icone?: React.ReactNode;
  borda?: string;
  sombra?: boolean;
  style?: React.CSSProperties;
}> = ({children, fundo = COR.azul, cor = COR.branco, tamanho = 40, peso = PESO_TITULO, icone, borda, sombra = true, style}) => (
  <div
    style={{
      display: 'inline-flex',
      alignItems: 'center',
      gap: '0.4em',
      padding: '0.42em 0.9em',
      borderRadius: 999,
      background: fundo,
      color: cor,
      fontFamily: FONTE,
      fontWeight: peso,
      fontSize: tamanho,
      lineHeight: 1,
      letterSpacing: '-0.01em',
      whiteSpace: 'nowrap',
      border: borda,
      boxShadow: sombra ? '0 14px 30px rgba(11,11,26,0.16)' : undefined,
      ...style,
    }}
  >
    {icone}
    <span>{children}</span>
  </div>
);

/** Ícone de check desenhado (SVG) — use no lugar do glifo "✓", que a Inter não tem. */
export const IconeCheck: React.FC<{tamanho?: number; cor?: string; espessura?: number; progresso?: number}> = ({
  tamanho = 40,
  cor = COR.branco,
  espessura = 4,
  progresso = 1,
}) => {
  const comprimento = 30;
  return (
    <svg width={tamanho} height={tamanho} viewBox="0 0 24 24" style={{flexShrink: 0}}>
      <path
        d="M4.5 12.5 L10 18 L19.5 6.5"
        fill="none"
        stroke={cor}
        strokeWidth={espessura * (24 / tamanho) * 1.6}
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeDasharray={comprimento}
        strokeDashoffset={comprimento * (1 - progresso)}
      />
    </svg>
  );
};

/** Check animado: círculo entra com spring e o traço do check se desenha. */
export const CheckAnimado: React.FC<{
  inicio: number; // quadro local
  tamanho?: number;
  corFundo?: string;
  corCheck?: string;
  semCirculo?: boolean;
  /** Anel que expande ao completar (feedback). */
  onda?: boolean;
}> = ({inicio, tamanho = 64, corFundo = COR.verde, corCheck = COR.branco, semCirculo = false, onda = true}) => {
  const frame = useQuadro();
  const {fps} = useVideoConfig();
  const f = frame - inicio;
  const s = spring({frame: Math.max(0, f), fps, config: {damping: 9, stiffness: 200, mass: 0.6}});
  const traco = interpolate(f, [4, 14], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });
  const ondaP = interpolate(f, [8, 26], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  if (f < 0) return <div style={{width: tamanho, height: tamanho, flexShrink: 0}} />;
  return (
    <div style={{position: 'relative', width: tamanho, height: tamanho, flexShrink: 0}}>
      {onda && !semCirculo && ondaP > 0 && ondaP < 1 ? (
        <div
          style={{
            position: 'absolute',
            inset: 0,
            borderRadius: '50%',
            border: `${Math.max(2, tamanho * 0.06)}px solid ${corFundo}`,
            transform: `scale(${1 + ondaP * 0.7})`,
            opacity: 1 - ondaP,
          }}
        />
      ) : null}
      <div
        style={{
          position: 'absolute',
          inset: 0,
          borderRadius: '50%',
          background: semCirculo ? 'transparent' : corFundo,
          transform: `scale(${s})`,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
        }}
      >
        <IconeCheck tamanho={tamanho * 0.62} cor={semCirculo ? corFundo : corCheck} espessura={tamanho * 0.09} progresso={traco} />
      </div>
    </div>
  );
};

/** Engrenagem em SVG que gira (velocidade em graus por quadro; negativo = anti-horário). */
export const Engrenagem: React.FC<{
  raio?: number;
  dentes?: number;
  cor?: string;
  velocidade?: number;
  furo?: number; // raio do furo central (0..1 do raio)
  quadro?: number; // passe um quadro externo para sincronizar engrenagens
  fase?: number; // graus
  style?: React.CSSProperties;
}> = ({raio = 100, dentes = 10, cor = COR.azul, velocidade = 2, furo = 0.32, quadro, fase = 0, style}) => {
  const local = useQuadro();
  const f = quadro ?? local;
  const rExt = raio;
  const rInt = raio * 0.8;
  const pts: string[] = [];
  const passo = (Math.PI * 2) / dentes;
  for (let i = 0; i < dentes; i++) {
    const a = i * passo;
    const p = (ang: number, r: number) => `${(Math.cos(ang) * r).toFixed(2)},${(Math.sin(ang) * r).toFixed(2)}`;
    pts.push(p(a - passo * 0.5, rInt));
    pts.push(p(a - passo * 0.22, rInt));
    pts.push(p(a - passo * 0.14, rExt));
    pts.push(p(a + passo * 0.14, rExt));
    pts.push(p(a + passo * 0.22, rInt));
  }
  const d = `M${pts.join(' L')} Z`;
  const rf = raio * furo;
  return (
    <svg
      width={raio * 2}
      height={raio * 2}
      viewBox={`${-raio} ${-raio} ${raio * 2} ${raio * 2}`}
      style={{transform: `rotate(${fase + f * velocidade}deg)`, overflow: 'visible', ...style}}
    >
      <path
        d={`${d} M${rf},0 A${rf},${rf} 0 1,0 ${-rf},0 A${rf},${rf} 0 1,0 ${rf},0 Z`}
        fill={cor}
        fillRule="evenodd"
      />
    </svg>
  );
};

/** Pulso contínuo (escala) para botões: 1 → 1+amp → 1, a cada `periodo` quadros. */
export const usePulso = (inicio: number, periodo = 30, amp = 0.06, fim?: number) => {
  const frame = useQuadro();
  if (frame < inicio) return 1;
  if (fim !== undefined && frame >= fim) return 1;
  const t = ((frame - inicio) % periodo) / periodo;
  return 1 + amp * Math.sin(t * Math.PI) ** 2;
};

/** Seta animada (SVG) — use no lugar do glifo "→", que a Inter não tem. */
export const Seta: React.FC<{tamanho?: number; cor?: string; espessura?: number}> = ({
  tamanho = 40,
  cor = COR.branco,
  espessura = 3,
}) => (
  <svg width={tamanho} height={tamanho} viewBox="0 0 24 24" style={{flexShrink: 0}}>
    <path
      d="M4 12 H19 M13 6 L19 12 L13 18"
      fill="none"
      stroke={cor}
      strokeWidth={espessura}
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  </svg>
);
