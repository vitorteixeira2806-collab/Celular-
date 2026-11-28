"""Motor de efeitos: camada pré-multiplicada (cor + alpha) com câmera, fundo de
cena (gradiente, piso em perspectiva, feixes, poeira), bloom, aberração
cromática, flare anamórfico, brilho que varre o texto, cartão 3D e engrenagem."""
import math
import random
import os
import sys
from functools import lru_cache

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "video-receita"))
import gfx  # noqa: E402  (fontes, máscaras, easing, logo)
from gfx import (clamp, font, prog, quint_out, back_out, cubic_in, cubic_out, text_mask,  # noqa
                 rrect_mask, ring_mask, circle_mask, check_mask, scale_mask, tlen, SS)

W, H = 1080, 1920
BG = (6, 9, 14)
NAVY = (14, 24, 44)
PANEL = (16, 21, 30)
TEXT = (240, 242, 246)
MUTED = (136, 146, 160)
LINE = (62, 70, 82)
BLUE = (46, 107, 255)
BLUE_L = (120, 165, 255)
GREEN = (52, 199, 120)
INK = (8, 11, 16)
X0, X1 = 96, 984


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def inout(x):
    x = clamp(x)
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


# ======================================================================= camada
class Layer:
    """Camada pré-multiplicada: C (RGB, já multiplicado por alpha) + A (L)."""

    def __init__(self, w=W, h=H):
        self.w, self.h = w, h
        self.C = Image.new("RGB", (w, h), 0)
        self.A = Image.new("L", (w, h), 0)
        self.log = None

    def paste(self, color, mask, x, y, alpha=1.0, clip=None):
        if mask is None or alpha <= 0.002:
            return
        x, y = int(round(x)), int(round(y))
        mw, mh = mask.size
        cx0, cy0, cx1, cy1 = (0, 0, self.w, self.h) if clip is None else clip
        ix0, iy0 = max(x, int(cx0), 0), max(y, int(cy0), 0)
        ix1 = min(x + mw, int(math.ceil(cx1)), self.w)
        iy1 = min(y + mh, int(math.ceil(cy1)), self.h)
        if ix1 <= ix0 or iy1 <= iy0:
            return
        m = mask.crop((ix0 - x, iy0 - y, ix1 - x, iy1 - y))
        m = scale_mask(m, min(alpha, 1.0))
        if m is None:
            return
        self.C.paste(color, (ix0, iy0, ix1, iy1), m)
        self.A.paste(255, (ix0, iy0, ix1, iy1), m)

    def rect(self, x0, y0, x1, y1, color, alpha=1.0):
        if x1 - x0 < 0.5 or y1 - y0 < 0.5:
            return
        m = Image.new("L", (max(int(round(x1 - x0)), 1), max(int(round(y1 - y0)), 1)), 255)
        self.paste(color, m, x0, y0, alpha)

    def text(self, x, base, s, f, color=TEXT, alpha=1.0, anchor="l", clip=None, tracking=0,
             shine=None, check=True):
        m, asc = text_mask(s, *f, tracking)
        w = m.size[0] - 4
        if anchor == "r":
            x -= w
        elif anchor == "c":
            x -= w / 2
        if self.log is not None and check:
            self.log.append((s, x, x + w))
        self.paste(color, m, x, base - asc, alpha, clip)
        if shine is not None and 0 < shine < 1:
            self.paste((255, 255, 255), shine_mask(m, shine), x, base - asc, alpha * 0.9, clip)
        return w

    def reveal(self, x, base, s, f, color, p, alpha=1.0, anchor="l", tracking=0, shine=None):
        fo = font(*f)
        asc, desc = fo.getmetrics()
        top = base - asc - int(f[2] * 0.2)
        bot = base + desc + 2
        off = (1 - p) * (bot - top)
        return self.text(x, base + off, s, f, color, alpha, anchor, clip=(0, top, W, bot),
                         tracking=tracking, shine=shine)

    def image(self, rgb, mask, x, y, alpha=1.0):
        """Cola uma imagem RGB não-multiplicada com máscara."""
        x, y = int(round(x)), int(round(y))
        m = scale_mask(mask, alpha) if alpha < 1 else mask
        if m is None:
            return
        self.C.paste(rgb, (x, y), m)
        self.A.paste(255, (x, y), m)

    def scaled_text(self, cx, cy, s, f, color, scale, alpha=1.0, rot=0.0, box=None):
        """Texto centrado em (cx, cy) com escala/rotação (para pancadas).
        box=(cor, pad_x, pad_y, raio) desenha uma tarja atrás."""
        m, asc = text_mask(s, *f)
        fo = font(*f)
        bb = fo.getbbox("H")
        capc = (bb[1] + bb[3]) / 2
        tw, th = m.size
        if box:
            bc, px, py, r = box
            bw, bh = int(tw - 4 + 2 * px), int(bb[3] - bb[1] + 2 * py)
            canvas_rgb = Image.new("RGB", (bw, bh), bc)
            cm = rrect_mask(bw, bh, r)
            canvas_rgb.paste(color, (px, int(py - (bb[1]))), m)
            rgb, mask = canvas_rgb, cm
        else:
            rgb = Image.new("RGB", m.size, color)
            mask = m
        if rot:
            rgb = rgb.rotate(rot, Image.BICUBIC, expand=True)
            mask = mask.rotate(rot, Image.BICUBIC, expand=True)
        if abs(scale - 1) > 0.005:
            sz = (max(int(rgb.size[0] * scale), 1), max(int(rgb.size[1] * scale), 1))
            rgb, mask = rgb.resize(sz, Image.BILINEAR), mask.resize(sz, Image.BILINEAR)
        if box or rot:
            x, y = cx - rgb.size[0] / 2, cy - rgb.size[1] / 2
        else:
            x, y = cx - rgb.size[0] / 2, cy - capc * scale
        self.image(rgb, mask, x, y, alpha)
        if self.log is not None:
            self.log.append((s, cx - (tw - 4) * scale / 2, cx + (tw - 4) * scale / 2))


