import React from 'react';
import {COR, FONTE, PESO_APOIO, PESO_TITULO} from '../theme';
import {TELAS} from '../textos';
import {useQuadro} from './Cena';

// Celular genérico (sem marca) com interface em pt-BR.
// Ele é desenhado SEMPRE numa largura base de 600 px e escalado por CSS:
// projete a interface no espaço da tela, que tem TELA_LARGURA x TELA_ALTURA px.

export const CELULAR_LARGURA_BASE = 600;
export const CELULAR_ALTURA_BASE = 1230;
const BORDA = 22;
export const TELA_LARGURA = CELULAR_LARGURA_BASE - 2 * BORDA; // 556
export const TELA_ALTURA = CELULAR_ALTURA_BASE - 2 * BORDA; // 1186
export const BARRA_STATUS = 64; // altura da barra de status dentro da tela

type Props = {
  /** Centro do celular na cena, em px. */
  x: number;
  y: number;
  /** Largura final na cena (px). A altura é proporcional (x2,05). */
  largura?: number;
  rotX?: number;
  rotY?: number;
  rotZ?: number;
  perspectiva?: number;
  fundoTela?: string;
  /** Mostrar reflexo de vidro. */
  reflexo?: boolean;
  /** Barra de status escura (para tela de fundo escuro). */
  statusClaro?: boolean;
  /** Opacidade da tela "apagada" (app fechado), 0..1. */
  escurecer?: number;
  children?: React.ReactNode;
  style?: React.CSSProperties;
};

export const Celular: React.FC<Props> = ({
  x,
  y,
  largura = 600,
  rotX = 0,
  rotY = 0,
  rotZ = 0,
  perspectiva = 2200,
  fundoTela = COR.branco,
  reflexo = true,
  statusClaro = false,
  escurecer = 0,
  children,
  style,
}) => {
  const escala = largura / CELULAR_LARGURA_BASE;
  return (
    <div
      style={{
        position: 'absolute',
        left: x - CELULAR_LARGURA_BASE / 2,
        top: y - CELULAR_ALTURA_BASE / 2,
        width: CELULAR_LARGURA_BASE,
        height: CELULAR_ALTURA_BASE,
        perspective: perspectiva,
        ...style,
      }}
    >
      <div
        style={{
          position: 'absolute',
          inset: 0,
          transform: `scale(${escala}) rotateX(${rotX}deg) rotateY(${rotY}deg) rotateZ(${rotZ}deg)`,
          transformStyle: 'preserve-3d',
          borderRadius: 92,
          background: 'linear-gradient(145deg, #3A3B47 0%, #15161D 45%, #23242E 100%)',
          boxShadow:
            '0 60px 120px rgba(11,11,26,0.35), 0 18px 40px rgba(11,11,26,0.25), inset 0 0 0 2px rgba(255,255,255,0.12)',
          padding: BORDA,
          boxSizing: 'border-box',
        }}
      >
        {/* Botões laterais */}
        <div style={{position: 'absolute', left: -6, top: 250, width: 6, height: 90, borderRadius: 3, background: '#2A2B35'}} />
        <div style={{position: 'absolute', right: -6, top: 300, width: 6, height: 140, borderRadius: 3, background: '#2A2B35'}} />
        <div
          style={{
            position: 'relative',
            width: TELA_LARGURA,
            height: TELA_ALTURA,
            borderRadius: 72,
            overflow: 'hidden',
            background: fundoTela,
            fontFamily: FONTE,
          }}
        >
          <BarraStatus claro={statusClaro} />
          <div style={{position: 'absolute', left: 0, right: 0, top: BARRA_STATUS, bottom: 0}}>{children}</div>
          {escurecer > 0 ? (
            <div style={{position: 'absolute', inset: 0, background: '#05050D', opacity: escurecer}} />
          ) : null}
          {/* Ilha da câmera */}
          <div
            style={{
              position: 'absolute',
              top: 16,
              left: '50%',
              width: 150,
              height: 40,
              marginLeft: -75,
              borderRadius: 20,
              background: '#05050A',
            }}
          />
          {reflexo ? (
            <div
              style={{
                position: 'absolute',
                inset: 0,
                background: 'linear-gradient(115deg, rgba(255,255,255,0.16) 0%, rgba(255,255,255,0) 32%)',
                pointerEvents: 'none',
              }}
            />
          ) : null}
        </div>
      </div>
    </div>
  );
};

