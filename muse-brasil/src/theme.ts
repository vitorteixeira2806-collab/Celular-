// Identidade visual do vídeo "O Muse chegou ao Brasil".
export const LARGURA = 1080;
export const ALTURA = 1920;
export const FPS = 30;

export const COR = {
  azul: '#0064E0', // azul Muse
  amarelo: '#FFD900',
  rosa: '#FF2E7E',
  verde: '#00E5A0',
  claro: '#F7F7F5', // fundo claro
  escuro: '#0B0B1A', // fundo escuro
  branco: '#FFFFFF',
  tinta: '#0B0B1A', // texto sobre fundo claro
  cinza: '#8C8C9A', // texto apagado
  cinzaClaro: '#E7E7EC',
  azulEngrenza: '#48A4EC', // faixa central do símbolo oficial da Engrenza
} as const;

// Inter ExtraBold (800) para títulos, Inter Regular (400) para apoio.
export const FONTE = "'Inter', system-ui, sans-serif";
export const PESO_TITULO = 800;
export const PESO_APOIO = 400;

// Margem segura do Reels: nada de texto fora dessa caixa.
export const MARGEM = {
  topo: 120,
  base: 160,
  lateral: 80,
} as const;

// Caixa útil (área segura) em pixels.
export const AREA_SEGURA = {
  x: MARGEM.lateral,
  y: MARGEM.topo,
  largura: LARGURA - 2 * MARGEM.lateral,
  altura: ALTURA - MARGEM.topo - MARGEM.base,
} as const;
