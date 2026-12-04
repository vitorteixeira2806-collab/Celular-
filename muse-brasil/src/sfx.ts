// Efeitos sonoros leves. Cada cena exporta uma lista com quadros LOCAIS
// (0 = corte nominal de entrada da cena); o Video.tsx soma o início da cena.
// O whoosh das transições entre cenas é colocado automaticamente pelo Video.tsx:
// não repita whoosh no corte.
export type TipoSfx = 'pop' | 'whoosh' | 'ding';

export type Sfx = {
  quadro: number;
  tipo: TipoSfx;
  volume?: number; // 0..1, padrão por tipo em Video.tsx
};
