import {separarPalavras} from '../../components/PalavraPorPalavra';
import {TEXTOS} from '../../textos';
import {ASSENTAR, batida, colcheia} from '../../timing';

// CENA 4 (5 s, 150 quadros) — "Planeja viagens."
// Tudo na grade de 120 BPM: batida = 15 quadros, colcheia = 7,5.

export const DURACAO = 150;

// Título: 4, 11 -> completo em 21.
export const T_TITULO = [0.5, 1.5].map(colcheia);
export const FIM_TITULO = T_TITULO[T_TITULO.length - 1] + ASSENTAR;

// Celular sobe de baixo (já começa na transição) e assenta por volta de 24.
export const Q_CELULAR = -2;
// Cartão da viagem dentro do app.
export const Q_CARTAO = colcheia(3); // 23

// Avião voa em arco de 8 a 62; o rastro pontilhado some de 84 a 116.
export const Q_AVIAO_INI = 8;
export const Q_AVIAO_FIM = 62;
export const Q_RASTRO_SAI_INI = 84;
export const Q_RASTRO_SAI_FIM = 116;

// Itens: entram nas colcheias "fracas" e o check cai em cima da batida.
export const Q_ITENS = [5, 7, 9, 11].map(colcheia); // 38, 53, 68, 83
export const Q_CHECKS = [6, 8, 10, 12].map(colcheia); // 45, 60, 75, 90
// "Planejando sua viagem…" para de digitar quando o último check termina
// de desenhar (check desenha de +4 a +14): colcheia 14 = 105.
export const Q_DIGITANDO_FIM = colcheia(14);

// Selos fora do celular (primeiro plano).
export const Q_BILHETE = batida(2); // 30
export const Q_PINO = batida(4); // 60

// Apoio: colcheias 5..12 -> 38 ... 90, completo em 100 (<= 108).
const N_APOIO = separarPalavras(TEXTOS.cena4.apoio).length;
export const T_APOIO = Array.from({length: N_APOIO}, (_, i) => colcheia(5 + i));
export const FIM_APOIO = T_APOIO[T_APOIO.length - 1] + ASSENTAR;