@lru_cache(1)
def _band():
    """Faixa diagonal suave usada no brilho que varre o texto."""
    w, h = 3000, 400
    x = np.arange(w)[None, :] + np.arange(h)[:, None] * 0.35
    c = w / 2
    g = np.exp(-((x - c) / 38.0) ** 2) * 0.85 + np.exp(-((x - c - 90) / 14.0) ** 2) * 0.5
    return Image.fromarray((np.clip(g, 0, 1) * 255).astype(np.uint8))


def shine_mask(m, p):
    band = _band()
    w, h = m.size
    off = int(-band.size[0] / 2 + (p * 1.4 - 0.2) * w)
    hh = min(h, band.size[1])
    crop = band.crop((-off, 0, -off + w, hh)).resize((w, h)) if hh != h else band.crop((-off, 0, -off + w, h))
    return ImageChops.multiply(m, crop)


# ======================================================================= câmera
def apply_camera(layer, scale=1.0, rot=0.0, dx=0.0, dy=0.0, cx=W / 2, cy=H / 2):
    """Transforma C e A juntos (pré-multiplicado => interpolação correta)."""
    if abs(scale - 1) < 1e-4 and abs(rot) < 1e-4 and abs(dx) < 0.05 and abs(dy) < 0.05:
        return layer.C, layer.A
    a = math.radians(rot)
    ca, sa = math.cos(a) / scale, math.sin(a) / scale
    # saída (x,y) -> entrada
    tx = cx - ca * (cx + dx) - sa * (cy + dy)
    ty = cy + sa * (cx + dx) - ca * (cy + dy)
    coeffs = (ca, sa, tx, -sa, ca, ty)
    C = layer.C.transform((W, H), Image.AFFINE, coeffs, Image.BILINEAR)
    A = layer.A.transform((W, H), Image.AFFINE, coeffs, Image.BILINEAR)
    return C, A


