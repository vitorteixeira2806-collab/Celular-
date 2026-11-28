"""Primitivos gráficos: fontes, easing, máscaras, fundo editorial, moldura e logo.

Regra de transparência: tudo é desenhado sobre uma imagem RGB. Cor + máscara L
são coladas com Image.paste(cor, caixa, máscara). Nunca desenhar alpha sobre RGBA.
"""
import math
import os
from functools import lru_cache

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont

from timeline import W, H, DUR, SCENES

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")

# ---------------------------------------------------------------- paleta
BG = (8, 11, 16)            # #080B10
PANEL = (16, 20, 27)        # #10141B
TEXT = (238, 240, 243)      # #EEF0F3
MUTED = (128, 137, 150)     # #808996
LINE = (62, 70, 82)         # #3E4652
BLUE = (46, 107, 255)       # #2E6BFF
GREEN = (52, 199, 120)      # #34C778
INK = (8, 11, 16)           # quase-preto sobre o azul
INK_MUTED = (12, 30, 78)    # secundário sobre o azul

M = 96                      # margem lateral
X0, X1 = M, W - M           # área útil horizontal (96..984)
SAFE_TOP, SAFE_BOT = 176, 1744


# ---------------------------------------------------------------- fontes
@lru_cache(None)
def font(family, weight, size):
    name = {"sg": "space-grotesk", "jb": "jetbrains-mono"}[family]
    return ImageFont.truetype(os.path.join(FONTS, f"{name}-latin-{weight}-normal.woff"), size)


def sg(size, weight=700):
    return font("sg", weight, size)


def jb(size, weight=400):
    return font("jb", weight, size)


def tlen(s, f, tracking=0):
    return f.getlength(s) + tracking * max(len(s) - 1, 0)


# ---------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def prog(t, t0, dur):
    return clamp((t - t0) / dur) if dur > 0 else float(t >= t0)


def quint_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 5


def cubic_in(x):
    x = clamp(x)
    return x * x * x


def cubic_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def back_out(x, s=1.70158):
    x = clamp(x)
    x -= 1
    return 1 + (s + 1) * x ** 3 + s * x ** 2


def lerp(a, b, x):
    return a + (b - a) * x


def mix(c1, c2, x):
    return tuple(int(round(lerp(a, b, x))) for a, b in zip(c1, c2))


# ---------------------------------------------------------------- máscaras
@lru_cache(4096)
def text_mask(s, family, weight, size, tracking=0):
    """Máscara L de uma linha. Baseline em y = ascent. Retorna (mask, ascent)."""
    f = font(family, weight, size)
    asc, desc = f.getmetrics()
    w = int(math.ceil(tlen(s, f, tracking))) + 4
    m = Image.new("L", (max(w, 1), asc + desc), 0)
    d = ImageDraw.Draw(m)
    if tracking:
        x = 0.0
        for ch in s:
            d.text((x, asc), ch, font=f, fill=255, anchor="ls")
            x += f.getlength(ch) + tracking
    else:
        d.text((0, asc), s, font=f, fill=255, anchor="ls")
    return m, asc


SS = 4  # supersampling das formas


@lru_cache(512)
def rrect_mask(w, h, r):
    w, h = int(round(w)), int(round(h))
    big = Image.new("L", (w * SS, h * SS), 0)
    ImageDraw.Draw(big).rounded_rectangle((0, 0, w * SS - 1, h * SS - 1), radius=r * SS, fill=255)
    return big.resize((w, h), Image.LANCZOS)


@lru_cache(512)
def ring_mask(w, h, r, th):
    """Contorno de retângulo arredondado (borda de espessura th)."""
    outer = rrect_mask(w, h, r)
    inner_small = rrect_mask(w - 2 * th, h - 2 * th, max(r - th, 0))
    inner = Image.new("L", (int(round(w)), int(round(h))), 0)
    inner.paste(inner_small, (th, th))
    return ImageChops.subtract(outer, inner)


