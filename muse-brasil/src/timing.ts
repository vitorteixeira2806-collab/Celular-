import cenasJson from './cenas.json';
import {FPS} from './theme';

// Música a 120 BPM: uma batida a cada 15 quadros (30 fps).
export const BPM = 120;
export const QUADROS_POR_BATIDA = (FPS * 60) / BPM; // 15
export const QUADROS_POR_COLCHEIA = QUADROS_POR_BATIDA / 2; // 7,5

/** Quadro (local da cena) da k-ésima colcheia. k=2 é uma batida (15 quadros). */
export const colcheia = (k: number) => Math.round(k * QUADROS_POR_COLCHEIA);
/** Quadro (local da cena) da n-ésima batida. */
export const batida = (n: number) => Math.round(n * QUADROS_POR_BATIDA);

// Transição entre cenas: zoom 1.05x + fade + blur leve, 12 quadros
// (6 antes e 6 depois do corte nominal).
export const TRANSICAO = 12;
export const MEIA_TRANSICAO = TRANSICAO / 2;

// Cada frase fica legível por no mínimo 1,2 s depois de completa.
export const LEITURA_MIN = Math.round(1.2 * FPS); // 36 quadros

// Uma palavra "completa" (spring assentado) uns 10 quadros depois do pop.
export const ASSENTAR = 10;

export type Cena = {
  id: number;
  nome: string;
  inicio: number; // quadro global do corte nominal de entrada
  duracao: number; // quadros
};

// Todos os cortes caem em cima da batida (múltiplos de 15).
// Fonte única: cenas.json (lido também pelo gerador de áudio).
// 1: 0–4 s · 2: 4–8 s · 3: 8–13 s · 4: 13–18 s · 5: 18–22 s · 6: 22–25 s · 7: 25–31 s · 8: 31–35 s
export const CENAS: Cena[] = cenasJson;

export const DURACAO_TOTAL = 1050; // 35 s

/**
 * Último quadro local em que uma frase pode terminar de entrar para continuar
 * legível por 1,2 s antes de a transição de saída começar.
 */
export const ultimoQuadroParaCompletar = (duracaoCena: number) =>
  duracaoCena - MEIA_TRANSICAO - LEITURA_MIN;