def composite(bg, C, A):
    """bg (float32 HxWx3) + camada pré-multiplicada."""
    a = np.asarray(A, np.float32)[..., None] / 255.0
    return bg * (1 - a) + np.asarray(C, np.float32)


def shake(t, t0, amp=18, dur=0.35, seed=0):
    """Tremida amortecida depois de uma pancada."""
    if t < t0 or t > t0 + dur:
        return 0.0, 0.0
    k = (t - t0) / dur
    e = (1 - k) ** 2
    return (amp * e * math.sin(t * 93 + seed), amp * e * math.cos(t * 71 + seed * 2))


# ======================================================================= fundo
@lru_cache(4)
def base_gradient(kind):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    if kind == "blue":
        c0, c1 = np.array((62, 124, 255), np.float32), np.array((30, 80, 225), np.float32)
        cy = 0.42 * H
    else:
        c0, c1 = np.array(NAVY, np.float32), np.array(BG, np.float32)
        cy = 0.40 * H
    r = np.sqrt(((xx - W / 2) / (W * 0.85)) ** 2 + ((yy - cy) / (H * 0.62)) ** 2)
    k = np.clip(r, 0, 1)[..., None] ** 1.3
    return c0 * (1 - k) + c1 * k


@lru_cache(1)
def floor_verticals():
    """Linhas convergentes do piso em perspectiva (estáticas)."""
    img = Image.new("L", (W * 2, H * 2), 0)
    d = ImageDraw.Draw(img)
    hz = 1240 * 2
    vx = W
    for k in range(-14, 15):
        x_bot = vx + k * 260 * 2
        d.line((vx + k * 6, hz, x_bot, H * 2), fill=255, width=2)
    img = img.resize((W, H), Image.LANCZOS)
    a = np.asarray(img, np.float32) / 255
    yy = np.arange(H, dtype=np.float32)[:, None]
    fade = np.clip((yy - 1240) / 680, 0, 1) ** 1.4
    return a * fade


HORIZON = 1240


def floor_layer(t, speed=0.6, color=BLUE, strength=0.16):
    a = floor_verticals().copy()
    # linhas horizontais que vêm na direção da câmera
    for k in range(14):
        z = ((k - (t * speed) % 1.0) + 1) / 14.0
        if z <= 0:
            continue
        y = HORIZON + (H - HORIZON) * (z ** 2.2)
        yi = int(y)
        if HORIZON < yi < H - 1:
            fade = ((yi - HORIZON) / (H - HORIZON)) ** 1.2
            a[yi:yi + 2, :] = np.maximum(a[yi:yi + 2, :], 0.9 * fade)
    return a[..., None] * np.array(color, np.float32) * strength


@lru_cache(1)
def beams_img():
    """Feixes de luz volumétricos vindos do alto (desfocados)."""
    w, h = W // 4, H // 4
    img = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(7)
    for i in range(7):
        x = rng.uniform(-0.1, 1.1) * w
        spread = rng.uniform(20, 55)
        ang = rng.uniform(-0.35, 0.35)
        d.polygon([(x - 6, -10), (x + 6, -10), (x + ang * h + spread, h), (x + ang * h - spread, h)],
                  fill=int(rng.uniform(90, 200)))
    img = img.filter(ImageFilter.GaussianBlur(12))
    a = np.asarray(img.resize((W, H), Image.BILINEAR), np.float32) / 255
    yy = np.arange(H, dtype=np.float32)[:, None]
    return a * np.clip(1.0 - yy / (H * 0.9), 0, 1)


