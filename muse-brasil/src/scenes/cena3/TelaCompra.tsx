import React from 'react';
import {Easing, interpolate, spring, useVideoConfig} from 'remotion';
import {AvatarMuse, BARRA_STATUS, TELA_ALTURA, TELA_LARGURA} from '../../components/Celular';
import {useQuadro} from '../../components/Cena';
import {usePulso} from '../../components/Elementos';
import {TELAS} from '../../textos';
import {COR, FONTE, PESO_APOIO, PESO_TITULO} from '../../theme';
import {IconeFone, IconeLoja} from './Icones';
import {Q_BARATO, Q_BOLHA, Q_CARTOES, Q_PAINEL, Q_PRODUTO, Q_PULSO} from './tempos';

// Interface do app dentro do celular (coordenadas da TELA, largura 556,
// já abaixo da barra de status). Tudo vem de TELAS.cena3.

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

export const ALTURA_CONTEUDO = TELA_ALTURA - BARRA_STATUS; // 1122

// Layout (px da tela).
export const TELA = {
  margem: 24,
  cabecalho: 108,
  bolhaTopo: 130,
  produtoTopo: 270,
  cartaoTopo: 352,
  cartaoAltura: 116,
  cartaoVao: 24,
  painelAltura: 328,
} as const;

/** Topo de cada cartão de oferta (px da tela). */
export const topoCartao = (i: number) => TELA.cartaoTopo + i * (TELA.cartaoAltura + TELA.cartaoVao);

/** Selo "Mais barato" (px da tela, relativo ao cartão): fonte 27, padding 11/22 -> ~200 x 49. */
export const SELO_BARATO = {direita: 20, topo: -26, meiaLargura: 100, meiaAltura: 24} as const;

/** Centro do selo "Mais barato" (px da tela), para o confete sair dele. */
export const centroSeloBarato = () => ({
  x: TELA_LARGURA - TELA.margem - SELO_BARATO.direita - SELO_BARATO.meiaLargura,
  y: topoCartao(TELAS.cena3.indiceMaisBarato) + SELO_BARATO.topo + SELO_BARATO.meiaAltura,
});

/**
 * Mantém "R$ 300?" / "R$ 239,90?" inteiro na mesma linha (o texto visível não muda:
 * só embrulha o preço num span sem quebra).
 */
const precoSemQuebra = (texto: string, cor?: string) =>
  texto.split(/(R\$ [\d.,]+\??)/).map((parte, k) =>
    k % 2 === 1 ? (
      <span key={k} style={{whiteSpace: 'nowrap', color: cor}}>
        {parte}
      </span>
    ) : (
      <React.Fragment key={k}>{parte}</React.Fragment>
    ),
  );

/** Pulinho em arco: 0 -> 1 -> 0 em `duracao` quadros. */
const arco = (f: number, duracao: number) => (f <= 0 || f >= duracao ? 0 : Math.sin((Math.PI * f) / duracao));

// Variante local do CabecalhoApp: status em 24 px (o compartilhado usa 21 px)
// e fundo branco para separar do chat.
const Cabecalho: React.FC = () => {
  const frame = useQuadro();
  // Os pontinhos de "digitando" somem quando a oferta já foi escolhida e o painel sobe.
  const pontos = interpolate(frame, [Q_PAINEL, Q_PAINEL + 10], [1, 0], clamp);
  return (
    <div
      style={{
        height: TELA.cabecalho,
        display: 'flex',
        alignItems: 'center',
        gap: 18,
        padding: '0 30px',
        background: COR.branco,
        borderBottom: `2px solid ${COR.cinzaClaro}`,
        boxSizing: 'border-box',
      }}
    >
      <AvatarMuse tamanho={62} />
      <div style={{display: 'flex', flexDirection: 'column', gap: 4}}>
        <span style={{fontWeight: PESO_TITULO, fontSize: 32, lineHeight: 1.05, color: COR.tinta, letterSpacing: '-0.02em'}}>
          {TELAS.app.nome}
        </span>
        <span
          style={{
            fontWeight: PESO_APOIO,
            fontSize: 24,
            lineHeight: 1.15,
            color: COR.azul,
            display: 'flex',
            alignItems: 'center',
            gap: 8,
          }}
        >
          {TELAS.cena3.status}
          <span style={{display: 'inline-flex', gap: 5, marginLeft: 2, opacity: pontos}}>
            {[0, 1, 2].map((i) => (
              <span
                key={i}
                style={{
                  width: 7,
                  height: 7,
                  borderRadius: 4,
                  background: COR.azul,
                  opacity: 0.3 + 0.7 * Math.max(0, Math.sin(frame / 5 - i * 0.9)),
                  transform: `translateY(${-3 * Math.max(0, Math.sin(frame / 5 - i * 0.9))}px)`,
                }}
              />
            ))}
          </span>
        </span>
      </div>
    </div>
  );
};

