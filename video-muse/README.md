# Engrenza — "O Muse chegou ao Brasil" (HyperFrames)

Reels de 36 s (versão animada v3) (1080×1920, 30 fps), com locução em português explicando o Muse, agente pessoal de IA da Meta, lançado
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
HYPERFRAMES_NO_TELEMETRY=1 $L render --quality delivery -o renders/muse-brasil-v3-animado.mp4
```

## Locução
Um único take contínuo em `vo_single/take.wav` (Qwen TTS, `language: pt`, voz "Andre", instrução de
conversa fluida de Reels), com os tempos de palavra do Whisper em `vo_single/take.json`. `tl.py` corta
cada cena na pausa real antes da frase e põe cada destaque na palavra falada; a música abaixa sob a
voz (`score.py`). As 8 falas separadas da versão anterior continuam em `vo/` só como histórico.

## Versões
- `renders/muse-brasil-v2.mp4`: correções do briefing (telas em português e em reais, +20 em grade, CTA).
- `renders/muse-brasil-v3-animado.mp4`: a mesma, com animações e efeitos (ver REVIEW.md, rodada 5).
- `phone.py` desenha as telas do celular; `sfx.json` (gerado por `gen.py`) lista os efeitos sonoros
  que `score.py` coloca na trilha; `legendas.py` gera `legendas.srt`. Fonte Inter (OFL, `assets/fonts`).