class Dust:
    """Partículas de poeira em 3 profundidades, com paralaxe e desfoque."""

    def __init__(self, n=70, seed=11):
        rng = np.random.default_rng(seed)
        self.p = rng.uniform(0, 1, (n, 2))
        self.z = rng.choice([0.35, 0.6, 1.0], n, p=[0.5, 0.35, 0.15])
        self.v = rng.uniform(-0.012, 0.012, (n, 2)) + np.array([0.004, -0.010])
        self.ph = rng.uniform(0, 6.28, n)
        self.spr = {}

    def sprite(self, r):
        if r not in self.spr:
            s = int(r * 4)
            yy, xx = np.mgrid[-s:s + 1, -s:s + 1].astype(np.float32)
            self.spr[r] = np.exp(-(xx ** 2 + yy ** 2) / (2 * r * r))[..., None]
        return self.spr[r]

    def draw(self, img, t, strength=1.0, color=(170, 200, 255)):
        col = np.array(color, np.float32)
        for (px, py), z, (vx, vy), ph in zip(self.p, self.z, self.v, self.ph):
            x = ((px + vx * t * z * 3) % 1.0) * W
            y = ((py + vy * t * z * 3) % 1.0) * H
            r = {0.35: 2, 0.6: 4, 1.0: 9}[z]
            spr = self.sprite(r)
            s = spr.shape[0] // 2
            a = strength * (0.55 + 0.45 * math.sin(t * 1.3 + ph)) * {0.35: 0.5, 0.6: 0.35, 1.0: 0.18}[z]
            x0, y0 = int(x) - s, int(y) - s
            x1, y1 = x0 + spr.shape[1], y0 + spr.shape[0]
            if x0 < 0 or y0 < 0 or x1 > W or y1 > H:
                continue
            img[y0:y1, x0:x1] += spr * col * a


DUST = Dust()


def background(t, kind="dark", floor=True, beams=0.10, dust=1.0, floor_strength=0.16):
    bg = base_gradient(kind).copy()
    if beams > 0 and kind == "dark":
        pulse = 0.75 + 0.25 * math.sin(t * 0.7)
        bg += beams_img()[..., None] * np.array((90, 130, 220), np.float32) * beams * pulse
    if floor:
        col = BLUE if kind == "dark" else (10, 30, 90)
        bg += floor_layer(t, color=col, strength=floor_strength) * (1 if kind == "dark" else -1.4)
    if dust > 0:
        DUST.draw(bg, t, dust, (170, 200, 255) if kind == "dark" else (230, 240, 255))
    return bg


