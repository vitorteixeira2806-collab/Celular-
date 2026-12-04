import React, {createContext, useContext} from 'react';
import {AbsoluteFill, Easing, interpolate, useCurrentFrame} from 'remotion';
import {MEIA_TRANSICAO} from '../timing';

// Contexto de cada cena: permite que a cena trabalhe em quadros LOCAIS
// (0 = corte nominal de entrada), mesmo começando 6 quadros antes por causa
// da transição cruzada.
type InfoCena = {
  antes: number; // quadros renderizados antes do corte nominal (0 ou 6)
  depois: number; // quadros renderizados depois do fim nominal (0 ou 6)
  duracao: number; // duração nominal em quadros
  inicioGlobal: number; // quadro global do corte nominal
};

const CenaContext = createContext<InfoCena>({antes: 0, depois: 0, duracao: 0, inicioGlobal: 0});

/** Quadro local da cena: 0 no corte nominal; negativo durante a transição de entrada. */
export const useQuadro = () => {
  const {antes} = useContext(CenaContext);
  return useCurrentFrame() - antes;
};

/** Quadro global do vídeo (bom para loops que devem continuar entre cenas). */
export const useQuadroGlobal = () => {
  const {antes, inicioGlobal} = useContext(CenaContext);
  return useCurrentFrame() - antes + inicioGlobal;
};

export const useCena = () => useContext(CenaContext);

const suave = Easing.bezier(0.33, 0, 0.2, 1);

/**
 * Envolve uma cena e aplica a transição: zoom suave 1.05x + fade + blur leve,
 * 12 quadros no total (6 antes e 6 depois do corte).
 * A cena que entra fica por cima e aparece em fade; a que sai continua opaca
 * por baixo, só com zoom e blur, para não "apagar" no meio da troca.
 */
export const CenaShell: React.FC<{
  info: InfoCena;
  children: React.ReactNode;
}> = ({info, children}) => {
  const frame = useCurrentFrame();
  const local = frame - info.antes;

  const entrada =
    info.antes > 0
      ? interpolate(local, [-MEIA_TRANSICAO, MEIA_TRANSICAO], [0, 1], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
          easing: suave,
        })
      : 1;
  const saida =
    info.depois > 0
      ? interpolate(local, [info.duracao - MEIA_TRANSICAO, info.duracao + MEIA_TRANSICAO], [0, 1], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
          easing: suave,
        })
      : 0;

  const escala = 1 + 0.05 * (1 - entrada) + 0.05 * saida;
  const blur = 10 * (1 - entrada) + 10 * saida;

  return (
    <CenaContext.Provider value={info}>
      <AbsoluteFill
        style={{
          opacity: entrada,
          transform: `scale(${escala})`,
          filter: blur > 0.05 ? `blur(${blur.toFixed(2)}px)` : undefined,
          overflow: 'hidden',
        }}
      >
        {children}
      </AbsoluteFill>
    </CenaContext.Provider>
  );
};
