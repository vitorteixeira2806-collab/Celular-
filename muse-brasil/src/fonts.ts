import {loadFont} from '@remotion/fonts';
import {staticFile} from 'remotion';

// Inter (OFL) servida localmente: 800 = ExtraBold (títulos), 400 = Regular (apoio).
// loadFont segura a renderização até a fonte carregar.
export const fontesProntas = Promise.all([
  loadFont({family: 'Inter', url: staticFile('fonts/inter-latin-800-normal.woff2'), weight: '800'}),
  loadFont({family: 'Inter', url: staticFile('fonts/inter-latin-400-normal.woff2'), weight: '400'}),
]);
