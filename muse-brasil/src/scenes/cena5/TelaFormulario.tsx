import React from 'react';
import {Easing, interpolate, spring, useVideoConfig} from 'remotion';
import {AvatarMuse, BARRA_STATUS, TELA_ALTURA, TELA_LARGURA} from '../../components/Celular';
import {useQuadro} from '../../components/Cena';
import {CheckAnimado, IconeCheck, usePulso} from '../../components/Elementos';
import {TELAS} from '../../textos';
import {COR, FONTE, PESO_APOIO, PESO_TITULO} from '../../theme';
import {
  Q_BOTAO_ATIVO,
  Q_CAMPO_OK,
  Q_CHECK,
  Q_DIGITA,
  Q_ENVIADO,
  Q_FECHA,
  Q_FECHA_FIM,
  Q_FOCO,
  Q_PULSO_ICONE,
  Q_TOQUE,
} from './tempos';

// Tudo aqui está em coordenadas da TELA inteira do celular (556 x 1186),
// inclusive a faixa da barra de status: a camada raiz sobe BARRA_STATUS px.
// Todos os textos vêm de TELAS.cena5 (e TELAS.app).

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

/** Papel de parede da tela inicial (fica no fundo da tela do Celular). */
export const PAPEL_DE_PAREDE = `radial-gradient(ellipse 80% 45% at 30% 18%, rgba(255,255,255,0.22) 0%, rgba(255,255,255,0) 70%), linear-gradient(162deg, ${COR.azul} 0%, ${COR.rosa} 100%)`;

const L = {
  margem: 32,
  cabecalho: 108,
  tituloTopo: 204,
  barraTopo: 268,
  campoTopo: 300,
  campoPasso: 166,
  rotulo: 40, // do topo do campo até a caixa
  caixa: 86,
  botaoTopo: 978,
  botaoAltura: 98,
} as const;

// Tela inicial: grade 4 x 4 de ícones genéricos + dock.
const ICONE = 100;
const COLUNAS = 4;
const VAO_X = (TELA_LARGURA - COLUNAS * ICONE) / (COLUNAS + 1);
const LINHA_TOPO = 250;
const LINHA_PASSO = 146;
const icone = (col: number, lin: number) => ({x: VAO_X + col * (ICONE + VAO_X), y: LINHA_TOPO + lin * LINHA_PASSO});
const ICONE_MUSE = {col: 1, lin: 1};

/** Progresso 0..1 da janela do app encolhendo para o ícone. */
const useFechar = () => {
  const frame = useQuadro();
  return interpolate(frame, [Q_FECHA, Q_FECHA_FIM], [0, 1], {...clamp, easing: Easing.bezier(0.55, 0, 0.25, 1)});
};