@lru_cache(256)
def circle_mask(d, th=0):
    """Disco (th=0) ou anel de espessura th."""
    D = int(round(d)) * SS
    big = Image.new("L", (D, D), 0)
    dr = ImageDraw.Draw(big)
    dr.ellipse((0, 0, D - 1, D - 1), fill=255)
    if th:
        k = th * SS
        dr.ellipse((k, k, D - 1 - k, D - 1 - k), fill=0)
    return big.resize((int(round(d)),) * 2, Image.LANCZOS)


@lru_cache(64)
def check_mask(d, th):
    """Traço de check (✓) dentro de um quadrado d×d."""
    D = int(d) * SS
    big = Image.new("L", (D, D), 0)
    pts = [(0.27 * D, 0.52 * D), (0.43 * D, 0.68 * D), (0.74 * D, 0.35 * D)]
    ImageDraw.Draw(big).line(pts, fill=255, width=int(th * SS), joint="curve")
    r = th * SS / 2
    dr = ImageDraw.Draw(big)
    for x, y in (pts[0], pts[2]):
        dr.ellipse((x - r, y - r, x + r, y + r), fill=255)
    return big.resize((int(d), int(d)), Image.LANCZOS)


def scale_mask(m, a):
    if a >= 0.999:
        return m
    if a <= 0.001:
        return None
    lut = [int(v * a + 0.5) for v in range(256)]
    return m.point(lut)


# ---------------------------------------------------------------- canvas
class Canvas:
    """Desenha numa imagem RGB com deslocamento vertical e opacidade globais
    (usados na saída de cena). Registra caixas de texto para checar margem."""

    def __init__(self, img, dy=0.0, alpha=1.0, log=None):
        self.img = img
        self.dy = dy
        self.alpha = alpha
        self.log = log

    def paste(self, color, mask, x, y, alpha=1.0, clip=None):
        """Cola cor através da máscara em (x, y). clip = (x0, y0, x1, y1) já em
        coordenadas da cena (o dy global é aplicado também ao clip)."""
        a = alpha * self.alpha
        if mask is None or a <= 0.001:
            return
        x = int(round(x))
        y = int(round(y + self.dy))
        w, h = mask.size
        bx0, by0, bx1, by1 = x, y, x + w, y + h
        cx0, cy0, cx1, cy1 = 0, 0, W, H
        if clip is not None:
            cx0, cy0, cx1, cy1 = clip
            cy0 += self.dy
            cy1 += self.dy
            cx0, cy0 = max(cx0, 0), max(cy0, 0)
            cx1, cy1 = min(cx1, W), min(cy1, H)
        ix0, iy0 = max(bx0, int(cx0)), max(by0, int(cy0))
        ix1, iy1 = min(bx1, int(math.ceil(cx1))), min(by1, int(math.ceil(cy1)))
        if ix1 <= ix0 or iy1 <= iy0:
            return
        m = mask.crop((ix0 - x, iy0 - y, ix1 - x, iy1 - y))
        m = scale_mask(m, a)
        if m is None:
            return
        self.img.paste(color, (ix0, iy0, ix1, iy1), m)

    def rect(self, x0, y0, x1, y1, color, alpha=1.0):
        if x1 <= x0 or y1 <= y0:
            return
        a = alpha * self.alpha
        if a <= 0.001:
            return
        m = Image.new("L", (int(math.ceil(x1 - x0)), int(math.ceil(y1 - y0))), 255)
        self.paste(color, m, x0, y0, a / max(self.alpha, 1e-6))

    def text(self, x, base, s, f=("sg", 700, 84), color=TEXT, alpha=1.0, clip=None,
             tracking=0, anchor="l", check=True):
        """Texto com baseline em `base`. anchor l/r/c em x."""
        m, asc = text_mask(s, *f, tracking)
        w = m.size[0] - 4
        if anchor == "r":
            x -= w
        elif anchor == "c":
            x -= w / 2
        if self.log is not None and check:
            self.log.append((s, x, x + w))
        self.paste(color, m, x, base - asc, alpha, clip)
        return w

    def reveal(self, x, base, s, f, color, p, alpha=1.0, tracking=0, anchor="l", pad=0.18):
        """Linha subindo de trás de uma máscara. p = progresso já com easing."""
        size = f[2]
        fo = font(*f)
        asc, desc = fo.getmetrics()
        top = base - asc - int(size * pad)
        bot = base + desc + int(size * 0.05)
        off = (1 - p) * (bot - top + 4)
        return self.text(x, base + off, s, f, color, alpha, clip=(0, top, W, bot),
                         tracking=tracking, anchor=anchor)


