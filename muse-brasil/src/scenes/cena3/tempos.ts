import {separarPalavras} from '../../components/PalavraPorPalavra';
import {TEXTOS} from '../../textos';
import {ASSENTAR, colcheia} from '../../timing';

// CENA 3 (5 s, 150 quadros) — "Compara preços e compra."
// Tudo na grade de 120 BPM: colcheia = 7,5 quadros, semicolcheia = 3,75.

/** Semicolcheia (1/16) a 120 BPM. */
export const semi = (k: number) => Math.round(k * 3.75);

// Título: 4, 11, 19, 26 -> completo em 36.
export const T_TITULO = [0.5, 1.5, 2.5, 3.5].map(colcheia);

// Celular entra girando em 3D a partir de -2 (já vem na transição): chega em ~10 e endireita até ~24.
export const Q_CELULAR = -2;
export const Q_BOLHA = colcheia(2); // 15: pedido do usuário
export const Q_PRODUTO = colcheia(3); // 23: "Fone sem fio"
export const Q_CARTOES = [colcheia(4), colcheia(5), colcheia(6)]; // 30, 38, 45
export const Q_BARATO = colcheia(8); // 60: selo "Mais barato" + confete
export const Q_PAINEL = colcheia(10); // 75: painel de aprovação sobe
export const Q_PULSO = colcheia(12); // 90: "Aprovar" pulsa (picos nas batidas 7 e 9)
export const Q_SELO = colcheia(12); // 90: selo "com o seu OK"

// Apoio: semicolcheias 15..26 -> 56 ... 98, completo em 108 (= ultimoQuadroParaCompletar(150)).
const N_APOIO = separarPalavras(TEXTOS.cena3.apoio).length;
export const T_APOIO = Array.from({length: N_APOIO}, (_, i) => semi(15 + i));
export const FIM_TITULO = T_TITULO[T_TITULO.length - 1] + ASSENTAR;
export const FIM_APOIO = T_APOIO[T_APOIO.length - 1] + ASSENTAR;
