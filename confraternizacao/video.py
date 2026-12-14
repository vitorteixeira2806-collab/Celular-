#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Vídeo da confraternização no Restaurante da Fazenda: renderizador procedural.

Formato vertical para celular: 1080x1920, 30 fps, 74 s, sincronizado com a trilha
original em 120 BPM (musica/trilha.wav, gerada por musica/compose.py).
Compasso = 2 s, tempo = 0,5 s. Viradas de cena caem nos compassos da música.

Uso (dentro de confraternizacao/):
  python3 video.py --stills 2,10,25        # quadros de teste em tmp/stills/
  python3 video.py --render --jobs 4       # vídeo final em saida/
"""
import argparse
import math
import os
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

cv2.setNumThreads(1)

W, H, FPS = 1080, 1920, 30
DUR = 74.0
NFRAMES = int(round(DUR * FPS))
BEAT = 0.5
BASE = os.path.dirname(os.path.abspath(__file__))
FOTOS = os.path.join(BASE, 'fotos')
FONTES = os.path.join(BASE, 'fontes')
SAIDA = os.path.join(BASE, 'saida')
TMP = os.path.join(BASE, 'tmp')
TRILHA = os.path.join(BASE, 'musica', 'trilha.wav')

SCRIPT = 'GreatVibes-Regular.ttf'
SERIF_IT = 'PlayfairDisplay-Italic-VF.ttf'
SANS = 'Montserrat-VF.ttf'

CREAM = (0.985, 0.965, 0.925)
GOLD = [(0.0, (1.00, 0.95, 0.76)), (0.40, (0.99, 0.83, 0.47)),
        (0.72, (0.86, 0.62, 0.27)), (1.0, (0.98, 0.85, 0.52))]
GOLD_FLAT = (0.98, 0.82, 0.50)


# ----------------------------------------------------------------- easing ---
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def seg(t, a, b):
    return clamp((t - a) / (b - a))


def lerp(a, b, u):
    return a + (b - a) * u


def smooth(u):
    u = clamp(u)
    return u * u * (3 - 2 * u)


def ease_in_out(u):
    u = clamp(u)
    return 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2


def ease_out(u):
    u = clamp(u)
    return 1 - (1 - u) ** 3


def ease_in(u):
    u = clamp(u)
    return u ** 3


def ease_out_back(u, s=1.5):
    u = clamp(u) - 1
    return 1 + (s + 1) * u ** 3 + s * u ** 2


# ------------------------------------------------------------- geometria ---
def affine(pos, scale, rot_deg, anchor):
    """2x3: leva o ponto `anchor` (coords da fonte) para `pos` (quadro)."""
    r = math.radians(rot_deg)
    c, s = math.cos(r) * scale, math.sin(r) * scale
    ax, ay = anchor
    return np.array([[c, -s, pos[0] - (c * ax - s * ay)],
                     [s, c, pos[1] - (s * ax + c * ay)]], np.float64)


def compose(A, B):
    """A ∘ B (aplica B, depois A)."""
    A3 = np.vstack([A, [0, 0, 1]])
    B3 = np.vstack([B, [0, 0, 1]])
    return (A3 @ B3)[:2]


def apply_pt(M, p):
    return (M[0, 0] * p[0] + M[0, 1] * p[1] + M[0, 2],
            M[1, 0] * p[0] + M[1, 1] * p[1] + M[1, 2])


def rect_pts(M, x0, y0, x1, y1):
    pts = np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], np.float64)
    return pts @ M[:, :2].T + M[:, 2]


def bbox(pts, pad=2):
    x0 = max(int(math.floor(pts[:, 0].min())) - pad, 0)
    x1 = min(int(math.ceil(pts[:, 0].max())) + pad, W)
    y0 = max(int(math.floor(pts[:, 1].min())) - pad, 0)
    y1 = min(int(math.ceil(pts[:, 1].max())) + pad, H)
    return x0, y0, x1, y1


def poly_mask(pts, x0, y0, w, h):
    m = np.zeros((h, w), np.float32)
    q = np.round((pts - [x0, y0]) * 16).astype(np.int32)
    cv2.fillConvexPoly(m, q, 1.0, lineType=cv2.LINE_AA, shift=4)
    return m


# ------------------------------------------------------------------ fotos ---
class Photo:
    def __init__(self, name):
        im = cv2.imread(os.path.join(FOTOS, name + '.jpg'), cv2.IMREAD_COLOR)
        im = cv2.cvtColor(im, cv2.COLOR_BGR2RGB)
        self.name = name
        self.h, self.w = im.shape[:2]
        self.levels = [(1.0, im)]
        s = 1.0
        while min(self.w, self.h) * s > 500:
            s *= 0.70710678
            self.levels.append((s, cv2.resize(im, (round(self.w * s), round(self.h * s)),
                                              interpolation=cv2.INTER_AREA)))
        self.cover = max(W / self.w, H / self.h)
        sb = max((W / 8) / self.w, (H / 8) / self.h)
        small = cv2.resize(im, (math.ceil(self.w * sb), math.ceil(self.h * sb)),
                           interpolation=cv2.INTER_AREA)
        y0 = (small.shape[0] - H // 8) // 2
        x0 = (small.shape[1] - W // 8) // 2
        small = small[y0:y0 + H // 8, x0:x0 + W // 8].astype(np.float32) / 255
        self.bg_small = cv2.GaussianBlur(small, (0, 0), 5)

    def bg(self, dark=0.45):
        return cv2.resize(self.bg_small, (W, H), interpolation=cv2.INTER_LINEAR) * dark

    def warp_into(self, M, x0, y0, x1, y1):
        sc = math.sqrt(abs(M[0, 0] * M[1, 1] - M[0, 1] * M[1, 0]))
        ls, arr = self.levels[0]
        for lv in self.levels:
            if lv[0] >= sc * 0.999:
                ls, arr = lv
            else:
                break
        Ml = M.copy()
        Ml[:, :2] = M[:, :2] / ls
        Ml[0, 2] -= x0
        Ml[1, 2] -= y0
        out = cv2.warpAffine(arr, Ml, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR,
                             borderMode=cv2.BORDER_REPLICATE)
        return out.astype(np.float32) * (1 / 255)


_P = {}


def photo(name):
    if name not in _P:
        _P[name] = Photo(name)
    return _P[name]


def cam(p, cx, cy, z=1.0, rot=0.0, dx=0.0, dy=0.0, clampit=True):
    """Câmera sobre a foto: (cx, cy) normalizado vai ao centro; z=1 preenche o quadro."""
    s = p.cover * z
    if clampit and z >= 1.0:
        hw = W / (2 * s) / p.w
        hh = H / (2 * s) / p.h
        cx = clamp(cx, hw, 1 - hw)
        cy = clamp(cy, hh, 1 - hh)
    return affine((W / 2 + dx, H / 2 + dy), s, rot, (cx * p.w, cy * p.h))


def draw_photo(frame, p, M, opacity=1.0):
    pts = rect_pts(M, 0, 0, p.w, p.h)
    x0, y0, x1, y1 = bbox(pts)
    if x1 <= x0 or y1 <= y0:
        return
    img = p.warp_into(M, x0, y0, x1, y1)
    m = poly_mask(pts, x0, y0, x1 - x0, y1 - y0) * opacity
    roi = frame[y0:y1, x0:x1]
    roi += (img - roi) * m[..., None]


def fill_poly(frame, pts, color, opacity=1.0):
    x0, y0, x1, y1 = bbox(pts)
    if x1 <= x0 or y1 <= y0:
        return
    m = poly_mask(pts, x0, y0, x1 - x0, y1 - y0) * opacity
    roi = frame[y0:y1, x0:x1]
    roi += (np.array(color, np.float32) - roi) * m[..., None]


def drop_shadow(frame, pts, off=(10, 16), blur=22, strength=0.5):
    q = pts + np.array(off, np.float64)
    pad = int(blur * 3) + 4
    x0, y0, x1, y1 = bbox(q, pad)
    if x1 - x0 < 8 or y1 - y0 < 8 or strength <= 0:
        return
    sw, sh = max(2, (x1 - x0) // 4), max(2, (y1 - y0) // 4)
    m = np.zeros((sh, sw), np.float32)
    qq = np.round(((q - [x0, y0]) / 4) * 16).astype(np.int32)
    cv2.fillConvexPoly(m, qq, 1.0, lineType=cv2.LINE_AA, shift=4)
    m = cv2.GaussianBlur(m, (0, 0), blur / 4)
    m = cv2.resize(m, (x1 - x0, y1 - y0), interpolation=cv2.INTER_LINEAR)
    frame[y0:y1, x0:x1] *= (1 - strength * m)[..., None]


_RAMP = np.arange(max(W, H), dtype=np.float32)


def shot(p, cx, cy, z, rot=0.0, dark=0.45, dx=0.0, dy=0.0, shadow=True, feather=0, clampit=True):
    M = cam(p, cx, cy, z, rot, dx, dy, clampit)
    pts = rect_pts(M, 0, 0, p.w, p.h)
    if abs(rot) < 1e-6 and pts[:, 0].min() <= 0 and pts[:, 0].max() >= W \
            and pts[:, 1].min() <= 0 and pts[:, 1].max() >= H:
        return p.warp_into(M, 0, 0, W, H)
    frame = p.bg(dark)
    if feather and abs(rot) < 1e-6:
        # borda esfumada para dentro do fundo desfocado (sem emenda dura)
        x0, x1 = pts[:, 0].min(), pts[:, 0].max()
        y0, y1 = pts[:, 1].min(), pts[:, 1].max()
        ys, xs = _RAMP[:H], _RAMP[:W]
        my = np.clip((ys - y0) / feather, 0, 1) * np.clip((y1 - ys) / feather, 0, 1)
        mx = np.clip((xs - x0) / feather, 0, 1) * np.clip((x1 - xs) / feather, 0, 1)
        my, mx = my * my * (3 - 2 * my), mx * mx * (3 - 2 * mx)
        m = (my[:, None] * mx[None, :])[..., None]
        img = p.warp_into(M, 0, 0, W, H)
        return frame * (1 - m) + img * m
    if shadow:
        drop_shadow(frame, pts, (0, 18), 34, 0.6)
    draw_photo(frame, p, M)
    return frame


# ---------------------------------------------------------------- efeitos ---
def blur_fast(img, sigma):
    if sigma < 0.4:
        return img
    f = 4 if sigma > 8 else 2
    small = cv2.resize(img, (W // f, H // f), interpolation=cv2.INTER_AREA)
    small = cv2.GaussianBlur(small, (0, 0), max(sigma / f, 0.3))
    up = cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR)
    k = clamp(sigma / 4)
    return img * (1 - k) + up * k


def zoom_blur(img, amt, center=(W / 2, H / 2), n=7):
    if amt < 0.004:
        return img
    w2, h2 = W // 2, H // 2
    small = cv2.resize(img, (w2, h2), interpolation=cv2.INTER_AREA)
    acc = np.zeros_like(small)
    cx, cy = center[0] / 2, center[1] / 2
    for i in range(n):
        s = 1 + amt * i / (n - 1)
        M = np.array([[s, 0, cx - s * cx], [0, s, cy - s * cy]], np.float64)
        acc += cv2.warpAffine(small, M, (w2, h2), borderMode=cv2.BORDER_REFLECT)
    acc /= n
    up = cv2.resize(acc, (W, H), interpolation=cv2.INTER_LINEAR)
    k = clamp(amt * 7)
    return img * (1 - k) + up * k


def whip(img, v, entering):
    a = abs(v)
    if a < 0.01:
        return img
    shift = W * 0.24 * a * (1 if entering else -1) * (1 if v > 0 else -1)
    M = np.array([[1, 0, shift], [0, 1, 0]], np.float64)
    out = cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT)
    k = int(8 + 170 * a)
    return cv2.blur(out, (k, 1))


def edge_fx(img, t, a, b, fin=None, fout=None):
    for spec, entering in ((fin, True), (fout, False)):
        if not spec:
            continue
        kind, d, amt = spec
        if entering:
            if t >= a + d:
                continue
            u = 1 - ease_out(seg(t, a, a + d))
        else:
            if t <= b - d:
                continue
            u = ease_in(seg(t, b - d, b))
        img = zoom_blur(img, u * amt) if kind == 'zoom' else whip(img, u * amt, entering)
    return img


def vgrad(y0, y1, power=1.5, top=True):
    y = np.arange(H, dtype=np.float32)
    if top:
        g = np.clip((y1 - y) / (y1 - y0), 0, 1)
    else:
        g = np.clip((y - y0) / (y1 - y0), 0, 1)
    return (g ** power)[:, None, None]


TOPG = vgrad(0, 820, 1.6, top=True)
BOTG = vgrad(1220, 1920, 1.4, top=False)
CAP_BOT = vgrad(1180, 1920, 1.3, top=False)
CAP_TOP = vgrad(0, 760, 1.3, top=True)
INTRO_TOP = vgrad(0, 700, 0.9, top=True)


def _warm_bg():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((x - 540) / 900) ** 2 + ((y - 900) / 1300) ** 2)
    r = np.clip(r, 0, 1)[..., None]
    inner = np.array([0.24, 0.13, 0.07], np.float32)
    outer = np.array([0.045, 0.025, 0.018], np.float32)
    return inner * (1 - r) + outer * r


WARM_BG = None


def warm_bg():
    global WARM_BG
    if WARM_BG is None:
        WARM_BG = _warm_bg()
    return WARM_BG.copy()


# ------------------------------------------------------------------ texto ---
_fonts = {}


def font(name, size, var=None):
    key = (name, size, var)
    if key not in _fonts:
        f = ImageFont.truetype(os.path.join(FONTES, name), size)
        if var:
            f.set_variation_by_name(var)
        _fonts[key] = f
    return _fonts[key]


class TextSprite:
    """Texto pré-renderizado: RGBA pré-multiplicado + máscara do preenchimento."""

    def __init__(self, text, fontfile, size, var=None, tracking=0, fill=CREAM,
                 gradient=None, glow=None, shadow=(0, 6, 9, 0.6), rules=0):
        f = font(fontfile, size, var)
        pad = int(size * 0.35) + 34 + rules
        if tracking:
            ws = [f.getlength(c) for c in text]
            adv = sum(ws) + tracking * (len(text) - 1)
            asc, desc = f.getmetrics()
            l, t_, r, b = 0, -asc, adv, desc
        else:
            l, t_, r, b = f.getbbox(text, anchor='ls')
            adv = f.getlength(text)
        w = int(math.ceil(r - l)) + 2 * pad
        h = int(math.ceil(b - t_)) + 2 * pad
        ox, oy = pad - l, pad - t_
        im = Image.new('L', (w, h), 0)
        d = ImageDraw.Draw(im)
        if tracking:
            x = ox
            for c, cw in zip(text, ws):
                d.text((x, oy), c, font=f, fill=255, anchor='ls')
                x += cw + tracking
        else:
            d.text((ox, oy), text, font=f, fill=255, anchor='ls')
        m = np.asarray(im, np.float32) / 255
        ys, xs = np.nonzero(m > 0.03)
        ink = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
        if rules:  # filetes dourados dos dois lados
            cyr = int((ink[1] + ink[3]) / 2)
            gap = int(size * 0.55)
            mm = np.asarray(im, np.float32) / 255
            for xa, xb in ((ink[0] - gap - rules, ink[0] - gap), (ink[2] + gap, ink[2] + gap + rules)):
                mm[cyr - 1:cyr + 2, max(xa, 0):xb] = 1.0
            m = mm
            ink = (ink[0] - gap - rules, ink[1], ink[2] + gap + rules, ink[3])
        self.ink = ink
        self.cx = (ink[0] + ink[2]) / 2
        self.cy = (ink[1] + ink[3]) / 2
        self.ink_w = ink[2] - ink[0]
        self.ox, self.oy, self.adv = ox, oy, adv
        self.mask = m
        if gradient:
            yy = np.clip((np.arange(h) - ink[1]) / max(1, ink[3] - ink[1]), 0, 1)
            col = np.stack([np.interp(yy, [p for p, _ in gradient], [c[i] for _, c in gradient])
                            for i in range(3)], -1).astype(np.float32)
            rgb = np.repeat(col[:, None, :], w, 1)
        else:
            rgb = np.empty((h, w, 3), np.float32)
            rgb[:] = fill
        out = np.zeros((h, w, 4), np.float32)

        def over(color, a):
            out[..., :3] = out[..., :3] * (1 - a[..., None]) + color * a[..., None]
            out[..., 3] = out[..., 3] * (1 - a) + a

        if shadow:
            dx, dy, bl, op = shadow
            sm = cv2.GaussianBlur(m, (0, 0), bl)
            sm = np.roll(np.roll(sm, dy, 0), dx, 1) * op
            over(np.zeros(3, np.float32), sm)
        if glow:
            gc, bl, op = glow
            g = np.clip(cv2.GaussianBlur(m, (0, 0), bl) * op, 0, 1)
            over(np.array(gc, np.float32), g)
        over(rgb, m)
        self.rgba = out
        self.h, self.w = h, w


def blit(frame, rgba, M, opacity=1.0):
    h, w = rgba.shape[:2]
    pts = rect_pts(M, 0, 0, w, h)
    x0, y0, x1, y1 = bbox(pts)
    if x1 <= x0 or y1 <= y0 or opacity <= 0.002:
        return
    M2 = M.copy()
    M2[0, 2] -= x0
    M2[1, 2] -= y0
    roi = cv2.warpAffine(rgba, M2, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR,
                         borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    if opacity < 1:
        roi *= opacity
    a = roi[..., 3:4]
    dst = frame[y0:y1, x0:x1]
    dst *= (1 - a)
    dst += roi[..., :3]


def draw_text(frame, spr, x, y, scale=1.0, rot=0.0, opacity=1.0, reveal=None, glint=None):
    """Desenha o sprite com o centro da tinta em (x, y)."""
    rgba = spr.rgba
    if reveal is not None and reveal < 1:
        soft = 0.22
        xs = (np.arange(spr.w, dtype=np.float32) - spr.ink[0]) / max(1, spr.ink_w)
        edge = reveal * (1 + soft) - soft * 0.5
        mk = np.clip((edge - xs) / soft + 0.5, 0, 1)
        rgba = rgba * mk[None, :, None]
    if glint is not None and 0 < glint < 1:
        xs = (np.arange(spr.w, dtype=np.float32) - spr.ink[0]) / max(1, spr.ink_w)
        ys = (np.arange(spr.h, dtype=np.float32) - spr.ink[1]) / max(1, spr.ink[3] - spr.ink[1])
        band = np.exp(-((xs[None, :] - 0.35 * ys[:, None]) - lerp(-0.4, 1.3, glint)) ** 2 / 0.006)
        add = (band * spr.mask * 0.85)[..., None]
        rgba = rgba.copy()
        rgba[..., :3] += add * (1 - rgba[..., :3])
    M = affine((x, y), scale, rot, (spr.cx, spr.cy))
    blit(frame, rgba, M, opacity)


def fit_size(text, fontfile, size, maxw, var=None, tracking=0):
    while size > 20:
        f = font(fontfile, size, var)
        if tracking:
            w = sum(f.getlength(c) for c in text) + tracking * (len(text) - 1)
        else:
            l, _, r, _ = f.getbbox(text, anchor='ls')
            w = r - l
        if w <= maxw:
            return size
        size -= 4
    return size


# --------------------------------------------------------------- legendas ---
class Caption:
    """kind: serif (palavras sobem), script (dourado escrito à mão), caps (versal espaçado)."""

    def __init__(self, kind, text, t_in, t_out, y, size=None, glint=False, grad=True, grad_k=0.5, plate=0.0):
        self.kind, self.text, self.t_in, self.t_out, self.y = kind, text, t_in, t_out, y
        self.grad_k = grad_k
        self.plate = plate
        self.glint = glint
        self.grad = grad
        self.built = False
        self.size = size

    def build(self):
        if self.built:
            return
        if self.kind == 'serif':
            size = fit_size(self.text, SERIF_IT, self.size or 98, 940, 'SemiBold Italic')
            f = font(SERIF_IT, size, 'SemiBold Italic')
            words = self.text.split(' ')
            self.words = []
            x = 0.0
            space = f.getlength(' ')
            for wd in words:
                spr = TextSprite(wd, SERIF_IT, size, 'SemiBold Italic', fill=CREAM,
                                 shadow=(0, 5, 10, 0.75), glow=None)
                self.words.append((spr, x))
                x += f.getlength(wd) + space
            self.total = x - space
            self.size_px = size
        elif self.kind == 'script':
            size = fit_size(self.text, SCRIPT, self.size or 160, 960)
            self.spr = TextSprite(self.text, SCRIPT, size, gradient=GOLD,
                                  glow=((1.0, 0.72, 0.32), size * 0.09, 0.55), shadow=(0, 6, 10, 0.7))
        else:
            size = self.size or 44
            tr = int(size * 0.32)
            size = fit_size(self.text, SANS, size, 920, 'SemiBold', tr)
            self.spr = TextSprite(self.text, SANS, size, 'SemiBold', tracking=int(size * 0.32),
                                  fill=(0.99, 0.93, 0.80), shadow=(0, 4, 7, 0.8))
        self.built = True

    def alpha(self, t):
        return smooth(seg(t, self.t_in, self.t_in + 0.45)) * (1 - smooth(seg(t, self.t_out - 0.4, self.t_out)))

    def draw(self, frame, t):
        if t < self.t_in - 0.05 or t > self.t_out + 0.05:
            return
        self.build()
        a = self.alpha(t)
        if self.grad and a > 0.003:
            g = CAP_BOT if self.y > 960 else CAP_TOP
            frame *= 1 - self.grad_k * a * g
        if self.plate and a > 0.003:
            hh = 150 if self.kind == 'script' else 110
            yy = (_RAMP[:H] - self.y) / hh
            band = np.exp(-yy * yy * 2.2)[:, None, None]
            frame *= 1 - self.plate * a * band
        if self.kind == 'serif':
            fsize = self.size_px
            x0 = W / 2 - self.total / 2
            out = ease_in(seg(t, self.t_out - 0.38, self.t_out))
            for i, (spr, xo) in enumerate(self.words):
                ti = self.t_in + i * 0.1
                u = ease_out(seg(t, ti, ti + 0.55))
                op = u * (1 - out)
                if op <= 0.003:
                    continue
                dy = (1 - u) * 40 - out * 22
                # posiciona pela linha de base comum
                bx = x0 + xo
                by = self.y + fsize * 0.32 + dy
                M = affine((bx, by), 1.0, 0, (spr.ox, spr.oy))
                blit(frame, spr.rgba, M, op)
        elif self.kind == 'script':
            rv = seg(t, self.t_in, self.t_in + 0.95)
            sc = 1.0 + 0.035 * seg(t, self.t_in, self.t_out)
            out = smooth(seg(t, self.t_out - 0.4, self.t_out))
            gl = seg(t, self.t_in + 1.0, self.t_in + 1.7) if self.glint else None
            draw_text(frame, self.spr, W / 2, self.y, sc, 0, 1 - out, reveal=rv, glint=gl)
        else:
            u = ease_out(seg(t, self.t_in, self.t_in + 0.6))
            out = smooth(seg(t, self.t_out - 0.4, self.t_out))
            draw_text(frame, self.spr, W / 2, self.y + (1 - u) * 22, lerp(1.06, 1.0, u), 0, u * (1 - out))


CAPTIONS = [
    Caption('serif', 'Mesa cheia,', 8.45, 11.7, 1440, grad_k=0.62),
    Caption('serif', 'coração cheio.', 12.45, 15.7, 1440, grad_k=0.62),
    Caption('serif', 'Boas conversas,', 16.45, 19.7, 1440, grad_k=0.62),
    Caption('serif', 'muitas risadas.', 20.45, 23.55, 1440, grad_k=0.62),
    Caption('script', 'Um brinde', 24.2, 27.75, 300, size=170, glint=True, grad_k=0.8, plate=0.45),
    Caption('caps', 'À AMIZADE', 24.8, 27.75, 455, size=52, grad=False, plate=0.5),
    Caption('serif', 'Momentos assim...', 40.6, 47.45, 300, plate=0.62),
    Caption('serif', 'ficam pra sempre.', 44.1, 47.45, 1440, plate=0.62),
    Caption('script', 'Obrigado a todos!', 59.2, 63.75, 1430, size=150, glint=True, grad_k=0.7, plate=0.55),
    Caption('caps', 'PELA NOITE INCRÍVEL', 59.8, 63.75, 1570, size=40, grad=False, plate=0.45),
    Caption('script', 'Até a próxima!', 68.35, 74.5, 420, size=175, glint=True),
    Caption('caps', 'ARTEC GALVANOTÉCNICA', 69.0, 74.5, 1415, size=50, grad=False),
    Caption('caps', 'CONFRATERNIZAÇÃO 2026', 69.5, 74.5, 1505, size=34, grad=False),
]


# -------------------------------------------------------------- partículas ---
def _disc(R):
    s = 2 * R + 3
    y, x = np.mgrid[0:s, 0:s].astype(np.float32) - (s - 1) / 2
    r = np.sqrt(x * x + y * y) / R
    a = np.clip((1 - r) * R / 1.6, 0, 1)
    a *= 0.7 + 0.3 * np.clip((r - 0.55) / 0.45, 0, 1)
    return cv2.GaussianBlur(a, (0, 0), max(0.8, R * 0.06))


def _star(R):
    s = 2 * R + 1
    y, x = np.mgrid[0:s, 0:s].astype(np.float32) - R
    ax, ay = np.abs(x) / R, np.abs(y) / R
    a = np.exp(-ay * ay * 160) * np.clip(1 - ax, 0, 1) ** 2.2 + np.exp(-ax * ax * 160) * np.clip(1 - ay, 0, 1) ** 2.2
    a += 0.9 * np.exp(-(x * x + y * y) / (2 * (R * 0.11) ** 2))
    a += 0.25 * np.exp(-(x * x + y * y) / (2 * (R * 0.3) ** 2))
    return np.clip(a, 0, 1.4)


class Bokeh:
    RADII = [10, 14, 20, 28, 38, 52, 72]

    def __init__(self, n=44, seed=11):
        rng = np.random.default_rng(seed)
        self.n = n
        self.x = rng.uniform(0, W, n)
        self.y = rng.uniform(0, H, n)
        self.ri = rng.choice(len(self.RADII), n, p=[.2, .2, .18, .15, .12, .09, .06])
        self.vy = rng.uniform(-46, -12, n)
        self.vx = rng.uniform(-10, 10, n)
        self.ph = rng.uniform(0, 2 * math.pi, n)
        self.fr = rng.uniform(0.15, 0.6, n)
        self.a = rng.uniform(0.35, 1.0, n)
        pal = np.array([[1.0, 0.78, 0.42], [1.0, 0.66, 0.30], [1.0, 0.88, 0.62], [0.98, 0.55, 0.32]], np.float32)
        self.col = pal[rng.integers(0, len(pal), n)]
        self.spr = [_disc(R) for R in self.RADII]

    def draw(self, frame, t, level):
        if level <= 0.01:
            return
        for i in range(self.n):
            R = self.RADII[self.ri[i]]
            span = H + 4 * R
            y = (self.y[i] + self.vy[i] * t) % span - 2 * R
            x = (self.x[i] + self.vx[i] * t + 26 * math.sin(self.ph[i] + t * self.fr[i])) % (W + 4 * R) - 2 * R
            tw = 0.65 + 0.35 * math.sin(self.ph[i] * 3 + t * (1.1 + self.fr[i] * 2))
            k = 0.16 * level * self.a[i] * tw
            spr = self.spr[self.ri[i]]
            s = spr.shape[0]
            x0, y0 = int(x - s / 2), int(y - s / 2)
            xa, ya, xb, yb = max(x0, 0), max(y0, 0), min(x0 + s, W), min(y0 + s, H)
            if xb <= xa or yb <= ya:
                continue
            frame[ya:yb, xa:xb] += spr[ya - y0:yb - y0, xa - x0:xb - x0, None] * (self.col[i] * k)


class Sparkles:
    def __init__(self, box, t0, t1, n=14, seed=3, size=(12, 34)):
        rng = np.random.default_rng(seed)
        self.t0, self.t1 = t0, t1
        self.x = rng.uniform(box[0], box[2], n)
        self.y = rng.uniform(box[1], box[3], n)
        self.per = rng.uniform(0.9, 1.8, n)
        self.off = rng.uniform(0, 3, n)
        self.R = rng.integers(size[0], size[1], n)
        self.spr = {int(R): _star(int(R)) for R in set(self.R.tolist())}

    def draw(self, frame, t):
        if t < self.t0 or t > self.t1:
            return
        env = smooth(seg(t, self.t0, self.t0 + 0.5)) * (1 - smooth(seg(t, self.t1 - 0.6, self.t1)))
        for i in range(len(self.x)):
            ph = ((t - self.t0 + self.off[i]) / self.per[i]) % 1.0
            k = math.sin(math.pi * ph) ** 3 * env
            if k < 0.02:
                continue
            spr = self.spr[int(self.R[i])]
            s = spr.shape[0]
            x0, y0 = int(self.x[i] - s / 2), int(self.y[i] - s / 2)
            xa, ya, xb, yb = max(x0, 0), max(y0, 0), min(x0 + s, W), min(y0 + s, H)
            if xb <= xa or yb <= ya:
                continue
            frame[ya:yb, xa:xb] += spr[ya - y0:yb - y0, xa - x0:xb - x0, None] * (np.array([1.0, 0.92, 0.75], np.float32) * k * 0.9)


class Confetti:
    PAL = np.array([[1.0, 0.80, 0.30], [1.0, 0.90, 0.62], [0.98, 0.98, 0.98], [0.95, 0.36, 0.34],
                    [0.25, 0.78, 0.74], [0.96, 0.45, 0.66], [0.99, 0.65, 0.20]], np.float32)

    def __init__(self, t0, n, mode, seed, center=(540, 960)):
        rng = np.random.default_rng(seed)
        self.t0, self.n, self.mode = t0, n, mode
        if mode == 'cannons':
            side = np.where(np.arange(n) % 2 == 0, -1, 1)
            self.x0 = np.where(side < 0, -20.0, W + 20.0)
            self.y0 = np.full(n, H * 0.86) + rng.uniform(-40, 40, n)
            ang = np.radians(rng.uniform(58, 82, n))
            sp = rng.uniform(1700, 2900, n)
            self.vx = -side * np.cos(ang) * sp
            self.vy = -np.sin(ang) * sp
            self.delay = rng.uniform(0, 0.12, n)
        elif mode == 'burst':
            self.x0 = np.full(n, float(center[0])) + rng.uniform(-30, 30, n)
            self.y0 = np.full(n, float(center[1])) + rng.uniform(-30, 30, n)
            ang = rng.uniform(0, 2 * math.pi, n)
            sp = rng.uniform(700, 1700, n)
            self.vx = np.cos(ang) * sp
            self.vy = np.sin(ang) * sp - 500
            self.delay = np.zeros(n)
        else:  # rain
            self.x0 = rng.uniform(-40, W + 40, n)
            self.y0 = rng.uniform(-700, -30, n)
            self.vx = rng.uniform(-80, 80, n)
            self.vy = rng.uniform(150, 450, n)
            self.delay = rng.uniform(0, 0.6, n)
        self.k = rng.uniform(1.6, 2.8, n)
        self.g = 950.0
        self.w = rng.uniform(13, 26, n)
        self.h = rng.uniform(7, 13, n)
        self.rot0 = rng.uniform(0, 2 * math.pi, n)
        self.om = rng.uniform(-7, 7, n)
        self.fl0 = rng.uniform(0, 2 * math.pi, n)
        self.flw = rng.uniform(6, 15, n)
        self.wob = rng.uniform(20, 55, n)
        self.wobf = rng.uniform(1.2, 2.8, n)
        self.col = self.PAL[rng.integers(0, len(self.PAL), n)]
        self.life = 5.5

    def draw(self, frame, t):
        tau = t - self.t0 - self.delay
        if (tau < 0).all() or (tau > self.life).all():
            return
        k = self.k
        e = np.exp(-k * np.clip(tau, 0, None))
        tt = np.clip(tau, 0, None)
        x = self.x0 + self.vx / k * (1 - e) + self.wob * np.sin(self.wobf * tt * 2 * math.pi + self.fl0) * (1 - np.exp(-tt * 2))
        y = self.y0 + (self.vy - self.g / k) / k * (1 - e) + self.g / k * tt
        rot = self.rot0 + self.om * tt
        flip = np.cos(self.fl0 + self.flw * tt)
        fade = np.clip((self.life - tau) / 0.8, 0, 1)
        overlay = None
        for i in range(self.n):
            if tau[i] < 0 or tau[i] > self.life:
                continue
            if x[i] < -60 or x[i] > W + 60 or y[i] < -80 or y[i] > H + 60:
                continue
            hw = self.w[i] / 2
            hh = self.h[i] / 2 * max(abs(flip[i]), 0.12)
            c, s = math.cos(rot[i]), math.sin(rot[i])
            pts = np.array([[-hw, -hh], [hw, -hh], [hw, hh], [-hw, hh]])
            pts = pts @ np.array([[c, s], [-s, c]]) + [x[i], y[i]]
            shade = 0.55 + 0.45 * abs(flip[i])
            col = self.col[i] * shade
            a = fade[i]
            if a >= 0.999:
                cv2.fillConvexPoly(frame, np.round(pts * 16).astype(np.int32), tuple(float(v) for v in col),
                                   lineType=cv2.LINE_AA, shift=4)
            else:
                x0, y0, x1, y1 = bbox(pts)
                if x1 <= x0 or y1 <= y0:
                    continue
                m = poly_mask(pts, x0, y0, x1 - x0, y1 - y0) * a
                roi = frame[y0:y1, x0:x1]
                roi += (col - roi) * m[..., None]


def light_leak(frame, t, t0, dur, seed=0):
    u = (t - t0) / dur
    if u <= 0 or u >= 1:
        return
    k = math.sin(math.pi * u) ** 1.4 * 0.6
    sw, sh = 108, 192
    y, x = np.mgrid[0:sh, 0:sw].astype(np.float32)
    x /= sw
    y /= sh
    d = 1 if seed % 2 == 0 else -1
    bx = lerp(-0.35, 1.35, u) if d > 0 else lerp(1.35, -0.35, u)
    by = lerp(0.15, 0.55, u)
    f1 = np.exp(-(((x - bx) / 0.45) ** 2 + ((y - by) / 0.35) ** 2))
    f2 = np.exp(-(((x - bx + 0.35 * d) / 0.3) ** 2 + ((y - by - 0.25) / 0.4) ** 2))
    field = f1[..., None] * np.array([1.0, 0.55, 0.18], np.float32) + f2[..., None] * np.array([1.0, 0.32, 0.42], np.float32)
    field = cv2.resize(field, (W, H), interpolation=cv2.INTER_LINEAR) * k
    np.clip(frame, 0, 1, out=frame)
    frame[:] = 1 - (1 - frame) * (1 - np.clip(field, 0, 1))


# ------------------------------------------------------------- linha tempo ---
CHORUS = [(24.0, 32.0), (48.0, 52.0)]


def pulse_any(t, a):
    return math.exp(-((t - a) % BEAT) / 0.11)


def pulse(t):
    for a, b in CHORUS:
        if a <= t < b:
            return math.exp(-((t - a) % BEAT) / 0.11)
    return 0.0


def pan_scene(name, a, b, c0, c1, ease=ease_in_out, fin=None, fout=None, swap=None,
              punches=(), rush=None, pulse_on=False):
    def fn(t):
        u = ease(seg(t, a, b))
        cx, cy, z = lerp(c0[0], c1[0], u), lerp(c0[1], c1[1], u), lerp(c0[2], c1[2], u)
        if pulse_on:
            z *= 1 + 0.022 * pulse(t)
        for tp, amt in punches:
            if t >= tp:
                z *= 1 + amt * math.exp(-(t - tp) / 0.13)
        if rush:
            z *= 1 + rush[1] * ease_in(seg(t, rush[0], b))
        nm = swap[1] if (swap and t >= swap[0]) else name
        img = shot(photo(nm), cx, cy, z)
        return edge_fx(img, t, a, b, fin, fout)
    return fn


def sc_intro(t):
    p = photo('IMG_3259')
    z = 0.80 + 0.10 * ease_in_out(seg(t, 0, 7.6)) + 0.14 * ease_in(seg(t, 7.3, 8.0))
    img = shot(p, 0.48, lerp(0.47, 0.405, ease_in_out(seg(t, 3.8, 5.3))), z, dark=0.6, shadow=False,
               feather=260, clampit=False)
    foc = 1 - smooth(seg(t, 3.7, 5.4))
    if foc > 0.01:
        img = blur_fast(img, 30 * foc)
    img *= lerp(0.42, 1.0, smooth(seg(t, 3.7, 5.6)))
    mv = ease_in_out(seg(t, 3.8, 5.3))
    img *= 1 - 0.9 * INTRO_TOP * mv
    img *= 1 - 0.6 * BOTG * smooth(seg(t, 5.0, 6.0))
    INTRO_SPARK.draw(img, t)
    T = intro_text()
    ty = lerp(840, 245, mv)
    sc = lerp(1.0, 0.78, mv)
    gl = seg(t, 2.0, 2.8)
    draw_text(img, T['title'], W / 2, ty, sc * (1 + 0.02 * seg(t, 0.8, 3.8)), 0, 1.0,
              reveal=seg(t, 0.15, 1.6), glint=gl if 0 < gl < 1 else None)
    ac = ease_out(seg(t, 1.3, 2.1))
    draw_text(img, T['company'], W / 2, ty + 150 * sc + (1 - ac) * 24, sc * lerp(1.08, 1.0, ac), 0, ac)
    ay = ease_out(seg(t, 1.9, 2.7))
    draw_text(img, T['year'], W / 2, ty + 250 * sc + (1 - ay) * 26, sc * lerp(1.12, 1.0, ay), 0, ay)
    sb = ease_out(seg(t, 5.5, 6.3))
    draw_text(img, T['sub'], W / 2, 1470 + (1 - sb) * 20, 1.0, 0, sb)
    return zoom_blur(img, 0.16 * ease_in(seg(t, 7.55, 8.0)))


_INTRO = {}


def intro_text():
    if not _INTRO:
        size = fit_size('Confraternização', SCRIPT, 190, 960)
        _INTRO['title'] = TextSprite('Confraternização', SCRIPT, size, gradient=GOLD,
                                     glow=((1.0, 0.70, 0.30), size * 0.10, 0.6), shadow=(0, 7, 12, 0.75))
        _INTRO['company'] = TextSprite('ARTEC GALVANOTÉCNICA', SANS, 46, 'SemiBold', tracking=13,
                                       fill=(0.99, 0.93, 0.80), glow=((1.0, 0.7, 0.3), 8, 0.25), shadow=(0, 4, 8, 0.85))
        _INTRO['year'] = TextSprite('2026', 'PlayfairDisplay-VF.ttf', 74, 'SemiBold', tracking=30,
                                    gradient=GOLD, glow=((1.0, 0.7, 0.3), 9, 0.35), shadow=(0, 4, 8, 0.7), rules=120)
        _INTRO['sub'] = TextSprite('UMA NOITE ENTRE AMIGOS', SANS, 36, 'Medium', tracking=12,
                                   fill=(0.99, 0.94, 0.84), shadow=(0, 3, 6, 0.85))
    return _INTRO


INTRO_SPARK = Sparkles((140, 680, 940, 1180), 0.3, 7.4, n=16, seed=5)

STRIPS = [  # foto, u, v, largura relativa do recorte, lado de entrada, deriva horizontal
    ('IMG_3249', 0.30, 0.55, 0.52, -1, 0.04),
    ('IMG_3254', 0.38, 0.40, 0.50, 1, -0.04),
    ('IMG_3247', 0.58, 0.40, 0.55, -1, 0.03),
]


def sc_strips(t):
    frame = warm_bg()
    uu = seg(t, 32, 36)
    for i, (nm, u0, v0, wf, d, pan) in enumerate(STRIPS):
        ti = 32.0 + 0.5 * i
        if t < ti:
            continue
        p = photo(nm)
        ui = ease_out_back(seg(t, ti, ti + 0.4), 1.15)
        te = 35.52 + 0.1 * i
        uo = ease_in(seg(t, te, te + 0.3))
        xoff = (1 - ui) * d * 1150 - uo * d * 1150
        y0, hh = 20 + i * 640, 600
        x0, x1 = int(round(max(xoff, 0))), int(round(min(xoff + W, W)))
        if x1 - x0 < 2:
            continue
        rect = np.array([[xoff, y0], [xoff + W, y0], [xoff + W, y0 + hh], [xoff, y0 + hh]], np.float64)
        drop_shadow(frame, rect, (0, 14), 26, 0.7)
        scale = W / (wf * p.w) * (1 + 0.05 * uu)
        M = affine((W / 2 + xoff, y0 + hh / 2), scale, 0, ((u0 + pan * (uu - 0.5)) * p.w, v0 * p.h))
        frame[y0:y0 + hh, x0:x1] = p.warp_into(M, x0, y0, x1, y0 + hh)
        line = np.array([1.0, 0.86, 0.6], np.float32)
        for yy in (y0, y0 + hh - 3):
            frame[yy:yy + 3, x0:x1] = frame[yy:yy + 3, x0:x1] * 0.3 + line * 0.7
    return frame


MONTAGE = [('IMG_3238', 0.24, 0.40, 1.55), ('IMG_3243', 0.77, 0.40, 1.55),
           ('IMG_3246', 0.60, 0.45, 1.50), ('IMG_3249', 0.40, 0.50, 1.25),
           ('IMG_3254', 0.37, 0.42, 1.20), ('IMG_3267', 0.30, 0.58, 1.40),
           ('IMG_3249', 0.80, 0.55, 1.20), ('IMG_3254', 0.17, 0.55, 1.15)]


def sc_montage(t):
    i = min(7, max(0, int((t - 36) / 0.5)))
    nm, cx, cy, z = MONTAGE[i]
    tau = t - (36 + 0.5 * i)
    zz = z * (1 + 0.12 * (1 - ease_out(seg(tau, 0, 0.35))))
    if i == 7:
        zz *= 1 + 0.06 * seg(tau, 0, 0.8)
    rf = 1 - ease_out(seg(tau, 0, 0.3))
    rot = (1.5 if i % 2 else -1.5) * rf
    zz *= 1 + 0.04 * rf
    return shot(photo(nm), cx, cy, zz, rot)


FILM = [('IMG_3238', 0.36), ('IMG_3254', None), ('IMG_3246', 0.42), ('IMG_3249', None),
        ('IMG_3243', 0.36), ('IMG_3255', None), ('IMG_3247', 0.42)]
FILM_SW, FILM_FW, FILM_FH, FILM_PITCH, FILM_Y0 = 860, 720, 540, 600, 300
_FILM = {}


def film_strip():
    if 'rgba' in _FILM:
        return _FILM['rgba']
    n = len(FILM)
    HH = FILM_Y0 + n * FILM_PITCH + 500
    rgba = np.zeros((HH, FILM_SW, 4), np.uint8)
    rgba[..., :3] = (20, 17, 15)
    rgba[..., 3] = 248
    for y in range(-20, HH, 62):
        for x in (20, FILM_SW - 20 - 26):
            cv2.rectangle(rgba, (x, y + 12), (x + 26, y + 46), (0, 0, 0, 0), -1)
    mx = (FILM_SW - FILM_FW) // 2
    for i, (nm, vc) in enumerate(FILM):
        p = photo(nm)
        src = p.levels[0][1]
        if vc is None:
            crop = src
        else:
            ch = int(p.w * 3 / 4)
            yc = int(vc * p.h)
            ya = clamp(yc - ch // 2, 0, p.h - ch)
            crop = src[int(ya):int(ya) + ch]
        img = cv2.resize(crop, (FILM_FW, FILM_FH), interpolation=cv2.INTER_AREA).astype(np.float32)
        gray = img @ np.array([0.299, 0.587, 0.114], np.float32)
        sep = gray[..., None] * np.array([1.08, 0.92, 0.72], np.float32)
        img = img * 0.72 + sep * 0.28
        yy, xx = np.mgrid[0:FILM_FH, 0:FILM_FW].astype(np.float32)
        r = ((xx / FILM_FW - 0.5) ** 2 + (yy / FILM_FH - 0.5) ** 2) * 2
        img *= (1 - 0.35 * r ** 1.5)[..., None]
        y0 = FILM_Y0 + i * FILM_PITCH
        rgba[y0:y0 + FILM_FH, mx:mx + FILM_FW, :3] = np.clip(img, 0, 255).astype(np.uint8)
        rgba[y0:y0 + FILM_FH, mx:mx + FILM_FW, 3] = 255
    _FILM['rgba'] = rgba
    return rgba


def sc_film(t):
    frame = warm_bg()
    strip = film_strip()
    zoom = 1 + 0.3 * ease_in(seg(t, 47.1, 48.0))
    yc = 840 + (t - 40) * 228
    M = affine((W / 2, H / 2), zoom, -6, (FILM_SW / 2, yc))
    shadow_pts = rect_pts(M, 0, 0, FILM_SW, strip.shape[0])
    drop_shadow(frame, shadow_pts, (0, 0), 40, 0.75)
    wr = cv2.warpAffine(strip, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                        borderValue=(0, 0, 0, 0)).astype(np.float32) * (1 / 255)
    a = wr[..., 3:4]
    frame = frame * (1 - a) + wr[..., :3] * a
    frame *= 1 + 0.03 * math.sin(t * 31) * math.sin(t * 17.3)
    return zoom_blur(frame, 0.2 * ease_in(seg(t, 47.45, 48.0)))


# colagem de polaroids: (foto, x, y, rotação, largura da foto, momento de pouso, vetor de entrada)
SLOTS = [
    ('IMG_3267', 330, 300, -7, 500, 54.0, (0, 0)),
    ('IMG_3238', 845, 330, 6, 330, 54.5, (700, -500)),
    ('IMG_3254', 255, 760, 5, 450, 55.0, (-800, 0)),
    ('IMG_3243', 865, 830, -5, 320, 55.5, (800, 100)),
    ('IMG_3249', 300, 1215, -6, 460, 56.0, (-800, 200)),
    ('IMG_3246', 840, 1290, 7, 320, 56.5, (800, -100)),
    ('IMG_3255', 575, 1600, 3, 470, 57.0, (0, 900)),
    ('IMG_3247', 190, 1625, -8, 290, 57.5, (-700, 600)),
    ('IMG_3259', 895, 1655, 9, 270, 58.0, (700, 600)),
    ('IMG_3272', 540, 900, -3, 470, 58.5, (0, -1300)),
]
PAPER = (0.975, 0.962, 0.935)


def polaroid_rect(p):
    L = max(p.w, p.h)
    s, b = 0.04 * L, 0.14 * L
    return -s, -s, p.w + s, p.h + b


def collage_cam(t):
    s0 = 1 + 0.03 * smooth(seg(t, 54, 64))
    if 54.0 <= t < 64.0:
        s0 *= 1 + 0.014 * pulse_any(t, 54.0)
    C0 = affine((W / 2, H / 2), s0, 0, (W / 2, H / 2))
    if t < 64:
        return C0
    nm, hx, hy, hrot, hw, _, _ = SLOTS[-1]
    p = photo(nm)
    hs = hw / p.w
    s0e = 1.03
    hp = apply_pt(C0, (hx, hy))
    u = seg(t, 64, 68) ** 1.6
    kend = (W / p.w) / (hs * s0e)
    k = kend ** u
    pos = (lerp(hp[0], W / 2, u), lerp(hp[1], H / 2, u))
    Z = affine(pos, k, -hrot * u, hp)
    return compose(Z, C0)


def element_state(i, t):
    nm, x, y, rot, pw, tl, vec = SLOTS[i]
    p = photo(nm)
    ss = pw / p.w
    if nm == 'IMG_3267':
        if t < 53.1:
            u = ease_in_out(seg(t, 52, 53.1))
            anc = (lerp(0.78, 0.5, u) * p.w, 0.5 * p.h)
            sc = math.exp(lerp(math.log(p.cover), math.log(W / p.w), u))
            return affine((W / 2, H / 2), sc, 0, anc), 0.0, 1.0
        u = ease_in_out(seg(t, 53.1, 54.0))
        sc = math.exp(lerp(math.log(W / p.w), math.log(ss), u))
        M = affine((lerp(W / 2, x, u), lerp(H / 2, y, u)), sc, lerp(0, rot, u), (p.w / 2, p.h / 2))
        return M, smooth(seg(t, 53.0, 53.6)), 1.0
    if t < tl - 0.42:
        return None
    u = seg(t, tl - 0.42, tl)
    uo = ease_out(u)
    sc = ss * lerp(1.35, 1.0, ease_out_back(u, 1.3))
    spin = 18 if i % 2 else -18
    M = affine((x + vec[0] * (1 - uo), y + vec[1] * (1 - uo)), sc, rot + spin * (1 - uo), (p.w / 2, p.h / 2))
    return M, 1.0, smooth(seg(t, tl - 0.42, tl - 0.22))


def sc_collage(t):
    p67 = photo('IMG_3267')
    C = collage_cam(t)
    bg = p67.bg(0.42)
    if abs(C[0, 0] - 1) > 1e-4 or abs(C[0, 2]) > 0.5 or abs(C[0, 1]) > 1e-5:
        bg = cv2.warpAffine(bg, C, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    frame = bg
    for i in range(len(SLOTS)):
        st = element_state(i, t)
        if st is None:
            continue
        Me, border, op = st
        p = photo(SLOTS[i][0])
        M = compose(C, Me)
        if border > 0:
            outer = rect_pts(M, *polaroid_rect(p))
            drop_shadow(frame, outer, (10, 18), 24, 0.55 * border * op)
            fill_poly(frame, outer, PAPER, border * op)
            inner = rect_pts(M, -2, -2, p.w + 2, p.h + 2)
            fill_poly(frame, inner, (0.82, 0.80, 0.76), border * op)
        draw_photo(frame, p, M, op)
    return frame


def sc_final(t):
    p = photo('IMG_3272')
    zf = (W / p.w) / p.cover
    z = zf * (1 + 0.045 * ease_out(seg(t, 68, 74)))
    img = shot(p, 0.5, 0.5, z, dark=0.7, shadow=False, feather=200, clampit=False)
    img *= 1 - 0.62 * TOPG
    img *= 1 - 0.55 * BOTG
    FINAL_SPARK.draw(img, t)
    return img


FINAL_SPARK = Sparkles((120, 250, 960, 600), 68.4, 74.0, n=16, seed=9)
HERO_SPARK = Sparkles((280, 500, 800, 1300), 58.5, 63.8, n=12, seed=21, size=(10, 26))

SCENES = [
    dict(a=0, b=8, fn=sc_intro),
    dict(a=8, b=12, fn=pan_scene('IMG_3238', 8, 12, (0.36, 0.5, 1.12), (0.64, 0.5, 1.06),
                                 fin=('zoom', 0.35, 0.14), fout=('whip', 0.16, 1.0))),
    dict(a=12, b=16, fn=pan_scene('IMG_3243', 12, 16, (0.75, 0.42, 1.55), (0.70, 0.45, 1.25),
                                  fin=('whip', 0.16, 1.0), fout=('zoom', 0.22, 0.14))),
    dict(a=16, b=20, fn=pan_scene('IMG_3246', 16, 20, (0.60, 0.42, 1.30), (0.50, 0.48, 1.03),
                                  fin=('zoom', 0.25, 0.14), fout=('whip', 0.16, -1.0))),
    dict(a=20, b=24, fn=pan_scene('IMG_3255', 20, 24, (0.725, 0.49, 1.40), (0.74, 0.48, 1.55),
                                  fin=('whip', 0.16, -1.0),
                                           punches=[(22, .03), (22.5, .035), (23, .045), (23.5, .055)],
                                           rush=(23.55, 0.16), fout=('zoom', 0.3, 0.18))),
    dict(a=24, b=28, fn=pan_scene('IMG_3249', 24, 28, (0.22, 0.5, 1.03), (0.78, 0.5, 1.03),
                                  fin=('zoom', 0.35, 0.16), fout=('whip', 0.16, 1.0), pulse_on=True)),
    dict(a=28, b=32, fn=pan_scene('IMG_3254', 28, 32, (0.38, 0.5, 1.04), (0.21, 0.5, 1.04),
                                  fin=('whip', 0.16, 1.0), fout=('zoom', 0.2, 0.14),
                                  swap=(30.0, 'IMG_3255'), pulse_on=True)),
    dict(a=32, b=36, fn=sc_strips),
    dict(a=36, b=40, fn=sc_montage),
    dict(a=40, b=48, fn=sc_film),
    dict(a=48, b=52, fn=pan_scene('IMG_3267', 48, 52, (0.22, 0.5, 1.0), (0.78, 0.5, 1.0),
                                  fin=('zoom', 0.35, 0.16), pulse_on=True)),
    dict(a=52, b=68, fn=sc_collage),
    dict(a=68, b=74, fn=sc_final),
]

# (momento, intensidade, decaimento, subida antes do pico)
FLASHES = [(8.0, 0.85, 0.22, 0.05), (24.0, 1.0, 0.30, 0.06), (30.0, 0.9, 0.16, 0.0),
           (32.0, 0.55, 0.15, 0.03), (36.0, 0.75, 0.14, 0.03), (48.0, 1.0, 0.30, 0.06),
           (68.0, 1.0, 0.45, 0.04), (40.0, 0.5, 0.22, 0.02), (64.0, 0.4, 0.18, 0.0)]
FLASHES += [(36.0 + 0.5 * i, 0.32, 0.07, 0.0) for i in range(1, 8)]
LEAKS = [(15.6, 1.1, 0), (19.6, 1.3, 1), (39.6, 1.8, 0), (44.0, 2.2, 1), (53.0, 1.6, 0), (69.0, 3.0, 1)]
BOKEH_LEVEL = [(0, 1.0), (7.5, 1.0), (8.3, 0.35), (23.8, 0.35), (24.2, 0.2), (39.5, 0.2), (40.5, 0.95),
               (47.5, 0.95), (48.2, 0.25), (52, 0.25), (54, 0.7), (67.8, 0.7), (68.2, 1.0), (74, 1.0)]

_G = {}


def globals_init():
    if _G:
        return
    _G['bokeh'] = Bokeh()
    _G['confetti'] = [Confetti(24.0, 130, 'cannons', 1), Confetti(48.0, 170, 'rain', 2),
                      Confetti(58.5, 70, 'burst', 3, center=(540, 900)), Confetti(68.0, 220, 'cannons', 4)]
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((x - W / 2) / (W * 0.75)) ** 2 + ((y - H / 2) / (H * 0.68)) ** 2)
    _G['vig'] = np.clip(1 - 0.42 * r ** 2.4, 0.35, 1)[..., None].astype(np.float32)
    _G['warm'] = np.array([1.015, 1.0, 0.965], np.float32)
    rng = np.random.default_rng(99)
    _G['dither'] = [(rng.random((H, W, 1), np.float32) + rng.random((H, W, 1), np.float32)).astype(np.float32)
                    for _ in range(4)]  # triangular, média 1 = arredondamento + dither


def scene_frame(t):
    act = []
    for i, s in enumerate(SCENES):
        xin = s.get('xin', 0.0)
        xout = SCENES[i + 1].get('xin', 0.0) if i + 1 < len(SCENES) else 0.0
        if s['a'] - xin / 2 <= t < s['b'] + xout / 2:
            act.append(s)
    if len(act) == 1:
        return act[0]['fn'](t)
    A, B = act[0], act[1]
    w = smooth(seg(t, B['a'] - B['xin'] / 2, B['a'] + B['xin'] / 2))
    return A['fn'](t) * (1 - w) + B['fn'](t) * w


def flash_amount(t):
    v = 0.0
    for t0, s, dec, pre in FLASHES:
        if t >= t0:
            v += s * math.exp(-(t - t0) / dec)
        elif pre > 0 and t > t0 - pre:
            v += s * smooth((t - (t0 - pre)) / pre)
    return min(v, 1.0)


def render(t, fi=0):
    globals_init()
    frame = scene_frame(t).astype(np.float32, copy=False)
    _G['bokeh'].draw(frame, t, float(np.interp(t, *zip(*BOKEH_LEVEL))))
    if 58.5 <= t <= 63.8:
        HERO_SPARK.draw(frame, t)
    for c in CAPTIONS:
        c.draw(frame, t)
    for cf in _G['confetti']:
        cf.draw(frame, t)
    for t0, d, sd in LEAKS:
        light_leak(frame, t, t0, d, sd)
    np.clip(frame, 0, None, out=frame)
    fl = flash_amount(t)
    if fl > 0.002:
        np.clip(frame, 0, 1, out=frame)
        frame += (np.array([1.0, 0.97, 0.9], np.float32) - frame) * fl
    frame *= _G['vig']
    np.clip(frame, 0, 1, out=frame)
    frame -= np.sin(frame * (2 * np.pi)) * (0.32 / (2 * np.pi))
    frame *= _G['warm']
    fade = 1 - smooth(seg(t, 71.1, 73.6))
    if fade < 1:
        frame *= fade
    frame *= 255
    frame += _G['dither'][fi % 4]
    np.clip(frame, 0, 255, out=frame)
    return frame.astype(np.uint8)


# ------------------------------------------------------------------ saída ---
COLOR_TAGS = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
              '-color_range', 'tv']


def x264_args():
    return ['-c:v', 'libx264', '-preset', 'medium', '-crf', '12', '-pix_fmt', 'yuv420p',
            '-profile:v', 'high', '-g', '60', '-bf', '2']


def render_chunk(a, b, out):
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
           '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-vf', 'scale=out_color_matrix=bt709:out_range=tv'] + x264_args() + COLOR_TAGS + [out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(a, b):
        proc.stdin.write(render(i / FPS, i).tobytes())
        if (i - a) % 60 == 0:
            print(f'  [{a}-{b}] quadro {i}', flush=True)
    proc.stdin.close()
    if proc.wait() != 0:
        sys.exit('ffmpeg falhou no trecho %d-%d' % (a, b))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--stills', help='lista de segundos, ex: 1,9.5,30')
    ap.add_argument('--render', action='store_true')
    ap.add_argument('--mux', action='store_true', help='só refaz as entregas com a trilha atual')
    ap.add_argument('--jobs', type=int, default=4)
    ap.add_argument('--chunk', nargs=3, metavar=('A', 'B', 'OUT'))
    ap.add_argument('--out', default=os.path.join(SAIDA, 'confraternizacao_2026.mp4'))
    args = ap.parse_args()

    if args.chunk:
        render_chunk(int(args.chunk[0]), int(args.chunk[1]), args.chunk[2])
        return
    if args.stills:
        os.makedirs(os.path.join(TMP, 'stills'), exist_ok=True)
        for s in args.stills.split(','):
            t = float(s)
            img = render(t, int(t * FPS))
            fn = os.path.join(TMP, 'stills', f't{t:06.2f}.jpg')
            cv2.imwrite(fn, cv2.cvtColor(img, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88])
            print(fn)
        return
    if args.render or args.mux:
        os.makedirs(SAIDA, exist_ok=True)
        os.makedirs(os.path.join(TMP, 'chunks'), exist_ok=True)
        n = args.jobs
        bounds = [round(NFRAMES * k / n) for k in range(n + 1)]
        procs, parts = [], []
        for k in range(0 if args.mux else n):
            part = os.path.join(TMP, 'chunks', f'parte_{k}.mp4')
            parts.append(part)
            procs.append(subprocess.Popen([sys.executable, __file__, '--chunk', str(bounds[k]),
                                           str(bounds[k + 1]), part]))
        for pr in procs:
            if pr.wait() != 0:
                sys.exit('falha na renderização')
        lst = os.path.join(TMP, 'chunks', 'lista.txt')
        mudo = os.path.join(TMP, 'chunks', 'video_mudo.mp4')
        if not args.mux:
            with open(lst, 'w') as f:
                for part in parts:
                    f.write(f"file '{part}'\n")
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst,
                            '-c', 'copy', mudo], check=True)
        if not os.path.exists(TRILHA):
            sys.exit('trilha não encontrada: rode python3 musica/compose.py')
        base, ext = os.path.splitext(args.out)
        entregas = [
            # alta qualidade (Instagram/YouTube/guardar)
            (args.out, ['-vf', 'null', '-crf', '19', '-maxrate', '14M', '-bufsize', '28M', '-b:a', '256k']),
            # leve para mandar no WhatsApp
            (base + '_whatsapp' + ext, ['-vf', 'scale=720:1280:flags=lanczos', '-crf', '23',
                                        '-maxrate', '4M', '-bufsize', '8M', '-b:a', '160k']),
        ]
        for out, extra in entregas:
            vf = extra[extra.index('-vf') + 1]
            rest = [x for i, x in enumerate(extra) if i not in (extra.index('-vf'), extra.index('-vf') + 1)]
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', mudo, '-i', TRILHA,
                            '-map', '0:v', '-map', '1:a', '-vf', vf, '-c:v', 'libx264', '-preset', 'slow',
                            '-profile:v', 'high', '-level', '4.1', '-pix_fmt', 'yuv420p', '-r', str(FPS),
                            '-g', '60', '-af', 'alimiter=limit=0.79:attack=2:release=60:level=false',
                            '-c:a', 'aac', '-ar', '48000', '-ac', '2'] + COLOR_TAGS + [
                            '-t', f'{DUR:.3f}', '-movflags', '+faststart'] + rest + [out], check=True)
            print('pronto:', out)


if __name__ == '__main__':
    main()
