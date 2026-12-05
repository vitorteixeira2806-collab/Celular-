import {Easing, interpolate} from 'remotion';
import {ASSENTAR, ultimoQuadroParaCompletar} from '../../timing';

// CENA 6 (3 s, 90 quadros) — "+20 parceiros no Brasil".
// Tudo em quadros LOCAIS (0 = corte nominal de entrada).

export const DURACAO = 90;

/** Semicolcheia (1/16) a 120 BPM: 3,75 quadros. */
export const semi = (k: number) => Math.round(k * 3.75);

// Contador "+0" aparece com pop e conta 0 -> 20 (nunca passa de 20).
export const Q_CONTADOR = 2; // pop de entrada do "+0"
export const Q_CONTA_INICIO = semi(1); // 4
export const Q_CONTA_FIM = semi(8); // 30: chega em +20 (pop + confete + ding)

// Rótulo "parceiros no Brasil": 8, 12, 15 -> completo em 25 (semicolcheias 2 e 4;
// o "no" entra 1 quadro depois da semicolcheia 3 para não encostar em "parceiros"
// enquanto as duas palavras ainda estão no overshoot do pop).
export const T_ROTULO = [semi(2), semi(3) + 1, semi(4)];
// Pincel amarelo atrás de "Brasil": começa 2 quadros antes do pop da palavra
// (a palavra escura nasce em cima do amarelo, nunca escura sobre o fundo escuro).
export const Q_PINCEL = T_ROTULO[T_ROTULO.length - 1] - 2;
export const FIM_ROTULO = T_ROTULO[T_ROTULO.length - 1] + ASSENTAR;

// Apoio "E mais marcas em breve.": semicolcheias 6..10 -> 23, 26, 30, 34, 38 -> completo em 48.
export const T_APOIO = [6, 7, 8, 9, 10].map(semi);
export const FIM_APOIO = T_APOIO[T_APOIO.length - 1] + ASSENTAR;

// Legibilidade: tudo completo até ultimoQuadroParaCompletar(90) = 48 e fica até o corte.
export const LIMITE = ultimoQuadroParaCompletar(DURACAO);

/**
 * Valor do contador no quadro (inteiro 0..20). Curva com desaceleração
 * (ease-out de potência 1,6), arredondada para baixo: só mostra 20 em Q_CONTA_FIM
 * e nunca passa de 20.
 */
export const valorContador = (frame: number, final: number) => {
  if (frame >= Q_CONTA_FIM) return final;
  const p = interpolate(frame, [Q_CONTA_INICIO, Q_CONTA_FIM], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: (t) => 1 - Math.pow(1 - t, 1.6),
  });
  return Math.min(final - 1, Math.floor(final * p + 1e-9));
};

/** Progresso suave (0..1) da contagem, para o brilho e a escala. */
export const progressoContagem = (frame: number) =>
  interpolate(frame, [Q_CONTA_INICIO, Q_CONTA_FIM], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.quad),
  });
