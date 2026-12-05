import {ASSENTAR, ultimoQuadroParaCompletar} from '../../timing';

// CENA 8 (4 s, 120 quadros) — "Final".
// Tudo em quadros LOCAIS (0 = corte nominal de entrada), na grade de 120 BPM.

export const DURACAO = 120;

/** Semicolcheia (1/16) a 120 BPM: 3,75 quadros. */
export const semi = (k: number) => Math.round(k * 3.75);
/** Fusa (1/32) a 120 BPM: 1,875 quadro. */
export const fusa = (k: number) => Math.round(k * 1.875);

// Confete em chuva: começa já na transição (-6) e some todo até o quadro 57.
// Os pedaços nascem numa faixa de 700 px acima do quadro e entram pelo topo aos poucos.
export const Q_CONFETE = -6;
export const CONFETE_ESPALHAR = 8; // pedaços soltos ao longo de 8 quadros
export const CONFETE_VIDA = 56; // último pedaço some em -6 + 7 + 56 = 57
export const CONFETE_QUEDA = 24; // px/quadro (0,8..1,2 x)
export const CONFETE_ALTURA = 700;

// Logo: cresce de 0,6x até 1 com spring (0 -> ~16, sobra máx. ~1,02x, sempre na área segura), depois o brilho passa da
// esquerda para a direita (14 -> 34).
export const Q_LOGO = 0;
export const Q_BRILHO = 14;
export const DURACAO_BRILHO = 20;

// "Siga a Engrenza: IA aplicada ao seu negócio.": 8 palavras em semicolcheias
// 3..10 -> 11, 15, 19, 23, 26, 30, 34, 38 -> completo em 48.
export const T_CHAMADA = [3, 4, 5, 6, 7, 8, 9, 10].map(semi);
export const FIM_CHAMADA = T_CHAMADA[T_CHAMADA.length - 1] + ASSENTAR;

// Botão CTA: pula com bounce em 30; palavras em semicolcheias 8..11 -> 30, 34, 38, 41
// -> completo em 51. A seta entra com a última palavra e dá dois empurrõezinhos.
export const Q_BOTAO = semi(8);
export const T_CTA = [8, 9, 10, 11].map(semi);
export const FIM_CTA = T_CTA[T_CTA.length - 1] + ASSENTAR;
export const Q_SETA = T_CTA[T_CTA.length - 1];
export const Q_EMPURRAO = 47; // dois empurrões de 5 quadros: 47 -> 57
export const DURACAO_EMPURRAO = 5;

// Pulso do botão: duas batidas de colcheia, 45 -> 52,5 -> 60, termina em escala 1.
export const Q_PULSO = 45;
export const PERIODO_PULSO = 7.5;
export const Q_PULSO_FIM = 60;

// "Fonte e imagens: Meta, dez/2026.": fusas 21..25 -> 39, 41, 43, 45, 47 -> completo em 57.
export const T_FONTE = [21, 22, 23, 24, 25].map(fusa);
export const FIM_FONTE = T_FONTE[T_FONTE.length - 1] + ASSENTAR;

// Pausa final: de 60 até o fim (119) a cena fica TOTALMENTE parada (2 s para ler e tocar).
export const Q_CONGELA = 60;

// Legibilidade: tudo completo bem antes de ultimoQuadroParaCompletar(120) = 78.
export const LIMITE = ultimoQuadroParaCompletar(DURACAO);
