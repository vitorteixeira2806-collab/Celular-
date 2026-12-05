import React from 'react';
import {Easing, interpolate, spring, useVideoConfig} from 'remotion';
import {useQuadro} from '../../components/Cena';
import {LogoEngrenza, SimboloEngrenza} from '../../components/LogoEngrenza';

// Logo da Engrenza (componente oficial) entrando com ZOOM (cresce de 0,6x -> 1, spring
// com um leve assentamento de ~1,02x, sempre dentro da área segura) + fade, e depois um BRILHO diagonal que passa da esquerda
// para a direita, recortado no desenho do logo.
//
// Como o brilho fica preso ao desenho: uma segunda cópia do logo, toda em branco,
// fica por cima da original e é recortada por uma máscara em gradiente (faixa
// diagonal) que anda da esquerda para a direita. O brilho branco com um halo leve
// (drop-shadow) só aparece onde a faixa cruza as letras e o símbolo.

type Props = {
  inicio: number; // quadro local da entrada
  inicioBrilho: number;
  duracaoBrilho: number;
  altura: number; // altura do símbolo, px
};

// Espaço em volta da cópia para o halo do brilho não ser cortado pela borda da máscara
// (os dois drop-shadow somados chegam a ~60 px).
const FOLGA = 72;

export const LogoComBrilho: React.FC<Props> = ({inicio, inicioBrilho, duracaoBrilho, altura}) => {
  const frame = useQuadro();
  const {fps} = useVideoConfig();
  const f = frame - inicio;

  // Entrada: cresce de 0,6x com spring, assentando com um quase nada de sobra (~1,02x).
  const s = spring({frame: Math.max(0, f), fps, config: {damping: 12, stiffness: 80, mass: 1}});
  const escala = interpolate(s, [0, 1], [0.6, 1]);
  const opacidade = interpolate(f, [0, 7], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.quad),
  });
  const desfoque = interpolate(f, [0, 8], [8, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});

  // Brilho: posição da faixa (em % da linha do gradiente), em velocidade constante:
  // a faixa começa e termina fora do logo, então o linear só deixa a passada igual
  // em todo o desenho (com ease-in-out ela corria no meio da palavra).
  const p = interpolate(frame, [inicioBrilho, inicioBrilho + duracaoBrilho], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const brilhoAtivo = frame >= inicioBrilho && frame <= inicioBrilho + duracaoBrilho;
  const centro = -14 + p * 128; // -14% -> 114%: começa e termina fora do logo
  const meia = 15; // meia largura da faixa, em % (~150 px)
  const mascara = `linear-gradient(112deg, transparent ${centro - meia}%, rgba(0,0,0,0.55) ${centro - meia * 0.45}%, #000 ${centro}%, rgba(0,0,0,0.55) ${centro + meia * 0.45}%, transparent ${centro + meia}%)`;

  return (
    <div
      style={{
        position: 'relative',
        display: 'inline-block',
        opacity: opacidade,
        transform: `scale(${escala})`,
        filter: desfoque > 0.05 ? `blur(${desfoque.toFixed(2)}px)` : undefined,
      }}
    >
      <LogoEngrenza altura={altura} />

      {brilhoAtivo ? (
        <div
          style={{
            position: 'absolute',
            left: -FOLGA,
            top: -FOLGA,
            right: -FOLGA,
            bottom: -FOLGA,
            padding: FOLGA,
            WebkitMaskImage: mascara,
            maskImage: mascara,
            filter: 'drop-shadow(0 0 14px rgba(255,255,255,0.95)) drop-shadow(0 0 28px rgba(120,190,255,0.7))',
          }}
        >
          <div style={{position: 'relative'}}>
            <LogoEngrenza altura={altura} cor="#FFFFFF" />
            {/* O símbolo é o primeiro item do logo, no canto (0,0): cobre também a faixa azul. */}
            <div style={{position: 'absolute', left: 0, top: 0, lineHeight: 0}}>
              <SimboloEngrenza altura={altura} cor="#FFFFFF" corMeio="#FFFFFF" />
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
};
