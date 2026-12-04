"""Monta uma folha de contato: python3 scripts/folha.py saida.png img1 rotulo1 img2 rotulo2 ..."""
import sys
from PIL import Image, ImageDraw

saida, resto = sys.argv[1], sys.argv[2:]
pares = list(zip(resto[0::2], resto[1::2]))
LARG = 300
imgs = []
for arq, rot in pares:
    im = Image.open(arq).convert("RGB")
    im = im.resize((LARG, int(im.height * LARG / im.width)))
    imgs.append((im, rot))
cols = min(4, len(imgs))
linhas = (len(imgs) + cols - 1) // cols
alt = imgs[0][0].height + 30
folha = Image.new("RGB", (cols * (LARG + 10) + 10, linhas * (alt + 10) + 10), "#444")
d = ImageDraw.Draw(folha)
for i, (im, rot) in enumerate(imgs):
    x = 10 + (i % cols) * (LARG + 10)
    y = 10 + (i // cols) * (alt + 10)
    folha.paste(im, (x, y + 30))
    d.text((x + 4, y + 8), rot, fill="#fff")
folha.save(saida)
