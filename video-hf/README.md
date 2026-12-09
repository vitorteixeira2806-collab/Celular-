# Engrenza — versão HyperFrames

Remake do anúncio da Receita Federal em [HyperFrames](https://hyperframes.heygen.com) (HTML + GSAP
renderizado para vídeo), 1080×1920, 30 fps, 57,5 s.

- `gen.py` gera `index.html` e `compositions/*.html` a partir de `../video-propaganda/tl.py`
  (cenas, falas alinhadas pelo Whisper, pancadas, digitação). Rode de novo se a locução mudar.
- O áudio (`assets/mix.wav`) vem de `../video-propaganda/score.py` (não versionado).
- GSAP fica local em `assets/vendor/` (o CDN não é usado no render).
- `REVIEW.md`: decisões e o que foi medido.

```bash
cd ../video-propaganda && python3 align.py && python3 score.py && cp out/mix.wav ../video-hf/assets/
cd ../video-hf && python3 gen.py
L="node ../.claude/skills/hyperframes/scripts/plugin-cli.mjs"
HYPERFRAMES_NO_TELEMETRY=1 $L check
HYPERFRAMES_NO_TELEMETRY=1 $L render --quality delivery -o renders/engrenza-hyperframes.mp4
```
