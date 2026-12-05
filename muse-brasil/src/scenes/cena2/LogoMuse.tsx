import React from 'react';
import {Easing, interpolate, interpolateColors, spring, useVideoConfig} from 'remotion';
import {useQuadro} from '../../components/Cena';
import {TEXTOS} from '../../textos';
import {COR, FONTE, PESO_TITULO} from '../../theme';

// Logo do Muse (marca original e simples, coerente com o AvatarMuse do celular):
// brilho de 4 pontas dentro de um círculo em degradê azul -> rosa, ao lado da
// palavra "Muse" (texto real em SVG). Tudo se desenha com traço animado
// (stroke-dasharray / dashoffset) e depois ganha preenchimento.
// Ponta redonda no traço do texto: o começo e o fim de cada contorno se fecham
// sem "degrau" no canto.

const LARG = 640;
const ALT = 200;
const CX = 100; // centro do símbolo
const CY = 100;
const R = 80;
const FONTE_TAM = 158;
const TEXTO_X = 210;
// Linha de base: centraliza a altura de maiúscula da Inter (~0,727 em) no símbolo.
const TEXTO_Y = CY + (0.727 * FONTE_TAM) / 2;
const TRACO_TEXTO = 1500; // comprimento do traço por contorno (sobra para cada letra)

// Brilho de 4 pontas (mesmo desenho do AvatarMuse), caixa 24x24.
const BRILHO = 'M12 1 C13 8 16 11 23 12 C16 13 13 16 12 23 C11 16 8 13 1 12 C8 11 11 8 12 1 Z';
const BRILHO_TAM = 92; // px no símbolo
const BRILHO_ESC = BRILHO_TAM / 24;

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
// Cor do fundo atrás do logo: o miolo das letras começa nesta cor (invisível) e
// cobre os contornos internos sobrepostos da fonte enquanto só o traço aparece.
const FUNDO_LOGO = '#F9F9F8';
const saida = Easing.out(Easing.cubic);

/** Faíscas pequenas que saltam do símbolo quando ele completa. */
const FAISCAS = [
  {ang: -150, dist: 150, cor: COR.amarelo, tam: 40},
  {ang: -95, dist: 138, cor: COR.rosa, tam: 30},
  {ang: -42, dist: 140, cor: COR.verde, tam: 34},
  {ang: 160, dist: 140, cor: COR.verde, tam: 28},
  {ang: 118, dist: 132, cor: COR.amarelo, tam: 34},
  {ang: 62, dist: 128, cor: COR.rosa, tam: 26},
];