/** Balão do usuário (azul, à direita). */
const BolhaPedido: React.FC = () => {
  const frame = useQuadro();
  const {fps} = useVideoConfig();
  const f = frame - Q_BOLHA;
  if (f < 0) return null;
  const s = spring({frame: f, fps, config: {damping: 11, stiffness: 180, mass: 0.6}});
  return (
    <div
      style={{
        position: 'absolute',
        top: TELA.bolhaTopo,
        right: TELA.margem,
        maxWidth: 400,
        padding: '20px 26px 22px',
        borderRadius: '30px 30px 8px 30px',
        background: COR.azul,
        color: COR.branco,
        fontWeight: PESO_APOIO,
        fontSize: 30,
        lineHeight: 1.22,
        letterSpacing: '-0.01em',
        boxShadow: '0 10px 22px rgba(0,100,224,0.22)',
        opacity: interpolate(f, [0, 3], [0, 1], clamp),
        transform: `translateY(${(1 - s) * 30}px) scale(${interpolate(s, [0, 1], [0.55, 1])})`,
        transformOrigin: '100% 100%',
      }}
    >
      {precoSemQuebra(TELAS.cena3.pedido)}
    </div>
  );
};

/** Resposta do agente: avatar + etiqueta do produto. */
const EtiquetaProduto: React.FC = () => {
  const frame = useQuadro();
  const {fps} = useVideoConfig();
  const f = frame - Q_PRODUTO;
  if (f < 0) return null;
  const s = spring({frame: f, fps, config: {damping: 11, stiffness: 180, mass: 0.6}});
  return (
    <div
      style={{
        position: 'absolute',
        top: TELA.produtoTopo,
        left: TELA.margem,
        display: 'flex',
        alignItems: 'center',
        gap: 14,
        opacity: interpolate(f, [0, 3], [0, 1], clamp),
        transform: `scale(${interpolate(s, [0, 1], [0.6, 1])})`,
        transformOrigin: '0% 50%',
      }}
    >
      <AvatarMuse tamanho={50} />
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: 12,
          padding: '12px 24px 12px 18px',
          borderRadius: 999,
          background: COR.branco,
          boxShadow: '0 6px 16px rgba(11,11,26,0.07)',
          fontWeight: PESO_TITULO,
          fontSize: 30,
          lineHeight: 1,
          color: COR.tinta,
          letterSpacing: '-0.01em',
        }}
      >
        <IconeFone tamanho={36} />
        {TELAS.cena3.produto}
      </div>
    </div>
  );
};

/** Cartão de oferta: entra deslizando da direita, com leve overshoot. */
const CartaoOferta: React.FC<{i: number}> = ({i}) => {
  const frame = useQuadro();
  const {fps} = useVideoConfig();
  const oferta = TELAS.cena3.ofertas[i];
  const f = frame - Q_CARTOES[i];
  const ehBarato = i === TELAS.cena3.indiceMaisBarato;
  const fB = frame - Q_BARATO;
  if (f < 0) return null;
  // Overshoot pequeno (~4 %, ~20 px): o cartão não passa da borda esquerda da tela.
  const s = spring({frame: f, fps, config: {damping: 15, stiffness: 160, mass: 0.7}});
  const x = interpolate(s, [0, 1], [TELA_LARGURA * 0.85, 0]);
  const giro = interpolate(s, [0, 1], [5, 0]);
  const op = interpolate(f, [0, 4], [0, 1], clamp);

  // O mais barato ganha borda verde e dá um pulinho; os outros recuam um pouco.
  const destaque = ehBarato ? interpolate(fB, [0, 6], [0, 1], clamp) : 0;
  const pulo = ehBarato ? arco(fB, 12) : 0;
  const recuo = ehBarato ? 0 : interpolate(fB, [0, 10], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});

  return (
    <div
      style={{
        position: 'absolute',
        top: topoCartao(i),
        left: TELA.margem,
        right: TELA.margem,
        height: TELA.cartaoAltura,
        opacity: op * (1 - 0.35 * recuo),
        transform: `translateX(${x}px) rotate(${giro}deg) translateY(${-10 * pulo}px) scale(${1 + 0.04 * pulo - 0.02 * recuo})`,
        transformOrigin: '50% 50%',
      }}
    >
      <div
        style={{
          position: 'absolute',
          inset: 0,
          borderRadius: 28,
          background: COR.branco,
          boxShadow: ehBarato
            ? `0 0 0 ${4 * destaque}px ${COR.verde}, 0 ${10 + 8 * destaque}px ${24 + 10 * destaque}px rgba(11,11,26,${0.08 + 0.04 * destaque})`
            : '0 8px 22px rgba(11,11,26,0.08)',
          display: 'flex',
          alignItems: 'center',
          gap: 20,
          padding: '0 26px 0 22px',
          boxSizing: 'border-box',
        }}
      >
        <IconeLoja indice={i} tamanho={68} />
        <span style={{flex: 1, fontWeight: PESO_TITULO, fontSize: 31, color: COR.tinta, letterSpacing: '-0.01em'}}>
          {oferta.loja}
        </span>
        <span style={{fontWeight: PESO_TITULO, fontSize: 35, color: COR.tinta, letterSpacing: '-0.02em'}}>
          {oferta.preco}
        </span>
      </div>
      {ehBarato ? <SeloMaisBarato /> : null}
    </div>
  );
};

