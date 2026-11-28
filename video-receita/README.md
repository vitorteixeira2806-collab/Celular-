# Vídeo Engrenza: Receita Federal abre o código da reforma tributária no GitHub

Reels/Stories/LinkedIn, 1080×1920, 30 fps, 36 s, H.264 (crf 18, yuv420p) + AAC 192k.
Tudo gerado por código (Python + Pillow + numpy + scipy + ffmpeg): sem banco de imagens, sem IA.

| Arquivo | O quê |
|---|---|
| `timeline.py` | tempos compartilhados por vídeo e trilha (cenas, batidas, digitação, dings) |
| `gfx.py` | paleta, fontes, easing, máscaras, fundo (grade + grão + vinheta), moldura, logo |
| `video.py` | as 7 cenas e `frame(t)` |
| `music.py` | trilha original 120 BPM em Lá menor (Am7–Fmaj7–C–G), master −13,5 LUFS / −1 dBTP |
| `build.py` | stills + folha de contato, render paralelo por cena, concat, mux, conferência |
| `fonts/` | Space Grotesk e JetBrains Mono (subset latin, `.woff`, licença OFL) via `npm pack @fontsource/...` |

O símbolo do logo usa `../assets/logo-engrenza.png` (cores e forma conferidas contra o PNG oficial).

## Como gerar

```bash
pip install pillow numpy scipy pyloudnorm
python3 build.py stills      # out/stills/*.png + out/still_contato.png (checa margens)
python3 build.py music       # out/trilha.wav + espectrograma e waveform + ebur128
python3 build.py render      # engrenza-receita-github.mp4 (uma cena por núcleo)
python3 build.py check       # ffprobe, frames do arquivo final, loudness
```

O MP4 final (~100 MB por causa do grão em crf 18) não é versionado: passa do limite de 100 MB do GitHub.