export const LogoMuse: React.FC<{
  /** Centro do logo na cena, px. */
  x: number;
  y: number;
  /** Quadro local em que o desenho começa. */
  inicio?: number;
}> = ({x, y, inicio = 0}) => {
  const quadro = useQuadro();
  const {fps} = useVideoConfig();
  const f = quadro - inicio;

  // 1) Traços.
  const tCirculo = interpolate(f, [0, 16], [0, 1], {...clamp, easing: saida});
  const tBrilho = interpolate(f, [5, 19], [0, 1], {...clamp, easing: saida});
  const tTexto = interpolate(f, [2, 21], [0, 1], {...clamp, easing: Easing.inOut(Easing.cubic)});

  // 2) Preenchimentos.
  // O disco em degradê já nasce quase do tamanho do anel (0,9 R) e aparece em
  // 4 quadros: sem "alvo" de disco pequeno com vão branco dentro do anel.
  const sFundo = spring({frame: Math.max(0, f - 13), fps, config: {damping: 13, stiffness: 160, mass: 0.6}});
  const opFundo = interpolate(f, [13, 17], [0, 1], clamp);
  const rFundo = R * Math.min(1.04, interpolate(sFundo, [0, 1], [0.9, 1.04]));
  // O traço do brilho passa de azul para branco junto com o disco (azul sobre azul sumia).
  const corTracoBrilho = interpolateColors(f, [14, 18], [COR.azul, COR.branco]);
  const opBrilhoBranco = interpolate(f, [17, 23], [0, 1], clamp);
  // Preenchimento curto e o traço afina ao mesmo tempo: a fase "cinza com contorno
  // preto" fica bem curta.
  const opTextoFill = interpolate(f, [19, 25], [0, 1], {...clamp, easing: Easing.inOut(Easing.quad)});
  const corMiolo = interpolateColors(opTextoFill, [0, 1], [FUNDO_LOGO, COR.tinta]);
  // paint-order "stroke": o miolo cobre a metade interna do traço (traço visível ~3 px).
  const largTraco = interpolate(f, [20, 25], [6.5, 0], clamp);

  // 3) "Pop" do símbolo ao completar + faíscas.
  const sPop = spring({frame: Math.max(0, f - 20), fps, config: {damping: 8, stiffness: 220, mass: 0.5}});
  const popSimbolo = f < 20 ? 1 : 1 + 0.14 * Math.sin(Math.min(1, sPop) * Math.PI) * (1 - Math.min(1, (f - 20) / 14));
  const pFaisca = interpolate(f, [22, 42], [0, 1], {...clamp, easing: saida});

  // 4) Vida depois de pronto: flutua de leve e o brilho cintila a cada 2 batidas.
  const vivo = interpolate(f, [26, 40], [0, 1], clamp);
  const flutua = Math.sin(quadro / 17) * 5 * vivo;
  const ciclo = ((quadro - 30) % 30 + 30) % 30;
  const cintila = 1 + 0.09 * Math.exp(-ciclo / 5) * vivo;
  const giroBrilho = Math.sin(quadro / 22) * 8 * vivo;

  return (
    <div
      style={{
        position: 'absolute',
        left: x - LARG / 2,
        top: y - ALT / 2,
        width: LARG,
        height: ALT,
        transform: `translateY(${flutua}px)`,
      }}
    >
      <svg width={LARG} height={ALT} viewBox={`0 0 ${LARG} ${ALT}`} style={{overflow: 'visible'}}>
        <defs>
          <linearGradient id="cena2-muse-grad" gradientUnits="userSpaceOnUse" x1={CX - R} y1={CY - R} x2={CX + R} y2={CY + R}>
            <stop offset="0.12" stopColor={COR.azul} />
            <stop offset="1" stopColor={COR.rosa} />
          </linearGradient>
        </defs>

        {/* Faíscas */}
        {pFaisca > 0 && pFaisca < 1
          ? FAISCAS.map((fa, i) => {
              const a = (fa.ang * Math.PI) / 180;
              const d = R * 0.7 + (fa.dist - R * 0.7) * pFaisca;
              const s = (fa.tam / 24) * (pFaisca < 0.35 ? pFaisca / 0.35 : 1 - (pFaisca - 0.35) / 0.65);
              return (
                <path
                  key={i}
                  d={BRILHO}
                  fill={fa.cor}
                  transform={`translate(${CX + Math.cos(a) * d} ${CY + Math.sin(a) * d}) scale(${s}) translate(-12 -12)`}
                />
              );
            })
          : null}

        {/* Símbolo */}
        <g transform={`translate(${CX} ${CY}) scale(${popSimbolo}) translate(${-CX} ${-CY})`}>
          {/* Fundo em degradê inundando do centro */}
          {opFundo > 0 ? (
            <circle cx={CX} cy={CY} r={rFundo} fill="url(#cena2-muse-grad)" opacity={opFundo} />
          ) : null}
          {/* Contorno desenhado (começa no topo) */}
          <circle
            cx={CX}
            cy={CY}
            r={R}
            fill="none"
            stroke="url(#cena2-muse-grad)"
            strokeWidth={8}
            strokeLinecap="round"
            pathLength={1}
            strokeDasharray="1 1"
            strokeDashoffset={1 - tCirculo}
            transform={`rotate(-90 ${CX} ${CY})`}
            opacity={tCirculo > 0 ? 1 : 0}
          />
          {/* Brilho: primeiro o traço, depois vira branco sólido */}
          <g
            transform={`translate(${CX} ${CY}) rotate(${giroBrilho}) scale(${cintila}) translate(${-BRILHO_TAM / 2} ${-BRILHO_TAM / 2}) scale(${BRILHO_ESC})`}
          >
            <path
              d={BRILHO}
              fill="none"
              stroke={corTracoBrilho}
              strokeWidth={5 / BRILHO_ESC}
              strokeLinejoin="round"
              strokeLinecap="round"
              pathLength={1}
              strokeDasharray="1 1"
              strokeDashoffset={1 - tBrilho}
              opacity={(tBrilho > 0 ? 1 : 0) * (1 - opBrilhoBranco)}
            />
            <path d={BRILHO} fill={COR.branco} opacity={opBrilhoBranco} />
          </g>
        </g>

        {/* Palavra "Muse": traço que se desenha e depois preenche */}
        <text
          x={TEXTO_X}
          y={TEXTO_Y}
          fontFamily={FONTE}
          fontWeight={PESO_TITULO}
          fontSize={FONTE_TAM}
          letterSpacing="-0.03em"
          fill={corMiolo}
          fillOpacity={interpolate(f, [1, 5], [0, 1], clamp)}
          paintOrder="stroke"
          stroke={COR.tinta}
          strokeWidth={largTraco}
          strokeLinejoin="round"
          strokeLinecap="round"
          strokeDasharray={`${TRACO_TEXTO} ${TRACO_TEXTO}`}
          strokeDashoffset={TRACO_TEXTO * (1 - tTexto)}
          strokeOpacity={tTexto > 0 ? 1 : 0}
        >
          {TEXTOS.cena2.logo}
        </text>
      </svg>
    </div>
  );
};