/** Selo verde "Mais barato" que estoura no canto do cartão. */
const SeloMaisBarato: React.FC = () => {
  const frame = useQuadro();
  const {fps} = useVideoConfig();
  const f = frame - Q_BARATO;
  if (f < 0) return null;
  const s = spring({frame: f, fps, config: {damping: 9, stiffness: 220, mass: 0.6}});
  return (
    <div
      style={{
        position: 'absolute',
        right: SELO_BARATO.direita,
        top: SELO_BARATO.topo,
        padding: '11px 22px',
        borderRadius: 999,
        background: COR.verde,
        color: COR.tinta,
        fontWeight: PESO_TITULO,
        fontSize: 27,
        lineHeight: 1,
        letterSpacing: '-0.01em',
        whiteSpace: 'nowrap',
        boxShadow: '0 8px 18px rgba(0,160,110,0.30)',
        opacity: interpolate(f, [0, 2], [0, 1], clamp),
        transform: `rotate(${interpolate(s, [0, 1], [-16, -4])}deg) scale(${interpolate(s, [0, 1], [0.2, 1])})`,
        transformOrigin: '50% 60%',
      }}
    >
      {TELAS.cena3.seloMaisBarato}
    </div>
  );
};

/** Painel de aprovação que sobe de baixo. */
const PainelAprovacao: React.FC = () => {
  const frame = useQuadro();
  const {fps} = useVideoConfig();
  const pulso = usePulso(Q_PULSO, 30, 0.06);
  const f = frame - Q_PAINEL;
  if (f < 0) return null;
  const s = spring({frame: f, fps, config: {damping: 13, stiffness: 140, mass: 0.8}});
  const y = interpolate(s, [0, 1], [TELA.painelAltura + 40, 0]);
  // Botões chegam um tiquinho depois do painel.
  const sB = spring({frame: Math.max(0, f - 5), fps, config: {damping: 10, stiffness: 190, mass: 0.6}});
  // Anel que se expande a cada pulso do "Aprovar".
  const fp = frame - Q_PULSO;
  const anel = fp >= 0 ? (fp % 30) / 30 : -1;

  const botao: React.CSSProperties = {
    height: 92,
    borderRadius: 999,
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    fontWeight: PESO_TITULO,
    fontSize: 32,
    letterSpacing: '-0.01em',
    lineHeight: 1,
  };

  return (
    <div
      style={{
        position: 'absolute',
        left: 0,
        right: 0,
        bottom: 0,
        height: TELA.painelAltura,
        background: COR.branco,
        borderRadius: '40px 40px 0 0',
        boxShadow: '0 -14px 40px rgba(11,11,26,0.14)',
        transform: `translateY(${y}px)`,
        padding: '0 28px',
        boxSizing: 'border-box',
      }}
    >
      <div
        style={{
          position: 'absolute',
          top: 14,
          left: '50%',
          width: 64,
          height: 7,
          marginLeft: -32,
          borderRadius: 4,
          background: COR.cinzaClaro,
        }}
      />
      <div style={{display: 'flex', alignItems: 'center', gap: 20, marginTop: 44}}>
        <IconeLoja indice={TELAS.cena3.indiceMaisBarato} tamanho={72} />
        <div
          style={{
            fontWeight: PESO_TITULO,
            fontSize: 32,
            lineHeight: 1.22,
            color: COR.tinta,
            letterSpacing: '-0.015em',
          }}
        >
          {precoSemQuebra(TELAS.cena3.pergunta, COR.azul)}
        </div>
      </div>
      <div
        style={{
          display: 'flex',
          gap: 16,
          marginTop: 28,
          transform: `translateY(${(1 - sB) * 40}px)`,
          opacity: interpolate(f, [5, 9], [0, 1], clamp),
        }}
      >
        <div style={{...botao, flex: 1, background: COR.cinzaClaro, color: COR.tinta}}>{TELAS.cena3.recusar}</div>
        <div style={{flex: 1.2, position: 'relative'}}>
          {anel >= 0 ? (
            <div
              style={{
                position: 'absolute',
                inset: 0,
                borderRadius: 999,
                boxShadow: `0 0 0 ${(4 + 20 * anel).toFixed(2)}px rgba(0,100,224,${(0.38 * (1 - anel) ** 1.5).toFixed(3)})`,
              }}
            />
          ) : null}
          <div
            style={{
              ...botao,
              background: COR.azul,
              color: COR.branco,
              boxShadow: '0 12px 26px rgba(0,100,224,0.35)',
              transform: `scale(${pulso})`,
            }}
          >
            {TELAS.cena3.aprovar}
          </div>
        </div>
      </div>
    </div>
  );
};

/** Conteúdo inteiro da tela do celular. */
export const TelaCompra: React.FC = () => (
  <div style={{position: 'absolute', inset: 0, background: COR.claro, fontFamily: FONTE, overflow: 'hidden'}}>
    <Cabecalho />
    <BolhaPedido />
    <EtiquetaProduto />
    {TELAS.cena3.ofertas.map((_, i) => (
      <CartaoOferta key={i} i={i} />
    ))}
    <PainelAprovacao />
  </div>
);
