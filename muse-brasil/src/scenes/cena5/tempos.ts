import {separarPalavras} from '../../components/PalavraPorPalavra';
import {TEXTOS} from '../../textos';
import {ASSENTAR, colcheia} from '../../timing';

// CENA 5 (4 s, 120 quadros) — "Preenche formulários."
// Grade de 120 BPM: colcheia = 7,5 quadros, semicolcheia = 3,75.
// Último quadro para uma frase completar: ultimoQuadroParaCompletar(120) = 78.

export const DURACAO = 120;

/** Semicolcheia (1/16) a 120 BPM. */
export const semi = (k: number) => Math.round(k * 3.75);

// Título: 4, 11 -> completo em 21 e fica até o corte.
export const T_TITULO = [0.5, 1.5].map(colcheia);
export const FIM_TITULO = T_TITULO[T_TITULO.length - 1] + ASSENTAR;

// Celular sobe de baixo (já começa na transição) e assenta por volta de 18.
export const Q_CELULAR = -4;
// Engrenagens estouram uma a uma.
export const Q_ENGRENAGENS = [1, 4, 7];

// Formulário se preenche sozinho: foco (contorno azul) e digitação de cada campo.
export const Q_FOCO = [6, 20, 30, 38];
export const Q_DIGITA: Array<[number, number]> = [
  [8, 19],
  [21, 29],
  [31, 37],
  [39, 42],
];
/** Quadro em que cada campo fica pronto (check pequeno no campo). */
export const Q_CAMPO_OK = Q_DIGITA.map(([, fim]) => fim + 1); // 20, 30, 38, 43

// Botão "Enviar": acende enquanto o último campo é digitado (azul cheio ~44),
// é apertado em 45 e o formulário vira um check gigante.
export const Q_BOTAO_ATIVO = 40;
export const Q_TOQUE = semi(12); // 45
export const Q_CHECK = 48;
export const Q_ENVIADO = semi(13); // 49: "Enviado!" logo depois do check

// "App fechado": a janela do app encolhe para o ícone na tela inicial.
export const Q_FECHA = semi(16); // 60 (termina ~70; "fechado." cai em 64)
export const Q_FECHA_FIM = 70;
// Notificação desce na tela inicial (assentada por volta de 77, <= 78).
export const Q_NOTIF = semi(18); // 68
// Pulso leve no ícone do Muse na tela inicial (picos em 90 e 120, na batida).
export const Q_PULSO_ICONE = colcheia(10); // 75

// Apoio: semicolcheias 10..17 -> 38, 41, 45, 49, 53, 56, 60, 64; completo em 74 (<= 78).
const N_APOIO = separarPalavras(TEXTOS.cena5.apoio).length;
export const T_APOIO = Array.from({length: N_APOIO}, (_, i) => semi(10 + i));
export const FIM_APOIO = T_APOIO[T_APOIO.length - 1] + ASSENTAR;
