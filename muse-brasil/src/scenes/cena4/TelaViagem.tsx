import React from 'react';
import {Easing, interpolate, interpolateColors, spring, useVideoConfig} from 'remotion';
import {useQuadro} from '../../components/Cena';
import {CabecalhoApp} from '../../components/Celular';
import {CheckAnimado} from '../../components/Elementos';
import {TELAS} from '../../textos';
import {COR, FONTE, PESO_APOIO, PESO_TITULO} from '../../theme';
import {AviaoMini, IconeCama, IconePino, IconeTalheres} from './Icones';
import {Q_CARTAO, Q_CHECKS, Q_DIGITANDO_FIM, Q_ITENS} from './tempos';

// Interface do app dentro do celular (coordenadas da TELA: 556 px de largura,
// a área abaixo da barra de status tem 1122 px de altura).

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

const MARGEM_X = 22;
const CARTAO_TOPO = 116;
const CARTAO_ALTURA = 236;
const LISTA_TOPO = 380;
const LINHA_ALTURA = 150;
const LINHA_VAO = 16;
const RAIO_CARTAO = 30;

const CINZA_LINHA = '#F3F4F8';
const BORDA_LINHA = '#E9EBF1';
const CINZA_TEXTO = '#5A5A6B';
// Tom verde-claro da linha concluída (verde da paleta bem diluído no branco).
const VERDE_LINHA = '#E3FAF2';
const VERDE_BORDA = '#9FEBD1';
// Esqueleto do cartão (azul bem claro) antes de o cartão da viagem entrar.
const AZUL_ESQUELETO = '#E6F0FD';
const AZUL_ESQUELETO_FORMA = '#D4E5FB';

type Icone = {fundo: string; cor: string; Comp: React.FC<{tamanho?: number; cor?: string}>};

const IconeVoo: React.FC<{tamanho?: number; cor?: string}> = ({tamanho, cor}) => (
  <AviaoMini tamanho={tamanho} cor={cor} rot={-38} />
);

const ICONES: Icone[] = [
  {fundo: COR.azul, cor: COR.branco, Comp: IconeVoo},
  {fundo: COR.rosa, cor: COR.branco, Comp: IconeCama},
  {fundo: COR.verde, cor: COR.escuro, Comp: IconePino},
  {fundo: COR.amarelo, cor: COR.escuro, Comp: IconeTalheres},
];

/** Hump suave 0 -> 1 -> 0 em `dur` quadros. */
const lombada = (f: number, dur: number) => (f <= 0 || f >= dur ? 0 : Math.sin((Math.PI * f) / dur));

// ---------------------------------------------------------------------------
// Cartão da viagem: destino, datas e uma mini rota que avança a cada check.

const ROTA_X0 = 44;
const ROTA_X1 = 466;
const ROTA_Y = 186;
const ROTA_ARCO = 30;

const pontoMiniRota = (p: number) => {
  const x = ROTA_X0 + (ROTA_X1 - ROTA_X0) * p;
  const y = ROTA_Y - ROTA_ARCO * Math.sin(Math.PI * p);
  const ang = (Math.atan2(-ROTA_ARCO * Math.PI * Math.cos(Math.PI * p), ROTA_X1 - ROTA_X0) * 180) / Math.PI;
  return {x, y, ang};
};

const caminhoMiniRota = (p0: number, p1: number) => {
  const n = 40;
  const pts: string[] = [];
  for (let k = 0; k <= n; k++) {
    const {x, y} = pontoMiniRota(p0 + ((p1 - p0) * k) / n);
    pts.push(`${x.toFixed(1)},${y.toFixed(1)}`);
  }
  return `M${pts.join(' L')}`;
};

