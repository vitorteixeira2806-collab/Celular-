# Engrenza: "Simples Nacional: o que muda em 2027" (HyperFrames)

Reels de 46,7 s (1080×1920, 30 fps), com locução em português, em estilo **vidro líquido**:
cartões translúcidos que desfocam o fundo, borda especular, reflexo que passa e entrada com efeito de gota.
O fundo é um papel de parede de manchas de cor calculado em tempo absoluto, por isso continua sem emenda entre as cenas.

- **Dados**: carrossel de referência enviado pelo usuário, conferidos em notícias de out–dez/2026:
  - fim da escala 6x1 a partir de 16/12/2026, jornada de 42 h e depois 40 h;
  - PIS e Cofins viram CBS em 1º/1/2027;
  - fim do regime de caixa no Simples em 2027;
  - crédito de CBS limitado ao valor pago na guia.
  A tela final pede para confirmar com o contador.
- **Nada do carrossel original foi copiado**: não há fotos, pessoas ou marca da V4. Todas as telas são desenhadas em código.
- **Arquivos**:
  - `tl.py`: linha do tempo, a partir da locução.
  - `gen.py`: gera as cenas.
  - `score.py`: trilha de 100 BPM, efeitos de `sfx.json` e mix a −14 LUFS.
  - `legendas.py`: gera `legendas.srt`.
- **Locução**: um take contínuo em `vo/take.wav` (Qwen TTS, pt), com os tempos de palavra do Whisper em `vo/take.json`.
  Em `tl.GAPS` entram respiros de silêncio nos cortes, para cada tela ser lida.
- **Fontes**: Inter Display e Inter (OFL), em `assets/fonts`.

```bash
python3 gen.py && python3 score.py && python3 legendas.py
L="node ../.claude/skills/hyperframes/scripts/plugin-cli.mjs"
HYPERFRAMES_NO_TELEMETRY=1 $L check
HYPERFRAMES_NO_TELEMETRY=1 $L render --quality delivery --fps 30 -o renders/raw.mp4
ffmpeg -i renders/raw.mp4 -c:v libx264 -preset slow -crf 21 -c:a aac -b:a 192k -ar 48000 -movflags +faststart renders/engrenza-simples-2027.mp4
```
