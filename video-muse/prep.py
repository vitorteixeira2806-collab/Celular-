"""Prepara as mídias oficiais do Muse (sala de imprensa da Meta) para o vídeo.

Fontes (baixe para src/ se faltarem):
  https://about.fb.com/wp-content/uploads/2026/09/Muse_Shopping.mp4
  https://about.fb.com/wp-content/uploads/2026/09/Muse_Japan.mp4
  https://about.fb.com/wp-content/uploads/2026/09/Muse_FieldTrip.mp4
  https://about.fb.com/br/wp-content/uploads/sites/11/2026/12/Jolly-Brasil-16x9-1.png   (-> src/br_hero.png)
  https://about.fb.com/wp-content/uploads/2026/09/Introducing-Muse_-Personal-AI-Agent_SocialShare.jpg (-> src/us_social.jpg)
"""
import os
import subprocess

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC, OUT = os.path.join(HERE, "src"), os.path.join(HERE, "assets", "media")

import tl

# demos: (arquivo, recorte do celular x,y,w,h, início na fonte, duração na fonte, cena)
# a velocidade é calculada para o trecho preencher a cena (o vídeo entra 0,3 s após o corte)
_CL = {
    "shopping": ("Muse_Shopping.mp4", (574, 28, 770, 1614), 9.6, 9.2, 2),
    "japan": ("Muse_Japan.mp4", (288, 16, 384, 804), 5.5, 9.25, 3),
    "fieldtrip": ("Muse_FieldTrip.mp4", (288, 16, 384, 804), 5.6, 9.25, 4),
}
# a 1ª demo começa 0,3 s depois do corte (entrada do celular); as outras ocupam a cena inteira
CLIPS = {n: (f, box, ss, dur, dur / (tl.S[k + 1] - tl.S[k] - (0.3 if k == 2 else 0.0))) for n, (f, box, ss, dur, k) in _CL.items()}
PHONE_W = 640  # resolução de trabalho (a tela aparece a ~450 px e aproxima 1,4x)


def clips():
    for name, (f, (x, y, w, h), ss, dur, speed) in CLIPS.items():
        out = os.path.join(OUT, f"{name}.mp4")
        hh = int(round(PHONE_W * h / w / 2)) * 2
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(ss), "-t", str(dur), "-i", os.path.join(SRC, f),
                        "-an", "-vf", f"crop={w}:{h}:{x}:{y},setpts=PTS/{speed},scale={PHONE_W}:{hh}:flags=lanczos,fps=30",
                        "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], check=True)
        print(name, out, PHONE_W, hh, round(dur / speed, 2), "s")


def stills():
    hero = Image.open(os.path.join(SRC, "br_hero.png")).convert("RGB")
    W, H = hero.size
    cw = int(H * 9 / 16)
    x0 = int(W * 0.535 - cw / 2)
    hero.crop((x0, 0, x0 + cw, H)).resize((1080, 1920), Image.LANCZOS).save(os.path.join(OUT, "hero_rio.jpg"), quality=92)
    soc = Image.open(os.path.join(SRC, "us_social.jpg")).convert("RGB")
    soc.crop((690, 352, 1214, 724)).save(os.path.join(OUT, "muse_m.png"))
    print("stills ok")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    clips()
    stills()