/** Cartão "carregando" (mesma geometria do cartão) para a tela não ficar vazia. */
const EsqueletoCartao: React.FC<{opacidade: number; brilho: number}> = ({opacidade, brilho}) => (
  <div
    style={{
      position: 'absolute',
      left: MARGEM_X,
      right: MARGEM_X,
      top: CARTAO_TOPO,
      height: CARTAO_ALTURA,
      borderRadius: RAIO_CARTAO,
      background: AZUL_ESQUELETO,
      opacity: opacidade,
      overflow: 'hidden',
    }}
  >
    <div style={{position: 'absolute', left: 26, top: 24, width: 72, height: 72, borderRadius: '50%', background: AZUL_ESQUELETO_FORMA}} />
    <div style={{position: 'absolute', left: 116, top: 34, width: 220, height: 26, borderRadius: 13, background: AZUL_ESQUELETO_FORMA}} />
    <div style={{position: 'absolute', left: 116, top: 72, width: 170, height: 16, borderRadius: 8, background: AZUL_ESQUELETO_FORMA}} />
    <div
      style={{
        position: 'absolute',
        left: ROTA_X0 - 12,
        top: ROTA_Y - 6,
        width: ROTA_X1 - ROTA_X0 + 24,
        height: 12,
        borderRadius: 6,
        background: AZUL_ESQUELETO_FORMA,
      }}
    />
    {/* brilho passando (carregando), igual ao das linhas */}
    <div
      style={{
        position: 'absolute',
        top: 0,
        bottom: 0,
        width: 160,
        left: -200 + brilho * 760,
        background: 'linear-gradient(100deg, rgba(255,255,255,0) 0%, rgba(255,255,255,0.75) 50%, rgba(255,255,255,0) 100%)',
      }}
    />
  </div>
);