# ---------------------------------------------------------------- fundo
GRID = 120


def _grid_plate(bg, line, opacity):
    hh, ww = H + GRID, W + GRID
    a = np.empty((hh, ww, 3), np.float32)
    a[:] = bg
    lc = np.array(bg, np.float32) * (1 - opacity) + np.array(line, np.float32) * opacity
    a[::GRID, :, :] = lc
    a[:, ::GRID, :] = lc
    return np.clip(a + 0.5, 0, 255).astype(np.uint8)


_PLATES = {}


def plate(kind):
    if kind not in _PLATES:
        if kind == "dark":
            _PLATES[kind] = _grid_plate(BG, TEXT, 0.04)
        else:
            _PLATES[kind] = _grid_plate(BLUE, INK, 0.07)
    return _PLATES[kind]


def background(t, kind="dark"):
    """Cor chapada + grade técnica de 120 px que deriva devagar."""
    ox = int(t * 5.0) % GRID
    oy = int(t * 8.0) % GRID
    p = plate(kind)
    return p[oy:oy + H, ox:ox + W]


_GRAIN = None
_VIG = None


def grain(i):
    global _GRAIN
    if _GRAIN is None:
        rng = np.random.default_rng(2026)
        _GRAIN = [rng.integers(-5, 6, size=(H, W, 1)).astype(np.float32) for _ in range(6)]
    return _GRAIN[i % 6]


def vignette():
    global _VIG
    if _VIG is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        nx = (xx - W / 2) / (W / 2)
        ny = (yy - H / 2) / (H / 2)
        r = np.sqrt(nx * nx * 0.9 + ny * ny * 0.55)
        _VIG = (1.0 - 0.20 * np.clip(r - 0.35, 0, None) ** 1.6)[..., None].astype(np.float32)
    return _VIG