// ---------------------------------------------------------------------------
// Cabeçalho do app (variante local do CabecalhoApp: status em 24 px, como na cena 3).
const Cabecalho: React.FC = () => {
  const frame = useQuadro();
  return (
    <div
      style={{
        position: 'absolute',
        left: 0,
        right: 0,
        top: BARRA_STATUS,
        height: L.cabecalho,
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
        <span style={{fontWeight: PESO_APOIO, fontSize: 24, lineHeight: 1.15, color: COR.azul, display: 'flex', alignItems: 'center', gap: 8}}>
          {TELAS.cena5.status}
          <span style={{display: 'inline-flex', gap: 5, marginLeft: 2}}>
            {[0, 1, 2].map((i) => {
              const v = Math.max(0, Math.sin(frame / 4 - i * 0.9));
              return (
                <span
                  key={i}
                  style={{
                    width: 7,
                    height: 7,
                    borderRadius: 4,
                    background: COR.azul,
                    opacity: 0.3 + 0.7 * v,
                    transform: `translateY(${-3 * v}px)`,
                  }}
                />
              );
            })}
          </span>
        </span>
      </div>
    </div>
  );
};

// ---------------------------------------------------------------------------
/**
 * Check pequeno do campo (variante local do CheckAnimado, sem onda) com o
 * intervalo do traço configurável: o do último campo precisa ficar pronto
 * antes de o formulário sumir.
 */
const CheckCampo: React.FC<{inicio: number; tamanho: number; traco: [number, number]}> = ({inicio, tamanho, traco}) => {
  const frame = useQuadro();
  const {fps} = useVideoConfig();
  const f = frame - inicio;
  if (f < 0) return null;
  const s = spring({frame: f, fps, config: {damping: 9, stiffness: 200, mass: 0.6}});
  const p = interpolate(f, traco, [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  return (
    <div
      style={{
        width: tamanho,
        height: tamanho,
        flexShrink: 0,
        borderRadius: '50%',
        background: COR.verde,
        transform: `scale(${s})`,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
      }}
    >
      <IconeCheck tamanho={tamanho * 0.62} cor={COR.branco} espessura={tamanho * 0.09} progresso={p} />
    </div>
  );
};
// Traço do check: [4, 14] como no CheckAnimado; o último campo desenha em [1, 5]
// (pronto em ~47, antes de o formulário começar a sumir).
const TRACO_CAMPO: [number, number] = [4, 14];
const TRACO_ULTIMO_CAMPO: [number, number] = [1, 5];

/** Quantos caracteres do valor já foram digitados no quadro atual. */
const digitados = (frame: number, i: number) => {
  const [ini, fim] = Q_DIGITA[i];
  const total = TELAS.cena5.campos[i].valor.length;
  const p = interpolate(frame, [ini, fim], [0, 1], {...clamp, easing: Easing.bezier(0.3, 0.1, 0.7, 0.9)});
  return Math.min(total, Math.floor(p * total + (frame >= ini ? 1 : 0)));
};

const Campo: React.FC<{i: number}> = ({i}) => {
  const frame = useQuadro();
  const {fps} = useVideoConfig();
  const campo = TELAS.cena5.campos[i];
  const foco0 = Q_FOCO[i];
  const ultimo = i === Q_FOCO.length - 1;
  // O foco sai quando o campo fica pronto (o próximo campo recebe o foco no mesmo quadro).
  const foco1 = ultimo ? Q_CAMPO_OK[i] : Q_FOCO[i + 1];
  const focado = frame >= foco0 && frame < foco1;
  const sFoco = spring({frame: Math.max(0, frame - foco0), fps, config: {damping: 12, stiffness: 220, mass: 0.5}});
  const sSai = spring({frame: Math.max(0, frame - foco1), fps, config: {damping: 14, stiffness: 220, mass: 0.5}});
  const foco = frame < foco0 ? 0 : Math.max(0, Math.min(1.2, sFoco) - (frame >= foco1 ? sSai : 0));
  const n = digitados(frame, i);
  const texto = campo.valor.slice(0, n);
  // Cursor piscando: 5 quadros aceso, 3 apagado.
  const cursorAceso = focado && (frame - foco0) % 8 < 5;
  const pronto = frame >= Q_CAMPO_OK[i];
  const topo = L.campoTopo + i * L.campoPasso;
  // Pulinho do campo quando recebe o foco.
  const pulo = frame >= foco0 ? Math.sin(Math.min(1, (frame - foco0) / 8) * Math.PI) * 0.025 : 0;

  return (
    <div style={{position: 'absolute', left: L.margem, right: L.margem, top: topo}}>
      <div
        style={{
          fontWeight: PESO_APOIO,
          fontSize: 26,
          lineHeight: 1,
          color: foco > 0.5 ? COR.azul : COR.cinza,
          letterSpacing: '-0.005em',
        }}
      >
        {campo.rotulo}
      </div>
      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          top: L.rotulo,
          height: L.caixa,
          borderRadius: 22,
          background: COR.branco,
          boxShadow: [
            `0 0 0 ${(2 + 1.5 * foco).toFixed(2)}px ${foco > 0.02 ? COR.azul : COR.cinzaClaro}`,
            `0 0 0 ${(10 * foco).toFixed(2)}px rgba(0,100,224,${(0.14 * Math.min(1, foco)).toFixed(3)})`,
            '0 6px 14px rgba(11,11,26,0.05)',
          ].join(', '),
          display: 'flex',
          alignItems: 'center',
          padding: '0 22px 0 24px',
          boxSizing: 'border-box',
          transform: `scale(${1 + pulo})`,
        }}
      >
        <span
          style={{
            flex: 1,
            display: 'flex',
            alignItems: 'center',
            fontWeight: PESO_APOIO,
            fontSize: 32,
            color: COR.tinta,
            letterSpacing: '-0.015em',
            whiteSpace: 'pre',
            overflow: 'hidden',
          }}
        >
          {texto}
          {focado ? (
            <span
              style={{
                display: 'inline-block',
                width: 3.5,
                height: 40,
                marginLeft: 2,
                borderRadius: 2,
                background: COR.azul,
                opacity: cursorAceso ? 1 : 0,
              }}
            />
          ) : null}
        </span>
        {pronto ? <CheckCampo inicio={Q_CAMPO_OK[i]} tamanho={38} traco={ultimo ? TRACO_ULTIMO_CAMPO : TRACO_CAMPO} /> : null}
      </div>
    </div>
  );
};

/** Barra de progresso fininha sob o título do formulário. */
const Progresso: React.FC = () => {
  const frame = useQuadro();
  const total = Q_DIGITA.reduce((acc, [ini, fim]) => {
    const p = interpolate(frame, [ini, fim + 1], [0, 1], {...clamp, easing: Easing.out(Easing.quad)});
    return acc + p / Q_DIGITA.length;
  }, 0);
  return (
    <div
      style={{
        position: 'absolute',
        left: L.margem,
        right: L.margem,
        top: L.barraTopo,
        height: 8,
        borderRadius: 4,
        background: COR.cinzaClaro,
        overflow: 'hidden',
      }}
    >
      <div
        style={{
          width: `${(total * 100).toFixed(2)}%`,
          height: '100%',
          borderRadius: 4,
          background: `linear-gradient(90deg, ${COR.azul}, ${COR.verde})`,
        }}
      />
    </div>
  );
};

const Botao: React.FC = () => {
  const frame = useQuadro();
  const {fps} = useVideoConfig();
  const sAtivo = spring({frame: Math.max(0, frame - Q_BOTAO_ATIVO), fps, config: {damping: 10, stiffness: 200, mass: 0.6}});
  const ativo = frame >= Q_BOTAO_ATIVO ? sAtivo : 0;
  // Aperto: afunda em 3 quadros e volta com mola.
  const fT = frame - Q_TOQUE;
  const afunda = interpolate(fT, [0, 3], [0, 1], {...clamp, easing: Easing.out(Easing.quad)});
  const volta = spring({frame: Math.max(0, fT - 3), fps, config: {damping: 9, stiffness: 240, mass: 0.5}});
  const aperto = fT < 0 ? 0 : afunda * (1 - volta);
  const escala = 1 + 0.04 * Math.sin(Math.min(1, ativo) * Math.PI) - 0.07 * aperto;
  // Onda branca do toque.
  const onda = interpolate(fT, [0, 12], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  return (
    <div
      style={{
        position: 'absolute',
        left: L.margem,
        right: L.margem,
        top: L.botaoTopo,
        height: L.botaoAltura,
        borderRadius: 999,
        overflow: 'hidden',
        background: COR.azul,
        opacity: 0.38 + 0.62 * Math.min(1, ativo),
        boxShadow: `0 ${(6 + 10 * Math.min(1, ativo)).toFixed(1)}px ${(14 + 14 * Math.min(1, ativo)).toFixed(1)}px rgba(0,100,224,${(0.12 + 0.24 * Math.min(1, ativo)).toFixed(3)})`,
        transform: `scale(${escala})`,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        color: COR.branco,
        fontWeight: PESO_TITULO,
        fontSize: 34,
        letterSpacing: '-0.01em',
      }}
    >
      {fT >= 0 && onda < 1 ? (
        <div
          style={{
            position: 'absolute',
            left: '50%',
            top: '50%',
            width: 560,
            height: 560,
            marginLeft: -280,
            marginTop: -280,
            borderRadius: '50%',
            background: COR.branco,
            opacity: 0.35 * (1 - onda),
            transform: `scale(${0.05 + 0.95 * onda})`,
          }}
        />
      ) : null}
      <span style={{position: 'relative'}}>{TELAS.cena5.enviar}</span>
    </div>
  );
};

/** Formulário (título, progresso, campos, botão): some quando vira check. */
const Formulario: React.FC = () => {
  const frame = useQuadro();
  // Some de 47 a 51: o "Enviar" fica azul cheio e afundado por uns 4 quadros antes.
  const p = interpolate(frame, [Q_TOQUE + 2, Q_CHECK + 3], [0, 1], {...clamp, easing: Easing.out(Easing.quad)});
  if (p >= 1) return null;
  return (
    <div
      style={{
        position: 'absolute',
        inset: 0,
        opacity: 1 - p,
        transform: `scale(${1 - 0.12 * p})`,
        transformOrigin: '50% 55%',
      }}
    >
      <div
        style={{
          position: 'absolute',
          left: L.margem,
          top: L.tituloTopo,
          fontWeight: PESO_TITULO,
          fontSize: 50,
          lineHeight: 1,
          color: COR.tinta,
          letterSpacing: '-0.03em',
        }}
      >
        {TELAS.cena5.formulario}
      </div>
      <Progresso />
      {TELAS.cena5.campos.map((_, i) => (
        <Campo key={i} i={i} />
      ))}
      <Botao />
    </div>
  );
};

// Faíscas que estouram em volta do check gigante.
// Só no arco de cima e nos lados, para não cair em cima do "Enviado!".
const FAISCAS = Array.from({length: 10}, (_, k) => ({
  ang: -205 + k * 26 + (k % 2 ? 6 : -4),
  cor: [COR.azul, COR.rosa, COR.amarelo, COR.verde][k % 4],
  dist: k % 2 ? 230 : 260,
  tam: k % 2 ? 14 : 18,
}));

const CENTRO_CHECK = {x: TELA_LARGURA / 2, y: 612};
const TAM_CHECK = 290;

const Sucesso: React.FC = () => {
  const frame = useQuadro();
  const {fps} = useVideoConfig();
  if (frame < Q_CHECK) return null;
  const fE = frame - Q_ENVIADO;
  const sE = spring({frame: Math.max(0, fE), fps, config: {damping: 10, stiffness: 190, mass: 0.6}});
  const fF = frame - (Q_CHECK + 5);
  const pF = interpolate(fF, [0, 16], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  // Respiro leve do check depois de assentar.
  const respiro = 1 + 0.015 * Math.sin((frame - Q_CHECK) / 5) * interpolate(frame, [Q_CHECK + 12, Q_CHECK + 18], [0, 1], clamp);
  return (
    <>
      {fF >= 0 && pF < 1
        ? FAISCAS.map((fs, k) => {
            const r = (fs.ang * Math.PI) / 180;
            const d = TAM_CHECK * 0.42 + (fs.dist - TAM_CHECK * 0.42) * pF;
            return (
              <div
                key={k}
                style={{
                  position: 'absolute',
                  left: CENTRO_CHECK.x + Math.cos(r) * d - fs.tam / 2,
                  top: CENTRO_CHECK.y + Math.sin(r) * d - fs.tam / 2,
                  width: fs.tam,
                  height: fs.tam,
                  borderRadius: k % 3 === 0 ? 4 : '50%',
                  background: fs.cor,
                  opacity: interpolate(pF, [0, 0.15, 0.7, 1], [0, 1, 1, 0]),
                  transform: `scale(${1 - 0.5 * pF}) rotate(${pF * 90}deg)`,
                }}
              />
            );
          })
        : null}
      <div
        style={{
          position: 'absolute',
          left: CENTRO_CHECK.x - TAM_CHECK / 2,
          top: CENTRO_CHECK.y - TAM_CHECK / 2,
          transform: `scale(${respiro})`,
          filter: 'drop-shadow(0 18px 30px rgba(0,180,120,0.30))',
        }}
      >
        <CheckAnimado inicio={Q_CHECK} tamanho={TAM_CHECK} corFundo={COR.verde} corCheck={COR.branco} onda />
      </div>
      {fE >= 0 ? (
        <div
          style={{
            position: 'absolute',
            left: 0,
            right: 0,
            top: CENTRO_CHECK.y + TAM_CHECK / 2 + 46,
            display: 'flex',
            justifyContent: 'center',
            fontWeight: PESO_TITULO,
            fontSize: 56,
            lineHeight: 1,
            color: COR.tinta,
            letterSpacing: '-0.03em',
            opacity: interpolate(fE, [0, 3], [0, 1], clamp),
            transform: `translateY(${(1 - sE) * 26}px) scale(${interpolate(sE, [0, 1], [0.5, 1])})`,
          }}
        >
          {TELAS.cena5.enviado}
        </div>
      ) : null}
    </>
  );
};

/** Janela do app: no fim encolhe e voa para o ícone do Muse na tela inicial. */
const JanelaApp: React.FC = () => {
  const p = useFechar();
  if (p >= 1) return null;
  const alvo = icone(ICONE_MUSE.col, ICONE_MUSE.lin);
  const escalaFinal = ICONE / TELA_LARGURA;
  const esc = interpolate(p, [0, 1], [1, escalaFinal]);
  const cx = interpolate(p, [0, 1], [TELA_LARGURA / 2, alvo.x + ICONE / 2]);
  const cy = interpolate(p, [0, 1], [TELA_ALTURA / 2, alvo.y + ICONE / 2]);
  return (
    <div
      style={{
        position: 'absolute',
        left: 0,
        top: 0,
        width: TELA_LARGURA,
        height: TELA_ALTURA,
        transform: `translate(${cx - TELA_LARGURA / 2}px, ${cy - TELA_ALTURA / 2}px) scale(${esc})`,
        transformOrigin: '50% 50%',
        borderRadius: interpolate(p, [0, 1], [72, 26 / escalaFinal]),
        overflow: 'hidden',
        background: COR.claro,
        opacity: interpolate(p, [0, 0.6, 1], [1, 1, 0]),
        boxShadow: p > 0 ? `0 30px 80px rgba(11,11,26,${(0.4 * p).toFixed(3)})` : undefined,
      }}
    >
      {/* Faixa branca atrás da barra de status. */}
      <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: BARRA_STATUS, background: COR.branco}} />
      <Cabecalho />
      <Formulario />
      <Sucesso />
    </div>
  );
};

// ---------------------------------------------------------------------------
// Tela inicial (aparece quando o app fecha).

/** Desenhos simples e genéricos dos ícones (sem marca, sem texto). */
const Glifo: React.FC<{k: number}> = ({k}) => {
  const c = 'rgba(255,255,255,0.92)';
  const t = k % 6;
  if (t === 0) return <div style={{width: 40, height: 40, borderRadius: '50%', border: `6px solid ${c}`, boxSizing: 'border-box'}} />;
  if (t === 1) return <div style={{width: 38, height: 38, borderRadius: 10, background: c}} />;
  if (t === 2)
    return (
      <div style={{display: 'flex', gap: 5, alignItems: 'flex-end', height: 40}}>
        {[18, 30, 40].map((h, j) => (
          <div key={j} style={{width: 9, height: h, borderRadius: 3, background: c}} />
        ))}
      </div>
    );
  if (t === 3) return <div style={{width: 26, height: 26, borderRadius: '50%', background: c, boxShadow: `0 0 0 8px rgba(255,255,255,0.35)`}} />;
  if (t === 4)
    return (
      <div style={{display: 'flex', flexDirection: 'column', gap: 6}}>
        {[44, 32, 38].map((w, j) => (
          <div key={j} style={{width: w, height: 7, borderRadius: 4, background: c}} />
        ))}
      </div>
    );
  return <div style={{width: 0, height: 0, borderLeft: '22px solid transparent', borderRight: '22px solid transparent', borderBottom: `38px solid ${c}`}} />;
};

const IconeGenerico: React.FC<{x: number; y: number; k: number}> = ({x, y, k}) => (
  <div
    style={{
      position: 'absolute',
      left: x,
      top: y,
      width: ICONE,
      height: ICONE,
      borderRadius: 26,
      background: 'rgba(255,255,255,0.2)',
      boxShadow: 'inset 0 0 0 1.5px rgba(255,255,255,0.22)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
    }}
  >
    <Glifo k={k} />
  </div>
);

const TelaInicial: React.FC = () => {
  const frame = useQuadro();
  const {fps} = useVideoConfig();
  const p = useFechar();
  // Pulso leve do ícone (picos em 90 e 120, na batida): o Muse segue trabalhando.
  const pulso = usePulso(Q_PULSO_ICONE, 30, 0.04);
  if (frame < Q_FECHA) return null;
  const zoom = interpolate(p, [0, 1], [1.12, 1]);
  const alvo = icone(ICONE_MUSE.col, ICONE_MUSE.lin);
  // O ícone do Muse dá um pulinho quando a janela "entra" nele.
  const sIcone = spring({frame: Math.max(0, frame - (Q_FECHA_FIM - 3)), fps, config: {damping: 8, stiffness: 220, mass: 0.5}});
  const icMuse = frame < Q_FECHA_FIM - 3 ? 1 : 1 + 0.16 * Math.sin(Math.min(1, sIcone) * Math.PI) * (1 - Math.min(1, (frame - Q_FECHA_FIM) / 14));
  // Anel girando em volta do ícone: o Muse segue trabalhando.
  const anelOp = interpolate(frame, [Q_FECHA_FIM, Q_FECHA_FIM + 6], [0, 1], clamp);
  const icones: React.ReactNode[] = [];
  let k = 0;
  for (let lin = 0; lin < 4; lin++) {
    for (let col = 0; col < COLUNAS; col++) {
      const pos = icone(col, lin);
      if (col === ICONE_MUSE.col && lin === ICONE_MUSE.lin) continue;
      icones.push(<IconeGenerico key={`${col}-${lin}`} x={pos.x} y={pos.y} k={k++} />);
    }
  }
  const dockTopo = TELA_ALTURA - 158;
  return (
    <div
      style={{
        position: 'absolute',
        inset: 0,
        opacity: interpolate(p, [0, 0.4], [0, 1], clamp),
        transform: `scale(${zoom})`,
      }}
    >
      {icones}
      {/* Ícone do Muse */}
      <div
        style={{
          position: 'absolute',
          left: alvo.x,
          top: alvo.y,
          width: ICONE,
          height: ICONE,
          borderRadius: 26,
          background: COR.branco,
          boxShadow: '0 10px 24px rgba(11,11,26,0.25)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          transform: `scale(${icMuse * pulso})`,
        }}
      >
        <AvatarMuse tamanho={68} />
        <svg
          width={ICONE + 32}
          height={ICONE + 32}
          viewBox="-66 -66 132 132"
          style={{position: 'absolute', left: -16, top: -16, opacity: anelOp}}
        >
          <circle r={61} fill="none" stroke="rgba(255,255,255,0.4)" strokeWidth={5} />
          <circle
            r={61}
            fill="none"
            stroke={COR.verde}
            strokeWidth={9}
            strokeLinecap="round"
            strokeDasharray="130 253"
            transform={`rotate(${(frame * 10).toFixed(1)})`}
          />
        </svg>
      </div>
      {/* Dock */}
      <div
        style={{
          position: 'absolute',
          left: 22,
          right: 22,
          top: dockTopo,
          height: 132,
          borderRadius: 40,
          background: 'rgba(255,255,255,0.18)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-around',
          padding: '0 10px',
        }}
      >
        {[0, 1, 2, 3].map((j) => (
          <div
            key={j}
            style={{
              width: ICONE - 6,
              height: ICONE - 6,
              borderRadius: 24,
              background: 'rgba(255,255,255,0.24)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            <Glifo k={j + 2} />
          </div>
        ))}
      </div>
    </div>
  );
};

/** Conteúdo inteiro da tela (passe como children do Celular). */
export const TelaFormulario: React.FC = () => (
  <div
    style={{
      position: 'absolute',
      left: 0,
      top: -BARRA_STATUS,
      width: TELA_LARGURA,
      height: TELA_ALTURA,
      fontFamily: FONTE,
    }}
  >
    <TelaInicial />
    <JanelaApp />
  </div>
);

/** A barra de status fica clara quando a tela inicial aparece. */
export const statusClaroEm = (frame: number) => frame >= Q_FECHA + 4;
