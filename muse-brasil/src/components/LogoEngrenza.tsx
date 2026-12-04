import React from 'react';
import {COR, FONTE, PESO_TITULO} from '../theme';
import {TEXTOS} from '../textos';

// Símbolo oficial da Engrenza redesenhado em vetor a partir de assets/logo-engrenza.png
// (três faixas inclinadas; a do meio em azul, com ponta à esquerda), para ficar nítido
// em qualquer tamanho. A palavra ENGRENZA é texto real (Inter ExtraBold).
// Coordenadas medidas no PNG oficial (caixa 80 x 63).

export const SimboloEngrenza: React.FC<{altura?: number; cor?: string; corMeio?: string}> = ({
  altura = 120,
  cor = '#ECF0F6',
  corMeio = COR.azulEngrenza,
}) => {
  const largura = (altura * 80) / 63;
  return (
    <svg width={largura} height={altura} viewBox="0 0 80 63" style={{flexShrink: 0, overflow: 'visible'}}>
      <polygon points="26,0 78,0 66,16 14,16" fill={cor} />
      <polygon points="14,23.5 79,23.5 65,39.5 17,39.5 1,33" fill={corMeio} />
      <polygon points="26,47 78,47 66,63 14,63" fill={cor} />
    </svg>
  );
};

/** Logo completo: símbolo + ENGRENZA, alinhados como no logo oficial. */
export const LogoEngrenza: React.FC<{
  altura?: number; // altura do símbolo, px
  cor?: string;
  mostrarSimbolo?: boolean;
}> = ({altura = 120, cor = '#ECF0F6', mostrarSimbolo = true}) => {
  // Altura de maiúscula do texto ~ 64% da altura do símbolo (proporção do logo oficial).
  const capHeight = altura * 0.64;
  const fontSize = capHeight / 0.727; // cap height da Inter ≈ 0,727 em
  return (
    <div style={{display: 'inline-flex', alignItems: 'center', gap: altura * 0.42}}>
      {mostrarSimbolo ? <SimboloEngrenza altura={altura} cor={cor} /> : null}
      <span
        style={{
          fontFamily: FONTE,
          fontWeight: PESO_TITULO,
          fontSize,
          lineHeight: 1,
          letterSpacing: '0.05em',
          color: cor,
          // compensa o espaço interno da linha para centralizar pela altura de maiúscula
          paddingTop: fontSize * 0.02,
        }}
      >
        {TEXTOS.cena8.marca}
      </span>
    </div>
  );
};