def finish(img, n, fade_black=0.0):
    """Vinheta de lente + grão de filme (muda a cada quadro) + fade para preto."""
    a = np.asarray(img, dtype=np.float32)
    a = a * vignette() + grain(n)
    if fade_black > 0:
        a *= 1.0 - fade_black
    return np.clip(a + 0.5, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- moldura
def crop_marks(cv, curtain=H + 1):
    L, th = 13, 2
    for x, y in ((X0, SAFE_TOP), (X1, SAFE_TOP), (X0, SAFE_BOT), (X1, SAFE_BOT)):
        color = INK_MUTED if y > curtain else LINE
        cv.rect(x - L, y - th / 2, x + L + 1, y + th / 2, color)
        cv.rect(x - th / 2, y - L, x + th / 2, y + L + 1, color)


def chrome(cv, t, scene, top_dark=False, bottom_dark=False, curtain=H + 1):
    """Moldura fixa: topo, marcas de corte, contador e barra de progresso.
    *_dark = desenhar em quase-preto (fundo azul da cena 5)."""
    tc = INK if top_dark else TEXT
    tm = INK_MUTED if top_dark else MUTED
    tl = INK_MUTED if top_dark else LINE
    f = ("jb", 500, 24)
    cv.text(X0, 112, "ENGRENZA", f, tc, tracking=3)
    cv.text(X1, 112, "REFORMA TRIBUTÁRIA · 2026", f, tm, anchor="r")
    cv.rect(X0, 140, X1, 141, tl, 0.8)

    crop_marks(cv, curtain)

    bc = INK if bottom_dark else TEXT
    bm = INK_MUTED if bottom_dark else MUTED
    track = INK_MUTED if bottom_dark else LINE
    fill = INK if bottom_dark else BLUE
    base = 1822
    # contador: o número novo sobe de trás de uma máscara no corte
    s0 = SCENES[scene][0]
    p = quint_out(prog(t, s0, 0.35)) if scene > 0 else 1.0
    num = f"{scene + 1:02d}"
    fo = font(*f)
    asc, desc = fo.getmetrics()
    clip = (0, base - asc, W, base + desc)
    w1 = cv.text(X0, base + (1 - p) * 30, num, f, bc, clip=clip)
    if scene > 0 and p < 1:
        cv.text(X0, base - p * 30, f"{scene:02d}", f, bc, clip=clip)
    w2 = cv.text(X0 + w1 + 2, base, "/07", f, bm)
    bx0 = X0 + w1 + w2 + 30
    by = base - 9
    cv.rect(bx0, by, X1, by + 2, track)
    cv.rect(bx0, by - 1, bx0 + (X1 - bx0) * clamp(t / DUR), by + 3, fill)


# ---------------------------------------------------------------- logo
# Polígonos do símbolo, medidos no logo oficial (coordenadas do PNG de 84 px).
LOGO_POLYS = [
    ([(25.5, 10), (76.7, 10), (65.0, 25), (13.8, 25)], "light"),
    ([(12.8, 32.5), (77.0, 32.5), (64.2, 49), (16.5, 49), (1.8, 43.3)], "blue"),
    ([(26.5, 55.6), (77.0, 55.6), (65.5, 71), (14.0, 71)], "light"),
]
LOGO_BOX = (1.5, 9.5, 77.5, 71.5)


def _find_logo():
    for p in (os.path.join(HERE, "logo-engrenza.png"),
              os.path.join(HERE, "..", "assets", "logo-engrenza.png")):
        if os.path.exists(p):
            return p
    return None


@lru_cache(8)
def logo_mark(height):
    """Símbolo (três barras inclinadas, a do meio azul em seta) em `height` px.
    Se o PNG oficial existe, usa-se o símbolo e as cores dele (ampliado e com as
    bordas re-afiadas); senão, desenha-se pelos polígonos.
    Retorna lista [(cor, máscara)] com tamanho comum."""
    bx0, by0, bx1, by1 = LOGO_BOX
    k = height / (by1 - by0)
    w = int(round((bx1 - bx0) * k))
    path = _find_logo()
    light, blue = (235, 238, 245), (72, 163, 234)
    if path:
        im = Image.open(path).convert("RGBA")
        crop = im.crop((int(bx0), int(by0), int(math.ceil(bx1)), int(math.ceil(by1))))
        arr = np.asarray(crop).astype(np.float32)
        a = arr[..., 3] / 255
        isblue = (arr[..., 2] - arr[..., 0] > 80) & (a > 0.5)
        if isblue.any():
            blue = tuple(int(v) for v in np.median(arr[isblue][:, :3], axis=0))
        islight = (~isblue) & (a > 0.9)
        if islight.any():
            light = tuple(int(v) for v in np.median(arr[islight][:, :3], axis=0))
    out = []
    for poly, kind in LOGO_POLYS:
        big = Image.new("L", (w * SS, height * SS), 0)
        pts = [((x - bx0) * k * SS, (y - by0) * k * SS) for x, y in poly]
        ImageDraw.Draw(big).polygon(pts, fill=255)
        out.append((blue if kind == "blue" else light, big.resize((w, height), Image.LANCZOS)))
    if path:
        # confere que o desenho bate com o PNG (cobertura semelhante)
        ref = np.asarray(crop.getchannel("A").resize((w, height), Image.BICUBIC), np.float32) / 255
        ours = sum(np.asarray(m, np.float32) for _, m in out) / 255
        err = float(np.abs(ref - np.clip(ours, 0, 1)).mean())
        assert err < 0.08, f"símbolo diverge do PNG oficial (erro {err:.3f})"
    return out


def draw_logo(cv, x, y, height, alpha=1.0, clip=None):
    for color, m in logo_mark(height):
        cv.paste(color, m, x, y, alpha, clip)
    return logo_mark(height)[0][1].size[0]
