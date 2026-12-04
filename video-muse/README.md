# Engrenza — "O Muse chegou ao Brasil" (HyperFrames)

Reels de 35 s (1080×1920, 30 fps), com locução em português explicando o Muse, agente pessoal de IA da Meta, lançado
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
HYPERFRAMES_NO_TELEMETRY=1 $L render --quality delivery -o renders/engrenza-muse-fluido.mp4
```

## Locução
Um único take contínuo em `vo_single/take.wav` (Qwen TTS, `language: pt`, voz "Andre", instrução de
conversa fluida de Reels), com os tempos de palavra do Whisper em `vo_single/take.json`. `tl.py` corta
cada cena na pausa real antes da frase e põe cada destaque na palavra falada; a música abaixa sob a
voz (`score.py`). As 8 falas separadas da versão anterior continuam em `vo/` só como histórico.
