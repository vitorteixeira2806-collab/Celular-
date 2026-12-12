# Vídeo da Confraternização Artec Galvanotécnica (Restaurante da Fazenda)

Vídeo vertical para celular (1080x1920, 30 fps, 74 s) feito com as fotos da confraternização,
com trilha sonora original composta aqui (sem direitos de terceiros).

## O que tem no vídeo

| Tempo | Música | Cena |
|---|---|---|
| 0–8 s | introdução | Título "Confraternização / Artec Galvanotécnica / 2026" escrito à mão em dourado, foco revelando o letreiro do restaurante |
| 8–24 s | verso | Fotos da mesa com pan e zoom; legendas "Mesa cheia, / coração cheio. / Boas conversas, / muitas risadas." |
| 24–40 s | refrão 1 | Confete, "Um brinde à amizade", flash de câmera, faixas deslizantes, montagem rápida na batida |
| 40–48 s | pausa | Rolo de filme em tom de memória: "Momentos assim... ficam pra sempre." |
| 48–68 s | refrão 2 | Foto do grupo, mural de polaroids caindo na batida, "Obrigado a todos!", zoom para dentro da foto principal |
| 68–74 s | final | Explosão de confete, "Até a próxima!", "Artec Galvanotécnica / Confraternização 2026" e fade |

Efeitos: Ken Burns, chicote (whip pan), zoom blur, flashes, vazamentos de luz, bokeh dourado,
brilhos, confete com física, pulsação na batida do refrão.

## Pastas

```
video.py           renderizador do vídeo (Python + OpenCV + Pillow, saída via ffmpeg)
musica/compose.py  compõe e renderiza a trilha (MIDI + FluidSynth + soundfont FluidR3_GM)
fontes/            Great Vibes, Playfair Display, Montserrat (licença OFL)
fotos/             fotos originais (NÃO versionadas)
saida/             vídeos prontos (NÃO versionados)
```

**Privacidade:** este repositório é público, por isso `fotos/`, `saida/` e o áudio gerado estão
no `.gitignore`. Só o código vai para o Git.

## Como refazer

```bash
sudo apt-get install -y fluidsynth fluid-soundfont-gm ffmpeg
pip install "opencv-python-headless<5" pillow numpy mido
cd confraternizacao
python3 musica/compose.py              # gera musica/trilha.wav
python3 video.py --render --jobs 4     # gera saida/
python3 video.py --stills 3,25,60      # quadros de teste em tmp/stills/
```

Textos das legendas: lista `CAPTIONS` no `video.py`. Ordem e enquadramento das fotos: `SCENES`,
`STRIPS`, `MONTAGE`, `FILM` e `SLOTS`.