# ======================================================================= pós
def bloom(img, thresh=150, strength=0.55, radius=9):
    small = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((W // 6, H // 6), Image.BILINEAR)
    s = np.asarray(small, np.float32)
    lum = s.max(axis=2, keepdims=True)
    s = s * np.clip((lum - thresh) / (255 - thresh), 0, 1)
    b = Image.fromarray(np.clip(s, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius))
    b = np.asarray(b.resize((W, H), Image.BILINEAR), np.float32)
    return img + b * strength


def chroma(img, k):
    """Aberração cromática radial aproximada: R para fora, B para dentro."""
    k = int(round(k))
    if k <= 0:
        return img
    out = img.copy()
    out[:, k:, 0] = img[:, :-k, 0]
    out[:, :-k, 2] = img[:, k:, 2]
    out[k:, :, 0] = 0.5 * out[k:, :, 0] + 0.5 * img[:-k, :, 0]
    return out


@lru_cache(1)
def streak_sprite():
    w, h = 2200, 140
    xx = np.linspace(-1, 1, w)[None, :]
    yy = np.linspace(-1, 1, h)[:, None]
    core = np.exp(-(yy / 0.05) ** 2) * np.exp(-(xx / 0.55) ** 2)
    halo = np.exp(-(yy / 0.25) ** 2) * np.exp(-(xx / 0.25) ** 2) * 0.6
    return (core + halo).astype(np.float32)[..., None]


def flare(img, x, y, strength=1.0, color=(120, 170, 255)):
    """Flare anamórfico horizontal (lente de cinema) centrado em (x, y)."""
    spr = streak_sprite()
    sh, sw = spr.shape[:2]
    x0, y0 = int(x - sw / 2), int(y - sh / 2)
    ax0, ay0 = max(x0, 0), max(y0, 0)
    ax1, ay1 = min(x0 + sw, W), min(y0 + sh, H)
    if ax1 <= ax0 or ay1 <= ay0:
        return
    piece = spr[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0]
    img[ay0:ay1, ax0:ax1] += piece * np.array(color, np.float32) * strength
    # núcleo
    r = 60
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32)
    g = np.exp(-(xx ** 2 + yy ** 2) / (2 * 14 ** 2))[..., None]
    cx0, cy0 = int(x) - r, int(y) - r
    if 0 <= cx0 and cx0 + 2 * r + 1 <= W and 0 <= cy0 and cy0 + 2 * r + 1 <= H:
        img[cy0:cy0 + 2 * r + 1, cx0:cx0 + 2 * r + 1] += g * np.array((255, 255, 255), np.float32) * strength


_VIG = None
_GRAIN = None


def finish(img, n, flash=0.0, fade=0.0, letterbox=0.0, ca=0.0):
    global _VIG, _GRAIN
    if _VIG is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 * 0.8 + ((yy - H / 2) / (H / 2)) ** 2 * 0.6)
        _VIG = (1.0 - 0.32 * np.clip(r - 0.3, 0, None) ** 1.5)[..., None].astype(np.float32)
        rng = np.random.default_rng(5)
        _GRAIN = [rng.normal(0, 3.2, (H, W, 1)).astype(np.float32) for _ in range(6)]
    if ca > 0:
        img = chroma(img, ca)
    if flash > 0:
        img = img + (255 - img) * flash * 0.85
    img = img * _VIG + _GRAIN[n % 6]
    if fade > 0:
        img = img * (1 - fade)
    if letterbox > 0:
        b = int(letterbox)
        img[:b] = 0
        img[H - b:] = 0
    return np.clip(img + 0.5, 0, 255).astype(np.uint8)


# ======================================================================= 3D
def _coeffs(dst, src):
    """Coeficientes PERSPECTIVE do PIL: mapeia pontos de saída -> entrada."""
    A, B = [], []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y])
        B += [u, v]
    return np.linalg.solve(np.array(A, np.float64), np.array(B, np.float64)).tolist()


def project_quad(w, h, cx, cy, ry=0.0, rx=0.0, scale=1.0, f=1500.0, z=0.0):
    """Cantos de um plano w×h girado (graus) em Y e X, projetado em (cx, cy)."""
    ay, ax = math.radians(ry), math.radians(rx)
    pts = []
    for X, Y in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
        X, Y = X * scale, Y * scale
        x1 = X * math.cos(ay)
        z1 = X * math.sin(ay)
        y2 = Y * math.cos(ax) - z1 * math.sin(ax)
        z2 = Y * math.sin(ax) + z1 * math.cos(ax) + z
        k = f / (f + z2)
        pts.append((cx + x1 * k, cy + y2 * k))
    return pts


def warp_into(layer, rgb, mask, quad, alpha=1.0, motion=0.0):
    """Cola rgb/mask (não pré-multiplicado) deformado para o quadrilátero `quad`."""
    w, h = rgb.size
    xs = [p[0] for p in quad]
    ys = [p[1] for p in quad]
    bx0, by0 = int(max(min(xs) - 2, 0)), int(max(min(ys) - 2, 0))
    bx1, by1 = int(min(max(xs) + 3, W)), int(min(max(ys) + 3, H))
    if bx1 <= bx0 or by1 <= by0:
        return
    dst = [(x - bx0, y - by0) for x, y in quad]
    src = [(0, 0), (w, 0), (w, h), (0, h)]
    c = _coeffs(dst, src)
    size = (bx1 - bx0, by1 - by0)
    r = rgb.transform(size, Image.PERSPECTIVE, c, Image.BICUBIC)
    m = mask.transform(size, Image.PERSPECTIVE, c, Image.BICUBIC)
    if motion > 1:
        # borrão de movimento horizontal
        k = int(motion)
        r = r.filter(ImageFilter.BoxBlur(0)) if k < 2 else _hblur(r, k)
        m = _hblur(m, k)
    layer.image(r, m, bx0, by0, alpha)


