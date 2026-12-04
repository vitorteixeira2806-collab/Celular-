# Engrenza — "O Muse chegou ao Brasil" (HyperFrames)

Reels de 30 s (1080×1920, 30 fps) explicando o Muse, agente pessoal de IA da Meta, lançado
no Brasil em 03/12/2026.

- **Fatos**: só da sala de imprensa oficial da Meta — "Introducing Muse" (about.fb.com, set/2026),
  "Muse, o agente pessoal de IA da Meta, chega ao Brasil" e "Muse chega ao Brasil conectado às marcas…"
  (about.fb.com/br, 03/12/2026).
- **Imagens**: mídia oficial da Meta (arte de Ipanema, logo "M", 4 vídeos de demonstração do app);
  links em `prep.py`. Originais em `src/` (não versionados).
- `prep.py` recorta o celular dos vídeos e acelera os trechos; `score.py` gera a trilha
  (120 BPM, −14 LUFS); `gen.py` gera as cenas; `tl.py` é a linha do tempo comum.

```bash
python3 prep.py && python3 score.py && python3 gen.py
L="node ../.claude/skills/hyperframes/scripts/plugin-cli.mjs"
HYPERFRAMES_NO_TELEMETRY=1 $L check
HYPERFRAMES_NO_TELEMETRY=1 $L render --quality delivery -o renders/engrenza-muse.mp4
```
