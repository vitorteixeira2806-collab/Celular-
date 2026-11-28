# Anúncio Engrenza: Receita Federal abre o código da reforma tributária

Propaganda vertical (Reels, Stories, TikTok, LinkedIn), 1080×1920, 30 fps, **60 s**,
H.264 (crf 18) + AAC 192k, com locução em português, legendas palavra a palavra
queimadas no vídeo e arquivo `.srt` separado.

## O que tem
- **Locução**: 8 falas em `vo/`, geradas no Higgsfield com Qwen TTS (`language: pt`,
  voz "Andre", instrução "locutor brasileiro nativo, sotaque paulista neutro, tom animado
  de comercial"). Roteiro coloquial ("pro", "pra", "segue a gente"); siglas escritas
  foneticamente (`ême-í-tê`, `cê-bê-ésse`, `ê-érre-pê`).
- **Cores**: cada cena tem sua paleta (laranja, ciano, rosa, âmbar, verde-limão,
  vermelho → dourado, violeta, azul da marca) com fundo aurora animado.
- **Legendas**: palavra ativa destacada em azul; tempo de cada palavra vem das pausas
  medidas em cada fala (`tl.py`). O `.srt` sai junto para subir no LinkedIn/YouTube.
- **Efeitos de cinema (todos em código)**: letterbox de abertura e fechamento, flare
  anamórfico, feixes de luz volumétricos, poeira em 3 profundidades, piso em perspectiva,
  bloom, aberração cromática e tremida nas pancadas, flashes, brilho que varre o texto,
  cartões e terminal em 3D com perspectiva, engrenagens girando e engrenando, letras
  cinéticas com mola, ondas de choque e linhas de velocidade nas pancadas, confete,
  glitch RGB, cortinas coloridas nos cortes, soquinho de câmera no tempo da música,
  grão de filme e vinheta.
- **Trilha original** (numpy/scipy, 120 BPM, Lá menor): braams, sub drops, impactos
  sincronizados com cada pancada visual, pulso de baixo em 16 avos, toms, risers,
  whooshes, cliques de teclado, ding no check, ducking automático sob a voz,
  master −14 LUFS / −1 dBTP.

| Arquivo | O quê |
|---|---|
| `tl.py` | cenas, falas, tempo de cada palavra, eventos de efeito |
| `fx.py` | motor de efeitos (camadas, câmera, bloom, flare, 3D, engrenagem) |
| `scenes.py` | as 8 cenas, legendas e composição do quadro |
| `score.py` | trilha + locução + efeitos sonoros, mix e master |
| `build.py` | stills, render paralelo, mux, `.srt`, conferência |

Usa fontes, logo e instrumentos de `../video-receita/`.

```bash
python3 build.py stills    # quadros de conferência + folha de contato
python3 build.py audio     # out/mix.wav + espectrograma + loudness
python3 build.py render    # engrenza-propaganda-receita.mp4 + .srt
python3 build.py check     # ffprobe, frames do final, loudness
```

O MP4 final não é versionado (tamanho).