const BarraStatus: React.FC<{claro: boolean}> = ({claro}) => {
  const c = claro ? COR.branco : COR.tinta;
  return (
    <div
      style={{
        position: 'absolute',
        top: 0,
        left: 0,
        right: 0,
        height: BARRA_STATUS,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '6px 44px 0 52px',
        boxSizing: 'border-box',
        color: c,
        fontFamily: FONTE,
        fontWeight: PESO_TITULO,
        fontSize: 22,
        zIndex: 2,
      }}
    >
      <span>{TELAS.app.hora}</span>
      <svg width={92} height={22} viewBox="0 0 92 22">
        {/* sinal */}
        {[0, 1, 2, 3].map((i) => (
          <rect key={i} x={i * 7} y={14 - i * 4} width={5} height={6 + i * 4} rx={1.5} fill={c} />
        ))}
        {/* wi-fi */}
        <path d="M38 9 a12 12 0 0 1 16 0" stroke={c} strokeWidth={2.6} fill="none" strokeLinecap="round" />
        <path d="M41 13 a7 7 0 0 1 10 0" stroke={c} strokeWidth={2.6} fill="none" strokeLinecap="round" />
        <circle cx={46} cy={17} r={2} fill={c} />
        {/* bateria */}
        <rect x={60} y={4} width={27} height={14} rx={4} stroke={c} strokeWidth={2} fill="none" />
        <rect x={63} y={7} width={19} height={8} rx={2} fill={c} />
        <rect x={88.5} y={8.5} width={2.5} height={5} rx={1} fill={c} />
      </svg>
    </div>
  );
};

/** Avatar genérico do agente (círculo em degradê com brilho). */
export const AvatarMuse: React.FC<{tamanho?: number}> = ({tamanho = 56}) => (
  <div
    style={{
      width: tamanho,
      height: tamanho,
      borderRadius: '50%',
      background: `conic-gradient(from 200deg, ${COR.azul}, #6A5CFF, ${COR.rosa}, ${COR.azul})`,
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      flexShrink: 0,
    }}
  >
    <svg width={tamanho * 0.5} height={tamanho * 0.5} viewBox="0 0 24 24">
      <path d="M12 1 C13 8 16 11 23 12 C16 13 13 16 12 23 C11 16 8 13 1 12 C8 11 11 8 12 1 Z" fill="#FFFFFF" />
    </svg>
  </div>
);

/** Cabeçalho do app dentro do celular: avatar + "Muse" + linha de status. */
export const CabecalhoApp: React.FC<{status?: string; digitando?: boolean}> = ({status, digitando}) => {
  const frame = useQuadro();
  return (
    <div
      style={{
        display: 'flex',
        alignItems: 'center',
        gap: 16,
        padding: '18px 30px 18px',
        borderBottom: `2px solid ${COR.cinzaClaro}`,
        fontFamily: FONTE,
      }}
    >
      <AvatarMuse />
      <div style={{display: 'flex', flexDirection: 'column', gap: 2}}>
        <span style={{fontWeight: PESO_TITULO, fontSize: 30, color: COR.tinta, letterSpacing: '-0.02em'}}>
          {TELAS.app.nome}
        </span>
        {status ? (
          <span style={{fontWeight: PESO_APOIO, fontSize: 21, color: COR.azul, display: 'flex', alignItems: 'center', gap: 6}}>
            {status}
            {digitando ? (
              <span style={{display: 'inline-flex', gap: 4, marginLeft: 4}}>
                {[0, 1, 2].map((i) => (
                  <span
                    key={i}
                    style={{
                      width: 6,
                      height: 6,
                      borderRadius: 3,
                      background: COR.azul,
                      opacity: 0.35 + 0.65 * Math.max(0, Math.sin((frame / 6 - i * 0.8) % (Math.PI * 2))),
                    }}
                  />
                ))}
              </span>
            ) : null}
          </span>
        ) : null}
      </div>
    </div>
  );
};
