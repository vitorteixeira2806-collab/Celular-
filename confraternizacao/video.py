#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Vídeo da confraternização no Restaurante da Fazenda: renderizador procedural.

Formato vertical para celular: 1080x1920, 30 fps, 74 s, sincronizado com a trilha
original em 120 BPM (musica/trilha.wav, gerada por musica/compose.py).
Compasso = 2 s, tempo = 0,5 s. Viradas de cena caem nos compassos da música.

Uso (dentro de confraternizacao/):
  python3 video.py --stills 2,10,25        # quadros de teste em tmp/stills/
  python3 video.py --stills 2,10 --stills-dir /tmp/x --stills-fmt png
  python3 video.py --render --jobs 4       # vídeo final em saida/
"""
import argparse
import glob
import hashlib
import inspect
import json
import math
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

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


# --------------------------------------------------------- notas da trilha ---
MIDI = os.path.join(BASE, 'musica', 'trilha.mid')


def midi_onsets(track, t0, t1, fallback, q=0.0625):
    """Ataques (s) das notas da faixa `track` de musica/trilha.mid em [t0, t1), arredondados à grade de q s
    (desfaz o adiantamento de alguns ms das notas de metais/lead, ver PRE_TICKS em compose.py). Se o MIDI ou
    o mido faltarem (o .mid não é versionado), ou a faixa não tiver notas ali, devolve `fallback`."""
    try:
        import mido
        mf = mido.MidiFile(MIDI)
        tempo = 500000
        out = set()
        for tr in mf.tracks:
            name, tick = None, 0
            for msg in tr:
                tick += msg.time
                if msg.type == 'set_tempo':
                    tempo = msg.tempo
                elif msg.type == 'track_name':
                    name = msg.name
                elif msg.type == 'note_on' and msg.velocity > 0 and name == track:
                    s = round(mido.tick2second(tick, mf.ticks_per_beat, tempo) / q) * q
                    if t0 <= s < t1:
                        out.add(round(s, 4))
        if out:
            return tuple(sorted(out))
    except Exception:  # noqa: BLE001 (sem MIDI: usa a lista fixa, que é a da trilha atual)
        pass
    return tuple(fallback)


# 'jin-gle bells' da celesta/glock na introdução; o 'jin-gle bells' do trompete nos dois refrões;
# a escala do glock no 'SLEIGH!' final (fusas: 68.0 + i/16 s, não i/8)
GLOCK_HOOK = midi_onsets('Celesta', 0.0, 7.0, (0.0, 0.5, 1.0, 2.0, 2.5, 3.0, 4.0, 4.5, 5.0, 5.75, 6.0))
JINGLE_HITS = (midi_onsets('Lead Trumpet', 23.9, 27.5, (24.0, 24.5, 25.0, 26.0, 26.5, 27.0))
               + midi_onsets('Lead Trumpet', 47.9, 51.5, (48.0, 48.5, 49.0, 50.0, 50.5, 51.0)))
GLOCK_RUN_T = midi_onsets('Glockenspiel', 67.95, 68.5, tuple(68.0 + 0.0625 * i for i in range(6)))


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


# ------------------------------------------------------ tratamento das fotos ---
# Cada foto passa uma vez por prep_photo() ao ser carregada (cache em tmp/prep/):
# balanço de branco parcial rumo a um neutro quente comum (corta os saltos de cor entre
# cortes), levanta os médios das fotos escuras, limpa o ruído das duas fotos noturnas,
# contraste local suave, vibração que poupa a pele e doma os laranjas, nitidez leve só em L.
_X8 = np.arange(256, dtype=np.float32) / 255
_S2L = np.where(_X8 <= 0.04045, _X8 / 12.92, ((_X8 + 0.055) / 1.055) ** 2.4).astype(np.float32)
_LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
WB_TARGET = (1.62, 0.70)  # R/G e B/G lineares do gray-world de IMG_3238/3243 (tungstênio quente natural)
PREP_DEFAULT = dict(k_wb=0.55, ev=None, clahe=0.40, vib=0.18, usm=0.35, nr=0.0)
PREP = {  # k_wb: fração do caminho até WB_TARGET; ev: mediana-alvo de Y linear (só levanta)
    'IMG_3246': dict(k_wb=0.80, vib=0.12),                       # as mais laranjas (Lab b 24 vs 15)
    'IMG_3247': dict(k_wb=0.80, vib=0.12),
    'IMG_3254': dict(ev=0.15, clahe=0.45),                       # rostos a contraluz: L* 40 -> ~49
    'IMG_3255': dict(ev=0.15, clahe=0.45),
    'IMG_3259': dict(k_wb=0.0, clahe=0.25, vib=0.0, usm=0.25),   # placa iluminada: manter o brilho
    'IMG_3267': dict(k_wb=0.45, clahe=0.30, usm=0.15, nr=1.0),   # noturnas, 2-4x mais ruído
    'IMG_3272': dict(k_wb=0.45, clahe=0.30, usm=0.15, nr=1.0),
}
PREP_DIR = os.path.join(TMP, 'prep')


def prep_params(name):
    return dict(PREP_DEFAULT, **PREP.get(name, {}))


def _l2s(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * np.power(v, 1 / 2.4) - 0.055).astype(np.float32)


_XYZ2RGB = np.array([[3.240479, -1.53715, -0.498535], [-0.969256, 1.875991, 0.041556],
                     [0.055648, -0.204043, 1.057311]], np.float32)  # D65, a mesma do OpenCV


def _lab2lin(L, A, B):
    """Lab (L 0..100) -> RGB linear SEM cortar em 0..1 (o cvtColor do OpenCV corta e
    desvia o matiz das altas luzes, p.ex. o vermelho estourado na pele)."""
    fy = (L + 16) / 116
    d = 6 / 29

    def finv(f):
        return np.where(f > d, f ** 3, (f - 4 / 29) * (3 * d * d))
    xyz = np.stack([finv(fy + A / 500) * 0.950456, finv(fy), finv(fy - B / 200) * 1.088754], -1)
    return xyz.astype(np.float32) @ _XYZ2RGB.T


def _shoulder(lin, knee=0.85):
    """Rolagem suave das altas luzes em luz linear: o pixel inteiro é escalado (mantém o matiz)
    para que o canal mais alto acima de `knee` tenda a 1 sem estourar."""
    m = lin.max(-1)
    over = m > knee
    mo = m[over]
    mn = knee + (1 - knee) * (1 - np.exp(-(mo - knee) / (1 - knee)))
    lin[over] *= (mn / mo)[:, None]
    return np.maximum(lin, 0, out=lin)


def prep_photo(rgb, P):
    """rgb uint8 -> uint8 com o tratamento P (ver PREP_DEFAULT)."""
    lin = _S2L[rgb]
    if P['k_wb'] > 0:  # gray-world parcial, preservando a luminância
        Y = lin @ _LUMA
        m = (Y > 0.01) & (Y < 0.85) & (rgb.max(-1) < 248)
        mr, mg, mb = (float(lin[..., c][m].mean()) for c in range(3))
        gr = (WB_TARGET[0] / (mr / mg)) ** P['k_wb']
        gb = (WB_TARGET[1] / (mb / mg)) ** P['k_wb']
        lin = lin * (np.array([gr, 1.0, gb], np.float32) / (0.2126 * gr + 0.7152 + 0.0722 * gb))
    if P['ev']:  # levanta os médios só se a foto for escura (gama em Y linear, 0.80..1.0)
        Y = lin @ _LUMA
        med = float(np.median(Y[Y > 0.003]))
        if med < P['ev']:
            gam = clamp(math.log(P['ev']) / math.log(med), 0.80, 1.0)
            Yc = np.maximum(Y, 1e-6)
            lin = lin * (np.power(Yc, gam) / Yc)[..., None]
    lab = cv2.cvtColor(_l2s(lin), cv2.COLOR_RGB2LAB)  # float: L 0..100
    L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]
    if P['nr'] > 0:  # NLM no L + desfoque de croma (fotos noturnas)
        L8 = np.clip(L * 2.55 + 0.5, 0, 255).astype(np.uint8)
        Ld = cv2.fastNlMeansDenoising(L8, None, h=4 * P['nr'], templateWindowSize=5, searchWindowSize=15)
        L = L + (Ld.astype(np.float32) / 2.55 - L) * 0.7
        A = cv2.GaussianBlur(A, (0, 0), 1.6)
        B = cv2.GaussianBlur(B, (0, 0), 1.6)
    if P['clahe'] > 0:  # delta de CLAHE calculado num L suavizado (não realça ruído)
        Lb = cv2.GaussianBlur(L, (0, 0), 2.0)
        Lc = cv2.createCLAHE(clipLimit=1.6, tileGridSize=(6, 8)).apply(
            np.clip(Lb * 655.35, 0, 65535).astype(np.uint16)).astype(np.float32) / 655.35
        L = L + P['clahe'] * (Lc - Lb)
    C = np.hypot(A, B)  # vibração que poupa a pele + rolagem dos laranjas quentes acima de C 34
    h = np.degrees(np.arctan2(B, A))
    skin = np.exp(-((h - 55.0) / 20.0) ** 2) * np.clip((C - 6) / 8, 0, 1)
    Cn = C * (1 + P['vib'] * np.clip(1 - C / 45.0, 0, 1) * (1 - 0.85 * skin))
    hot = Cn > 34.0
    Cn[hot] = 34.0 + (Cn[hot] - 34.0) * (1 - 0.45 * skin[hot])
    f = Cn / np.maximum(C, 1e-4)
    A, B = A * f, B * f
    if P['usm'] > 0:  # máscara de nitidez leve, só em L, com limiar 0.6..2.4 L*
        d = L - cv2.GaussianBlur(L, (0, 0), 1.2)
        L = L + P['usm'] * d * np.clip((np.abs(d) - 0.6) / 1.8, 0, 1)
    out = _l2s(_shoulder(_lab2lin(np.clip(L, 0, 100), A, B)))
    return np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8)


def _code_id(fn):
    try:
        return inspect.getsource(fn)
    except (OSError, TypeError):
        return fn.__code__.co_code.hex()


def load_photo(name):
    """Foto tratada (RGB uint8). Cache em tmp/prep/, chave = hash dos parâmetros, do código do
    tratamento, da versão do OpenCV e do conteúdo do JPG: mudar qualquer um refaz o cache."""
    src = os.path.join(FOTOS, name + '.jpg')
    with open(src, 'rb') as fh:
        raw = fh.read()
    P = prep_params(name)
    key = json.dumps([WB_TARGET, P, [_code_id(f) for f in (prep_photo, _l2s, _lab2lin, _shoulder)],
                      cv2.__version__, hashlib.md5(raw).hexdigest()], sort_keys=True)
    hx = hashlib.md5(key.encode()).hexdigest()[:12]
    fn = os.path.join(PREP_DIR, f'{name}_{hx}.png')
    if os.path.exists(fn):
        im = cv2.imread(fn, cv2.IMREAD_COLOR)
        if im is not None:
            return cv2.cvtColor(im, cv2.COLOR_BGR2RGB)
    im = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    im = prep_photo(cv2.cvtColor(im, cv2.COLOR_BGR2RGB), P)
    os.makedirs(PREP_DIR, exist_ok=True)
    tmpf = f'{fn}.{os.getpid()}.png'  # escrita atômica: os trechos do render começam juntos
    cv2.imwrite(tmpf, cv2.cvtColor(im, cv2.COLOR_RGB2BGR))
    os.replace(tmpf, fn)
    for old in glob.glob(os.path.join(PREP_DIR, f'{name}_' + '[0-9a-f]' * 12 + '.png')):
        if old != fn:  # caches de parâmetros antigos
            try:
                os.remove(old)
            except OSError:
                pass
    return im


def photo_names():
    return sorted(f[:-4] for f in os.listdir(FOTOS) if f.endswith('.jpg'))


def usm_out(img, sc, amt=0.45, thr=0.006):
    """Nitidez no espaço de saída para fotos ampliadas: 0 em <=1.05x até `amt` em >=1.65x.
    Limiar suave (máximo entre canais) para não realçar textura de pele nem ruído.
    Atenção: modifica `img` (float32 0..1) no lugar e o devolve limitado a 0..1."""
    if sc <= 1.05:
        return img
    k = amt * min((sc - 1.05) / 0.6, 1.0)
    bl = cv2.GaussianBlur(img, (0, 0), 0.7 + 0.5 * (sc - 1.0))
    d = cv2.subtract(img, bl)
    c = cv2.split(cv2.absdiff(img, bl))
    w = (cv2.max(cv2.max(c[0], c[1]), c[2]) - thr) * (k / (2 * thr))
    np.clip(w, 0, k, out=w)
    img += d * w[..., None]
    return np.clip(img, 0, 1, out=img)


# ------------------------------------------------------------------ fotos ---
UP_BLEND = 0.06  # faixa de escala (1..1.06x) em que a ampliação passa de bilinear a bicúbica
MIP_BLEND0 = 0.4  # warp_into: fração da meia-oitava entre mipmaps a partir da qual mistura com o nível seguinte


class Photo:
    def __init__(self, name, crop=None):
        im = load_photo(name)
        if crop:  # (u0, v0, u1, v1) em frações da foto: recorte próprio (polaroides da colagem)
            h, w = im.shape[:2]
            u0, v0, u1, v1 = crop
            im = np.ascontiguousarray(im[int(round(v0 * h)):int(round(v1 * h)), int(round(u0 * w)):int(round(u1 * w))])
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
        j = 0
        for i, lv in enumerate(self.levels):
            if lv[0] >= sc * 0.999:
                j = i
            else:
                break
        ls, arr = self.levels[j]
        size = (x1 - x0, y1 - y0)

        def lm(s_):
            Ml_ = M.copy()
            Ml_[:, :2] = M[:, :2] / s_
            Ml_[0, 2] -= x0
            Ml_[1, 2] -= y0
            return Ml_
        Ml = lm(ls)
        local = sc / ls  # >1: ampliando (sempre no nível 0); <=1: mipmaps + bilinear
        if local <= 1.0:
            out = cv2.warpAffine(arr, Ml, size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            if j + 1 < len(self.levels):
                # trilinear: mistura com o nível seguinte, linear em log(escala) na parte final da meia-oitava
                # (0 até MIP_BLEND0 da distância, 1 ao chegar no nível seguinte): sem salto de nitidez na troca
                # de nível num zoom lento, e imagens paradas perto do nível continuam com a nitidez de antes
                ln, arrn = self.levels[j + 1]
                wn = (math.log(ls / sc) / math.log(ls / ln) - MIP_BLEND0) / (1.0 - MIP_BLEND0)
                wn = min(wn, 1.0)
                if wn > 0.02:
                    nx = cv2.warpAffine(arrn, lm(ln), size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
                    out = cv2.addWeighted(out, 1.0 - wn, nx, wn, 0.0)
            return out.astype(np.float32) * (1 / 255)
        out = cv2.warpAffine(arr, Ml, size, flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        out = out.astype(np.float32) * (1 / 255)
        w = (local - 1.0) / UP_BLEND
        if w < 1:  # logo acima de 1x mistura bilinear -> bicúbica: sem salto de nitidez num zoom
            lin = cv2.warpAffine(arr, Ml, size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            out *= w
            out += lin.astype(np.float32) * ((1 - w) / 255)
        return usm_out(out, local)


_P = {}


def photo(name, crop=None):
    key = (name, crop)
    if key not in _P:
        _P[key] = Photo(name, crop)
    return _P[key]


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


def shot(p, cx, cy, z, rot=0.0, dark=0.45, dx=0.0, dy=0.0, shadow=True, feather=0, clampit=True, feather_x=True):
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
        mx = np.clip((xs - x0) / feather, 0, 1) * np.clip((x1 - xs) / feather, 0, 1) if feather_x else np.ones(W, np.float32)
        my, mx = my * my * (3 - 2 * my), mx * mx * (3 - 2 * mx)
        m = (my[:, None] * mx[None, :])[..., None]
        img = p.warp_into(M, 0, 0, W, H)
        return frame * (1 - m) + img * m
    if shadow:
        drop_shadow(frame, pts, (0, 18), 34, 0.6)
    draw_photo(frame, p, M)
    return frame


# ------------------------------------------------------------ vídeo do bufê ---
# fotos/IMG_3260.mp4 (celular: 1280x720 gravado com rotação -90 = retrato 720x1280, ~60 fps de taxa variável,
# BT.709). Só os trechos usados são decodificados, UMA vez, do início do arquivo (trim: nenhum quadro some ou
# dobra num -ss), na taxa nativa, com o tempo real de cada quadro (showinfo). Cada trecho recebe um tratamento
# FIXO, calculado uma vez em quadros de referência e igual em todos os quadros (nada adaptativo por quadro =
# nada de cintilação), e fica em tmp/clip/IMG_3260/<trecho>_<hash>.npy (uint8, lido por mmap: cada processo
# do --render lê só os quadros de que precisa e o resultado é idêntico ao de um processo só).
CLIP_NAME = 'IMG_3260'
CLIP_FILE = os.path.join(FOTOS, CLIP_NAME + '.mp4')
CLIP_DIR = os.path.join(TMP, 'clip', CLIP_NAME)
# k_wb: fração do caminho até WB_TARGET (gray-world somado nos quadros de referência, como em prep_photo);
# ev: ganho de exposição linear; lc: contraste local suave (desfoque grande no L, anda junto com a imagem);
# vib: vibração que poupa a pele (a mesma de prep_photo); usm: nitidez leve só no L, com limiar (a ampliação
# de 720 para 1080+ ainda ganha a nitidez de saída usm_out); cnr: desfoque do croma 4:2:0 comprimido
CLIP_DEFAULT = dict(k_wb=0.55, ev=1.0, lc=0.20, vib=0.10, usm=0.15, cnr=1.2)
CLIP_TAKES = {  # rng: trecho decodificado (s do clipe); ref: faixa dos quadros de referência do tratamento
    # panelas de barro fumegantes (o clipe corta para as saladas em 2.883 s). Já perto do neutro das fotos
    # (gray-world R/G 1.62, B/G 0.67); vapor macio: pouco contraste local e pouca nitidez
    'vapor': dict(rng=(0.45, 2.45), ref=(0.55, 2.25), lc=0.10, usm=0.10, vib=0.14),
    # bufê de saladas (corta para as sobremesas em 8.783 s). Bem mais amarelo que as fotos (neutros: R/G 1.27,
    # B/G 0.62 contra 1.04/0.90): k_wb 0.65 limpa os brancos e as folhas (0.50 deixava tudo creme) e a comida
    # continua quente e apetitosa (0.80 já esfriava a madeira e o vermelho da parede)
    'saladas': dict(rng=(4.05, 7.80), ref=(4.55, 7.65), k_wb=0.65, ev=1.06, lc=0.22, vib=0.06),
}
# velocidade do conteúdo de cada trecho: (t0, passo, valores) = fluxo óptico horizontal (Farneback, mediana da
# faixa do meio da tela, y 500-1100) em px por s do clipe na escala 1080, suavizado (gauss de 0.06 s). O
# celular chega embalado (~530 px/s em 4.1-5.0), passa a ~420 em 5.5-6.4 e freia de vez em 6.45 (~300, ~230
# em 7.4): clip_glide usa a tabela para manter constante na tela a velocidade do deslize
CLIP_FLOW = {
    'saladas': (4.00, 0.05, (
        465, 489, 512, 526, 528, 519, 507, 502, 509, 522, 533, 535, 528, 519, 515, 517, 518, 516, 509, 498,
        485, 473, 465, 464, 468, 475, 479, 472, 456, 444, 443, 440, 428, 417, 419, 429, 435, 435, 432, 426,
        418, 406, 399, 403, 413, 418, 417, 411, 399, 377, 349, 326, 314, 311, 310, 307, 302, 297, 296, 296,
        297, 299, 302, 301, 294, 288, 285, 283, 278, 269, 259, 250, 242, 236, 234, 235, 236, 232, 224, 213,
        202)),
}
CLIP_SHUTTER = 0.5  # obturador do vídeo: cada quadro de saída mistura (tenda) os quadros do clipe a +-0.5
#                     quadro de saída: câmera lenta e acelerado sem trancos, borrão de movimento natural
CLIP_MIN_HW = 1.5   # ...e a tenda tem meia largura de pelo menos 1.5 intervalo do clipe: com só os dois vizinhos
#                     (interpolação linear) a nitidez pulsava com a fase (2.7% por quadro, picos de 9.5% no
#                     vapor a 0.85x); com 1.5: 1.2%, picos de 5% (o próprio movimento do conteúdo), 3% mais macio


def clip_params(take):
    return dict(CLIP_DEFAULT, **CLIP_TAKES[take])


def _clip_decode(rng):
    """(tempos reais em s, quadros uint8 N x H x W x 3) do clipe em [rng[0], rng[1]], em retrato (o ffmpeg
    aplica a rotação gravada) e RGB pela matriz BT.709 do arquivo."""
    vf = (f'trim=start={rng[0]:.4f}:end={rng[1]:.4f},'
          'scale=in_color_matrix=bt709:in_range=tv:out_range=pc:flags=bicubic+accurate_rnd+full_chroma_int,'
          'format=rgb24,showinfo')
    p = subprocess.run(['ffmpeg', '-nostdin', '-hide_banner', '-nostats', '-loglevel', 'info', '-i', CLIP_FILE,
                        '-an', '-sn', '-dn', '-vf', vf, '-fps_mode', 'passthrough',
                        '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True)
    log = p.stderr.decode('utf-8', 'replace')
    ts = np.array([float(x) for x in re.findall(r'\] n:\s*\d+ pts:\s*-?\d+ pts_time:\s*(-?[0-9.]+)', log)])
    w, h = (int(x) for x in re.search(r'\] n:\s*0 .*? s:(\d+)x(\d+)', log).groups())
    fr = np.frombuffer(p.stdout, np.uint8).reshape(-1, h, w, 3)
    assert len(fr) == len(ts) > 1 and np.all(np.diff(ts) > 0), (len(fr), len(ts))
    return ts, fr


def clip_gains(frames, P):
    """Ganhos lineares (R, G, B) do trecho: o gray-world parcial de prep_photo (rumo a WB_TARGET, fração k_wb,
    luminância preservada), mas somado em todos os quadros de referência e aplicado igual em todos os quadros."""
    acc, n = np.zeros(3), 0
    for rgb in frames:
        lin = _S2L[rgb]
        Y = lin @ _LUMA
        m = (Y > 0.01) & (Y < 0.85) & (rgb.max(-1) < 248)
        acc += lin[m].sum(0, dtype=np.float64)
        n += int(m.sum())
    mr, mg, mb = acc / n
    gr = (WB_TARGET[0] / (mr / mg)) ** P['k_wb']
    gb = (WB_TARGET[1] / (mb / mg)) ** P['k_wb']
    g = np.array([gr, 1.0, gb]) / (0.2126 * gr + 0.7152 + 0.0722 * gb) * P['ev']
    return g.astype(np.float32)


def prep_clip(rgb, gains, P):
    """Um quadro do clipe (uint8) -> uint8 com o tratamento fixo do trecho. Mesmo caminho de cor de prep_photo
    (luz linear -> Lab -> vibração que poupa a pele -> Lab sem corte + ombro nas altas luzes), sem nada que
    dependa do conteúdo do quadro: no lugar do CLAHE (histograma por bloco: 'respiraria' com o movimento),
    contraste local por desfoque grande do L, que anda junto com a imagem."""
    lab = cv2.cvtColor(_l2s(_S2L[rgb] * gains), cv2.COLOR_RGB2LAB)
    L, A, B = cv2.split(lab)
    if P['cnr'] > 0:  # blocos coloridos da compressão (croma 4:2:0 a 2.5 Mb/s): só o croma
        A = cv2.GaussianBlur(A, (0, 0), P['cnr'])
        B = cv2.GaussianBlur(B, (0, 0), P['cnr'])
    if P['lc'] > 0:  # contraste local com limite suave (bordas fortes não ganham halo)
        d = L - cv2.GaussianBlur(L, (0, 0), 24)
        L = L + P['lc'] * d / (1 + np.abs(d) * (1 / 18))
    C = np.hypot(A, B)
    h = np.degrees(np.arctan2(B, A))
    skin = np.exp(-((h - 55.0) / 20.0) ** 2) * np.clip((C - 6) / 8, 0, 1)
    Cn = C * (1 + P['vib'] * np.clip(1 - C / 45.0, 0, 1) * (1 - 0.85 * skin))
    hot = Cn > 34.0
    Cn[hot] = 34.0 + (Cn[hot] - 34.0) * (1 - 0.45 * skin[hot])
    f = Cn / np.maximum(C, 1e-4)
    A, B = A * f, B * f
    if P['usm'] > 0:  # limiar 0.8..3.0 L*: não realça ruído nem blocos da compressão
        d = L - cv2.GaussianBlur(L, (0, 0), 1.0)
        L = L + P['usm'] * d * np.clip((np.abs(d) - 0.8) / 2.2, 0, 1)
    out = _l2s(_shoulder(_lab2lin(np.clip(L, 0, 100), A, B)))
    return np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8)


_CLIPS = {}


def _ffmpeg_id():
    try:
        return subprocess.run(['ffmpeg', '-version'], capture_output=True, text=True).stdout.split('\n')[0]
    except OSError:
        return ''


def clip_take(take):
    """(tempos, quadros tratados por mmap) do trecho. Cache em tmp/clip/: chave = hash dos parâmetros, do código
    da decodificação e do tratamento, das versões do OpenCV/ffmpeg e do conteúdo do .mp4."""
    if take in _CLIPS:
        return _CLIPS[take]
    P = clip_params(take)
    with open(CLIP_FILE, 'rb') as fh:
        md5 = hashlib.md5(fh.read()).hexdigest()
    key = json.dumps([WB_TARGET, P, [_code_id(f) for f in (_clip_decode, clip_gains, prep_clip, _l2s, _lab2lin,
                                                           _shoulder)], cv2.__version__, _ffmpeg_id(), md5],
                     sort_keys=True)
    hx = hashlib.md5(key.encode()).hexdigest()[:12]
    fn = os.path.join(CLIP_DIR, f'{take}_{hx}.npy')
    ft = os.path.join(CLIP_DIR, f'{take}_{hx}_t.npy')
    if not (os.path.exists(fn) and os.path.exists(ft)):
        ts, raw = _clip_decode(P['rng'])
        refs = [int(np.argmin(np.abs(ts - r))) for r in np.linspace(*P['ref'], 9)]
        g = clip_gains([raw[i] for i in refs], P)
        os.makedirs(CLIP_DIR, exist_ok=True)
        tmpf = f'{fn}.{os.getpid()}.npy'  # escrita atômica: os trechos do render podem começar juntos
        out = np.lib.format.open_memmap(tmpf, mode='w+', dtype=np.uint8, shape=raw.shape)
        with ThreadPoolExecutor(4) as ex:  # quadros independentes: mesmo resultado, ~3x mais rápido
            for i, im in enumerate(ex.map(lambda a: prep_clip(a, g, P), raw)):
                out[i] = im
        out.flush()
        del out
        tmpt = f'{ft}.{os.getpid()}.npy'
        np.save(tmpt, ts)
        os.replace(tmpt, ft)
        os.replace(tmpf, fn)
        for old in glob.glob(os.path.join(CLIP_DIR, f'{take}_' + '[0-9a-f]' * 12 + '*.npy')):
            if not old.startswith(fn[:-4]):  # caches de parâmetros antigos
                try:
                    os.remove(old)
                except OSError:
                    pass
    _CLIPS[take] = (np.load(ft), np.load(fn, mmap_mode='r'))
    return _CLIPS[take]


def clip_frame(take, ct, hw):
    """Quadro do trecho no instante ct (s do clipe): média em tenda dos quadros a menos de hw s de ct (hw de pelo
    menos CLIP_MIN_HW intervalos do clipe). Tempos reais: a taxa variável não vira tranco."""
    ts, fr = clip_take(take)
    ct = clamp(ct, ts[0], ts[-1])
    i1 = min(max(int(np.searchsorted(ts, ct)), 1), len(ts) - 1)
    hw = max(hw, CLIP_MIN_HW * (ts[i1] - ts[i1 - 1]))
    j0, j1 = int(np.searchsorted(ts, ct - hw)), int(np.searchsorted(ts, ct + hw, 'right'))
    w = 1 - np.abs(ts[j0:j1] - ct) / hw
    keep = w > 1e-4
    idx, w = np.arange(j0, j1)[keep], w[keep]
    if len(idx) == 1:
        return np.asarray(fr[idx[0]])
    acc = fr[idx[0]].astype(np.float32) * (w[0] / w.sum())
    for i, wi in zip(idx[1:], w[1:]):
        acc += fr[i].astype(np.float32) * (wi / w.sum())
    acc += 0.5
    return acc.astype(np.uint8)


class ClipFrame(Photo):
    """Um quadro do clipe como 'foto' para cam()/warp_into(): só o nível 0, porque o clipe (720 de largura) é
    sempre ampliado (1.5x ou mais): bicúbica + a nitidez de saída usm_out, como nas fotos ampliadas."""
    def __init__(self, name, im):
        self.name = name
        self.h, self.w = im.shape[:2]
        self.levels = [(1.0, im)]
        self.cover = max(W / self.w, H / self.h)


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


def tent_blur(img, k, axis=1):
    """Borrão de movimento linear com núcleo triangular de ~k px (axis=1 horizontal, 0 vertical).
    Bordas replicadas: nunca aparece pixel espelhado. Até 81 px: filter2D; acima: 2 caixas."""
    if k < 3:
        return img
    if k <= 81:
        r = int(k) // 2
        ker = np.concatenate([np.arange(1, r + 2), np.arange(r, 0, -1)]).astype(np.float32)
        ker /= ker.sum()
        ker = ker[None, :] if axis == 1 else ker[:, None]
        return cv2.filter2D(img, -1, ker, borderType=cv2.BORDER_REPLICATE)
    L = 2 * int(round(k / 4)) + 1  # caixa ímpar (sem meio pixel de deslocamento); caixa*caixa = triângulo
    ks = (L, 1) if axis == 1 else (1, L)
    out = cv2.blur(img, ks, borderType=cv2.BORDER_REPLICATE)
    return cv2.blur(out, ks, borderType=cv2.BORDER_REPLICATE)


FLY_MB = 0.6  # elementos que voam (faixas 32-36, polaroides 52-58.5): rastro = 0.6 x o deslocamento por quadro


def dir_blur(img, vx, vy, k=FLY_MB):
    """Borrão de movimento linear (triangular) de k x |(vx, vy)| px NA DIREÇÃO do movimento (diagonais
    incluídas: o borrão separável x-depois-y vira um retângulo, não um rastro). Perto de um eixo usa
    tent_blur direto; senão gira a camada para o eixo x (tela com folga), borra e desgira. Feito para
    camadas pré-multiplicadas (cor + alfa juntos, fundo zero); bordas da camada ficam em zero."""
    L = k * math.hypot(vx, vy)
    if L < 3:
        return img
    c, s = vx / math.hypot(vx, vy), vy / math.hypot(vx, vy)
    if abs(s) * L < 1.5:
        return tent_blur(img, L, 1)
    if abs(c) * L < 1.5:
        return tent_blur(img, L, 0)
    h, w = img.shape[:2]
    nw = int(math.ceil(abs(c) * w + abs(s) * h + L + 8))
    nh = int(math.ceil(abs(s) * w + abs(c) * h + 8))
    cx, cy = w / 2, h / 2
    M = np.array([[c, s, nw / 2 - (c * cx + s * cy)], [-s, c, nh / 2 - (-s * cx + c * cy)]], np.float64)
    rot = cv2.warpAffine(img, M, (nw, nh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    rot = tent_blur(rot, L, 1)
    return cv2.warpAffine(rot, M, (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                          borderMode=cv2.BORDER_CONSTANT, borderValue=0)


_RADC = {}


def _radius(cx, cy):
    key = (int(round(cx)), int(round(cy)))
    r = _RADC.get(key)
    if r is None:
        r = np.hypot(_RAMP[:W][None, :] - key[0], _RAMP[:H][:, None] - key[1]).astype(np.float32)
        if len(_RADC) > 4:
            _RADC.clear()
        _RADC[key] = r
    return r


def radial_blur(img, s0, s1, center=None, tent=False):
    """Rastro radial contínuo: média da imagem escalada em torno de `center` por fatores
    log-uniformes de s0 a s1 (um zoom durante a exposição). Meia resolução, por duplicação:
    m warps dão 2^m amostras (espaçamento <= ~0.75 px), então não sobra 'escada' de cópias.
    tent=True: duas metades em série = peso triangular. Onde o rastro tem < ~1 px a imagem
    nítida original é mantida (máscara radial), então o centro de um zoom não amolece."""
    if center is None:
        center = (W / 2, H / 2)
    cx, cy = center
    l0, l1 = math.log(s0), math.log(s1)
    span = abs(l1 - l0)
    rmax = max(math.hypot(cx, cy), math.hypot(W - cx, cy), math.hypot(cx, H - cy), math.hypot(W - cx, H - cy))
    if span * rmax < 1.5:
        return img
    w2, h2 = W // 2, H // 2
    c2x, c2y = cx / 2 - 0.25, cy / 2 - 0.25  # centro em coordenadas da meia resolução

    def warp(src, s):
        M = np.array([[s, 0, c2x - s * c2x], [0, s, c2y - s * c2y]], np.float64)
        return cv2.warpAffine(src, M, (w2, h2), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    acc = cv2.resize(img, (w2, h2), interpolation=cv2.INTER_AREA)
    if abs(l0) > 1e-6:
        acc = warp(acc, s0)
    sgn = 1.0 if l1 >= l0 else -1.0
    for L in ((span / 2, span / 2) if tent else (span,)):
        taps = L * rmax / 2 / 0.75
        m = int(clamp(math.ceil(math.log2(max(taps, 2.0))), 1, 8))
        for k in range(1, m + 1):
            acc = cv2.addWeighted(acc, 0.5, warp(acc, math.exp(sgn * L * 2.0 ** -k)), 0.5, 0)
    up = cv2.resize(acc, (W, H), interpolation=cv2.INTER_LINEAR)
    w = _radius(cx, cy) * (span / 2.0) - 0.5  # rastro de 1..3 px: passa de nítido a borrado
    np.clip(w, 0, 1, out=w)
    up -= img
    up *= w[..., None]
    up += img
    return up


def zoom_blur(img, amt, center=(W / 2, H / 2)):
    """Zoom blur das viradas: rastro radial de 1x a (1+amt)x, liso para qualquer amt."""
    if amt < 0.002:
        return img
    return radial_blur(img, 1.0, 1.0 + amt, center)


MB_K, MB_THR = 0.5, 6.0  # borrão de movimento: fração do deslocamento por quadro; limiar (px/quadro)


def cam_motion_blur(img, M0, M1, k=MB_K, thr=MB_THR):
    """Borrão de movimento pelo deslocamento real da câmera entre M0 (t - 1/2 quadro) e M1
    (t + 1/2 quadro), ambas foto->quadro sem rotação. Translação no centro do quadro ->
    borrão direcional triangular de k x deslocamento; o resto (zoom) -> rastro radial
    triangular de k x o zoom do quadro. Nada é feito abaixo de `thr` px por quadro."""
    F = compose(M1, cv2.invertAffineTransform(M0))
    fx, fy = apply_pt(F, (W / 2, H / 2))
    dx, dy = fx - W / 2, fy - H / 2
    if math.hypot(dx, dy) > thr:
        img = tent_blur(img, k * abs(dx), 1)
        img = tent_blur(img, k * abs(dy), 0)
    r = math.sqrt(abs(F[0, 0] * F[1, 1] - F[0, 1] * F[1, 0]))
    if abs(r - 1) * math.hypot(W / 2, H / 2) > thr:
        img = radial_blur(img, r ** (-k / 2), r ** (k / 2), tent=True)
    return img


def edge_fx(img, t, a, b, fin=None, fout=None):
    """Zoom blur de entrada/saída da cena. Fora de [a, b] (cena avaliada além das bordas,
    p.ex. durante um whip-pan) não faz nada."""
    for spec, entering in ((fin, True), (fout, False)):
        if not spec:
            continue
        kind, d, amt = spec
        assert kind == 'zoom', 'whips agora são transições (chave whip= em SCENES)'
        if entering:
            if t >= a + d or t < a:
                continue
            u = 1 - ease_out(seg(t, a, a + d))
        else:
            if t <= b - d or t > b:
                continue
            u = ease_in(seg(t, b - d, b))
        img = zoom_blur(img, u * amt)
    return img


WHIP_D = 0.17      # meia duração do whip-pan (s): a faixa A|B desliza em [T - D, T + D]
WHIP_BLUR = 0.6    # borrão horizontal = 0.6 x o deslocamento por quadro


def _whip_p(t, T):
    return ease_in_out(seg(t, T - WHIP_D, T + WHIP_D))


def whip_pan(fa, fb, t, T, d):
    """Whip-pan de verdade na fronteira T: a cena que sai (A) e a que entra (B), ambas
    avaliadas no mesmo t, ficam lado a lado numa faixa 2W que desliza com ease_in_out.
    d=+1: câmera vai para a direita (conteúdo anda para a esquerda, B entra pela direita);
    d=-1: o contrário. Sem pixels espelhados; borrão triangular do tamanho da velocidade."""
    p = _whip_p(t, T)
    o = int(round(p * W))
    if o <= 0:
        return fa(t)
    if o >= W:
        return fb(t)
    A, B = fa(t), fb(t)
    out = np.empty((H, W, 3), np.float32)
    if d > 0:
        out[:, :W - o] = A[:, o:]
        out[:, W - o:] = B[:, :o]
    else:
        out[:, o:] = A[:, :W - o]
        out[:, :o] = B[:, W - o:]
    h = 0.5 / FPS
    move = W * (_whip_p(t + h, T) - _whip_p(t - h, T))
    return tent_blur(out, WHIP_BLUR * move, 1)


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

    def __init__(self, kind, text, t_in, t_out, y, size=None, glint=False, grad=True, grad_k=0.5, plate=0.0,
                 tracking=0.32, gold=False):
        self.kind, self.text, self.t_in, self.t_out, self.y = kind, text, t_in, t_out, y
        self.tracking, self.gold = tracking, gold  # caps: espaçamento (x tamanho) e dourado em vez de creme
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
            tr = int(size * self.tracking)
            size = fit_size(self.text, SANS, size, 920, 'SemiBold', tr)
            if self.gold:
                self.spr = TextSprite(self.text, SANS, size, 'SemiBold', tracking=int(size * self.tracking),
                                      gradient=GOLD, glow=((1.0, 0.70, 0.30), size * 0.18, 0.30), shadow=(0, 4, 7, 0.85))
            else:
                self.spr = TextSprite(self.text, SANS, size, 'SemiBold', tracking=int(size * self.tracking),
                                      fill=(0.99, 0.93, 0.80), shadow=(0, 4, 7, 0.8))
            self.size_px = size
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


COUPLET_SCRIM = None


class Couplet:
    """Legenda de verso em duas linhas que atravessa o corte. A linha 1 entra e fica parada no
    mesmo lugar através do corte/whip (legendas são desenhadas depois da cena); a linha 2 entra
    embaixo dela no compasso seguinte e as duas saem juntas. Cada palavra sobe de trás de uma linha
    de corte (máscara macia na altura da descendente), com fade e escalonamento de 0.1 s.
    Leitura sobre qualquer fundo: véu escuro suave na base do quadro (y > ~1150) + halo escuro
    largo em volta das letras. Linhas de base em 1338 e 1438: a cedilha termina em ~1456 (< 1460).
    bounce=[(t, amt), ...]: a linha 2 inteira pulsa (escala em torno do próprio centro)."""
    SIZE, BASE1, BASE2, RISE = 96, 1338, 1438, 0.62

    def __init__(self, l1, l2, t1, t2, t_out, bounce=()):
        self.lines = [(l1, t1, self.BASE1), (l2, t2, self.BASE2)]
        self.t1, self.t_out = t1, t_out
        self.bounce = bounce
        self.built = None

    def build(self):
        if self.built is not None:
            return self.built
        f = font(SERIF_IT, self.SIZE, 'SemiBold Italic')
        space = f.getlength(' ')
        out = []
        for text, t0, base in self.lines:
            words, x = [], 0.0
            for wd in text.split(' '):
                spr = TextSprite(wd, SERIF_IT, self.SIZE, 'SemiBold Italic', fill=CREAM,
                                 shadow=(0, 4, 8, 0.85), glow=((0.0, 0.0, 0.0), self.SIZE * 0.24, 0.62))
                words.append((spr, x))
                x += f.getlength(wd) + space
            out.append((words, x - space, t0, base))
        self.built = out
        return out

    @staticmethod
    def scrim():
        global COUPLET_SCRIM
        if COUPLET_SCRIM is None:
            y = _RAMP[:H]
            g = np.clip((y - 1130) / (1330 - 1130), 0, 1)
            COUPLET_SCRIM = (0.50 * g * g * (3 - 2 * g))[:, None, None].astype(np.float32)
        return COUPLET_SCRIM

    def bump(self, t):
        v = 0.0
        for tb, amt in self.bounce:
            if t >= tb:
                v += amt * math.exp(-(t - tb) / 0.12)
        return v

    def draw(self, frame, t):
        if t < self.t1 - 0.05 or t > self.t_out + 0.05:
            return
        lines = self.build()
        a = smooth(seg(t, self.t1 - 0.1, self.t1 + 0.5)) * (1 - smooth(seg(t, self.t_out - 0.4, self.t_out + 0.05)))
        if a > 0.003:
            frame *= 1 - a * self.scrim()
        out = ease_in(seg(t, self.t_out - 0.38, self.t_out))
        rise = self.RISE * self.SIZE
        for li, (words, total, t0, base) in enumerate(lines):
            x0 = W / 2 - total / 2
            sc = 1 + (self.bump(t) if li == 1 else 0.0)
            ccx, ccy = W / 2, base - 0.36 * self.SIZE        # centro óptico da linha (meio da altura-x)
            clip_y = base + 0.30 * self.SIZE                  # abaixo da cedilha: palavra assentada sai inteira
            for i, (spr, xo) in enumerate(words):
                ti = t0 + i * 0.1
                u = ease_out(seg(t, ti, ti + 0.62))
                op = smooth(seg(t, ti, ti + 0.4)) * (1 - out)
                if op <= 0.003:
                    continue
                dy = (1 - u) * rise - out * 20
                bx, by = x0 + xo, base + dy
                rgba = spr.rgba
                if u < 1:  # esconde o que ainda está abaixo da linha de corte (sobe 'de dentro' da base)
                    ys = by - spr.oy + np.arange(spr.h, dtype=np.float32)
                    m = np.clip((clip_y - ys) / 10.0, 0, 1)
                    rgba = rgba * m[:, None, None]
                if sc != 1:
                    bx, by = ccx + (bx - ccx) * sc, ccy + (by - ccy) * sc
                blit(frame, rgba, affine((bx, by), sc, 0, (spr.ox, spr.oy)), op)


CAPTIONS = [
    Couplet('Mesa cheia,', 'coração cheio.', 8.45, 12.45, 15.7),
    Couplet('Boas conversas,', 'muitas risadas.', 16.45, 20.45, 23.55,
            bounce=[(22.5, 0.04), (22.75, 0.04), (23.0, 0.08)]),   # o 'ha-ha-HA' dos metais
    Caption('script', 'Um brinde', 24.2, 27.75, 314, size=170, glint=True, grad_k=0.8, plate=0.45),  # tinta 231-397
    Caption('caps', 'À AMIZADE', 24.8, 27.75, 455, size=52, grad=False, plate=0.5),
    # 'Momentos assim...' (sobre a ponta de bokeh) sai em 45.15-45.55, antes de as cabeças de IMG_3255 chegarem
    # a y ~370 (~45.5; depois passam IMG_3243 e IMG_3238 até 47.2); as duas linhas ficam juntas de 44.1 a 45.3 e
    # 'ficam pra sempre.' segue sozinha (sobre a mesa de IMG_3243 e a emenda de bokeh) até o mergulho (47.45)
    Caption('serif', 'Momentos assim...', 40.6, 45.55, 300, plate=0.62),
    Caption('serif', 'ficam pra sempre.', 44.1, 47.45, 1408, plate=0.62),   # tinta 1363-1458 (descendentes)
    # agradecimento acima da faixa de interface do Reels (texto importante entre y 230 e 1460). Escreve-se a
    # partir do tempo de 59.0 (termina em 59.95) e o brilho dourado varre o título a partir de 60.0, no prato +
    # tímpano; size 142 (não 150): com o crescimento de 3.5% a ponta do '!' fica em x ~947, fora da coluna de
    # ícones do Reels (x >= 960)
    Caption('script', 'Obrigado a todos!', 59.0, 63.75, 1320, size=142, glint=True, grad_k=0.7, plate=0.55),
    Caption('caps', 'PELA NOITE INCRÍVEL', 59.8, 63.75, 1440, size=42, grad=False, plate=0.45),
    # cartão final: um bloco só no alto, sobre o tijolo escurecido (sc_final); rostos limpos no meio, base vazia.
    # Sai de baixo para cima (fade de 0.4 s escalonado: 71.95-72.65) enquanto o grupo desfoca (71.5-73.0); só
    # depois (LOOP_X = 72.55-73.9) o bloco da abertura entra sozinho: os dois blocos nunca aparecem juntos
    Caption('script', 'Até a próxima!', 68.35, 72.65, 333, size=175, glint=True, grad=False),
    Caption('caps', 'ARTEC GALVANOTÉCNICA', 68.95, 72.55, 482, size=48, grad=False, tracking=0.24),
    Caption('caps', 'CONFRATERNIZAÇÃO 2026', 69.3, 72.45, 550, size=40, grad=False, tracking=0.28),
    Caption('caps', 'BOAS FESTAS · FELIZ 2027', 69.65, 72.35, 622, size=40, grad=False, tracking=0.22, gold=True),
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


def ring_env(dt, tau=0.16, pre=0.022):
    """Envelope de 'sino' de um brilho: dt = tempo desde o ataque (s). Antes do ataque sobe numa gaussiana
    curta (o quadro anterior a uma nota entre quadros já acende), depois decai exponencialmente."""
    if dt >= 0:
        return math.exp(-dt / tau)
    return math.exp(-(dt / pre) ** 2)


def add_sprite(frame, spr, x, y, col):
    """Soma (luz) o sprite 2D `spr` centrado em (x, y), cor/ganho `col` (3,)."""
    s = spr.shape[0]
    x0, y0 = int(round(x - s / 2)), int(round(y - s / 2))
    xa, ya, xb, yb = max(x0, 0), max(y0, 0), min(x0 + s, W), min(y0 + s, H)
    if xb <= xa or yb <= ya:
        return
    frame[ya:yb, xa:xb] += spr[ya - y0:yb - y0, xa - x0:xb - x0, None] * col


_STARS = {}


def star_sprite(R):
    R = max(3, int(round(R)))
    if R not in _STARS:
        _STARS[R] = _star(R)
    return _STARS[R]


def halo_sprite(R):
    R = max(3, int(round(R)))
    key = ('halo', R)
    if key not in _STARS:
        s = 2 * R + 1
        y, x = np.mgrid[0:s, 0:s].astype(np.float32) - R
        _STARS[key] = np.exp(-(x * x + y * y) / (2 * (0.38 * R) ** 2))
    return _STARS[key]


SPARK_COL = np.array([1.0, 0.92, 0.75], np.float32)


class Sparkles:
    """Estrelinhas que cintilam numa caixa, presas à grade de colcheias (grid = 0.25 s, tempo absoluto da
    música): a estrela i acende em t = j_i * grid (mod per_i), per_i de 1 ou 2 s, com o envelope de sino
    (ataque de ~1 quadro, decaimento tau): os picos batem junto com os guizos, em vez de ondular soltos.
    As fases j são distribuídas pelos 8 pontos da grade (nunca todas juntas num tempo)."""

    def __init__(self, box, t0, t1, n=14, seed=3, size=(12, 34), grid=0.25, tau=0.16, gain=0.9):
        rng = np.random.default_rng(seed)
        self.t0, self.t1, self.tau, self.gain = t0, t1, tau, gain
        self.x = rng.uniform(box[0], box[2], n)
        self.y = rng.uniform(box[1], box[3], n)
        self.per = rng.choice([1.0, 2.0], n)
        self.ph = rng.permutation(np.arange(n) % 8) * grid
        self.R = rng.integers(size[0], size[1], n)

    def draw(self, frame, t):
        if t < self.t0 or t > self.t1:
            return
        env = smooth(seg(t, self.t0, self.t0 + 0.5)) * (1 - smooth(seg(t, self.t1 - 0.6, self.t1)))
        for i in range(len(self.x)):
            dt = (t - self.ph[i]) % self.per[i]
            k = max(ring_env(dt, self.tau), ring_env(dt - self.per[i], self.tau)) * env
            if k < 0.02:
                continue
            spr = star_sprite(self.R[i] * (0.8 + 0.2 * k))
            add_sprite(frame, spr, self.x[i], self.y[i], SPARK_COL * (k * self.gain))


class HitSparkles:
    """Estrelas douradas disparadas por notas da trilha: no ataque hits[i] acendem as estrelas spots[i]
    (lista de (x, y, R)), com o envelope de sino (tau) e encolhendo 25% enquanto apagam. draw(..., xform)
    leva (x, y) a coordenadas do quadro (p.ex. presas ao título que se move) e escala o tamanho."""

    def __init__(self, hits, spots, tau=0.30, gain=0.95, col=(1.0, 0.90, 0.66), halo=0.0):
        assert len(hits) == len(spots)
        self.hits, self.spots, self.tau, self.gain, self.halo = list(hits), list(spots), tau, gain, halo
        self.col = np.array(col, np.float32)
        self.hcol = np.array([1.0, 0.72, 0.36], np.float32)   # halo quente em volta da estrela

    def draw(self, frame, t, xform=None, scale=1.0):
        for h, spots in zip(self.hits, self.spots):
            dt = t - h
            if dt < -0.06 or dt > 6 * self.tau:
                continue
            k = ring_env(dt, self.tau)
            if k < 0.02:
                continue
            for x, y, R in spots:
                if xform is not None:
                    x, y = xform(x, y)
                if self.halo > 0:
                    add_sprite(frame, halo_sprite(R * scale), x, y, self.hcol * (k * self.halo))
                add_sprite(frame, star_sprite(R * scale * (0.75 + 0.25 * k)), x, y, self.col * (k * self.gain))


def _glitter(R, soft):
    """Floco de purpurina: disco de borda macia (soft = desfoque relativo ao raio; perto = bokeh)."""
    s = 2 * int(math.ceil(R * (1 + 2 * soft))) + 3
    y, x = np.mgrid[0:s, 0:s].astype(np.float32) - (s - 1) / 2
    r = np.sqrt(x * x + y * y)
    a = np.clip(R + 0.5 - r, 0, 1)
    if soft > 0:
        a = cv2.GaussianBlur(a, (0, 0), max(0.5, R * soft))
    return a / max(a.max(), 1e-6)


class GoldSnow:
    """Purpurina dourada caindo, em 3 camadas de profundidade com paralaxe: longe = pontinhos nítidos e
    lentos, meio = flocos maiores, perto = poucos discos grandes, desfocados, mais rápidos e bem
    transparentes. Deriva lateral e balanço suaves; cintilação lenta e, nos flocos de longe e do meio,
    o 'pegar a luz' da purpurina (pico curto de brilho quando o floco gira de frente). Só nos trechos
    calmos (SNOW_LEVEL); snow_weight() tira a densidade de cima dos rostos."""
    # (fração, raio px, alfa, desfoque, queda px/s, balanço px)
    LAYERS = ((0.56, (1.3, 2.3), 0.80, 0.0, (28, 42), (5, 11)),
              (0.32, (2.8, 4.2), 0.55, 0.25, (52, 74), (10, 20)),
              (0.12, (9.0, 14.0), 0.13, 0.45, (105, 140), (18, 32)))

    def __init__(self, n=150, seed=17):
        rng = np.random.default_rng(seed)
        self.n = n
        lay = rng.choice(3, n, p=[L[0] for L in self.LAYERS])
        self.layer = lay
        self.R = np.array([rng.uniform(*self.LAYERS[k][1]) for k in lay])
        self.R = np.round(self.R * 2) / 2                                    # sprites em passos de 0.5 px
        self.alpha = np.array([self.LAYERS[k][2] for k in lay]) * rng.uniform(0.65, 1.0, n)
        self.vy = np.array([rng.uniform(*self.LAYERS[k][4]) for k in lay])
        self.sway = np.array([rng.uniform(*self.LAYERS[k][5]) for k in lay])
        self.sf = rng.uniform(0.12, 0.35, n) * 2 * math.pi                  # balanço lento (rad/s)
        self.drift = rng.uniform(-9, 9, n)
        self.x0 = rng.uniform(0, W, n)
        self.y0 = rng.uniform(0, H, n)
        self.ph = rng.uniform(0, 2 * math.pi, n)
        self.tw = rng.uniform(0.6, 1.4, n) * 2 * math.pi                    # cintilação (rad/s)
        self.spin = rng.uniform(0.25, 0.6, n) * 2 * math.pi                 # giro do floco (rad/s)
        self.sph = rng.uniform(0, 2 * math.pi, n)
        gold, champ = np.array([1.0, 0.80, 0.46], np.float32), np.array([1.0, 0.93, 0.78], np.float32)
        m = rng.uniform(0, 1, n)[:, None].astype(np.float32)
        self.col = gold * (1 - m) + champ * m
        self.spr = {}
        for R, k in set(zip(self.R.tolist(), lay.tolist())):
            self.spr[(R, k)] = _glitter(R, self.LAYERS[k][3])

    def positions(self, t):
        pad = 40
        y = (self.y0 + self.vy * t) % (H + 2 * pad) - pad
        x = (self.x0 + self.drift * t + self.sway * np.sin(self.ph + self.sf * t)) % (W + 2 * pad) - pad
        return x, y

    def draw(self, frame, t, level, layers=(0, 1, 2), weight=None):
        if level <= 0.01:
            return
        x, y = self.positions(t)
        k = self.alpha * level * (0.78 + 0.22 * np.sin(self.ph * 3 + self.tw * t))
        glint = np.maximum(np.cos(self.sph + self.spin * t), 0) ** 30 * (self.layer < 2) * 1.6
        k = k * (1 + glint)
        if weight is not None:
            k = k * weight(x, y)
        for i in range(self.n):
            if self.layer[i] not in layers or k[i] < 0.01:
                continue
            add_sprite(frame, self.spr[(self.R[i], self.layer[i])], x[i], y[i], self.col[i] * k[i])


class Confetti:
    # paleta de festa elegante (combina com o dourado/creme dos títulos): ouro, champanhe, marfim, rubi,
    # verde-pinheiro, ouro rosé. Peso de sorteio e brilho metálico por cor (o ouro aparece mais e reluz mais).
    PAL = np.array([[1.00, 0.76, 0.28],    # ouro
                    [0.96, 0.86, 0.62],    # champanhe
                    [0.97, 0.94, 0.86],    # marfim
                    [0.70, 0.07, 0.14],    # rubi
                    [0.07, 0.34, 0.20],    # verde-pinheiro
                    [0.93, 0.64, 0.52]],   # ouro rosé
                   np.float32)
    PAL_P = np.array([0.30, 0.18, 0.12, 0.16, 0.10, 0.14])
    METAL = np.array([1.0, 0.85, 0.35, 0.45, 0.35, 0.9], np.float32)

    def __init__(self, t0, n, mode, seed, center=(540, 960), inside=0.0):
        rng = np.random.default_rng(seed)
        self.t0, self.n, self.mode = t0, n, mode
        self.fin = np.zeros(n)  # fade-in (s) por peça; 0 = entra opaca (canhões, explosão, chuva de fora)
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
        else:  # rain: começa logo acima do quadro, com atraso curto
            self.x0 = rng.uniform(-40, W + 40, n)
            self.y0 = rng.uniform(-260, -20, n)
            self.vx = rng.uniform(-80, 80, n)
            self.vy = rng.uniform(150, 450, n)
            self.delay = rng.uniform(0, 0.25, n)
            # inside: fração que já nasce DENTRO do alto do quadro (y < 15% de H) com fade-in rápido de 0.08 s e
            # atraso -0.06..0.05 (nunca desenhada antes de t0): peças visíveis desde o 1o quadro do tempo forte
            k = int(round(inside * n))
            if k:
                self.y0[:k] = rng.uniform(-10, 0.15 * H, k)
                self.vy[:k] = rng.uniform(220, 520, k)
                self.delay[:k] = rng.uniform(-0.06, 0.05, k)
                self.fin[:k] = 0.08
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
        ci = rng.choice(len(self.PAL), n, p=self.PAL_P)
        self.col = self.PAL[ci]
        self.metal = self.METAL[ci]
        self.life = 5.5

    def draw(self, frame, t):
        tau = t - self.t0 - self.delay
        if t < self.t0 or (tau < 0).all() or (tau > self.life).all():
            return
        k = self.k
        e = np.exp(-k * np.clip(tau, 0, None))
        tt = np.clip(tau, 0, None)
        x = self.x0 + self.vx / k * (1 - e) + self.wob * np.sin(self.wobf * tt * 2 * math.pi + self.fl0) * (1 - np.exp(-tt * 2))
        y = self.y0 + (self.vy - self.g / k) / k * (1 - e) + self.g / k * tt
        rot = self.rot0 + self.om * tt
        flip = np.cos(self.fl0 + self.flw * tt)
        fade = np.clip((self.life - tau) / 0.8, 0, 1) * np.clip(tau / np.maximum(self.fin, 1e-6), 0, 1)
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
            af = abs(flip[i])
            col = self.col[i] * (0.55 + 0.45 * af)
            if af > 0.86:  # de frente para a câmera: reflexo metálico (puxa para o branco quente)
                g = self.metal[i] * ((af - 0.86) / 0.14) ** 2
                col = col + (np.array([1.0, 0.97, 0.88], np.float32) - col) * (0.75 * g)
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


def light_leak(frame, t, t0, dur, seed=0, peak=0.6):
    """Vazamento de luz em screen; envelope sin^1.4 com pico `peak` no meio (t0 + dur/2)."""
    u = (t - t0) / dur
    if u <= 0 or u >= 1:
        return
    k = math.sin(math.pi * u) ** 1.4 * peak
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


def moving_shot(state, t, **kw):
    """shot() com borrão de movimento pelo deslocamento real da câmera em um quadro.
    state(t) -> (chave, foto, cx, cy, z, rot); a chave identifica o plano: o borrão nunca mistura
    dois planos (num corte usa só o lado do plano atual, com o dobro do peso). kw vai para shot()."""
    st = state(t)
    p = photo(st[1])
    img = shot(p, *st[2:], **kw)
    h = 0.5 / FPS
    s0, s1 = state(t - h), state(t + h)
    k = MB_K
    if s0[:2] != st[:2]:   # primeiro quadro do plano: diferença só para a frente (x2)
        s0, k = st, 2 * MB_K
    if s1[:2] != st[:2]:   # último quadro antes de um corte: só para trás
        s1, k = st, 2 * MB_K
    if s0 is not s1:
        ck = (kw.get('dx', 0.0), kw.get('dy', 0.0), kw.get('clampit', True))
        img = cam_motion_blur(img, cam(p, *s0[2:], *ck), cam(p, *s1[2:], *ck), k)
    return img


def pan_ease(u):
    """Curva dos Ken Burns: quase linear (65% linear + 35% smoothstep). Pico de velocidade
    1.18x a média (o cúbico dava 3x: parado nas pontas e 'tranco' no meio); a câmera ainda
    está andando no fim da cena, o que casa com os whips."""
    u = clamp(u)
    return 0.65 * u + 0.35 * u * u * (3 - 2 * u)


def toast_ease(u):
    """Metade linear, metade ease_out: sai rápido e assenta no fim, ainda andando (casa com o whip)."""
    return 0.5 * clamp(u) + 0.5 * ease_out(u)


def pan_scene(name, a, b, c0, c1, ease=pan_ease, fin=None, fout=None, swap=None,
              punches=(), rush=None, pulse_on=False, cut=None):
    """Ken Burns de c0 a c1 (cx, cy, z) em [a, b]. swap=(t, foto): troca a foto (mesmo enquadramento).
    cut=(t, foto, c0b, c1b, ease_b): corte seco em t para outra foto e outro movimento; o primeiro
    movimento vai de c0 a c1 em [a, t] e o segundo de c0b a c1b em [t, b]."""
    def state(t):  # (foto, cx, cy, z) no instante t; u preso em [0, 1] fora de [a, b]
        if cut and t >= cut[0]:
            u = cut[4](seg(t, cut[0], b))
            p0, p1 = cut[2], cut[3]
        else:
            u = ease(seg(t, a, cut[0] if cut else b))
            p0, p1 = c0, c1
        cx, cy, z = lerp(p0[0], p1[0], u), lerp(p0[1], p1[1], u), lerp(p0[2], p1[2], u)
        if pulse_on:
            z *= 1 + 0.022 * pulse(t)
        for tp, amt in punches:
            if t >= tp:
                z *= 1 + amt * math.exp(-(t - tp) / 0.13)
        if rush:
            z *= 1 + rush[1] * ease_in(seg(t, rush[0], b))
        nm = swap[1] if (swap and t >= swap[0]) else name
        if cut and t >= cut[0]:
            nm = cut[1]
        return nm, cx, cy, z

    def cam_state(t):  # chave = (foto, trecho): o borrão de movimento nunca atravessa o corte
        nm, cx, cy, z = state(t)
        return (nm, bool(cut and t >= cut[0])), nm, cx, cy, z, 0.0

    def fn(t):
        return edge_fx(moving_shot(cam_state, t), t, a, b, fin, fout)
    fn.state = state
    return fn


def clip_glide(take, src0, p0, p1, x1):
    """Remapeamento de tempo com velocidade constante NA TELA: (xs, cs, rs) = s desde o início do plano, s do
    clipe e taxa (s do clipe por s de vídeo), para np.interp. O conteúdo anda p0 px por quadro de saída no
    início e p1 em x1 (rampa linear; px na escala 1080 do clipe, sem o zoom da câmera), qualquer que seja a
    velocidade do próprio celular (CLIP_FLOW[take]): cs(x) é o instante em que o conteúdo percorreu exatamente
    a distância planejada (inverte a distância acumulada da tabela; determinístico). Depois de x1 a taxa fica
    congelada (no whip-pan quem manda é o borrão do chicote)."""
    t0, st, vals = CLIP_FLOW[take]
    tg = t0 + st * np.arange(len(vals))
    cg = np.arange(tg[0], tg[-1] + 1e-9, 0.001)
    S = np.interp(cg, tg, vals)
    P = np.concatenate([[0.0], np.cumsum((S[1:] + S[:-1]) * (0.5 * np.diff(cg)))])
    P -= np.interp(src0, cg, P)
    xs = np.linspace(0.0, x1, int(round(x1 * 600)) + 1)
    Q = FPS * (p0 * xs + (p1 - p0) * xs * xs / (2 * x1))
    assert src0 >= cg[0] and Q[-1] < P[-1], 'CLIP_FLOW não cobre o trecho'
    cs = np.interp(Q, P, cg)
    rs = FPS * (p0 + (p1 - p0) * xs / x1) / np.interp(cs, cg, S)
    return xs, cs, rs


def clip_scene(take, a, b, src0, speed, c0, c1, ease=pan_ease, punch=0.0, fin=None, fout=None):
    """Plano de vídeo em [a, b]: o trecho `take` do clipe a partir de src0 (s do clipe) na velocidade `speed`
    (número, ou (v0, v1) = rampa linear de velocidade ao longo do plano; fora de [a, b] segue na velocidade da
    ponta, então a cena pode ser avaliada além das bordas num whip-pan; ou dict(glide=(p0, p1)) = velocidade
    constante na tela de p0 a p1 px/quadro até o início do whip de saída, em b - WHIP_D, ver clip_glide;
    depois disso, taxa congelada). Por cima, a câmera de pan_scene:
    (cx, cy, z) de c0 a c1 com `ease` (z >= 1: o quadro 9:16 do clipe sempre cobre a tela), e um soco de zoom
    no corte (punch: z x (1 + punch), decai em 0.13 s). Borrão de movimento: o do conteúdo vem da mistura dos
    quadros do clipe (CLIP_SHUTTER); o da câmera (soco, push) vem de cam_motion_blur, como em moving_shot,
    nunca atravessando o corte de entrada."""
    D = b - a
    if isinstance(speed, dict):
        xs, cs, rs = clip_glide(take, src0, *speed['glide'], D - WHIP_D)

        def src_t(t):
            x = t - a
            if x <= 0:
                return src0 + rs[0] * x
            if x >= xs[-1]:
                return float(cs[-1] + rs[-1] * (x - xs[-1]))
            return float(np.interp(x, xs, cs))

        def rate_t(t):
            return float(np.interp(t - a, xs, rs))
    else:
        v0, v1 = speed if isinstance(speed, tuple) else (speed, speed)

        def src_t(t):
            x = t - a
            if x < 0:
                return src0 + v0 * x
            if x > D:
                return src0 + (v0 + v1) * D / 2 + v1 * (x - D)
            return src0 + v0 * x + (v1 - v0) * x * x / (2 * D)

        def rate_t(t):
            return lerp(v0, v1, clamp((t - a) / D))

    def state(t):
        u = ease(seg(t, a, b))
        cx, cy, z = (lerp(c0[k], c1[k], u) for k in range(3))
        if punch and t >= a:
            z *= 1 + punch * math.exp(-(t - a) / 0.13)
        return cx, cy, z

    def fn(t):
        p = ClipFrame(take, clip_frame(take, src_t(t), CLIP_SHUTTER * rate_t(t) / FPS))
        img = p.warp_into(cam(p, *state(t)), 0, 0, W, H)
        h = 0.5 / FPS
        t0, k = t - h, MB_K
        if t0 < a <= t:  # primeiro quadro do plano: só para a frente (x2)
            t0, k = t, 2 * MB_K
        img = cam_motion_blur(img, cam(p, *state(t0)), cam(p, *state(t + h)), k)
        return edge_fx(img, t, a, b, fin, fout)
    fn.src_t = src_t
    fn.state = None  # whip_dir não lê clipes: o sentido do whip que sai daqui é explícito em SCENES
    return fn


INTRO_TY = (840.0, 318.0)    # centro do título: no quadro 0 (miniatura) e no fim da subida (tinta em y >= 234)
INTRO_SC = (1.0, 0.80)       # escala do bloco: 0.80 deixa o 'ARTEC GALVANOTÉCNICA' (48 px) com 38.4 px
INTRO_DY = (150.0, 250.0)    # empresa e ano abaixo do centro do título (x escala)
INTRO_SUB_Y = 1440           # 'UMA NOITE ENTRE AMIGOS' (tinta 1425-1455, acima da faixa de UI de baixo)


def glint_at(f):
    """Parâmetro de draw_text(glint=) que põe o centro da faixa de brilho na fração f da largura da tinta,
    na meia altura (a faixa é inclinada: x - 0.35 y = lerp(-0.4, 1.3, g))."""
    return (f - 0.175 + 0.4) / 1.7


def intro_lockup(t):
    """(ty, escala) do bloco do título: parado e inteiro desde o quadro 0; sobe no compasso 3 (4.0-5.5) junto
    com o foco no letreiro; respiração lenta de 1.5% até a subida."""
    mv = ease_in_out(seg(t, 4.0, 5.5))
    ty = lerp(INTRO_TY[0], INTRO_TY[1], mv)
    sc = lerp(INTRO_SC[0], INTRO_SC[1], mv) * (1 + 0.015 * smooth(seg(t, 0.0, 4.0)))
    return ty, sc, mv


def sc_intro(t):
    """Abertura (0-8). O quadro 0 já é o pôster (é a miniatura no WhatsApp/galeria): o bloco inteiro
    'Confraternização / ARTEC GALVANOTÉCNICA / 2026' em opacidade total sobre o letreiro desfocado.
    Na música: brilho dourado varrendo o título no primeiro 'jin-gle bells' (0-1 s), brilho no '2026' no
    terceiro 'bells' (3.0), uma estrela em cada nota do gancho da celesta/glock (GLOCK_HOOK, lida do MIDI),
    foco no letreiro e subida do título no compasso 3 (4.0-5.5), 'UMA NOITE ENTRE AMIGOS' na subida do
    riser (6.0-6.6) e o mergulho com zoom blur no rufo (7.3-8.0)."""
    p = photo('IMG_3259')
    # z 0.80 -> 0.86 e cy 0.47 -> 0.355: no fim da subida o letreiro inteiro (malas em y ~565 até a luz do
    # balcão em ~1375) cabe entre o bloco do título (tinta até y 540) e o subtítulo (1425-1455)
    z = 0.80 + 0.06 * ease_in_out(seg(t, 0, 7.6)) + 0.14 * ease_in(seg(t, 7.3, 8.0))
    ty, sc, mv = intro_lockup(t)
    img = shot(p, 0.48, lerp(0.47, 0.355, mv), z, dark=0.6, shadow=False, feather=260, clampit=False)
    foc = 1 - smooth(seg(t, 4.0, 5.5))
    if foc > 0.01:
        img = blur_fast(img, 30 * foc)
    img *= lerp(0.62, 1.0, smooth(seg(t, 4.0, 5.6)))
    img *= 1 - 0.9 * INTRO_TOP * mv
    img *= 1 - 0.6 * BOTG * smooth(seg(t, 5.5, 6.5))
    # camadas de trás: atrás do título. Fora da linha 'ARTEC GALVANOTÉCNICA' (zona macia em volta da tinta):
    # um pontinho nítido no vão entre duas letras lê como pontuação no nome da empresa (o quadro 0 é o pôster)
    cyc = ty + INTRO_DY[0] * sc
    GOLD_SNOW.draw(img, t, snow_level(t), layers=(0, 1),
                   weight=lambda x, y: np.where(np.abs(x - W / 2) < 470 * sc,
                                                np.clip((np.abs(y - cyc) - 26 * sc) / (16 * sc), 0, 1), 1.0))
    INTRO_SPARK.draw(img, t)
    T = intro_text()
    g1 = glint_at(lerp(-0.05, 1.05, seg(t, 0.0, 1.0))) if t < 1.05 else None
    draw_text(img, T['title'], W / 2, ty, sc, 0, 1.0, glint=g1)
    draw_text(img, T['company'], W / 2, ty + INTRO_DY[0] * sc, sc, 0, 1.0)
    g2 = glint_at(lerp(-0.05, 1.05, seg(t, 3.0, 3.6))) if 3.0 <= t < 3.65 else None
    draw_text(img, T['year'], W / 2, ty + INTRO_DY[1] * sc, sc, 0, 1.0, glint=g2)
    intro_pings().draw(img, t, lambda x, y: (W / 2 + x * sc, ty + y * sc), sc)
    sb = ease_out(seg(t, 6.0, 6.6))
    draw_text(img, T['sub'], W / 2, INTRO_SUB_Y + (1 - sb) * 20, 1.0, 0, sb)
    return zoom_blur(img, 0.16 * ease_in(seg(t, 7.55, 8.0)))


_INTRO = {}


def intro_text():
    if not _INTRO:
        size = fit_size('Confraternização', SCRIPT, 190, 960)
        _INTRO['title'] = TextSprite('Confraternização', SCRIPT, size, gradient=GOLD,
                                     glow=((1.0, 0.70, 0.30), size * 0.10, 0.6), shadow=(0, 7, 12, 0.75))
        _INTRO['company'] = TextSprite('ARTEC GALVANOTÉCNICA', SANS, 48, 'SemiBold', tracking=13,
                                       fill=(0.99, 0.93, 0.80), glow=((1.0, 0.7, 0.3), 8, 0.25), shadow=(0, 4, 8, 0.85))
        _INTRO['year'] = TextSprite('2026', 'PlayfairDisplay-VF.ttf', 74, 'SemiBold', tracking=30,
                                    gradient=GOLD, glow=((1.0, 0.7, 0.3), 9, 0.35), shadow=(0, 4, 8, 0.7), rules=120)
        _INTRO['sub'] = TextSprite('UMA NOITE ENTRE AMIGOS', SANS, 40, 'Medium', tracking=13,
                                   fill=(0.99, 0.94, 0.84), shadow=(0, 3, 6, 0.85))
    return _INTRO


def ink_top(spr, f, dy):
    """Ponto (em coords do bloco: relativo ao centro do título, escala 1) na borda de cima do traço do sprite
    na fração f da largura da tinta: onde a luz 'pega' na letra. dy = deslocamento do sprite no bloco."""
    m = spr.mask
    xc = int(round(spr.ink[0] + f * spr.ink_w))
    for d in range(0, 80, 2):
        for xx in (xc + d, xc - d):
            col = m[:, max(xx - 2, 0):xx + 3].max(1)
            ys = np.nonzero(col > 0.6)[0]
            if len(ys):  # centro da estrela na própria borda: metade do brilho cai no fundo escuro
                return xx - spr.cx, ys[0] - 1 - spr.cy + dy
    return xc - spr.cx, spr.ink[1] - spr.cy + dy


def intro_pings():
    """Uma estrela (mais um satélite pequeno nas notas fortes) em cada nota do gancho da introdução.
    Frase 1 (0, 0.5, 1): esquerda, meio e fim do título, junto com o brilho que varre; frase 2 (2, 2.5, 3):
    as pontas de 'ARTEC GALVANOTÉCNICA' e o '2026' (com o brilho dele); 'jin-gle all the way' (4-6):
    título e filetes do ano, já subindo; a última (6.0) no til de 'ã', com o subtítulo."""
    if 'pings' in _INTRO:
        return _INTRO['pings']
    T = intro_text()
    ti, co, ye = T['title'], T['company'], T['year']
    yr = (ye.ink[1] + ye.ink[3]) / 2 - ye.cy + INTRO_DY[1]

    def rule_end(side):
        return ((ye.ink[0] if side < 0 else ye.ink[2]) - ye.cx, yr)

    plan = [  # (ponto, raio, satélite)
        (ink_top(ti, 0.04, 0), 46, True), (ink_top(ti, 0.50, 0), 40, False), (ink_top(ti, 0.95, 0), 46, True),
        (ink_top(co, 0.03, INTRO_DY[0]), 32, False), (ink_top(co, 0.97, INTRO_DY[0]), 32, False),
        (ink_top(ye, 0.50, INTRO_DY[1]), 44, True),
        (ink_top(ti, 0.28, 0), 40, False), (ink_top(ti, 0.72, 0), 40, False),
        (rule_end(-1), 30, False), (rule_end(1), 30, False), (ink_top(ti, 0.93, 0), 50, True)]
    hits = list(GLOCK_HOOK)
    spots = []
    for i in range(len(hits)):
        (x, y), R, sat = plan[i % len(plan)]   # o plano tem uma entrada por nota do gancho atual (11)
        sp = [(x, y, R)]
        if sat:
            sp.append((x + 1.5 * R, y + 1.1 * R, 0.42 * R))
        spots.append(sp)
    _INTRO['pings'] = HitSparkles(hits, spots, tau=0.30, gain=1.0, halo=0.22)
    return _INTRO['pings']


INTRO_SPARK = Sparkles((140, 680, 940, 1180), 0.3, 7.4, n=12, seed=5, gain=0.7)

# 32-36: três faixas, três assuntos (o lugar / a mesa inteira / um momento de família), nenhum enquadramento
# de 8-32 repetido. Por faixa: foto; (u, v) centro e wf largura do recorte (fração da foto); lado de entrada;
# (du, dv) deriva ao longo de 32-36; push = empurrão lento; kick = zoom no tempo (34.0/34.5/35.0); anchor =
# ponto fixo do zoom (fração da faixa: (0, 1) = canto de baixo à esquerda). Janelas conferidas contra caixas
# de rosto (tools/stripcheck6.py do WP6) em todo quadro com a faixa inteira na tela, deriva/empurrão/pulso
# incluídos: nenhum rosto cortado pelas bordas da faixa.
STRIPS = [
    # o letreiro 'Restaurante da Fazenda' (IMG_3259): letras inteiras em qualquer zoom; v 0.437 põe o alto de
    # 'Restaurante' em y >= ~226 (abaixo da faixa de interface do topo) e 'PIZZARIA' acima da borda da faixa
    dict(nm='IMG_3259', u=0.48, v=0.437, wf=0.86, side=-1, du=0.02, dv=0.0, push=0.05, kick=0.06, anchor=(0.5, 0.5)),
    # a mesa toda de frente (IMG_3243, a do garçom chegando com a bandeja): x 0.035-0.931, bordas nos vãos
    # (moça de fundo cortada pela borda da foto em x < 0.03 fica fora; orelha do senhor de xadrez em 0.925 e o
    # dispenser do banheiro em 0.9375): sem zoom, só deriva vertical e o pulso de brilho
    dict(nm='IMG_3243', u=0.483, v=0.3765, wf=0.896, side=1, du=0.0, dv=-0.010, push=0.0, kick=0.0,
         anchor=(0.5, 0.5)),
    # a moça rindo, o rapaz de boné e o menino com o Minion (IMG_3249, x 0.01-0.355): zoom ancorado no canto
    # de baixo à esquerda: a borda de baixo fica entre o queixo do menino (0.475) e a testa do senhor do
    # brinde (0.53), a esquerda antes da moça (0.03)
    dict(nm='IMG_3249', u=0.1825, v=0.378, wf=0.345, side=-1, du=0.0, dv=0.0, push=0.05, kick=0.06,
         anchor=(0.0, 1.0)),
]
STRIP_T = (32.0, 32.25, 32.5)  # entradas na grade da música: prato (32.0), stab do piano (32.25), caixa+palmas (32.5)
STRIP_Y0, STRIP_H, STRIP_GAP = 20, 600, 40


def scene_starting(a):
    return next(s for s in SCENES if s['a'] == a)


_SBG = {}


def strips_bg(t):
    """Fundo das faixas: em 32.0 o último quadro de 28-32 desfoca e escurece de leve (0.5 s) e só vira o
    fundo quente em 32.35-32.8, quando a faixa de baixo (entra em 32.5) já vem cobrindo o pé do quadro: nunca
    há um terço de quadro marrom vazio; a partir de 35.45 o fundo vira o primeiro plano da montagem (estado de
    36.0) DESFOCADO e mais escuro, que as faixas revelam ao sair: em 36.0 (prato + tímpano) a montagem entra
    nítida com o soco, um corte de foco no tempo, como os outros cortes."""
    if 'b1' not in _SBG:
        nm, cx, cy, z = scene_starting(28)['fn'].state(32.0)
        sharp = shot(photo(nm), cx, cy, z)
        _SBG['b1'] = blur_fast(sharp, 9) * 0.8
        _SBG['b2'] = blur_fast(sharp, 24) * 0.62
        _, nm, cx, cy, z, rot = montage_state(36.0)
        _SBG['mont'] = blur_fast(shot(photo(nm), cx, cy, z, rot), 22) * 0.72
    w = smooth(seg(t, 32.35, 32.8))
    if w >= 1:
        frame = warm_bg()
    else:
        b = smooth(seg(t, 32.0, 32.5))
        frame = _SBG['b1'] * ((1 - b) * (1 - w)) + _SBG['b2'] * (b * (1 - w))
        if w > 0:
            frame += warm_bg() * w
    m = smooth(seg(t, 35.45, 35.8))
    if m > 0:
        frame *= 1 - m
        frame += _SBG['mont'] * m
    return frame


def strip_xoff(i, t):
    """Deslocamento horizontal da faixa i: entra pelo lado d com ease_out_back e sai pelo lado oposto
    (atravessa o quadro no mesmo sentido)."""
    d = STRIPS[i]['side']
    ti = STRIP_T[i]
    ui = ease_out_back(seg(t, ti, ti + 0.4), 1.15)
    te = 35.48 + 0.1 * i  # a última sai inteira em 35.98, antes do corte de 36.0
    uo = ease_in(seg(t, te, te + 0.3))
    return (1 - ui) * d * 1150 - uo * d * 1150


def strip_M(i, t, xoff):
    """Foto -> quadro da faixa i em t (deriva, empurrão, pulso no tempo em torno de anchor)."""
    S = STRIPS[i]
    p = photo(S['nm'])
    y0 = STRIP_Y0 + i * (STRIP_H + STRIP_GAP)
    uu = seg(t, 32, 36)
    tp = 34.0 + 0.5 * i  # pulso no tempo: faixa 0 em 34.0, 1 em 34.5, 2 em 35.0
    kick = math.exp(-(t - tp) / 0.13) if t >= tp else 0.0
    s1 = W / (S['wf'] * p.w)
    z = (1 + S['push'] * uu) * (1 + S['kick'] * kick)
    uc = (S['u'] + S['du'] * (uu - 0.5)) * p.w
    vc = (S['v'] + S['dv'] * (uu - 0.5)) * p.h
    ax, ay = W * S['anchor'][0] + xoff, y0 + STRIP_H * S['anchor'][1]
    pa = (uc + (ax - (W / 2 + xoff)) / s1, vc + (ay - (y0 + STRIP_H / 2)) / s1)
    return affine((ax, ay), s1 * z, 0, pa), kick


def sc_strips(t):
    frame = strips_bg(t)
    h = 0.5 / FPS
    line = np.array([1.0, 0.86, 0.6], np.float32)
    for i, S in enumerate(STRIPS):
        if t < STRIP_T[i]:
            continue
        p = photo(S['nm'])
        xoff = strip_xoff(i, t)
        y0, hh = STRIP_Y0 + i * (STRIP_H + STRIP_GAP), STRIP_H
        x0, x1 = int(round(max(xoff, 0))), int(round(min(xoff + W, W)))
        if x1 - x0 < 2:
            continue
        M, kick = strip_M(i, t, xoff)
        rect = np.array([[xoff, y0], [xoff + W, y0], [xoff + W, y0 + hh], [xoff, y0 + hh]], np.float64)
        drop_shadow(frame, rect, (0, 14), 26, 0.7)
        lay = np.zeros((hh, W, 4), np.float32)   # cor pré-multiplicada + alfa juntos (o borrão pega os dois)
        lay[:, x0:x1, :3] = p.warp_into(M, x0, y0, x1, y0 + hh) * (1 + 0.10 * kick)
        lay[:, x0:x1, 3] = 1.0
        for yy in (0, hh - 3):
            lay[yy:yy + 3, x0:x1, :3] = lay[yy:yy + 3, x0:x1, :3] * 0.3 + line * (0.7 + 0.3 * kick)
        v = abs(strip_xoff(i, t + h) - strip_xoff(i, t - h))  # px por quadro (até ~360 no primeiro quadro)
        if v > MB_THR:  # rastro horizontal de FLY_MB x o deslocamento
            lay = tent_blur(lay, FLY_MB * v, 1)
        band = frame[y0:y0 + hh]
        band *= (1 - lay[..., 3])[..., None]
        band += lay[..., :3]
    return frame


MONTAGE = [  # foto, cx, cy, z: recortes fechados novos (nenhum repete um quadro de 8-36), rostos inteiros,
    # ninguém comendo em destaque, ampliação <= 1.5x (retrato z <= 1.9, paisagem z <= 1.5)
    ('IMG_3238', 0.2975, 0.36, 1.90),   # 36.0 o casal jovem e os senhores de vermelho (x 0.10-0.50)
    ('IMG_3249', 0.78, 0.62, 1.35),     # 36.5 o senhor de óculos rindo (x 0.62-0.94)
    ('IMG_3246', 0.3775, 0.40, 1.90),   # 37.0 a moça de azul rindo (x 0.18-0.575, a de óculos fica fora)
    ('IMG_3254', 0.71, 0.57, 1.45),     # 37.5 as duas amigas (x 0.565-0.855; o dispenser do banheiro fica na faixa de UI do topo)
    ('IMG_3249', 0.32, 0.50, 1.50),     # 38.0 a moça de azul e o menino (x 0.18-0.46; o rapaz comendo fica fora)
    ('IMG_3254', 0.375, 0.36, 1.45),    # 38.5 a mesa dos rapazes, o de verde em pé (x 0.23-0.52)
]
# 39.0 'HEY!': o brinde de copo erguido. z 1.20 = ampliação 1.19x da foto (era 1.26x, mole); o tranco começa
# 15% mais perto (1.37x no 1o quadro) e o empurrão de 39.5-40 leva a 1.25x. Janela x 0-0.36 (o cabelo da moça
# de azul começa em 0.368 e fica fora até no recuo do ease_out_back), y 0.15-0.99: rosto e copo inteiros
HEY = ('IMG_3249', 0.185, 0.57, 1.20)
HEY_SLAM = 0.15
HEY_T = 39.0


def montage_state(t):
    """Cortes secos a cada tempo de 36.0 a 38.5; o 'HEY!' de 39.0 segura até 40.0 (sem corte em 39.5).
    Cada plano entra 16% mais perto e girado 1.5 grau e assenta em 0.35 s; o HEY entra 15% mais
    perto com ease_out_back (0.28 s) e um tranco de 3 graus; no respiro da bateria (39.5-40.0)
    um empurrão lento de 5%."""
    if t >= HEY_T:
        nm, cx, cy, z = HEY
        tau = t - HEY_T
        ub = ease_out_back(seg(tau, 0, 0.28), 1.4)
        zz = z * (1 + HEY_SLAM * (1 - ub)) * (1 + 0.05 * smooth(seg(t, 39.5, 40.0)))
        rot = -3.0 * (1 - ease_out(seg(tau, 0, 0.28)))   # sem passar de 0: o canto nunca sai da foto
        return 6, nm, cx, cy, zz, rot
    k = math.floor((t - 36) / 0.5)  # chave do plano (sem limitar: o corte não é borrado)
    i = min(5, max(0, k))
    nm, cx, cy, z = MONTAGE[i]
    tau = t - (36 + 0.5 * i)
    zz = z * (1 + 0.12 * (1 - ease_out(seg(tau, 0, 0.35))))
    rf = 1 - ease_out(seg(tau, 0, 0.3))
    rot = (1.5 if i % 2 else -1.5) * rf
    zz *= 1 + 0.04 * rf
    return k, nm, cx, cy, zz, rot


_SEPIA = np.array([1.08, 0.92, 0.72], np.float32)


def sc_montage(t):
    img = moving_shot(montage_state, t)
    k = smooth(seg(t, 39.5, 40.0))
    if k > 0:  # respiro antes do intervalo: escurece 12% e sangra para o sépia do filme de 40-48
        gray = img @ np.array([0.299, 0.587, 0.114], np.float32)
        img = img * (1 - 0.12 * k)
        img *= 1 - 0.32 * k
        img += gray[..., None] * (_SEPIA * (0.32 * k * (1 - 0.12 * k)))
    return img


LEADER = 'LEADER'
FILM = [  # (foto, recorte). recorte: None = paisagem inteira (4:3); float vc = retrato na largura toda, centro
    # vertical vc; (cx, cy, wf) = recorte 4:3 de largura wf (fração da foto) centrado em (cx, cy).
    # Ordem/posição conferidas contra caixas de rosto (tools/filmsim.py do WP4): com FILM_Y0 = 475 e o
    # movimento de film_yc(), 'Momentos assim...' (y 300) passa pela ponta escura do rolo de 41.5 a 46.0 e
    # 'ficam pra sempre.' (y 1440) pela metade de baixo (mesa, sem rostos) de IMG_3243 e pela emenda escura
    # de 44.5 a 47.2; só toca rostos enquanto some (alfa < 0.56). Em 48.0 o centro da tela está no meio de
    # IMG_3238 (fileira de rostos): o zoom de 47-48 entra nas pessoas.
    (LEADER, None),                       # ponta do rolo
    ('IMG_3255', (0.47, 0.56, 0.86)),     # y 0.13-0.99: a placa TOALETES (y < 0.11) fica fora
    ('IMG_3243', 0.43),                   # y 0.15-0.71: TOALETES fora; metade de baixo = mesa e pratos
    (LEADER, None),                       # emenda escura sob 'ficam pra sempre.'
    ('IMG_3238', (0.47, 0.32, 0.90)),     # x 0.02-0.92, y 0.07-0.57: alvo do zoom de 48.0 (TOALETES fora)
    ('IMG_3246', 0.42),
    ('IMG_3259', 0.47),                   # a placa do restaurante
    ('IMG_3254', (0.45, 0.55, 0.88)),     # y 0.11-0.99: TOALETES fora
]
FILM_SW, FILM_FW, FILM_FH, FILM_PITCH, FILM_Y0 = 860, 720, 540, 600, 475
FILM_V0, FILM_VMAX = 150.0, 1000.0            # rolagem (px da fita/s): 150 até 44.0, chega a 1000 em 48.0
FILM_C = (FILM_VMAX - FILM_V0) / 48.0         # cúbico: v(u) = 150 + 3 C u^2, u = t - 44 em [0, 4]
_FILM = {}


def film_crop(p, crop):
    """Recorte 4:3 da foto para um fotograma do filme (ver FILM)."""
    src = p.levels[0][1]
    if crop is None:
        return src
    if isinstance(crop, tuple):
        cx, cy, wf = crop
        cw = int(round(wf * p.w))
        ch = int(round(cw * 3 / 4))
    else:
        cx, cy = 0.5, crop
        cw, ch = p.w, int(p.w * 3 / 4)
    xa = int(clamp(round(cx * p.w - cw / 2), 0, p.w - cw))
    ya = int(clamp(round(cy * p.h - ch / 2), 0, p.h - ch))
    return src[ya:ya + ch, xa:xa + cw]


LEADER_DIM = 0.42  # o fotograma de ponta mostra um bokeh quente a ~40% (era um preto vazio sob as legendas)


def film_leader(seed=7):
    """Fotograma de ponta/emenda: bokeh quente desfocado (luzes de festa fora de foco, sépia, a ~40% do
    brilho) sobre um fundo âmbar escuro, com grão leve, um filete creme fino por dentro e marcas de canto.
    Discos com borda um pouco mais clara (como bokeh de lente) e tamanhos/intensidades variados. Fica
    escuro o bastante para as legendas do intervalo ('Momentos assim...' / 'ficam pra sempre.') passarem
    por cima com folga, mas não é mais um 'buraco' preto."""
    rng = np.random.default_rng(seed)
    S2 = 2  # desenha em 2x e reduz (bordas dos discos suaves sem serrilhado)
    w2, h2 = FILM_FW * S2, FILM_FH * S2
    yy, xx = np.mgrid[0:FILM_FH, 0:FILM_FW].astype(np.float32)
    r = ((xx / FILM_FW - 0.5) ** 2 + (yy / FILM_FH - 0.55) ** 2) * 2
    img = np.empty((FILM_FH, FILM_FW, 3), np.float32)
    img[:] = (62, 47, 34)
    img *= (1 - 0.55 * np.clip(r, 0, 1) ** 1.2)[..., None]   # meio âmbar, cantos quase pretos
    bok = np.zeros((h2, w2, 3), np.float32)
    pal = np.array([[255, 190, 100], [255, 160, 70], [250, 214, 150], [255, 136, 60], [244, 180, 112]], np.float32)
    for _ in range(34):
        R = rng.uniform(14, 50) * S2
        cx, cy = rng.uniform(-0.05, 1.05) * w2, rng.uniform(-0.05, 1.05) * h2
        a = rng.uniform(0.10, 0.42) * (1.25 - 0.006 * R / S2)        # os grandes mais fracos (mais fora de foco)
        col = pal[rng.integers(len(pal))]
        x0, x1 = int(max(cx - R - 3, 0)), int(min(cx + R + 4, w2))
        y0, y1 = int(max(cy - R - 3, 0)), int(min(cy + R + 4, h2))
        if x1 <= x0 or y1 <= y0:
            continue
        gy, gx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        d = np.sqrt((gx - cx) ** 2 + (gy - cy) ** 2) / R
        soft = (2.0 + 0.10 * R / S2) * S2                              # os grandes com borda mais macia
        m = np.clip((1 - d) * R / soft, 0, 1) * (0.78 + 0.22 * np.clip(d, 0, 1) ** 6)
        bok[y0:y1, x0:x1] += (a * m)[..., None] * col
    bok = cv2.resize(cv2.GaussianBlur(bok, (0, 0), 1.2 * S2), (FILM_FW, FILM_FH), interpolation=cv2.INTER_AREA)
    bok += cv2.GaussianBlur(bok, (0, 0), 14) * 0.45                   # halo de luz entre os discos
    img = 255 - (255 - img) * (1 - np.clip(bok / 255, 0, 1))     # discos em screen sobre o fundo
    gray = img @ np.array([0.299, 0.587, 0.114], np.float32)
    img = img * 0.65 + gray[..., None] * np.array([1.08, 0.92, 0.72], np.float32) * 0.35   # sépia do filme
    img *= LEADER_DIM / 0.62                                       # ~40% (o fundo já parte de ~62%)
    img += cv2.GaussianBlur(rng.normal(0, 4.0, (FILM_FH, FILM_FW)).astype(np.float32), (0, 0), 0.8)[..., None]
    line = np.zeros((FILM_FH, FILM_FW), np.float32)
    cv2.rectangle(line, (18, 18), (FILM_FW - 19, FILM_FH - 19), 1.0, 2, cv2.LINE_AA)
    for (x, y, dx, dy) in ((34, 34, 1, 1), (FILM_FW - 35, 34, -1, 1), (34, FILM_FH - 35, 1, -1),
                           (FILM_FW - 35, FILM_FH - 35, -1, -1)):
        cv2.line(line, (x, y), (x + 26 * dx, y), 1.0, 2, cv2.LINE_AA)
        cv2.line(line, (x, y), (x, y + 26 * dy), 1.0, 2, cv2.LINE_AA)
    img += line[..., None] * (np.array([238, 222, 190], np.float32) - img) * 0.22
    return np.clip(img, 0, 255)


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
    yy, xx = np.mgrid[0:FILM_FH, 0:FILM_FW].astype(np.float32)
    vig = (1 - 0.35 * (((xx / FILM_FW - 0.5) ** 2 + (yy / FILM_FH - 0.5) ** 2) * 2) ** 1.5)[..., None]
    for i, (nm, crop) in enumerate(FILM):
        if nm == LEADER:
            img = film_leader(7 + i)
        else:
            img = cv2.resize(film_crop(photo(nm), crop), (FILM_FW, FILM_FH),
                             interpolation=cv2.INTER_AREA).astype(np.float32)
            gray = img @ np.array([0.299, 0.587, 0.114], np.float32)
            sep = gray[..., None] * np.array([1.08, 0.92, 0.72], np.float32)
            img = (img * 0.72 + sep * 0.28) * vig
        y0 = FILM_Y0 + i * FILM_PITCH
        rgba[y0:y0 + FILM_FH, mx:mx + FILM_FW, :3] = np.clip(img, 0, 255).astype(np.uint8)
        rgba[y0:y0 + FILM_FH, mx:mx + FILM_FW, 3] = 255
    _FILM['rgba'] = rgba
    return rgba


def film_yc(t):
    """Posição da fita (y da fita no centro da tela). 40-44: 150 px/s constantes (a calma do intervalo);
    44-48: posição cúbica 150u + C u^3, velocidade 150 -> 1000 px/s e aceleração nula em 44.0 (sem tranco).
    Em 48.0: yc = 1440 + 600 + 64 C = 3173; com zoom 1.3 o canto mais distante da tela mostra a fita até
    y ~4020, antes do fim do último fotograma (FILM_Y0 + 7*600 + 540 = 5215) e da fita (5775)."""
    if t <= 44.0:
        return 840.0 + FILM_V0 * (t - 40.0)
    u = min(t, 48.0) - 44.0
    return 840.0 + 4 * FILM_V0 + FILM_V0 * u + FILM_C * u ** 3


def film_zoom(t):
    """Zoom da fita: pulso de 1.5% no bumbo (semínimas 44-46, colcheias 46-47.5) e o mergulho de 30%
    que começa no E7 (47.0)."""
    z = 1 + 0.3 * ease_in(seg(t, 47.0, 48.0))
    if 44.0 <= t < 47.5:
        beat = 0.5 if t < 46.0 else 0.25
        z *= 1 + 0.015 * math.exp(-((t - 44.0) % beat) / 0.08)
    return z


def film_M(t):
    return affine((W / 2, H / 2), film_zoom(t), -6, (FILM_SW / 2, film_yc(t)))


FILM_MB = 1.0  # borrão: triângulo de base 1.0x o deslocamento por quadro (= caixa de ~0.7x em variância)


def sc_film(t):
    frame = warm_bg()
    strip = film_strip()
    M = film_M(t)
    shadow_pts = rect_pts(M, 0, 0, FILM_SW, strip.shape[0])
    drop_shadow(frame, shadow_pts, (0, 0), 40, 0.75)
    wr = cv2.warpAffine(strip, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                        borderValue=(0, 0, 0, 0)).astype(np.float32) * (1 / 255)
    a = wr[..., 3:4]
    frame = frame * (1 - a) + wr[..., :3] * a
    frame *= (1 + 0.03 * math.sin(t * 31) * math.sin(t * 17.3)) * lerp(0.88, 1.05, seg(t, 44.0, 48.0) ** 2)
    # borrão de movimento pelo deslocamento real da fita em um quadro (rolagem + pulsos + zoom): sem ele as
    # perfurações (passo de 62 px) 'andam para trás' quando a fita passa de ~30 px por quadro
    h = 0.5 / FPS
    frame = cam_motion_blur(frame, film_M(t - h), film_M(t + h), FILM_MB, 3.0)
    return zoom_blur(frame, 0.2 * ease_in(seg(t, 47.5, 48.0)))


# 48-52: a foto do grupo (IMG_3267). Mesmo enquadramento final no pan e no início da colagem (sem salto em 52.0)
GROUP_C0, GROUP_C1 = (0.20, 0.60, 1.25), (0.80, 0.60, 1.25)   # olhos no terço de cima; 0.20/0.80 (não 0.24/0.76): pontas sem rosto cortado e tempo de tela 0.9-1.7 s por pessoa

# colagem de polaroids: (foto, recorte (u0, v0, u1, v1) ou None, x, y, rotação, largura da foto, pouso, vetor
# de entrada). Ordem = ordem de pouso e de desenho. IMG_3267 vira a própria polaroide (52.0-53.0); as outras
# pousam adiantadas para a colagem encher logo depois do pan do grupo: 53.0, 53.25 e 53.5 (os quatro quadrantes
# cheios em 53.5), depois a cada 0.5 s até 56.0 (a última no prato/soco de 56.0); a principal (IMG_3272) pousa
# em 58.5. Pares quase iguais com recortes diferentes: 3238 = lado esquerdo da
# mesa longa, 3243 = lado direito; 3254 = a mesa dos rapazes, 3255 = as duas amigas; 3246 = a mesa (boné,
# camisa vermelha, de azul, de óculos), 3247 = o salão ao fundo (luminárias, quadros, mesas).
SLOTS = [
    ('IMG_3267', None, 330, 330, -7, 490, 53.0, (0, 0)),                          # alto, esquerda
    ('IMG_3249', None, 290, 1215, -6, 450, 53.0, (-700, 200)),                    # baixo, esquerda
    ('IMG_3243', (0.43, 0.20, 0.93, 0.62), 860, 815, -5, 330, 53.25, (850, 50)),   # meio, direita
    ('IMG_3246', (0.10, 0.24, 0.74, 0.62), 815, 1250, 7, 420, 53.5, (850, 150)),   # baixo, direita
    ('IMG_3254', (0.0, 0.15, 0.56, 0.76), 240, 770, 5, 420, 54.0, (-850, -100)),   # meio, esquerda
    ('IMG_3255', (0.52, 0.33, 0.93, 0.82), 560, 1600, 3, 400, 54.5, (0, 950)),     # pé, centro
    ('IMG_3238', (0.02, 0.20, 0.53, 0.62), 840, 345, 6, 340, 55.0, (750, -600)),   # alto, direita
    ('IMG_3247', (0.05, 0.10, 0.70, 0.42), 185, 1640, -8, 360, 55.5, (-800, 650)),  # pé, esquerda
    ('IMG_3259', (0.0, 0.12, 1.0, 0.68), 895, 1660, 9, 330, 56.0, (750, 650)),     # pé, direita
    ('IMG_3272', None, 540, 880, -3, 470, 58.5, (0, -1450)),                       # a principal, no centro
]
PAPER = (0.975, 0.962, 0.935)
GROUP_END = 53.0                                # IMG_3267: 52.0 -> 53.0 de tela cheia a polaroide
FLIGHT = {1: 0.58}                              # duração do voo (s), padrão 0.42: a primeira de baixo entra
                                                # pela borda já em 52.42, enquanto a do grupo ainda encolhe
STABS = (64.0, 65.0, 66.0, 67.0)               # 'one / horse / o- / pen'
# os ataques crescem como a música (momentâneo -13.2 / -12.1 / -10.8 / -9.7 LUFS, e -8.3 no 'SLEIGH!' de 68.0):
# tranco de rotação (graus) e zoom blur por ataque; os flashes (FLASHES) sobem 0.16 -> 0.31 e o de 68.0 fica em 0.90
STAB_KICK = (1.0, 1.25, 1.5, 1.8)
STAB_ZB = (0.025, 0.03, 0.035, 0.042)


def slot_photo(i):
    return photo(SLOTS[i][0], SLOTS[i][1])


def polaroid_rect(p):
    L = max(p.w, p.h)
    s, b = 0.04 * L, 0.14 * L
    return -s, -s, p.w + s, p.h + b


def outro_u(t):
    """Escada de 64-68 (0 = colagem, 1 = enquadramento do cartão final): um degrau por ataque (ease_out_back
    em 0.3 s) e a corrida final com ease_in de 67.3 a 68.0, que chega exatamente a 1 em 68.0.
    u = 0.21 em 64.2, 0.40 em 65.3, 0.60 em 66.3, 0.75 em 67.3."""
    def E(t0):
        return ease_out_back(seg(t, t0, t0 + 0.30), 1.2)
    return (0.20 * E(64.0) + 0.20 * E(65.0) + 0.20 * E(66.0) + 0.15 * E(67.0)
            + 0.25 * ease_in(seg(t, 67.30, 68.0)))


def collage_u(t):
    """Progresso da escada que a câmera usa: 90% os degraus de outro_u + 10% de avanço linear (64 -> 68), então
    entre os ataques a imagem nunca congela (~2%/s de aproximação contínua; ~0.7 px/quadro nos cantos). Vale 0
    em 64.0 e exatamente 1 em 68.0 (o corte casado com o cartão final continua exato). Também comanda o
    desfoque/escurecimento progressivo do entorno da polaroide principal (sc_collage)."""
    return 0.9 * outro_u(t) + 0.1 * seg(t, 64.0, 68.0)


def collage_cam(t):
    """Câmera da colagem. Pulso no bumbo de 52 a 64, mais forte nos tempos 1 e 3 (1.6%) que nos 2 e 4 (0.9%),
    empurrão lento de 3% (54-64), soco de 2% no prato de 56.0 e de 1.5% no de 60.0. Em 64-68: zoom em escada
    para dentro da polaroide principal (collage_u), com tranco alternado de rotação crescente (STAB_KICK) e tremor de
    2-3 px crescendo no rufo de 67-68; em 68.0 a foto está exatamente como no cartão final (largura da tela,
    centrada, sem rotação)."""
    s0 = 1 + 0.03 * smooth(seg(t, 54, 64))
    if 52.0 <= t < 64.0:
        bi = int((t - 52.0) / BEAT)
        s0 *= 1 + (0.016 if bi % 2 == 0 else 0.009) * pulse_any(t, 52.0)
    if 56.0 <= t < 58.0:
        s0 *= 1 + 0.02 * math.exp(-(t - 56.0) / 0.15)
    if 60.0 <= t < 62.0:  # o prato + tímpano de 60.0 (o mais forte do refrão 2): o mesmo soco, um pouco menor
        s0 *= 1 + 0.015 * math.exp(-(t - 60.0) / 0.15)
    C0 = affine((W / 2, H / 2), s0, 0, (W / 2, H / 2))
    if t < 64:
        return C0
    _, _, hx, hy, hrot, hw, _, _ = SLOTS[-1]
    p = slot_photo(len(SLOTS) - 1)
    hs = hw / p.w
    hp = apply_pt(C0, (hx, hy))
    u = collage_u(t)
    kend = (W / p.w) / (hs * s0)
    k = kend ** u
    # tranco de rotação alternado, crescendo com a música (1.0 / 1.25 / 1.5 / 1.8 grau)
    kick = sum((1 if j % 2 else -1) * STAB_KICK[j] * math.exp(-(t - tj) / 0.12) for j, tj in enumerate(STABS) if t >= tj)
    sh = 2.5 * seg(t, 67.0, 68.0)  # tremor do rufo (determinístico, ~12 Hz)
    pos = (lerp(hp[0], W / 2, u) + sh * math.sin(t * 77.0 + 0.4), lerp(hp[1], H / 2, u) + sh * math.sin(t * 91.0 + 2.1))
    Z = affine(pos, k, -hrot * u + kick, hp)
    return compose(Z, C0)


def element_state(i, t):
    """(M foto->colagem, papel 0..1) do elemento i no instante t, ou None antes de entrar."""
    nm, crop, x, y, rot, pw, tl, vec = SLOTS[i]
    p = slot_photo(i)
    ss = pw / p.w
    if i == 0:
        # IMG_3267 vira a sua polaroide num movimento só: em 52.0 é exatamente o último quadro do pan de
        # 48-52 (GROUP_C1); a escala vai em linha reta (log) de 1.25x a cobertura até a polaroide, o ponto
        # ancorado vai de (0.76, 0.60) ao centro e o papel já está lá desde 52.0 (sem faixas pretas)
        cx, cy, z = GROUP_C1
        u = smooth(seg(t, 52.0, GROUP_END))
        sc = math.exp(lerp(math.log(p.cover * z), math.log(ss), u))
        anc = (lerp(cx, 0.5, u) * p.w, lerp(cy, 0.5, u) * p.h)
        return affine((lerp(W / 2, x, u), lerp(H / 2, y, u)), sc, lerp(0, rot, u), anc), 1.0
    fd = FLIGHT.get(i, 0.42)
    if t < tl - fd:
        return None
    u = seg(t, tl - fd, tl)
    uo = ease_out(u)
    sc = ss * lerp(1.35, 1.0, ease_out_back(u, 1.3))
    spin = 18 if i % 2 else -18
    M = affine((x + vec[0] * (1 - uo), y + vec[1] * (1 - uo)), sc, rot + spin * (1 - uo), (p.w / 2, p.h / 2))
    return M, 1.0


def _clip_box(pts, tw, th, pad):
    return (max(int(math.floor(pts[:, 0].min())) - pad, 0), max(int(math.floor(pts[:, 1].min())) - pad, 0),
            min(int(math.ceil(pts[:, 0].max())) + pad, tw), min(int(math.ceil(pts[:, 1].max())) + pad, th))


def polaroid_paint(cv, al, p, M, border=1.0):
    """Sombra + papel + foto de uma polaroide em `cv` (H x W x 3, coords de cv; M foto->cv). al: None (cv é o
    próprio quadro) ou a cobertura de uma camada pré-multiplicada (cv começa preto e al zero)."""
    th, tw = cv.shape[:2]
    outer = rect_pts(M, *polaroid_rect(p))

    def over(pts, col, k, img=None):
        x0, y0, x1, y1 = _clip_box(pts, tw, th, 2)
        if x1 <= x0 or y1 <= y0:
            return
        m = poly_mask(pts, x0, y0, x1 - x0, y1 - y0) * k
        roi = cv[y0:y1, x0:x1]
        src = p.warp_into(M, x0, y0, x1, y1) if img else np.asarray(col, np.float32)
        roi += (src - roi) * m[..., None]
        if al is not None:
            a = al[y0:y1, x0:x1]
            a += (1 - a) * m

    if border > 0:  # sombra (como drop_shadow, em 1/4 da resolução)
        q = outer + np.array((10, 18), np.float64)
        x0, y0, x1, y1 = _clip_box(q, tw, th, 76)
        if x1 - x0 >= 8 and y1 - y0 >= 8:
            sw, shh = max(2, (x1 - x0) // 4), max(2, (y1 - y0) // 4)
            m = np.zeros((shh, sw), np.float32)
            cv2.fillConvexPoly(m, np.round(((q - [x0, y0]) / 4) * 16).astype(np.int32), 1.0, lineType=cv2.LINE_AA, shift=4)
            m = cv2.resize(cv2.GaussianBlur(m, (0, 0), 6.0), (x1 - x0, y1 - y0), interpolation=cv2.INTER_LINEAR)
            m *= 0.55 * border
            cv[y0:y1, x0:x1] *= (1 - m)[..., None]
            if al is not None:
                a = al[y0:y1, x0:x1]
                a += (1 - a) * m
        over(outer, PAPER, border)
        over(rect_pts(M, -2, -2, p.w + 2, p.h + 2), (0.82, 0.80, 0.76), border)
    over(rect_pts(M, 0, 0, p.w, p.h), None, 1.0, img=True)


def draw_polaroid(frame, p, M, border, vel):
    """Polaroide no quadro. vel = deslocamento do centro em px por quadro: acima de MB_THR ela vai para uma
    camada própria (pré-multiplicada, cor + alfa num só array) com borrão linear de FLY_MB x o deslocamento
    NA DIREÇÃO do voo (dir_blur; o voo de entrada passa de 300 px por quadro: opaca e sem rastro ela
    'pularia', e o borrão separável x/y dava um retângulo nos voos diagonais)."""
    vx, vy = vel
    if math.hypot(vx, vy) <= MB_THR:
        polaroid_paint(frame, None, p, M, border)
        return
    kx, ky = FLY_MB * abs(vx) / 2 + 4, FLY_MB * abs(vy) / 2 + 4   # meia extensão do rastro em x e y
    outer = rect_pts(M, *polaroid_rect(p))
    x0, y0, x1, y1 = bbox(outer, 0)
    x0, x1 = max(x0 - 90 - int(kx), 0), min(x1 + 90 + int(kx), W)
    y0, y1 = max(y0 - 90 - int(ky), 0), min(y1 + 90 + int(ky), H)
    if x1 - x0 < 4 or y1 - y0 < 4:
        return
    lay = np.zeros((y1 - y0, x1 - x0, 4), np.float32)
    al = np.zeros((y1 - y0, x1 - x0), np.float32)
    polaroid_paint(lay[..., :3], al, p, compose(np.array([[1, 0, -x0], [0, 1, -y0]], np.float64), M), border)
    lay[..., 3] = al
    lay = dir_blur(lay, vx, vy)
    roi = frame[y0:y1, x0:x1]
    roi *= (1 - lay[..., 3])[..., None]
    roi += lay[..., :3]


def sc_collage(t):
    C = collage_cam(t)
    frame = warm_bg()
    if abs(C[0, 0] - 1) > 1e-4 or abs(C[0, 2]) > 0.5 or abs(C[0, 1]) > 1e-5:
        frame = cv2.warpAffine(frame, C, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)  # nunca espelhar
    h = 0.5 / FPS
    C0, C1 = collage_cam(t - h), collage_cam(t + h)
    for i in range(len(SLOTS)):
        st = element_state(i, t)
        if st is None:
            continue
        Me, border = st
        p = slot_photo(i)
        M = compose(C, Me)
        if i == len(SLOTS) - 1 and t >= 64.0:
            # escada 64-68: o entorno (as outras polaroides, já cortadas pelas bordas do quadro, e os vãos
            # escuros entre elas) desfoca e escurece aos poucos com a aproximação; só a principal fica nítida
            uu = collage_u(t)
            if uu > 0.005:
                frame = blur_fast(frame, 18 * uu)
                frame *= 1 - 0.45 * uu
        if i == 0 and t < GROUP_END:
            # a foto do grupo encolhendo: borrão radial em torno do ponto fixo do movimento entre t -+ 1/2 quadro
            # (aplicado antes das outras polaroides, então só pega ela e o fundo liso)
            draw_polaroid(frame, p, M, border, (0, 0))
            A0, A1 = element_state(0, t - h)[0], element_state(0, t + h)[0]
            F = compose(A1, cv2.invertAffineTransform(A0))
            r = math.sqrt(abs(F[0, 0] * F[1, 1] - F[0, 1] * F[1, 0]))
            if abs(r - 1) > 0.004:
                c = np.linalg.solve(np.eye(2) - F[:, :2], F[:, 2])
                c = apply_pt(C, (float(c[0]), float(c[1])))
                frame = radial_blur(frame, r ** (-MB_K / 2), r ** (MB_K / 2), center=c, tent=True)
            continue
        e0, e1 = element_state(i, t - h), element_state(i, t + h)
        vel = (0.0, 0.0)
        if e0 is not None and e1 is not None:
            cpt = (p.w / 2, p.h / 2)
            a, b = apply_pt(compose(C0, e0[0]), cpt), apply_pt(compose(C1, e1[0]), cpt)
            ca, cb = apply_pt(C0, apply_pt(Me, cpt)), apply_pt(C1, apply_pt(Me, cpt))  # parte da câmera: borrão global
            vel = ((b[0] - a[0]) - (cb[0] - ca[0]), (b[1] - a[1]) - (cb[1] - ca[1]))
        draw_polaroid(frame, p, M, border, vel)
    frame = cam_motion_blur(frame, C0, C1)  # borrão da câmera (pulsos, soco de 56.0, escada e corrida de 64-68)
    if t >= 64.0:  # chute de zoom blur curto em cada ataque, centrado na polaroide principal
        for s_ in STABS:
            if s_ <= t < s_ + 0.35:
                _, _, hx, hy, _, _, _, _ = SLOTS[-1]
                frame = zoom_blur(frame, STAB_ZB[STABS.index(s_)] * math.exp(-(t - s_) / 0.09), apply_pt(C, (hx, hy)))
    return frame


def _end_top():
    """Escurecimento do alto do cartão final: 0.80 até y 600 (bloco de texto sobre o tijolo), cai suave a 0 em
    y 770, logo acima das cabeças (a mais alta em ~750 com a foto na largura da tela)."""
    y = _RAMP[:H]
    u = np.clip((y - 600) / 170.0, 0, 1)
    return (0.80 * (1 - u * u * (3 - 2 * u)))[:, None, None].astype(np.float32)


END_TOP = _end_top()
END_PUNCH, END_SHAKE = 0.06, 9.0  # 68.0 'SLEIGH!': soco de zoom 1.06 -> 1.0 (ease_out 0.35 s) e tremor de 9 px
_GLOCK_STAR = {}


def caption_named(text):
    c = next(c for c in CAPTIONS if getattr(c, 'text', None) == text)
    c.build()
    return c


def glock_run_stars():
    """A escala do glock no 'SLEIGH!' (GLOCK_RUN_T, fusas de 68.0 a 68.31, lidas do MIDI): seis estrelas acendem
    da esquerda para a direita na borda de cima das letras de 'Até a próxima!', marcando o caminho que o título
    escreve logo depois (68.35-69.3). Desenhadas DEPOIS do flash de 68.0 (render_float), senão somem nele."""
    if 'run' not in _GLOCK_STAR:
        cap = caption_named('Até a próxima!')
        n = len(GLOCK_RUN_T)
        spots = []
        for i in range(n):
            x, y = ink_top(cap.spr, 0.05 + 0.90 * i / max(1, n - 1), 0)
            spots.append([(W / 2 + x, cap.y + y, 48 - 3 * i)])
        _GLOCK_STAR['run'] = HitSparkles(GLOCK_RUN_T, spots, tau=0.38, gain=1.0, halo=0.2)
    return _GLOCK_STAR['run']


def chorus_stars():
    """Estrelinhas nos 'jin-gle bells' do trompete (JINGLE_HITS). Refrão 1: na ponta da caneta de 'Um brinde'
    enquanto ele se escreve (24.0/24.5/25.0 seguem a borda do reveal), nas pontas de 'À AMIZADE' (26.0/26.5) e
    no 'b' (27.0). Refrão 2 (48-51, a foto do grupo sem legenda): pares nos cantos de cima, sobre o tijolo,
    acima das cabeças (y < 480; os rostos ficam em y > 560)."""
    if 'chorus' in _GLOCK_STAR:
        return _GLOCK_STAR['chorus']
    ub, am = caption_named('Um brinde'), caption_named('À AMIZADE')

    def on(cap, f, R, sat=False):
        x, y = ink_top(cap.spr, f, 0)
        s = [(W / 2 + x, cap.y + y, R)]
        if sat:
            s.append((W / 2 + x + 1.5 * R, cap.y + y + 1.1 * R, 0.42 * R))
        return s

    def end(cap, side, R):
        s = cap.spr
        x = (s.ink[0] if side < 0 else s.ink[2]) - s.cx + side * 34
        return [(W / 2 + x, cap.y, R)]

    c1 = [on(ub, 0.03, 40), on(ub, 0.27, 36), on(ub, 0.90, 40, True),
          end(am, -1, 32), end(am, 1, 32), on(ub, 0.42, 44, True)]
    c2 = [[(165, 300, 38), (240, 358, 16)], [(915, 335, 36)], [(250, 430, 30), (182, 474, 14)],
          [(845, 262, 38), (925, 310, 16)], [(150, 400, 32)], [(925, 445, 36), (850, 482, 15)]]
    spots = []
    for h in JINGLE_HITS:
        lst, j = (c1, [24.0, 24.5, 25.0, 26.0, 26.5, 27.0]) if h < 40 else (c2, [48.0, 48.5, 49.0, 50.0, 50.5, 51.0])
        i = min(range(len(j)), key=lambda k: abs(j[k] - h))
        spots.append(lst[i])
    _GLOCK_STAR['chorus'] = HitSparkles(JINGLE_HITS, spots, tau=0.26, gain=0.95, halo=0.18)
    return _GLOCK_STAR['chorus']


def sc_final(t):
    """Cartão final: IMG_3272 na largura da tela (esfumada só em cima e embaixo: as pessoas das pontas não
    somem), alto escurecido para o bloco de texto, base escura e vazia. As seis estrelas da escala do glock
    (glock_run_stars) são desenhadas por render_float, depois do flash."""
    p = photo('IMG_3272')
    zf = (W / p.w) / p.cover

    def zoom(tt):  # deriva lenta de 4.5% + o soco do 'SLEIGH!': 1.06x em 68.0 que assenta em 0.35 s
        return zf * (1 + 0.045 * ease_out(seg(tt, 68, 74))) * (1 + END_PUNCH * (1 - ease_out(seg(tt, 68.0, 68.35))))
    z = zoom(t)
    sk = END_SHAKE * math.exp(-max(t - 68.0, 0) / 0.11)   # tremor amortecido (px), ~17/23 Hz, some em ~0.4 s
    dx, dy = sk * math.sin((t - 68.0) * 107.0 + 0.3), sk * math.sin((t - 68.0) * 146.0 + 1.9)
    img = shot(p, 0.5, 0.5, z, dark=0.7, shadow=False, feather=200, clampit=False, feather_x=False, dx=dx, dy=dy)
    if t < 68.4:  # rastro radial do soco (o mesmo k dos movimentos de câmera, triangular)
        h = 0.5 / FPS
        r = zoom(max(t - h, 68.0)) / zoom(t + h)
        if t - h < 68.0:
            r = r * r  # 1o quadro: só a metade para a frente, com o dobro do peso
        if abs(r - 1) * math.hypot(W / 2, H / 2) > MB_THR:
            img = radial_blur(img, r ** (-MB_K / 2), r ** (MB_K / 2), tent=True)
    img *= 1 - END_TOP * (0.55 + 0.45 * smooth(seg(t, 68.0, 68.6)))
    img *= 1 - 0.55 * BOTG
    # rima com o foco da abertura: o grupo desfoca antes do loop, então a fusão no quadro 0 (letreiro
    # desfocado + título) é entre dois fundos lisos e o título novo não passa nítido por cima dos rostos
    foc = smooth(seg(t, 71.5, 73.0))
    if foc > 0.01:
        img = blur_fast(img, 30 * foc)
    FINAL_SPARK.draw(img, t)
    return img


# só na linha do 'Até a próxima!' (tinta y 231-436): brilho nos traços grandes do manuscrito; as linhas em versal
# (y ~455-640) ficam limpas (uma estrela entre duas letras lê como marca/acento a mais). Apaga com o manuscrito
# (sai em 72.25-72.65), antes de o bloco da abertura entrar no loop
FINAL_SPARK = Sparkles((120, 250, 960, 430), 68.4, 72.75, n=12, seed=9)
HERO_SPARK = Sparkles((280, 500, 800, 1300), 58.5, 63.8, n=12, seed=21, size=(10, 26))

SCENES = [  # whip='auto'|+1|-1: a entrada desta cena é um whip-pan a partir da anterior (ver whip_pan)
    dict(a=0, b=8, fn=sc_intro),
    # 8-12 'Mesa cheia,': o vídeo do bufê (IMG_3260.mp4, gravado logo depois da chegada, antes das fotos da mesa).
    # 8-10: as panelas de barro fumegantes em câmera lenta suave (0.85x, clipe 0.55-2.25 s), push-in até 1.07x
    # rumo ao vapor com a borda esquerda presa (cx = 0.5/z): o rosto do senhor de preto, colado na borda
    # esquerda do clipe (x ~0.01-0.13), fica inteiro até o fim (sai do quadro do clipe a partir de ~2.3 s);
    # entra pelo mergulho com zoom blur da abertura (flash de 8.0)
    dict(a=8, b=10, fn=clip_scene('vapor', 8, 10, 0.55, 0.85, (0.5, 0.5, 1.0), (0.5 / 1.07, 0.47, 1.07),
                                  fin=('zoom', 0.35, 0.14))),
    # 10-12: corte seco no compasso (soco de 4% + flash leve) para o bufê de saladas (abre na travessa vermelha
    # e nos frios), num deslize contínuo rumo ao whip de 12.0: o celular freia (CLIP_FLOW: ~530 -> ~300 px/s
    # do clipe), então a taxa sobe de 1.2x a ~2.2x para que o conteúdo ande na tela 21 -> 22 px/quadro (x o zoom
    # 1.02 -> 1.05: ~8% mais rápido até 11.83, sem freada antes do chicote). Clipe 4.15 -> ~7.17 s em 12.0,
    # ~7.5 no fim do whip (a moça de costas entra pela borda esquerda do clipe só a partir de ~7.6). O conteúdo
    # anda para a direita (a câmera do celular vai para a esquerda), o whip segue o mesmo sentido (-1)
    dict(a=10, b=12, fn=clip_scene('saladas', 10, 12, 4.15, dict(glide=(21.0, 22.0)), (0.51, 0.5, 1.02),
                                   (0.49, 0.5, 1.05), punch=0.04)),
    # 12-16: z >= 1.50 e borda direita <= 0.925 da foto: a placa TOALETES (y < 0.145), a porta azul e o
    # álcool em gel (x > 0.93) nunca entram; a borda esquerda fica no vão entre rostos (0.42-0.465)
    dict(a=12, b=16, whip=-1, fn=pan_scene('IMG_3243', 12, 16, (0.692, 0.48, 1.62), (0.675, 0.51, 1.50),
                                           fout=('zoom', 0.22, 0.14))),
    # 16-20: aproxima (em vez de abrir) até a conversa; borda direita <= 0.771 (a garçonete em x 0.775-0.905
    # nunca aparece cortada) e esquerda 0.232 (a cabeça do senhor de camisa vermelha fica inteira)
    dict(a=16, b=20, fn=pan_scene('IMG_3246', 16, 20, (0.445, 0.50, 1.15), (0.50, 0.515, 1.40),
                                  fin=('zoom', 0.25, 0.14))),
    # 20-24: socos no 'ha-ha-HA' dos metais (22.5, 22.75, 23.0) e corrida a partir de 23.4. cy 0.615/0.63 (não
    # 0.54/0.55): o dispenser e as placas do banheiro (y <= 0.323) ficam na faixa de UI do topo, rostos no terço
    dict(a=20, b=24, whip='auto', fn=pan_scene('IMG_3255', 20, 24, (0.735, 0.615, 1.30), (0.73, 0.63, 1.42),
                                               punches=[(22.5, .03), (22.75, .035), (23.0, .06)],
                                               rush=(23.4, 0.10), fout=('zoom', 0.3, 0.18))),
    # 24-28: o brinde termina NO copo erguido (x 0.09-0.48: rostos do brindador 0.09-0.18 e da moça 0.375-0.446)
    dict(a=24, b=28, fn=pan_scene('IMG_3249', 24, 28, (0.72, 0.50, 1.03), (0.285, 0.54, 1.08), ease=toast_ease,
                                  fin=('zoom', 0.35, 0.16), pulse_on=True)),
    # 28-32: segue para a esquerda (whip 'auto' = -1); o senhor de boné entra por inteiro antes de 30.0;
    # no prato de 30.0 corta (IMG_3255) para mais perto, borda direita no vão de 0.373-0.383 entre rostos
    dict(a=28, b=32, whip='auto', fn=pan_scene('IMG_3254', 28, 32, (0.38, 0.50, 1.04), (0.233, 0.52, 1.05),
                                               ease=toast_ease, fout=('zoom', 0.2, 0.14), pulse_on=True,
                                               cut=(30.0, 'IMG_3255', (0.2057, 0.515, 1.20),
                                                    (0.2135, 0.52, 1.27), pan_ease))),
    dict(a=32, b=36, fn=sc_strips),
    dict(a=36, b=40, fn=sc_montage),
    dict(a=40, b=48, fn=sc_film),
    # 48-52: o grupo em 1.25x (olhos no terço de cima, pés no pé do quadro), passeio quase linear da esquerda
    # para a direita; termina em GROUP_C1, que é exatamente onde a colagem começa (element_state, 52.0)
    dict(a=48, b=52, fn=pan_scene('IMG_3267', 48, 52, GROUP_C0, GROUP_C1, fin=('zoom', 0.35, 0.16), pulse_on=True)),
    dict(a=52, b=68, fn=sc_collage),
    dict(a=68, b=74, fn=sc_final),
]

# (momento, intensidade, decaimento, subida antes do pico). Flash de exposição (flash_expose):
# nunca mais de 3 em qualquer janela de 1 s (36.0-39.0 a cada 0,5 s = no máximo 3).
FLASHES = [(8.0, 0.65, 0.15, 0.05), (10.0, 0.30, 0.08, 0.0), (24.0, 0.85, 0.14, 0.05), (30.0, 0.35, 0.07, 0.0),
           (32.0, 0.45, 0.10, 0.03), (36.0, 0.45, 0.10, 0.02),
           (36.5, 0.18, 0.06, 0.0), (37.0, 0.18, 0.06, 0.0), (37.5, 0.18, 0.06, 0.0),
           (38.0, 0.18, 0.06, 0.0), (38.5, 0.18, 0.06, 0.0),
           (39.0, 0.80, 0.12, 0.03), (40.0, 0.22, 0.35, 0.0), (48.0, 0.85, 0.14, 0.05),
           (64.0, 0.16, 0.08, 0.0), (65.0, 0.21, 0.08, 0.0), (66.0, 0.26, 0.08, 0.0), (67.0, 0.31, 0.08, 0.0),
           (68.0, 0.90, 0.22, 0.04)]
# (início, duração, lado, pico): envelope simétrico, pico no meio (39.3+0.75 = 40.05; 46+1 = 47.0, o E7)
LEAKS = [(15.6, 1.1, 0, 0.6), (19.6, 1.3, 1, 0.6), (39.3, 1.5, 0, 0.55), (46.0, 2.0, 1, 0.5),
         (52.6, 1.2, 0, 0.28)]
BOKEH_LEVEL = [(0, 1.0), (7.5, 1.0), (8.3, 0.35), (23.8, 0.35), (24.2, 0.2), (39.5, 0.2), (40.5, 0.95),
               (47.5, 0.95), (48.2, 0.25), (52, 0.25), (54, 0.7), (67.8, 0.7), (68.2, 1.0), (74, 1.0)]
# purpurina dourada (GoldSnow) só nos trechos calmos: abertura, intervalo do filme e cartão final
SNOW_LEVEL = [(0, 1.0), (7.4, 1.0), (8.0, 0.0), (40.0, 0.0), (40.7, 0.75), (47.0, 0.75), (47.7, 0.0),
              (68.2, 0.0), (69.0, 0.85), (74, 0.85)]
GOLD_SNOW = GoldSnow()


def snow_level(t):
    return float(np.interp(t, *zip(*SNOW_LEVEL)))


def snow_weight(t):
    """Densidade da purpurina por posição (função de arrays x, y) ou None (uniforme). Filme: 30% sobre a fita
    (os fotogramas têm rostos), inteira nas margens. Cartão final: inteira sobre o tijolo escuro do bloco de
    texto e no chão, 12% na faixa das pessoas (y ~760-1330), nenhuma sobre as linhas em versal."""
    if t < 20:
        return None
    if t < 50:
        Mi = cv2.invertAffineTransform(film_M(t))

        def w(x, y):
            u = Mi[0, 0] * x + Mi[0, 1] * y + Mi[0, 2]
            return np.where((u > -12) & (u < FILM_SW + 12), 0.3, 1.0)
        return w
    # cartão final: fora das três linhas em versal (tinta y ~455-640) enquanto elas estão na tela, com borda
    # macia e entrada/saída gradual (o floco some/volta devagar): um pontinho nítido num vão entre letras lê como
    # pontuação no nome da empresa (o mesmo cuidado do quadro 0, sc_intro)
    ko = smooth(seg(t, 68.8, 69.3)) * (1 - smooth(seg(t, 72.3, 72.8)))

    def w_end(x, y):
        wy = np.interp(y, [0, 660, 770, 1330, 1460, H], [1.0, 1.0, 0.12, 0.12, 0.8, 0.8])
        if ko <= 0:
            return wy
        gap = np.where(np.abs(x - W / 2) < 470, np.clip((np.abs(y - 548) - 98) / 16, 0, 1), 1.0)
        return wy * (1 - ko * (1 - gap))
    return w_end

_G = {}


def globals_init():
    if _G:
        return
    _G['bokeh'] = Bokeh()
    _G['confetti'] = [Confetti(24.0, 130, 'cannons', 1), Confetti(48.0, 90, 'cannons', 5),
                      Confetti(48.0, 140, 'rain', 2, inside=0.45), Confetti(58.5, 70, 'burst', 3, center=(540, 900)),
                      Confetti(68.0, 140, 'cannons', 4)]
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((x - W / 2) / (W * 0.75)) ** 2 + ((y - H / 2) / (H * 0.68)) ** 2)
    _G['vig'] = np.clip(1 - 0.42 * r ** 2.4, 0.35, 1)[..., None].astype(np.float32)
    _G['warm'] = np.array([1.015, 1.0, 0.965], np.float32)
    rng = np.random.default_rng(99)
    _G['dither'] = [(rng.random((H, W, 1), np.float32) + rng.random((H, W, 1), np.float32)).astype(np.float32)
                    for _ in range(4)]  # triangular, média 1 = arredondamento + dither


def whip_dir(i):
    """Sentido do whip-pan para a cena i: +1 câmera indo para a direita, -1 para a esquerda.
    'auto' segue a câmera da cena que sai no fim dela (centro do quadro em coords da foto)."""
    s = SCENES[i]
    d = s.get('whip')
    if d != 'auto':
        return d
    if '_whip' not in s:
        d = 1
        st = getattr(SCENES[i - 1]['fn'], 'state', None)
        if st:
            b = SCENES[i - 1]['b']
            (n0, *c0), (n1, *c1) = st(b - 0.25), st(b)
            if n0 == n1:
                p = photo(n1)
                x0 = apply_pt(cv2.invertAffineTransform(cam(p, *c0)), (W / 2, H / 2))[0]
                x1 = apply_pt(cv2.invertAffineTransform(cam(p, *c1)), (W / 2, H / 2))[0]
                if abs(x1 - x0) > 0.5:
                    d = 1 if x1 > x0 else -1
        s['_whip'] = d
    return s['_whip']


def scene_frame(t):
    for i in range(1, len(SCENES)):
        if SCENES[i].get('whip') and abs(t - SCENES[i]['a']) < WHIP_D:
            return whip_pan(SCENES[i - 1]['fn'], SCENES[i]['fn'], t, SCENES[i]['a'], whip_dir(i))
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


FLASH_GAIN = 2.2 * np.array([1.0, 0.975, 0.92], np.float32)   # exposição, levemente quente
FLASH_LIFT = 0.12 * np.array([1.0, 0.94, 0.82], np.float32)    # pretos sobem só um pouco
FLASH_BLOOM, FLASH_BLOOM_THR = 0.55, 0.62  # bloom: força (x fl) e limiar; 1.0 já fica leitoso


def flash_expose(frame, fl):
    """Flash de exposição (frame em 0..1, no lugar). Ganho de exposição 1 + 2.2 fl (levemente
    quente) aplicado como resposta de filme: y = 1 - (1 - lift) (1 - x)^g. Inclinação g nas
    sombras (o quadro clareia de verdade), altas luzes comprimidas rumo ao branco quente sem
    estourar em chapado: rostos e estrutura continuam legíveis no pico, nada de véu creme
    (o antigo lerp para creme apagava o quadro inteiro). Com fl -> 0 vira a identidade."""
    g = 1 + fl * FLASH_GAIN
    np.subtract(1.0, frame, out=frame)
    np.maximum(frame, 1e-6, out=frame)
    np.log(frame, out=frame)
    frame *= g
    np.exp(frame, out=frame)
    frame *= -(1 - fl * FLASH_LIFT)
    frame += 1.0
    # bloom: brilho das altas luzes (1/8 da resolução, sigma ~40 px), em screen, proporcional ao flash
    sm = cv2.resize(frame, (W // 8, H // 8), interpolation=cv2.INTER_AREA)
    sm -= FLASH_BLOOM_THR
    np.maximum(sm, 0, out=sm)
    sm = cv2.GaussianBlur(sm, (0, 0), 5.0)
    sm *= FLASH_BLOOM * fl / (1 - FLASH_BLOOM_THR)
    np.minimum(sm, 1, out=sm)
    b = cv2.resize(sm, (W, H), interpolation=cv2.INTER_LINEAR)
    b *= 1 - frame
    frame += b


LOOP_X = (72.55, 73.9)  # o cartão final (já sem texto, desfocado) funde no quadro 0 (loop sem emenda no Reels);
# começa quando a última legenda do cartão termina de sair (72.65 menos o fim macio): nunca dois blocos de título
# juntos na tela; w = 1 desde 73.9, então o último quadro (2219) é o quadro 0; áudio mudo em 73.9


def render_float(t):
    """Quadro final em float (0..1, antes do dither): cena, partículas, legendas, flashes e acabamento."""
    globals_init()
    frame = scene_frame(t).astype(np.float32, copy=False)
    _G['bokeh'].draw(frame, t, float(np.interp(t, *zip(*BOKEH_LEVEL))))
    lv = snow_level(t)
    if lv > 0.01:  # na abertura as camadas de trás já foram desenhadas por sc_intro (atrás do título)
        GOLD_SNOW.draw(frame, t, lv, layers=(2,) if t < 8.0 else (0, 1, 2), weight=snow_weight(t))
    if 58.5 <= t <= 63.8:
        HERO_SPARK.draw(frame, t)
    for c in CAPTIONS:
        c.draw(frame, t)
    chorus_stars().draw(frame, t)
    for cf in _G['confetti']:
        cf.draw(frame, t)
    for t0, d, sd, pk in LEAKS:
        light_leak(frame, t, t0, d, sd, pk)
    np.clip(frame, 0, None, out=frame)
    fl = flash_amount(t)
    if fl > 0.002:
        np.clip(frame, 0, 1, out=frame)
        flash_expose(frame, fl)
    if 67.9 <= t < 70.0:  # a escala do glock corta o flash do 'SLEIGH!'
        glock_run_stars().draw(frame, t)
    frame *= _G['vig']
    np.clip(frame, 0, 1, out=frame)
    frame -= np.sin(frame * (2 * np.pi)) * (0.32 / (2 * np.pi))
    frame *= _G['warm']
    return frame


def loop_frame():
    """O quadro 0 exatamente como o render o faz (sc_intro(0) + bokeh + acabamento): mudanças futuras na
    abertura entram no loop sozinhas."""
    if 'loop0' not in _G:
        _G['loop0'] = render_float(0.0).copy()
    return _G['loop0']


def render(t, fi=0):
    frame = render_float(t)
    w = smooth(seg(t, *LOOP_X))
    if w > 0:
        frame *= 1 - w
        frame += loop_frame() * w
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
    ap.add_argument('--stills-dir', default=os.path.join(TMP, 'stills'), help='pasta dos --stills')
    ap.add_argument('--stills-fmt', choices=('jpg', 'png'), default='jpg')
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
        os.makedirs(args.stills_dir, exist_ok=True)
        for s in args.stills.split(','):
            t = float(s)
            img = render(t, int(t * FPS))
            fn = os.path.join(args.stills_dir, f't{t:06.2f}.{args.stills_fmt}')
            cv2.imwrite(fn, cv2.cvtColor(img, cv2.COLOR_RGB2BGR),
                        [cv2.IMWRITE_JPEG_QUALITY, 88] if args.stills_fmt == 'jpg' else [])
            print(fn)
        return
    if args.render or args.mux:
        os.makedirs(SAIDA, exist_ok=True)
        os.makedirs(os.path.join(TMP, 'chunks'), exist_ok=True)
        n = args.jobs
        if not args.mux:  # prepara o cache das fotos e do vídeo tratados antes de abrir os trechos
            for nm in photo_names():
                load_photo(nm)
            for tk in CLIP_TAKES:
                clip_take(tk)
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
            # alta qualidade (Instagram/YouTube/guardar); aq-mode=3 dá mais bits aos fundos escuros e lisos
            # (sem blocos de macrobloco nos degradês quase pretos da colagem e do cartão final)
            (args.out, ['-vf', 'null', '-crf', '19', '-maxrate', '14M', '-bufsize', '28M',
                        '-x264-params', 'aq-mode=3', '-b:a', '256k']),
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
                            '-g', '60', '-af', 'alimiter=limit=0.79:attack=2:release=60:level=false:latency=1',
                            '-c:a', 'aac', '-ar', '48000', '-ac', '2'] + COLOR_TAGS + [
                            '-t', f'{DUR:.3f}', '-movflags', '+faststart'] + rest + [out], check=True)
            print('pronto:', out)


if __name__ == '__main__':
    main()
