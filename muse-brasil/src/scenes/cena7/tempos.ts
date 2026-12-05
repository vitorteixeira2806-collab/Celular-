import {ASSENTAR, colcheia, ultimoQuadroParaCompletar} from '../../timing';

// CENA 7 (6 s, 180 quadros) — "Em português."
// Tudo em quadros LOCAIS (0 = corte nominal de entrada), na grade de 120 BPM.

export const DURACAO = 180;

/** Semicolcheia (1/16) a 120 BPM: 3,75 quadros. */
export const semi = (k: number) => Math.round(k * 3.75);
/** Fusa (1/32) a 120 BPM: 1,875 quadro. */
export const fusa = (k: number) => Math.round(k * 1.875);

// Balão azul do título: nasce no corte e cresce a partir do "rabinho".
export const Q_BALAO = 0;
// "Em português.": colcheias 0,5 e 1,5 -> 4, 11 -> completo em 21.
export const T_TITULO = [colcheia(0.5), colcheia(1.5)];
export const FIM_TITULO = T_TITULO[T_TITULO.length - 1] + ASSENTAR;

// Pílulas em cascata, sincronizadas com a narração ("no WhatsApp, iOS e Android"):
// colcheias 5, 7, 10, 11 -> 38, 53, 75, 83.
export const T_PILULAS = [5, 7, 10, 11].map(colcheia);
// O ícone de cada pílula salta 3 quadros depois do corpo.
export const ATRASO_ICONE = 3;
export const FIM_PILULAS = T_PILULAS.map((t) => t + ASSENTAR);

// "Grátis para o dia a dia.": uma semicolcheia por palavra, 26..31 -> 98, 101, 105, 109, 113, 116 -> completo em 126
// (entra junto com "e é grátis para o dia a dia" da narração).
export const T_APOIO1 = [26, 27, 28, 29, 30, 31].map(semi);
export const FIM_APOIO1 = T_APOIO1[T_APOIO1.length - 1] + ASSENTAR;
// Destaque amarelo suave passando por trás da frase inteira: 126 -> 138.
export const Q_PINCEL = 126;
export const DURACAO_PINCEL = 12;

// "Para maiores de 18 anos.": fusas 64..68 -> 120, 122, 124, 126, 128 -> completo em 138.
export const T_APOIO2 = [64, 65, 66, 67, 68].map(fusa);
export const FIM_APOIO2 = T_APOIO2[T_APOIO2.length - 1] + ASSENTAR;

// Legibilidade: tudo completo até ultimoQuadroParaCompletar(180) = 138 e fica até o corte.
export const LIMITE = ultimoQuadroParaCompletar(DURACAO);