def _hblur(im, k):
    a = np.asarray(im, np.float32)
    out = np.zeros_like(a)
    n = 0
    for s in range(-k, k + 1, max(k // 4, 1)):
        out += np.roll(a, s, axis=1)
        n += 1
    return Image.fromarray(np.clip(out / n, 0, 255).astype(np.uint8))


class Card:
    """Desenho 2D de um cartão (RGB opaco + máscara arredondada) para deformar."""

    def __init__(self, w, h, r=24, fill=PANEL, border=LINE, th=2):
        self.w, self.h = int(w), int(h)
        self.rgb = Image.new("RGB", (self.w, self.h), fill)
        self.mask = rrect_mask(self.w, self.h, r)
        ring = ring_mask(self.w, self.h, r, th)
        self.rgb.paste(border, (0, 0), ring)
        self.layer = None

    def paste(self, color, mask, x, y, alpha=1.0, clip=None):
        x, y = int(round(x)), int(round(y))
        m = scale_mask(mask, alpha) if alpha < 1 else mask
        if m is None:
            return
        if clip:
            cx0, cy0, cx1, cy1 = [int(v) for v in clip]
            mw, mh = m.size
            ix0, iy0, ix1, iy1 = max(x, cx0), max(y, cy0), min(x + mw, cx1), min(y + mh, cy1)
            if ix1 <= ix0 or iy1 <= iy0:
                return
            m = m.crop((ix0 - x, iy0 - y, ix1 - x, iy1 - y))
            x, y = ix0, iy0
        self.rgb.paste(color, (x, y), m)

    def text(self, x, base, s, f, color=TEXT, alpha=1.0, anchor="l", clip=None, tracking=0):
        m, asc = text_mask(s, *f, tracking)
        w = m.size[0] - 4
        if anchor == "r":
            x -= w
        elif anchor == "c":
            x -= w / 2
        self.paste(color, m, x, base - asc, alpha, clip)
        return w

    def rect(self, x0, y0, x1, y1, color, alpha=1.0):
        if x1 - x0 < 0.5 or y1 - y0 < 0.5:
            return
        m = Image.new("L", (max(int(round(x1 - x0)), 1), max(int(round(y1 - y0)), 1)), 255)
        self.paste(color, m, x0, y0, alpha)


# ======================================================================= engrenagem
def gear_mask(size, angle, teeth=12, inner=0.30, root=0.74, tip=0.94, ss=2):
    S = size * ss
    img = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(img)
    c = S / 2
    pts = []
    n = teeth * 4
    for i in range(n):
        a = angle + 2 * math.pi * i / n
        r = tip if (i % 4) in (1, 2) else root
        # chanfro: pontas um pouco mais estreitas
        da = (math.pi / n) * (0.25 if (i % 4) == 1 else -0.25 if (i % 4) == 2 else 0)
        pts.append((c + math.cos(a + da) * r * c, c + math.sin(a + da) * r * c))
    d.polygon(pts, fill=255)
    ri = inner * c
    d.ellipse((c - ri, c - ri, c + ri, c + ri), fill=0)
    # aro interno
    r2 = 0.58 * c
    d.ellipse((c - r2, c - r2, c + r2, c + r2), outline=0, width=int(0.05 * c))
    return img.resize((size, size), Image.LANCZOS)


# ======================================================================= v2: cor e energia
LW, LH = W // 4, H // 4
_LY, _LX = np.mgrid[0:LH, 0:LW].astype(np.float32)


def aurora_bg(t, c_mid, c_edge, blobs, leak=None):
    """Fundo colorido vivo: gradiente + manchas de cor que flutuam (baixa resolução,
    ampliada => sempre suave). blobs = [(cor, raio_rel, fase)]."""
    nx, ny = _LX / LW, _LY / LH
    r = np.sqrt(((nx - 0.5) / 0.85) ** 2 + ((ny - 0.42) / 0.62) ** 2)
    k = np.clip(r, 0, 1)[..., None] ** 1.2
    img = np.array(c_mid, np.float32) * (1 - k) + np.array(c_edge, np.float32) * k
    for col, rad, ph in blobs:
        cx = 0.5 + 0.38 * math.sin(t * 0.37 + ph)
        cy = 0.45 + 0.30 * math.sin(t * 0.29 + ph * 1.7)
        d2 = ((nx - cx) / rad) ** 2 + ((ny - cy) / (rad * 0.56)) ** 2
        img += np.exp(-d2)[..., None] * np.array(col, np.float32) * 0.45
    if leak is not None:
        col, amt = leak
        if amt > 0:
            d2 = ((nx - 1.05) / 0.55) ** 2 + ((ny + 0.05) / 0.35) ** 2
            img += np.exp(-d2)[..., None] * np.array(col, np.float32) * amt
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    return np.asarray(im, np.float32).copy()


def background2(t, P, floor=True, dust=1.0, leak=0.0):
    bg = aurora_bg(t, P["mid"], P["edge"], P["blobs"], (P["acc"], leak))
    if floor:
        bg += floor_layer(t, color=P["acc"], strength=0.13)
    if dust > 0:
        DUST.draw(bg, t, dust, P.get("dust", (255, 240, 220)))
    return bg


def shockwave(layer, cx, cy, p, color, r0=60, r1=760, th=14):
    if not 0 <= p < 1:
        return
    e = 1 - (1 - p) ** 3
    r = r0 + (r1 - r0) * e
    w = max(int(th * (1 - p)) + 1, 1)
    size = int(2 * r + 2 * w + 4)
    m = Image.new("L", (size, size), 0)
    c = size / 2
    ImageDraw.Draw(m).ellipse((c - r, c - r, c + r, c + r), outline=255, width=w)
    layer.paste(color, m, cx - c, cy - c, (1 - p) ** 1.5)


def speed_lines(layer, cx, cy, p, color, n=22, seed=0):
    if not 0 <= p < 1:
        return
    rng = random.Random(seed)
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    for i in range(n):
        a = 2 * math.pi * (i + rng.random() * 0.6) / n
        r0 = 150 + 520 * quint_out(p) + rng.uniform(0, 60)
        ln = (260 + rng.uniform(0, 200)) * (1 - p)
        w = rng.uniform(3, 9) * (1 - p) + 1
        ca, sa = math.cos(a), math.sin(a)
        x0, y0 = cx + ca * r0, cy + sa * r0
        x1, y1 = cx + ca * (r0 + ln), cy + sa * (r0 + ln)
        px, py = -sa * w / 2, ca * w / 2
        d.polygon([(x0 + px, y0 + py), (x1, y1), (x0 - px, y0 - py)], fill=255)
    layer.paste(color, m, 0, 0, 1 - p * 0.6)


class Confetti:
    def __init__(self, seed, n=80):
        rng = np.random.default_rng(seed)
        ang = rng.uniform(-math.pi, 0, n)  # para cima
        spd = rng.uniform(700, 1700, n)
        self.v = np.stack([np.cos(ang) * spd * 0.8, np.sin(ang) * spd], 1)
        self.rot = rng.uniform(0, 6.28, n)
        self.vr = rng.uniform(-14, 14, n)
        self.sz = rng.uniform(10, 22, n)
        self.col = rng.integers(0, 1000, n)

    def draw(self, layer, cx, cy, dt, colors):
        if dt < 0 or dt > 2.2:
            return
        dC = ImageDraw.Draw(layer.C)
        dA = ImageDraw.Draw(layer.A)
        g = 2200.0
        drag = math.exp(-1.2 * dt)
        for (vx, vy), r, vr, s, c in zip(self.v, self.rot, self.vr, self.sz, self.col):
            x = cx + vx * (1 - drag) / 1.2
            y = cy + vy * (1 - drag) / 1.2 + 0.5 * g * dt * dt * 0.45
            if y > H + 40:
                continue
            a = r + vr * dt
            flip = abs(math.cos(a * 1.7)) * 0.8 + 0.2
            hw, hh = s / 2, s * 0.32 * flip
            ca, sa = math.cos(a), math.sin(a)
            pts = [(x + ca * dx - sa * dy, y + sa * dx + ca * dy) for dx, dy in
                   ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))]
            col = colors[int(c) % len(colors)]
            fade = clamp((2.2 - dt) / 0.5)
            colf = tuple(int(v * fade) for v in col)
            dC.polygon(pts, fill=colf)
            dA.polygon(pts, fill=int(255 * fade))


