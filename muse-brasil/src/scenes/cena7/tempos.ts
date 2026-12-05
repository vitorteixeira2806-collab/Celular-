import {ASSENTAR, colcheia, ultimoQuadroParaCompletar} from '../../timing';

// CENA 7 (6 s, 180 quadros) — "Em português."
// Tudo em quadros LOCAIS (0 = corte nominal de entrada), na grade de 120 BPM.

export const DURACAO = 180;

/** Semicolcheia (1/16) a 120 BPM: 3,75 quadros. */
export const semi = (k: number) => Math.round(k * 3.75);

// Balão azul do título: nasce no corte e cresce a partir do "rabinho".
export const Q_BALAO = 0;
// "Em português.": colcheias 0,5 e 1,5 -> 4, 11 -> completo em 21.
export const T_TITULO = [colcheia(0.5), colcheia(1.5)];
export const FIM_TITULO = T_TITULO[T_TITULO.length - 1] + ASSENTAR;

// Pílulas em cascata, uma por colcheia: 30, 38, 45, 53.
export const T_PILULAS = [4, 5, 6, 7].map(colcheia);
// O ícone de cada pílula salta 3 quadros depois do corpo.
export const ATRASO_ICONE = 3;
export const FIM_PILULAS = T_PILULAS.map((t) => t + ASSENTAR);

// "Grátis para o dia a dia.": colcheias 10..14 -> 75, 83, 90, 98, 105 -> completo em 115.
export const T_APOIO1 = [10, 11, 12, 13, 14].map(colcheia);
export const FIM_APOIO1 = T_APOIO1[T_APOIO1.length - 1] + ASSENTAR;
// Destaque amarelo suave passando por trás da frase inteira: 108 -> 120.
export const Q_PINCEL = 108;
export const DURACAO_PINCEL = 12;

// "Para maiores de 18 anos.": semicolcheias 30..34 -> 113, 116, 120, 124, 128 -> completo em 138.
export const T_APOIO2 = [30, 31, 32, 33, 34].map(semi);
export const FIM_APOIO2 = T_APOIO2[T_APOIO2.length - 1] + ASSENTAR;

// Legibilidade: tudo completo até ultimoQuadroParaCompletar(180) = 138 e fica até o corte.
export const LIMITE = ultimoQuadroParaCompletar(DURACAO);
