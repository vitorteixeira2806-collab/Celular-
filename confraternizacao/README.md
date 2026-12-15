# Vídeo da Confraternização Artec Galvanotécnica (Restaurante da Fazenda)

Vídeo vertical para celular (1080x1920, 30 fps, 74 s) feito com as fotos da confraternização e um
trecho de vídeo do bufê gravado no celular.

**Trilha:** arranjo pop original e animado de "Jingle Bells" ("Bate o Sino", J. L. Pierpont, 1857,
domínio público), composto e gerado aqui por `musica/compose.py` (120 BPM, compasso de 2 s).
Não usa gravação nem arranjo de terceiros. Os cortes e flashes do vídeo caem nas batidas, e as
estrelas douradas nas notas da melodia (os ataques são lidos de `musica/trilha.mid`).

## O que tem no vídeo

| Tempo | Música | Cena |
|---|---|---|
| 0–8 s | introdução: guizos e o "jin-gle bells" do glockenspiel | O título inteiro "Confraternização / Artec Galvanotécnica / 2026" já no primeiro quadro (é a miniatura no WhatsApp). Um brilho dourado varre o título no primeiro "jin-gle bells", uma estrela acende em cada nota do glockenspiel. No compasso 3 o foco vai para o letreiro do restaurante e o título sobe. "Uma noite entre amigos" entra no riser, e o rufo leva à primeira foto. Purpurina dourada caindo. |
| 8–12 s | verso | O vídeo do bufê (sem o som ambiente) logo depois da chegada: as panelas de barro fumegantes em câmera lenta suave com um leve avanço da câmera (8–10) e, no corte seco do compasso 10,0, o bufê de saladas num deslize firme e contínuo (a velocidade do vídeo compensa a freada do celular) que embala o chicote de 12,0. Entra "Mesa cheia,". |
| 12–24 s | verso | Fotos da mesa com pan e zoom e chicotes (whip pan) nos compassos. Legendas em duas linhas que atravessam o corte: "Mesa cheia, / coração cheio." e "Boas conversas, / muitas risadas." (esta pula no "ha-ha-HA!" dos metais). |
| 24–32 s | refrão 1 (o "drop") | Flash e confete em 24,0. "Um brinde à amizade", com estrelinhas a cada "jin-gle bells" do trompete. Pan até o copo erguido e corte no prato de 30,0. |
| 32–36 s | refrão 1 | Três faixas de foto que entram e pulsam na batida. |
| 36–40 s | refrão 1 | Montagem com um corte a cada tempo, o "HEY!" em 39,0 e o respiro em sépia antes da pausa. |
| 40–48 s | pausa | Rolo de filme em tom de memória, "Momentos assim... ficam pra sempre.", com purpurina dourada. O rolo acelera na virada (44–48) e mergulha no acorde de passagem (47,0). |
| 48–52 s | refrão 2 (mudança de tom) | Foto do grupo com chuva de confete e estrelinhas nos "jin-gle bells". |
| 52–64 s | refrão 2 | Mural de polaroides pousando na batida. A foto principal chega em 58,5. "Obrigado a todos! / pela noite incrível". |
| 64–68 s | "one / horse / o- / pen" | Zoom em escada, um degrau por acorde (cada um mais forte que o anterior), para dentro da foto principal; as outras polaroides desfocam e escurecem em volta dela. |
| 68–74 s | final "SLEIGH!" | Flash e confete. Seis estrelas acendem na escala do glockenspiel e, logo depois, "Até a próxima!" é escrito. "Artec Galvanotécnica / Confraternização 2026 / Boas festas · Feliz 2027" e purpurina. No fim o texto sai de baixo para cima, o grupo sai de foco e só então a imagem se funde no primeiro quadro, então o vídeo fecha em loop sem emenda. |

Efeitos: Ken Burns com borrão de movimento, chicote (whip pan), zoom blur, flashes de exposição
(no máximo 3 por segundo), vazamentos de luz, bokeh e purpurina dourada em 3 camadas, estrelas
presas às notas da trilha, confete com física e pulsação na batida dos refrões.

## Pastas

```
video.py           renderizador do vídeo (Python + OpenCV + Pillow, saída via ffmpeg)
musica/compose.py  compõe e renderiza a trilha (MIDI + FluidSynth + soundfont FluidR3_GM)
fontes/            Great Vibes, Playfair Display, Montserrat (licença OFL)
fotos/             fotos originais e o vídeo do bufê IMG_3260.mp4 (NÃO versionados)
saida/             vídeos prontos (NÃO versionados)
```

**Privacidade:** este repositório é público. Por isso `fotos/` (fotos e vídeo), `saida/`, `tmp/` (inclusive
os quadros do vídeo já decodificados em `tmp/clip/`) e o áudio/MIDI gerados estão no `.gitignore`. Só o
código vai para o Git.

## Como refazer

```bash
sudo apt-get install -y fluidsynth fluid-soundfont-gm ffmpeg
pip install "opencv-python-headless<5" pillow numpy mido
cd confraternizacao
python3 musica/compose.py              # gera musica/trilha.wav e trilha.mid
python3 video.py --render --jobs 4     # gera saida/ (alta qualidade + versão leve para WhatsApp)
python3 video.py --mux                 # só refaz as entregas com a trilha atual
python3 video.py --stills 3,25,60      # quadros de teste em tmp/stills/ (--stills-dir para outra pasta)
```

Textos das legendas: lista `CAPTIONS` no `video.py`. Ordem e enquadramento das fotos: `SCENES`,
`STRIPS`, `MONTAGE`, `FILM` e `SLOTS`. Trechos, velocidades e tratamento de cor do vídeo do bufê:
`CLIP_TAKES`, `CLIP_FLOW` (a velocidade medida do celular nas saladas) e as duas cenas `clip_scene` em
`SCENES` (o vídeo é decodificado e tratado uma vez só e fica em `tmp/clip/`; mudar um parâmetro refaz
esse cache sozinho). Sem o `trilha.mid`, os brilhos usam os tempos fixos da trilha atual.