const CartaoViagem: React.FC = () => {
  const frame = useQuadro();
  const {fps} = useVideoConfig();
  const f = frame - Q_CARTAO;
  const s = spring({frame: Math.max(0, f), fps, config: {damping: 12, stiffness: 170, mass: 0.7}});
  const op = interpolate(f, [0, 4], [0, 1], clamp);

  // Progresso da mini rota: um quarto a cada check (spring curtinho).
  const prog = Q_CHECKS.reduce(
    (acc, q) => acc + 0.25 * spring({frame: Math.max(0, frame - q), fps, config: {damping: 16, stiffness: 120, mass: 0.8}}),
    0,
  );
  const p = Math.min(1, Math.max(0, prog));
  // o aviãozinho para um pouco antes do pino de destino (que dá um pulo);
  // começa com folga do círculo de origem, para ler como origem -> avião
  const pAviao = 0.13 + 0.745 * p;
  const mini = pontoMiniRota(pAviao);
  const chegou = spring({frame: Math.max(0, frame - Q_CHECKS[3] - 8), fps, config: {damping: 8, stiffness: 200, mass: 0.6}});
  const pinoEsc = frame >= Q_CHECKS[3] + 8 ? 1 + 0.35 * (1 - chegou) * Math.sin(chegou * Math.PI) : 1;
  const flutua = Math.sin(frame / 9) * 2.5;
  const brilhoFim = interpolate(frame, [Q_CHECKS[3] + 8, Q_CHECKS[3] + 26], [0, 1], {
    ...clamp,
    easing: Easing.inOut(Easing.cubic),
  });

  // Esqueleto do cartão até ele entrar (some de Q_CARTAO a Q_CARTAO + 6).
  const esqueleto =
    f < 6 ? <EsqueletoCartao opacidade={1 - interpolate(f, [0, 6], [0, 1], clamp)} brilho={(frame % 34) / 34} /> : null;

  if (f < 0) return esqueleto;
  return (
    <>
      {esqueleto}
      <div
        style={{
          position: 'absolute',
          left: MARGEM_X,
          right: MARGEM_X,
          top: CARTAO_TOPO,
          height: CARTAO_ALTURA,
          borderRadius: RAIO_CARTAO,
          background: `linear-gradient(135deg, ${COR.azul} 0%, #2A85FF 100%)`,
          boxShadow: '0 16px 30px rgba(0,100,224,0.28)',
          opacity: op,
          transform: `translateY(${(1 - s) * -26}px) scale(${interpolate(s, [0, 1], [0.86, 1])})`,
          transformOrigin: '50% 0%',
          overflow: 'hidden',
        }}
      >
        {/* brilho decorativo */}
        <div
          style={{
            position: 'absolute',
            right: -60,
            top: -90,
            width: 240,
            height: 240,
            borderRadius: '50%',
            background: 'rgba(255,255,255,0.10)',
          }}
        />
        <div style={{position: 'absolute', left: 26, top: 24, display: 'flex', alignItems: 'center', gap: 18}}>
          <div
            style={{
              width: 72,
              height: 72,
              borderRadius: '50%',
              background: COR.branco,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              boxShadow: '0 6px 14px rgba(11,11,26,0.14)',
            }}
          >
            <div style={{transform: `translateY(${flutua * 0.5}px)`}}>
              <AviaoMini tamanho={40} cor={COR.azul} rot={-30} />
            </div>
          </div>
          <div style={{display: 'flex', flexDirection: 'column', gap: 4, fontFamily: FONTE}}>
            <span style={{fontWeight: PESO_TITULO, fontSize: 36, color: COR.branco, letterSpacing: '-0.02em', lineHeight: 1.1}}>
              {TELAS.cena4.destino}
            </span>
            <span style={{fontWeight: PESO_APOIO, fontSize: 23, color: 'rgba(255,255,255,0.9)', lineHeight: 1.2}}>
              {TELAS.cena4.datas}
            </span>
          </div>
        </div>

        {/* brilho que atravessa o cartão quando o plano fica pronto */}
        {brilhoFim > 0 && brilhoFim < 1 ? (
          <div
            style={{
              position: 'absolute',
              top: -40,
              bottom: -40,
              width: 150,
              left: -220 + brilhoFim * 900,
              transform: 'rotate(18deg)',
              background: 'linear-gradient(90deg, rgba(255,255,255,0) 0%, rgba(255,255,255,0.38) 50%, rgba(255,255,255,0) 100%)',
            }}
          />
        ) : null}

        {/* mini rota */}
        <svg
          width={512}
          height={CARTAO_ALTURA}
          viewBox={`0 0 512 ${CARTAO_ALTURA}`}
          style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}
        >
          <path
            d={caminhoMiniRota(0, 1)}
            fill="none"
            stroke="#FFFFFF"
            strokeOpacity={0.45}
            strokeWidth={4}
            strokeDasharray="2 11"
            strokeLinecap="round"
          />
          <path d={caminhoMiniRota(0, pAviao)} fill="none" stroke="#FFFFFF" strokeWidth={4} strokeLinecap="round" />
          <circle cx={ROTA_X0} cy={ROTA_Y} r={10} fill={COR.azul} stroke="#FFFFFF" strokeWidth={4} />
        </svg>
        {/* pino de destino */}
        <div
          style={{
            position: 'absolute',
            left: ROTA_X1 - 20,
            top: ROTA_Y - 40,
            transform: `scale(${pinoEsc})`,
            transformOrigin: '50% 100%',
          }}
        >
          <IconePino tamanho={40} cor={COR.amarelo} />
        </div>
        {/* aviãozinho na rota */}
        <div
          style={{
            position: 'absolute',
            left: mini.x - 19,
            top: mini.y - 19,
            transform: `rotate(${mini.ang}deg)`,
          }}
        >
          <AviaoMini tamanho={38} cor={COR.branco} />
        </div>
      </div>
    </>
  );
};

// ---------------------------------------------------------------------------
// Linhas da lista: esqueleto "carregando" que vira item com check.

const Esqueleto: React.FC<{opacidade: number; brilho: number}> = ({opacidade, brilho}) => (
  <div
    style={{
      position: 'absolute',
      inset: 0,
      borderRadius: 28,
      background: CINZA_LINHA,
      border: `2px solid ${BORDA_LINHA}`,
      boxSizing: 'border-box',
      opacity: opacidade,
      overflow: 'hidden',
    }}
  >
    <div style={{position: 'absolute', left: 24, top: 36, width: 76, height: 76, borderRadius: 22, background: '#E4E6ED'}} />
    <div style={{position: 'absolute', left: 122, top: 48, width: 150, height: 22, borderRadius: 11, background: '#E4E6ED'}} />
    <div style={{position: 'absolute', left: 122, top: 84, width: 230, height: 16, borderRadius: 8, background: '#E4E6ED'}} />
    <div style={{position: 'absolute', right: 26, top: 48, width: 54, height: 54, borderRadius: '50%', background: '#E4E6ED'}} />
    {/* brilho passando (carregando) */}
    <div
      style={{
        position: 'absolute',
        top: 0,
        bottom: 0,
        width: 160,
        left: -200 + brilho * 760,
        background: 'linear-gradient(100deg, rgba(255,255,255,0) 0%, rgba(255,255,255,0.75) 50%, rgba(255,255,255,0) 100%)',
      }}
    />
  </div>
);