def kinetic(layer, x, base, s, f, color, t, t0, stagger=0.035, dur=0.5, anchor="l", rise=90):
    """Letras entrando uma a uma com mola (back ease)."""
    fo = font(*f)
    tw = fo.getlength(s)
    if anchor == "c":
        x -= tw / 2
    if layer.log is not None:
        layer.log.append((s, x, x + tw))
    for i, ch in enumerate(s):
        if ch == " ":
            continue
        p = prog(t, t0 + i * stagger, dur)
        if p <= 0:
            continue
        e = back_out(p, 2.2)
        layer.text(x + fo.getlength(s[:i]), base + (1 - e) * rise, ch, f, color, clamp(p * 4), check=False)
    return tw


def glitch(arr, t, seed):
    """Fatias horizontais deslocadas + separação de canais (corte com glitch)."""
    rng = np.random.default_rng(seed)
    out = arr.copy()
    for _ in range(9):
        y0 = int(rng.integers(0, H - 40))
        h = int(rng.integers(12, 90))
        dx = int(rng.integers(-60, 60))
        out[y0:y0 + h] = np.roll(arr[y0:y0 + h], dx, axis=1)
    k = int(rng.integers(6, 16))
    out[:, k:, 0] = out[:, :-k, 0]
    out[:, :-k, 2] = out[:, k:, 2]
    return out