const LinhaItem: React.FC<{i: number}> = ({i}) => {
  const frame = useQuadro();
  const {fps} = useVideoConfig();
  const item = TELAS.cena4.itens[i];
  const ic = ICONES[i];
  const qEntra = Q_ITENS[i];
  const qCheck = Q_CHECKS[i];
  const f = frame - qEntra;
  const s = spring({frame: Math.max(0, f), fps, config: {damping: 11, stiffness: 190, mass: 0.65}});
  const op = interpolate(f, [0, 4], [0, 1], clamp);
  const fc = frame - qCheck;
  // linha ganha um tom verde quando o check cai
  const feito = interpolate(fc, [2, 10], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const pulinhoIcone = 1 + 0.16 * lombada(fc, 12);
  const brilho = ((frame + i * 9) % 34) / 34;
  const top = LISTA_TOPO + i * (LINHA_ALTURA + LINHA_VAO);

  return (
    <div style={{position: 'absolute', left: MARGEM_X, right: MARGEM_X, top, height: LINHA_ALTURA}}>
      {f < 6 ? <Esqueleto opacidade={1 - interpolate(f, [0, 6], [0, 1], clamp)} brilho={brilho} /> : null}
      {f >= 0 ? (
        <div
          style={{
            position: 'absolute',
            inset: 0,
            borderRadius: 28,
            background: interpolateColors(feito, [0, 1], [CINZA_LINHA, VERDE_LINHA]),
            border: `2px solid ${interpolateColors(feito, [0, 1], [BORDA_LINHA, VERDE_BORDA])}`,
            boxSizing: 'border-box',
            display: 'flex',
            alignItems: 'center',
            padding: '0 22px 0 22px',
            gap: 16,
            opacity: op,
            transform: `translateX(${(1 - s) * 70}px) scale(${interpolate(s, [0, 1], [0.88, 1])})`,
            fontFamily: FONTE,
          }}
        >
          <div
            style={{
              width: 70,
              height: 70,
              borderRadius: 20,
              background: ic.fundo,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              flexShrink: 0,
              transform: `scale(${pulinhoIcone}) rotate(${-6 * lombada(fc, 12)}deg)`,
            }}
          >
            <ic.Comp tamanho={40} cor={ic.cor} />
          </div>
          <div style={{display: 'flex', flexDirection: 'column', gap: 6, flex: 1, minWidth: 0}}>
            <span style={{fontWeight: PESO_TITULO, fontSize: 35, color: COR.tinta, letterSpacing: '-0.02em', lineHeight: 1.1}}>
              {item.titulo}
            </span>
            <span
              style={{
                fontWeight: PESO_APOIO,
                fontSize: 23,
                color: CINZA_TEXTO,
                lineHeight: 1.2,
                whiteSpace: 'nowrap',
                letterSpacing: '-0.01em',
              }}
            >
              {item.detalhe}
            </span>
          </div>
          <CheckAnimado inicio={qCheck} tamanho={54} />
        </div>
      ) : null}
    </div>
  );
};

export const TelaViagem: React.FC = () => {
  const frame = useQuadro();
  return (
    <div style={{position: 'absolute', inset: 0, fontFamily: FONTE}}>
      {/* os pontinhos param quando o último check termina de desenhar */}
      <CabecalhoApp status={TELAS.cena4.status} digitando={frame < Q_DIGITANDO_FIM} />
      <CartaoViagem />
      {TELAS.cena4.itens.map((_, i) => (
        <LinhaItem key={i} i={i} />
      ))}
      {/* indicador de início (barra inferior) */}
      <div
        style={{
          position: 'absolute',
          left: '50%',
          bottom: 12,
          width: 170,
          height: 7,
          marginLeft: -85,
          borderRadius: 4,
          background: COR.tinta,
          opacity: 0.85,
        }}
      />
    </div>
  );
};