WIPE_D = 0.6
WIPE_AT_CUT = 0.553   # progresso em que a última faixa cobre a tela inteira


def wipe(img, p, colors, skew=420):
    """Cortina diagonal de faixas coloridas subindo pela tela (p 0..1). A última
    faixa cobre a tela inteira em p = WIPE_AT_CUT: o corte acontece por trás dela."""
    d = ImageDraw.Draw(img)
    bh = H + 2 * skew
    for k, col in enumerate(colors):
        q = clamp((p - k * 0.07) / (1 - 0.07 * (len(colors) - 1)))
        if q <= 0 or q >= 1:
            continue
        e = inout(q)
        top = H - e * (H + bh + skew)
        d.polygon([(0, top + skew), (W, top), (W, top + bh), (0, top + bh + skew)], fill=col)


def bloom_from(img, src, thresh=120, strength=0.6, radius=9):
    """Brilho gerado só pelos elementos (src = camada de conteúdo), não pelo fundo."""
    small = src.resize((W // 6, H // 6), Image.BILINEAR)
    s = np.asarray(small, np.float32)
    lum = s.max(axis=2, keepdims=True)
    s = s * np.clip((lum - thresh) / (255 - thresh), 0, 1)
    b = Image.fromarray(np.clip(s, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius))
    b = np.asarray(b.resize((W, H), Image.BILINEAR), np.float32)
    return img + b * strength
