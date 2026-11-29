"""Gera o projeto HyperFrames (index.html + compositions/*.html) a partir da mesma
linha do tempo do vídeo Python (../video-propaganda/tl.py: cenas, falas alinhadas
pelo Whisper, pancadas, digitação). Rodar de novo sempre que a locução mudar.

Saída editável: cada cena é um arquivo HTML com o próprio timeline GSAP; as legendas
são grupos escritos no HTML (nada é criado por script na hora do render).
"""
import json
import math
import os
import sys

from PIL import ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "video-propaganda"))
import tl  # noqa: E402

W, H, FPS = 1080, 1920, 30
S = tl.SCENES + [tl.DUR]
DUR = tl.DUR
# zona segura dos apps verticais (Reels/TikTok/Shorts)
SX0, SX1, SX1_LOW = 120, 888, 780
SY0, SY1 = 288, 1248

FONT_FILES = {
    ("sg", 700): "space-grotesk-latin-700-normal.woff",
    ("sg", 500): "space-grotesk-latin-500-normal.woff",
    ("jb", 400): "jetbrains-mono-latin-400-normal.woff",
    ("jb", 500): "jetbrains-mono-latin-500-normal.woff",
}
_F = {}


def font(fam, wt, size):
    k = (fam, wt, size)
    if k not in _F:
        _F[k] = ImageFont.truetype(os.path.join(HERE, "assets", "fonts", FONT_FILES[(fam, wt)]), size)
    return _F[k]


def width(text, size, fam="sg", wt=700, track=0.0):
    return font(fam, wt, size).getlength(text) + track * size * max(len(text) - 1, 0)


def fit(lines, maxw, start, lo=40, fam="sg", wt=700, track=-0.03):
    """Maior tamanho (≤ start) em que todas as linhas cabem em maxw."""
    s = start
    while s > lo and max(width(l, s, fam, wt, track) for l in lines) > maxw:
        s -= 2
    return s


FONTFACE = """
@font-face { font-family: 'SG'; font-weight: 700; src: url('assets/fonts/space-grotesk-latin-700-normal.woff') format('woff'); }
@font-face { font-family: 'SG'; font-weight: 500; src: url('assets/fonts/space-grotesk-latin-500-normal.woff') format('woff'); }
@font-face { font-family: 'JB'; font-weight: 400; src: url('assets/fonts/jetbrains-mono-latin-400-normal.woff') format('woff'); }
@font-face { font-family: 'JB'; font-weight: 500; src: url('assets/fonts/jetbrains-mono-latin-500-normal.woff') format('woff'); }
"""

INK = "#0A0A0A"
DARK = "#080B10"
BLUE = "#2E6BFF"


def local(t, k):
    return round(t - S[k], 3)


def words_line(prefix, text, cls="w"):
    out = []
    for i, w in enumerate(text.split(" ")):
        out.append(f'<span class="{cls}" id="{prefix}{i}">{w}</span>')
    return " ".join(out)


def scene(cid, bg, css, body, js, k=None):
    """Monta a cena. Com k: câmera viva (soquinho na batida + tremida nas pancadas),
    camada decorativa colorida (formas, palavra gigante ao fundo, confete, flashes)."""
    deco_html, deco_css, deco_js, front = ("", "", "", "")
    if k is not None:
        deco_html, front, deco_css, deco_js = deco_for(k, cid)
        body = (f'<div id="{cid}-cam" class="abs" style="left:0;top:0;width:{W}px;height:{H}px">'
                f'<div id="{cid}-shk" class="abs" style="left:0;top:0;width:{W}px;height:{H}px;background:{bg}">'
                f'{deco_html}{body}{front}</div></div>')
        js = js + "\n" + deco_js + "\n" + camera_js(k, cid)
    return f"""<template>
<style>
{FONTFACE}
#root {{ position: absolute; inset: 0; overflow: hidden; background: {bg}; font-family: 'SG', sans-serif; }}
.abs {{ position: absolute; }}
.w {{ display: inline-block; }}
.dz {{ position: absolute; }}
{css}
{deco_css}
</style>
<div id="root" data-composition-id="{cid}" data-width="{W}" data-height="{H}">
{body}
</div>
<script>
const tl = gsap.timeline({{ paused: true }});
{js}
window.__timelines["{cid}"] = tl;
</script>
</template>
"""


# ============================================================== energia: câmera, cor, partículas
import random as _random

GROOVE = lambda t: (tl.SCENES[1] <= t < tl.SCENES[5]) or (tl.SLAM["gear"] <= t < tl.SCENES[7] - 2.0)
SLAMS_BY_SCENE = {0: ["inedito"], 1: ["gratis"], 2: ["tile1", "tile2", "tile3"], 3: ["cbs", "ibs", "is"],
                  5: ["strike", "gear"], 6: ["check"], 7: ["logo"]}
POP = ["#FF3D8B", "#FFD23F", "#19D3C5", "#9BFF6A", "#2E6BFF", "#FF5A1F", "#FFFFFF"]


def camera_js(k, cid):
    s0, s1 = S[k], S[k + 1]
    out = []
    # soquinho de câmera em cada batida (grade de 0,5 s = 120 BPM), só nas partes com ritmo
    n0 = math.ceil(s0 / tl.BEAT)
    b = n0
    while b * tl.BEAT < s1 - 0.35:
        t = b * tl.BEAT
        if GROOVE(t) and t - s0 > 0.4:
            amp = 0.02 if b % 4 == 0 else 0.011
            out.append(f'tl.fromTo("#{cid}-cam", {{scale: {1 + amp}}}, {{scale: 1, duration: 0.3, ease: "expo.out", '
                       f'transformOrigin: "50% 42%", immediateRender: false}}, {t - s0:.3f});')
        b += 1
    # tremida amortecida em cada pancada (escala cobre as bordas enquanto treme)
    for name in SLAMS_BY_SCENE.get(k, []):
        t = tl.SLAM[name] - s0
        if not (0 <= t < s1 - s0 - 0.3):
            continue
        r = _random.Random(sum(map(ord, name)))
        sg = lambda: r.choice((-1, 1))
        kf = []
        for amp, sc, du in ((12, 1.035, 0.04), (9, 1.028, 0.05), (6, 1.02, 0.06), (3, 1.01, 0.08)):
            kf.append(f'{{x: {sg() * amp}, y: {sg() * amp * 0.6:.1f}, rotation: {sg() * amp * 0.05:.2f}, scale: {sc}, duration: {du}}}')
        kf.append('{x: 0, y: 0, rotation: 0, scale: 1, duration: 0.14, ease: "power2.out"}')
        out.append(f'tl.to("#{cid}-shk", {{keyframes: [{", ".join(kf)}]}}, {t:.3f});')
    return "\n".join(out)


def confetti(cid, tag, x, y, t, n=46, seed=1, spread=1.0):
    """Explosão determinística com gravidade (técnica do bloco "confetti" do catálogo)."""
    r = _random.Random(seed)
    html, js = [], []
    for i in range(n):
        a = r.uniform(-math.pi * 0.95, -math.pi * 0.05)
        v = r.uniform(380, 860) * spread
        vx, vy = math.cos(a) * v, math.sin(a) * v
        w, h = r.choice(((14, 24), (18, 18), (10, 30), (20, 12)))
        col = POP[i % len(POP)]
        rad = "50%" if i % 5 == 0 else "3px"
        pid = f"{cid}-{tag}{i}"
        html.append(f'<div id="{pid}" class="dz" data-layout-ignore style="left:{x - w / 2:.0f}px;top:{y - h / 2:.0f}px;'
                    f'width:{w}px;height:{h}px;background:{col};border-radius:{rad};opacity:0"></div>')
        rot = r.uniform(240, 900) * r.choice((-1, 1))
        js.append(f'tl.set("#{pid}", {{opacity: 1}}, {t:.3f});')
        js.append(f'tl.fromTo("#{pid}", {{x: 0, y: 0, rotation: 0, scale: 0.4}}, {{keyframes: ['
                  f'{{x: {vx * 0.45:.0f}, y: {vy * 0.45:.0f}, rotation: {rot * 0.3:.0f}, scale: 1, duration: 0.32, ease: "power3.out"}}, '
                  f'{{x: {vx * 0.75:.0f}, y: {vy * 0.45 + 520:.0f}, rotation: {rot:.0f}, duration: 1.25, ease: "power1.in"}}]}}, {t:.3f});')
        js.append(f'tl.to("#{pid}", {{opacity: 0, duration: 0.3}}, {t + 1.3:.3f});')
    return "".join(html), "\n".join(js)


def flash(cid, tag, t, color, peak=0.85):
    fid = f"{cid}-{tag}"
    return (f'<div id="{fid}" class="dz" data-layout-ignore style="left:0;top:0;width:{W}px;height:{H}px;background:{color};opacity:0"></div>',
            f'tl.fromTo("#{fid}", {{opacity: {peak}}}, {{opacity: 0, duration: 0.18, ease: "power2.out", immediateRender: false}}, {t:.3f});')


# formas por cena: (tipo, cor, cx, cy, tamanho, entrada local, giro em graus/s)
SHAPES = {
    0: [("circle", "#FF3D8B", 880, 1560, 300, 0.1, 0), ("square", "#FFD23F", 200, 1470, 230, 0.25, 22),
        ("ring", "#0A0A0A", 640, 1760, 180, 0.4, 0), ("circle", "#FFD23F", 960, 170, 120, 0.55, 0)],
    1: [("circle", BLUE, 900, 1580, 340, 0.2, 0), ("ring", "#19D3C5", 230, 1500, 220, 0.4, 0),
        ("square", "#FF3D8B", 560, 1760, 120, 0.6, -30), ("circle", "#FF3D8B", 150, 180, 70, 0.8, 0)],
    2: [("circle", "#E8322E", 230, 1540, 300, 0.15, 0), ("square", BLUE, 760, 1480, 240, 0.3, 18),
        ("tri", "#FFD23F", 560, 1760, 260, 0.45, -12), ("circle", "#0A0A0A", 960, 190, 90, 0.6, 0)],
    3: [("circle", "#0A0A0A", 860, 1580, 320, 0.15, 0), ("square", "#E8322E", 220, 1520, 200, 0.3, 26),
        ("ring", "#FFFFFF", 560, 1780, 200, 0.45, 0), ("circle", "#E8322E", 980, 210, 100, 0.6, 0)],
    4: [("square", "#9BFF6A", 180, 1480, 90, 0.2, 0), ("square", "#9BFF6A", 300, 1580, 60, 0.35, 0),
        ("square", "#19D3C5", 880, 1540, 140, 0.5, 15), ("ring", "#9BFF6A", 640, 1760, 220, 0.65, 0),
        ("square", "#9BFF6A", 960, 170, 50, 0.8, 0)],
    5: [("stripe", "#FFFFFF", 540, 1520, 1500, 0.1, 0), ("stripe", "#0A0A0A", 540, 1680, 1500, 0.2, 0),
        ("circle", "#FFD23F", 920, 1820, 200, 0.35, 0)],
    6: [("circle", "#FFD23F", 880, 1560, 300, 0.2, 0), ("square", "#FF3D8B", 210, 1500, 210, 0.35, -20),
        ("ring", "#FFFFFF", 560, 1770, 200, 0.5, 0), ("circle", "#FF3D8B", 960, 180, 90, 0.65, 0)],
    7: [("bar", "#48A3EA", 540, 1500, 900, 0.9, 0), ("bar", "#EBEEF5", 540, 1610, 700, 1.0, 0),
        ("bar", "#2E6BFF", 540, 1720, 820, 1.1, 0)],
}
BG_WORD = {0: ("CÓDIGO", "#F26128"), 1: ("GITHUB", "#10151D"), 2: ("MIT", "#E9E6DC"), 3: ("CBS IBS IS", "#F7C934"),
           4: ("&lt;/&gt;", "#11281A"), 5: ("NÃO É APP", "#D52B27"), 6: ("= = =", "#3A76FF"), 7: ("", "")}


def deco_for(k, cid):
    s0, s1 = S[k], S[k + 1]
    d = s1 - s0
    html, front, js, css = [], [], [], ""
    word, wcol = BG_WORD.get(k, ("", ""))
    if word:
        wid = f"{cid}-bgw"
        html.append(f'<div id="{wid}" class="dz" data-layout-ignore aria-hidden="true" style="left:0;top:1230px;'
                    f'white-space:nowrap;font-size:560px;font-weight:700;letter-spacing:-0.05em;line-height:1;color:{wcol}">'
                    f'{word} {word}</div>')
        js.append(f'tl.fromTo("#{wid}", {{x: 60}}, {{x: -620, duration: {d:.3f}, ease: "none"}}, 0);')
    for i, (kind, col, cx, cy, sz, t0, spin) in enumerate(SHAPES.get(k, [])):
        sid = f"{cid}-sh{i}"
        if kind == "circle":
            st = f"width:{sz}px;height:{sz}px;border-radius:50%;background:{col}"
            w, h = sz, sz
        elif kind == "ring":
            st = f"width:{sz}px;height:{sz}px;border-radius:50%;border:{max(sz // 9, 14)}px solid {col}"
            w, h = sz, sz
        elif kind == "square":
            st = f"width:{sz}px;height:{sz}px;background:{col}"
            w, h = sz, sz
        elif kind == "tri":
            st = (f"width:0;height:0;border-left:{sz // 2}px solid transparent;border-right:{sz // 2}px solid transparent;"
                  f"border-bottom:{int(sz * 0.87)}px solid {col}")
            w, h = sz, int(sz * 0.87)
        elif kind == "stripe":
            st = f"width:{sz}px;height:90px;background:{col}"
            w, h = sz, 90
        else:  # bar (barras do logo)
            st = f"width:{sz}px;height:70px;background:{col};clip-path:polygon(6% 0,100% 0,94% 100%,0 100%)"
            w, h = sz, 70
        html.append(f'<div id="{sid}" class="dz" data-layout-ignore style="left:{cx - w / 2:.0f}px;top:{cy - h / 2:.0f}px;{st}"></div>')
        if kind == "stripe":
            js.append(f'tl.fromTo("#{sid}", {{x: {-1400 if i % 2 == 0 else 1400}, rotation: -8}}, '
                      f'{{x: 0, rotation: -8, duration: 0.6, ease: "expo.out"}}, {t0});')
            js.append(f'tl.to("#{sid}", {{x: {-120 if i % 2 == 0 else 120}, duration: {max(d - t0 - 0.6, 0.1):.3f}, ease: "none"}}, {t0 + 0.6:.3f});')
        elif kind == "bar":
            js.append(f'tl.fromTo("#{sid}", {{x: {-1100 if i % 2 == 0 else 1100}}}, {{x: 0, duration: 0.7, ease: "expo.out"}}, '
                      f'{local(tl.SLAM["logo"], k) + t0 - 0.9:.3f});')
        else:
            js.append(f'tl.fromTo("#{sid}", {{scale: 0}}, {{scale: 1, duration: 0.55, ease: "back.out(1.8)"}}, {t0});')
            if spin:
                js.append(f'tl.to("#{sid}", {{rotation: {spin * d:.0f}, duration: {d:.3f}, ease: "none"}}, 0);')
            else:  # pulsa no tempo da música (a cada compasso)
                b = math.ceil((s0 + t0 + 0.6) / tl.BAR) * tl.BAR
                while b < s1 - 0.4:
                    js.append(f'tl.fromTo("#{sid}", {{scale: 1.12}}, {{scale: 1, duration: 0.4, ease: "expo.out", immediateRender: false}}, {b - s0:.3f});')
                    b += tl.BAR
    # confete e flashes nas pancadas certas
    burst = {0: [("inedito", None, None, "#FFFFFF")], 1: [("gratis", 500, 420, "#19D3C5")],
             3: [("cbs", None, None, "#FFFFFF"), ("ibs", None, None, "#FFFFFF"), ("is", None, None, "#FFFFFF")],
             5: [("gear", None, None, "#FFB020")], 6: [("check", 450, 1020, "#9BFF6A")], 7: [("logo", 450, 420, "#2E6BFF")]}
    for name, x, y, fcol in burst.get(k, []):
        t = tl.SLAM[name] - s0
        fh, fj = flash(cid, f"fl{name}", t, fcol, 0.55 if fcol == "#FFFFFF" else 0.7)
        front.append(fh)
        js.append(fj)
        if x is not None:
            ch, cj = confetti(cid, f"cf{name}", x, y, t + 0.02, seed=sum(map(ord, name)), spread=1.1 if k == 7 else 1.0)
            front.append(ch)
            js.append(cj)
    return "".join(html), "".join(front), css, "\n".join(js)


def blur_words(sel_prefix, n, t0, gap=0.067, dur=0.16, blur=6):
    return "\n".join(
        f'tl.fromTo("#{sel_prefix}{i}", {{opacity: 0, filter: "blur({blur}px)"}}, '
        f'{{opacity: 1, filter: "blur(0px)", duration: {dur}, ease: "power2.out"}}, {t0 + i * gap:.3f});'
        for i in range(n))


# ============================================================== A — gancho
def scene_a():
    k = 0
    d = S[1] - S[0]
    lines = ["A Receita", "Federal", "abriu o", "código."]
    sz = fit(lines, SX1 - SX0, 150)
    word = "Inédito."
    wsz = fit([word], SX1 - SX0, 150)
    lh = 0.95
    btop = int(320 + len(lines) * lh * sz + 16)
    bh = int(wsz * 1.22)
    ti = local(tl.SLAM["inedito"], k)
    css = f"""
#a-title {{ left: {SX0}px; top: 320px; color: {INK}; font-weight: 700; font-size: {sz}px; line-height: {lh}; letter-spacing: -0.04em; }}
#a-band {{ left: 0; top: {btop}px; width: {W}px; height: {bh}px; background: {INK}; }}
#a-word {{ left: {SX0}px; top: {btop + int(bh * 0.08)}px; color: #FF5A1F; font-weight: 700; font-size: {wsz}px; line-height: 1; letter-spacing: -0.04em; }}
#a-flood {{ left: 0; top: 0; width: {W}px; height: {H}px; background: {DARK}; }}
"""
    body = "<div id=\"a-title\" class=\"abs\">" + "".join(f'<div id="a-l{i}">{l}</div>' for i, l in enumerate(lines)) + "</div>" + f"""
<div id="a-band" class="abs"></div>
<div id="a-word" class="abs">{word}</div>
<div id="a-flood" class="abs"></div>
"""
    js = f"""
// quadro 0 já traz o gancho (capa): o título assenta e a notícia escurece até o preto
tl.fromTo("#a-title", {{scale: 1.05, transformOrigin: "0% 0%"}}, {{scale: 1, duration: 1.1, ease: "expo.out"}}, 0);
tl.fromTo(["#a-l2", "#a-l3"], {{color: "#8A2E0A"}}, {{color: "{INK}", duration: 0.5, ease: "power2.out"}}, 0.35);
// pancada "inédito": a faixa preta abre do centro e a palavra entra por máscara
tl.fromTo("#a-band", {{scaleY: 0}}, {{scaleY: 1, duration: 0.32, ease: "expo.out"}}, {ti});
tl.fromTo("#a-word", {{clipPath: "inset(0 100% 0 0)"}}, {{clipPath: "inset(0 0% 0 0)", duration: 0.34, ease: "power3.out"}}, {ti + 0.08:.3f});
// a faixa vira o mundo seguinte (escuro)
tl.to("#a-word", {{opacity: 0, filter: "blur(10px)", duration: 0.18, ease: "power2.in"}}, {d - 0.6:.3f});
gsap.set("#a-flood", {{opacity: 0}});
tl.set("#a-flood", {{opacity: 1}}, {d - 0.56:.3f});
tl.fromTo("#a-flood", {{clipPath: "inset({btop}px 0px {H - btop - bh}px 0px)"}}, {{clipPath: "inset(0px 0px 0px 0px)", duration: 0.55, ease: "power2.inOut"}}, {d - 0.55:.3f});
"""
    return scene("sa", "#FF5A1F", css, body, js, k=0)


# ============================================================== B — GitHub
REPO_ICON = ('<svg width="34" height="34" viewBox="0 0 16 16"><path fill="#9AA4B2" d="M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 '
             '.75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 '
             '11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8ZM5 12.25a.25.25 0 0 1 .25-.25h3.5a.25.25 0 0 1 .25.25v3.25a.25.25 0 0 1'
             '-.4.2l-1.45-1.087a.249.249 0 0 0-.3 0L5.4 15.7a.25.25 0 0 1-.4-.2Z"/></svg>')
LAW_ICON = ('<svg width="26" height="26" viewBox="0 0 16 16"><path fill="#9AA4B2" d="M8.75.75V2h.985c.304 0 .603.08.867.231l1.29.736c.038.022.08.033.124.033h2.234a.75.75 0 0 1 0 1.5h-.427l2.111 4.692a.75.75 0 0 1-.154.838l-.53-.53.529.531-.001.002-.002.002-.006.006-.006.005-.01.01-.045.04c-.21.176-.441.327-.686.45C14.556 10.78 13.88 11 13 11a4.498 4.498 0 0 1-2.023-.454 3.544 3.544 0 0 1-.686-.45l-.045-.04-.016-.015-.006-.006-.004-.004v-.001a.75.75 0 0 1-.154-.838L12.178 4.5h-.162c-.305 0-.604-.079-.868-.231l-1.29-.736a.245.245 0 0 0-.124-.033H8.75V13h2.5a.75.75 0 0 1 0 1.5h-6.5a.75.75 0 0 1 0-1.5h2.5V3.5h-.984a.245.245 0 0 0-.124.033l-1.289.737c-.265.15-.564.23-.869.23h-.162l2.112 4.692a.75.75 0 0 1-.154.838l-.53-.53.529.531-.001.002-.002.002-.006.006-.016.015-.045.04c-.21.176-.441.327-.686.45C4.556 10.78 3.88 11 3 11a4.498 4.498 0 0 1-2.023-.454 3.544 3.544 0 0 1-.686-.45l-.045-.04-.016-.015-.006-.006-.004-.004v-.001a.75.75 0 0 1-.154-.838L2.178 4.5H1.75a.75.75 0 0 1 0-1.5h2.234a.249.249 0 0 0 .125-.033l1.288-.737c.265-.15.564-.23.869-.23h.984V.75a.75.75 0 0 1 1.5 0Zm2.945 8.477c.285.135.718.273 1.305.273s1.02-.138 1.305-.273L13 6.327Zm-10 0c.285.135.718.273 1.305.273s1.02-.138 1.305-.273L3 6.327Z"/></svg>')


def scene_b():
    k = 1
    d = S[2] - S[1]
    lines = ["O código", "oficial está", "no GitHub."]
    sz = fit(lines, SX1 - SX0, 170)
    g = "De graça."
    gsz = fit([g], SX1 - SX0 - 72, 170)
    tg = local(tl.GITHUB_T, k)
    tf = local(tl.SLAM["gratis"], k)
    repo = "calculadora-rtc-regime-regular"
    ctop = int(320 + len(lines) * 1.0 * sz + 40)
    rsz = fit([repo], 660 - 64 - 34 - 20, 30, lo=28, fam="jb", wt=500, track=0)
    css = f"""
#b-all {{ left: 0; top: 0; width: {W}px; height: {H}px; }}
#b-title {{ left: {SX0}px; top: 320px; color: #F2F4F7; font-size: {sz}px; line-height: 1.0; letter-spacing: -0.04em; font-weight: 700; }}
#b-card {{ left: {SX0}px; top: {ctop}px; width: 660px; background: #11161E; border: 2px solid #283140; border-radius: 14px; padding: 30px 30px 32px; }}
#b-row1 {{ display: flex; align-items: center; gap: 16px; white-space: nowrap; }}
#b-repo {{ font-family: 'JB', monospace; font-weight: 500; font-size: {rsz}px; color: #79A6FF; }}
#b-pub {{ margin-left: auto; font-size: 28px; color: #9AA4B2; border: 2px solid #3A4352; border-radius: 999px; padding: 2px 16px; font-weight: 500; }}
#b-desc {{ margin-top: 20px; font-size: 30px; color: #D5DAE1; font-weight: 500; line-height: 1.25; }}
#b-lic {{ margin-top: 18px; display: flex; align-items: center; gap: 12px; font-size: 28px; color: #9AA4B2; font-weight: 500; }}
#b-free {{ left: {SX0}px; top: 340px; padding: 18px 36px 26px; background: {BLUE}; color: #FFFFFF; font-size: {gsz}px; font-weight: 700; letter-spacing: -0.04em; line-height: 1; }}
"""
    t = "".join(f'<div>{words_line(f"b-w{i}_", l)}</div>' for i, l in enumerate(lines))
    body = f"""
<div id="b-all" class="abs">
  <div id="b-title" class="abs">{t}</div>
  <div id="b-card" class="abs" data-ui="true">
    <div id="b-row1">{REPO_ICON}<span id="b-repo">{repo}</span></div>
    <div id="b-desc">Calculadora de Tributos<br>Receita Federal + Serpro</div>
    <div id="b-lic">{LAW_ICON}<span>MIT license</span><span id="b-pub">Public</span></div>
  </div>
  <div id="b-free" class="abs">{g}</div>
</div>
"""
    js = []
    n = 0
    for i, l in enumerate(lines):
        js.append(blur_words(f"b-w{i}_", len(l.split()), 0.02 + n * 0.067))
        n += len(l.split())
    js = "\n".join(js) + f"""
// o cartão do repositório chega com borrão de movimento (whip vertical)
tl.fromTo("#b-card", {{y: 260, opacity: 0, filter: "blur(14px)"}}, {{y: 0, opacity: 1, filter: "blur(0px)", duration: 0.7, ease: "expo.out"}}, 0.55);
// "No GitHub": o nome do repositório acende
tl.fromTo("#b-repo", {{color: "#79A6FF"}}, {{color: "#FFFFFF", duration: 0.25, ease: "power2.out"}}, {tg});
tl.to("#b-repo", {{color: "#79A6FF", duration: 0.6, ease: "power2.inOut"}}, {tg + 0.9:.3f});
// "De graça": carimbo azul sobre o canto do cartão (mola no tamanho, nunca na opacidade)
tl.to("#b-title", {{opacity: 0, filter: "blur(10px)", duration: 0.15, ease: "power2.in"}}, {tf - 0.12:.3f});
tl.fromTo("#b-free", {{opacity: 0}}, {{opacity: 1, duration: 0.06}}, {tf});
tl.fromTo("#b-free", {{scale: 1.6, rotation: -10, transformOrigin: "50% 50%"}}, {{scale: 1, rotation: -3, duration: 0.45, ease: "back.out(1.4)"}}, {tf});
// saída em whip para cima
tl.to("#b-all", {{y: -300, filter: "blur(16px)", opacity: 0, duration: 0.3, ease: "power3.in"}}, {d - 0.3:.3f});
"""
    return scene("sb", DARK, css, body, js, k=1)


# ============================================================== C — aberto
MIT = ("Permission is hereby granted, free of charge, to any person obtaining a copy of "
       "this software and associated documentation files (the “Software”), to deal in the "
       "Software without restriction, including without limitation the rights to use, copy, "
       "modify, merge, publish, distribute, sublicense…")


def scene_c():
    k = 2
    d = S[3] - S[2]
    lines = ["Código aberto.", "Licença MIT.", "Qualquer dev", "pode usar."]
    sz = fit(lines, SX1 - SX0, 160)
    t1, t2, t3 = (local(tl.SLAM[x], k) for x in ("tile1", "tile2", "tile3"))
    css = f"""
#c-all {{ left: 0; top: 0; width: {W}px; height: {H}px; }}
.c-l {{ position: absolute; left: {SX0}px; color: #D6D2C6; font-size: {sz}px; font-weight: 700; letter-spacing: -0.035em; line-height: 1; }}
#c-1 {{ top: 320px; }} #c-2 {{ top: {320 + int(sz * 1.08)}px; }} #c-3 {{ top: {320 + int(sz * 2.16)}px; }} #c-4 {{ top: {320 + int(sz * 3.16)}px; }}
#c-lic {{ left: {SX0}px; top: {320 + int(sz * 4.35)}px; width: {SX1_LOW - SX0}px; color: {INK}; font-size: 25px; line-height: 1.38; font-weight: 500; }}
#c-flood {{ left: 0; top: 0; width: {W}px; height: {H}px; background: #FFD23F; }}
"""
    body = f"""
<div id="c-all" class="abs">
  <div id="c-1" class="c-l">{lines[0]}</div>
  <div id="c-2" class="c-l">{words_line("c-2w", lines[1])}</div>
  <div id="c-3" class="c-l">{words_line("c-3w", lines[2])}</div>
  <div id="c-4" class="c-l">{words_line("c-4w", lines[3])}</div>
  <div id="c-lic" class="abs">{MIT}</div>
</div>
<div id="c-flood" class="abs"></div>
"""
    js = f"""
// chega do whip: sobe já borrado e assenta
tl.fromTo("#c-all", {{y: 300, filter: "blur(14px)"}}, {{y: 0, filter: "blur(0px)", duration: 0.35, ease: "expo.out"}}, 0);
// cada afirmação na hora em que é falada; a anterior recua de tom
tl.fromTo("#c-1", {{color: "#D6D2C6"}}, {{color: "{INK}", duration: 0.2, ease: "power2.out"}}, {t1});
{chr(10).join(f'tl.fromTo("#c-2w{i}", {{color: "#D6D2C6"}}, {{color: "{INK}", duration: 0.12}}, {t2 + i * 0.09:.3f});' for i in range(2))}
tl.to("#c-1", {{color: "#7E7A70", duration: 0.3}}, {t2});
{chr(10).join(f'tl.fromTo("#c-{r}w{i}", {{color: "#D6D2C6"}}, {{color: "{INK}", duration: 0.12}}, {t3 + (r - 3) * 0.2 + i * 0.09:.3f});' for r in (3, 4) for i in range(2))}
tl.to("#c-2", {{color: "#7E7A70", duration: 0.3}}, {t3});
// o texto real da licença MIT aparece linha a linha, como material
tl.fromTo("#c-lic", {{clipPath: "inset(0 0 100% 0)", opacity: 0.0}}, {{clipPath: "inset(0 0 0% 0)", opacity: 0.55, duration: 0.9, ease: "power2.out"}}, {t2 + 0.3:.3f});
// inundação de cor: o amarelo da próxima cena sobe por baixo
gsap.set("#c-flood", {{opacity: 0}});
tl.set("#c-flood", {{opacity: 1}}, {d - 0.46:.3f});
tl.fromTo("#c-flood", {{clipPath: "inset(100% 0 0 0)"}}, {{clipPath: "inset(0% 0 0 0)", duration: 0.45, ease: "power2.inOut"}}, {d - 0.45:.3f});
"""
    return scene("sc", "#F2F0EA", css, body, js, k=2)


# ============================================================== D — tributos
ROWS = [("CBS", ["Contribuição sobre", "Bens e Serviços"], "Federal"),
        ("IBS", ["Imposto sobre Bens", "e Serviços"], "Estados e municípios"),
        ("IS", ["Imposto", "Seletivo"], "Saúde e meio ambiente")]


def scene_d():
    k = 3
    d = S[4] - S[3]
    title = "Os novos tributos"
    tsz = fit([title], SX1 - SX0, 104)
    times = [local(tl.SLAM[x], k) for x in ("cbs", "ibs", "is")]
    sig = 200
    top0, rh = 470, 236
    css = f"""
#d-title {{ left: {SX0}px; top: 318px; color: {INK}; font-size: {tsz}px; font-weight: 700; letter-spacing: -0.03em; }}
.d-sig {{ position: absolute; left: {SX0}px; color: {INK}; font-size: {sig}px; font-weight: 700; letter-spacing: -0.05em; line-height: 1; }}
.d-desc {{ position: absolute; left: 520px; color: {INK}; font-size: 34px; line-height: 1.18; font-weight: 700; }}
.d-tag {{ display: block; max-width: 250px; margin-top: 10px; font-size: 28px; font-weight: 500; color: #4A3B00; }}
#d-zoom {{ left: 0; top: 0; width: {W}px; height: {H}px; background: {INK}; }}
"""
    body = [f'<div id="d-title" class="abs">{words_line("d-t", title)}</div>']
    js = [blur_words("d-t", 3, 0.02)]
    for i, ((s_, desc, tag), ts) in enumerate(zip(ROWS, times)):
        top = top0 + i * rh
        body.append(f'<div id="d-s{i}" class="d-sig" style="top:{top}px">{s_}</div>')
        body.append(f'<div id="d-d{i}" class="d-desc" style="top:{top + 30}px">{"<br>".join(desc)}'
                    f'<span class="d-tag">{tag}</span></div>')
        js.append(f'tl.fromTo("#d-s{i}", {{opacity: 0}}, {{opacity: 1, duration: 0.05}}, {ts});')
        js.append(f'tl.fromTo("#d-s{i}", {{scale: 2.3, transformOrigin: "20% 60%"}}, '
                  f'{{scale: 1, duration: 0.42, ease: "back.out(1.3)"}}, {ts});')
        js.append(f'tl.fromTo("#d-d{i}", {{opacity: 0, filter: "blur(6px)"}}, '
                  f'{{opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power2.out"}}, {ts + 0.2:.3f});')
        if i > 0:
            js.append(f'tl.to("#d-s{i - 1}", {{opacity: 0.4, duration: 0.25}}, {ts});')
    body.append('<div id="d-zoom" class="abs"></div>')
    # zoom através do "IS": a letra cresce até virar o fundo escuro da próxima cena
    js.append(f'tl.to(["#d-title", "#d-s0", "#d-d0", "#d-s1", "#d-d1", "#d-d2"], {{opacity: 0, duration: 0.15, ease: "power2.in"}}, {d - 0.27:.3f});')
    js.append(f'tl.to("#d-s2", {{scale: 16, transformOrigin: "34% 52%", duration: 0.42, ease: "power3.in"}}, {d - 0.42:.3f});')
    js.append('gsap.set("#d-zoom", {opacity: 0});')
    js.append(f'tl.set("#d-zoom", {{opacity: 1}}, {d - 0.1:.3f});')
    css += ""
    return scene("sd", "#FFD23F", css, "\n".join(body), "\n".join(js), k=3)


# ============================================================== E — terminal
def scene_e():
    k = 4
    d = S[5] - S[4]
    l1, l2 = "Uma calculadora", "para cada caso."
    sz = fit([l1, l2], SX1 - SX0, 150)
    ttop = int(320 + 2 * 1.02 * sz + 36)
    mono = 28
    cw = font("jb", 400, mono).getlength("a")
    css = f"""
#e-dip {{ left: 0; top: 0; width: {W}px; height: {H}px; background: {INK}; }}
#e-title {{ left: {SX0}px; top: 320px; color: #E8FFE0; font-size: {sz}px; font-weight: 700; letter-spacing: -0.03em; line-height: 1.02; }}
#e-term {{ left: {SX0}px; top: {ttop}px; width: {SX1_LOW - SX0}px; height: {1110 - ttop}px; background: #07110A; border: 2px solid #24452F; border-radius: 14px; }}
#e-bar {{ height: 58px; border-bottom: 2px solid #1A3323; position: relative; }}
.e-dot {{ position: absolute; top: 21px; width: 16px; height: 16px; border-radius: 50%; }}
#e-tt {{ position: absolute; width: 100%; text-align: center; top: 12px; font-family: 'JB'; font-size: 28px; color: #6F9A7B; }}
.e-line {{ position: absolute; left: 30px; font-family: 'JB', monospace; font-size: {mono}px; white-space: pre; color: #E8FFE0; }}
.e-num {{ color: #4F7A5C; }}
.e-name {{ display: inline-block; overflow: hidden; vertical-align: bottom; }}
.e-com {{ color: #8FB79A; }}
.e-com b {{ color: #9BFF6A; font-weight: 400; }}
.e-cur {{ position: absolute; width: {cw:.1f}px; height: 34px; background: #9BFF6A; }}
"""
    body = [f'<div id="e-title" class="abs"><div id="e-l1">{l1}</div><div id="e-l2" style="color:#9BFF6A">{l2}</div></div>',
            '<div id="e-term" class="abs" data-ui="true"><div id="e-bar">'
            '<span class="e-dot" style="left:24px;background:#FF5F56"></span>'
            '<span class="e-dot" style="left:50px;background:#FFBD2E"></span>'
            '<span class="e-dot" style="left:76px;background:#27C93F"></span>'
            '<span id="e-tt">terminal</span></div>']
    js = []
    js.append('tl.fromTo("#e-title", {opacity: 0, filter: "blur(8px)"}, {opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power2.out"}, 0.02);')
    js.append('tl.fromTo("#e-term", {opacity: 0, y: 40}, {opacity: 1, y: 0, duration: 0.6, ease: "expo.out"}, 0.2);')
    cursor_pos = []  # (t_local, x, y) cursor jumps
    for i, (num, name, comment) in enumerate(tl.REPOS):
        y = 96 + i * 150
        ts = local(tl.TYPE_T[i], k)
        n = len(name)
        body.append(f'<div class="e-line" id="e-n{i}" style="top:{y}px"><span class="e-num">{num} </span>'
                    f'<span class="e-name" id="e-nm{i}" style="width:0px">{name}</span></div>')
        body.append(f'<div class="e-line e-com" id="e-c{i}" style="top:{y + 44}px"><b>//</b>{comment[2:]}</div>')
        js.append(f'tl.fromTo("#e-n{i}", {{opacity: 0}}, {{opacity: 1, duration: 0.01}}, {ts:.3f});')
        js.append(f'tl.fromTo("#e-nm{i}", {{width: 0}}, {{width: {n * cw:.1f}, duration: {tl.TYPE_DUR}, ease: "steps({n})"}}, {ts:.3f});')
        done = ts + tl.TYPE_DUR
        js.append(f'tl.fromTo("#e-c{i}", {{opacity: 0, y: 12}}, {{opacity: 1, y: 0, duration: 0.3, ease: "expo.out"}}, {done + 0.05:.3f});')
        js.append(f'tl.fromTo("#e-n{i}", {{color: "#E8FFE0"}}, {{color: "#9BFF6A", duration: 0.15}}, {done:.3f});')
        js.append(f'tl.to("#e-n{i}", {{color: "#E8FFE0", duration: 0.6}}, {done + 0.3:.3f});')
        x0 = 30 + 3 * cw
        cursor_pos.append((ts, x0, y, n * cw, tl.TYPE_DUR, n))
    for i in range(3):
        body.append(f'<div class="e-cur" id="e-cur" style="left:{30 + 3 * cw:.1f}px;top:{96 + 4}px"></div>' if i == 0 else "")
    body.append('</div>')
    body.append('<div id="e-dip" class="abs"></div>')
    # cursor: acompanha a digitação; depois pisca no tempo (aceso na 1ª metade de cada batida)
    js.append('gsap.set("#e-cur", {opacity: 0});')
    js.append(f'tl.set("#e-cur", {{opacity: 1}}, 0.5);')
    for i, (ts, x0, y, wpx, dur, n) in enumerate(cursor_pos):
        js.append(f'tl.set("#e-cur", {{x: 0, y: {y - 96}}}, {ts - 0.01:.3f});')
        js.append(f'tl.fromTo("#e-cur", {{x: 0}}, {{x: {wpx:.1f}, duration: {dur}, ease: "steps({n})"}}, {ts:.3f});')
        nxt = cursor_pos[i + 1][0] if i + 1 < len(cursor_pos) else d - 0.3
        # pisca enquanto espera a próxima linha
        bt = math.ceil((ts + dur + 0.05) / 0.5) * 0.5
        while bt < nxt - 0.05:
            js.append(f'tl.set("#e-cur", {{opacity: 0}}, {bt + 0.25:.3f});')
            js.append(f'tl.set("#e-cur", {{opacity: 1}}, {min(bt + 0.5, nxt - 0.02):.3f});')
            bt += 0.5
    # entrada: sai do preto do zoom; saída: corte com mergulho (escurece 40% por 3 quadros)
    js.append('tl.fromTo("#e-dip", {opacity: 1}, {opacity: 0, duration: 0.3, ease: "power2.out"}, 0);')
    js.append(f'tl.to("#e-dip", {{opacity: 0.4, duration: 0.01}}, {d - 0.1:.3f});')
    return scene("se", "#0D1F14", css, "\n".join(body), "\n".join(js), k=4)


# ============================================================== F — não é app / motor
def gear_path(cx, cy, size, teeth, phase=0.0, root=0.74, tip=0.94):
    pts = []
    n = teeth * 4
    R = size / 2
    for i in range(n):
        a = phase + 2 * math.pi * i / n
        r = tip if (i % 4) in (1, 2) else root
        da = (math.pi / n) * (0.25 if (i % 4) == 1 else -0.25 if (i % 4) == 2 else 0)
        pts.append((cx + math.cos(a + da) * r * R, cy + math.sin(a + da) * r * R))
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + " Z"
    # furo central (regra evenodd)
    ri = 0.30 * R
    d += f" M{cx + ri:.1f},{cy:.1f} A{ri:.1f},{ri:.1f} 0 1 0 {cx - ri:.1f},{cy:.1f} A{ri:.1f},{ri:.1f} 0 1 0 {cx + ri:.1f},{cy:.1f} Z"
    return d


def scene_f():
    k = 5
    d = S[6] - S[5]
    tn = local(tl.NAO_T, k)
    tsk = local(tl.SLAM["strike"], k)
    tg = local(tl.SLAM["gear"], k)
    tsis = local(tl.SISTEMA_T, k)
    l1, l2 = "Não é um", "aplicativo."
    sz = fit([l1, l2], SX1 - SX0, 156)
    m1, m2 = "O motor oficial", "de cálculo."
    msz = fit([m1, m2], SX1 - SX0, 112)
    s1, s2 = 430, 223                       # engrenagens (o par engrena: 12 e 6 dentes)
    c1 = (390, 890)
    r1, r2 = 0.84 * s1 / 2, 0.84 * s2 / 2
    th = math.radians(-42)
    c2 = (c1[0] + (r1 + r2) * math.cos(th), c1[1] + (r1 + r2) * math.sin(th))
    a1 = th - 2 * math.pi * 3.5 / 48
    a2 = th + math.pi - 2 * math.pi * 1.5 / 24
    g1 = gear_path(0, 0, s1, 12, a1)
    g2 = gear_path(0, 0, s2, 6, a2)
    w_app = width(l2, sz)
    css = f"""
#f-att {{ left: {SX0}px; top: 320px; color: #FFFFFF; font-size: 120px; font-weight: 700; letter-spacing: -0.02em; }}
#f-t {{ left: {SX0}px; top: 480px; color: #FFFFFF; font-size: {sz}px; font-weight: 700; letter-spacing: -0.035em; line-height: 1; }}
#f-strike {{ left: {SX0 - 8}px; top: {480 + int(sz * 1.0 + sz * 0.5)}px; width: {w_app + 16:.0f}px; height: 26px; background: {INK}; }}
#f-dark {{ left: 0; top: 0; width: {W}px; height: {H}px; background: {INK}; }}
#f-m {{ left: {SX0}px; top: 320px; color: #FFFFFF; font-size: {msz}px; font-weight: 700; letter-spacing: -0.03em; line-height: 1.02; }}
#f-gears {{ left: 0; top: 0; width: {W}px; height: {H}px; }}
.f-side {{ position: absolute; background: #FFB020; }}
#f-lab {{ left: 130px; top: 538px; color: #FFB020; font-size: 30px; font-weight: 700; }}
#f-iris {{ left: 0; top: 0; width: {W}px; height: {H}px; background: {BLUE}; }}
"""
    bx0, by0, bx1, by1 = 130, 590, 790, 1115
    body = f"""
<div id="f-att" class="abs">Atenção.</div>
<div id="f-t" class="abs"><div>{words_line("f-a", l1)}</div><div>{words_line("f-b", l2)}</div></div>
<div id="f-strike" class="abs"></div>
<div id="f-dark" class="abs"></div>
<div id="f-m" class="abs"><div>{words_line("f-m", m1)}</div><div style="color:#FFB020">{words_line("f-n", m2)}</div></div>
<svg id="f-gears" class="abs" viewBox="0 0 {W} {H}">
  <g transform="translate({c2[0]:.1f},{c2[1]:.1f})"><path id="f-g2" fill="#FF6A2B" fill-rule="evenodd" d="{g2}"/></g>
  <g transform="translate({c1[0]:.1f},{c1[1]:.1f})"><path id="f-g1" fill="#FFB020" fill-rule="evenodd" d="{g1}"/></g>
</svg>
<div id="f-top" class="f-side" style="left:{bx0}px;top:{by0}px;width:{bx1 - bx0}px;height:10px"></div>
<div id="f-rgt" class="f-side" style="left:{bx1 - 10}px;top:{by0}px;width:10px;height:{by1 - by0}px"></div>
<div id="f-bot" class="f-side" style="left:{bx0}px;top:{by1 - 10}px;width:{bx1 - bx0}px;height:10px"></div>
<div id="f-lft" class="f-side" style="left:{bx0}px;top:{by0}px;width:10px;height:{by1 - by0}px"></div>
<div id="f-lab" class="abs">Sistema da sua empresa</div>
<div id="f-iris" class="abs"></div>
"""
    spin_t = d - tg
    js = f"""
tl.fromTo("#f-att", {{opacity: 0, filter: "blur(8px)"}}, {{opacity: 1, filter: "blur(0px)", duration: 0.18, ease: "power2.out"}}, 0.02);
{blur_words("f-a", 3, tn)}
{blur_words("f-b", 1, tn + 0.25)}
// o risco corta "aplicativo" com um tranco
tl.fromTo("#f-strike", {{scaleX: 0, transformOrigin: "0% 50%"}}, {{scaleX: 1, duration: 0.16, ease: "power4.out"}}, {tsk});
tl.fromTo("#f-t", {{x: -14}}, {{keyframes: [{{x: 10, duration: 0.05}}, {{x: -6, duration: 0.05}}, {{x: 0, duration: 0.08}}]}}, {tsk + 0.12:.3f});
// inundação: o fundo escurece a partir do centro da engrenagem
gsap.set(["#f-dark", "#f-m", "#f-gears", "#f-lab"], {{opacity: 0}});
tl.set("#f-dark", {{opacity: 1}}, {tg - 0.4:.3f});
tl.fromTo("#f-dark", {{clipPath: "circle(0px at {c1[0]}px {c1[1]}px)"}}, {{clipPath: "circle(2200px at {c1[0]}px {c1[1]}px)", duration: 0.45, ease: "power2.inOut"}}, {tg - 0.4:.3f});
tl.set(["#f-gears", "#f-m"], {{opacity: 1}}, {tg});
tl.set(["#f-att", "#f-t", "#f-strike"], {{opacity: 0}}, {tg + 0.06:.3f});
tl.fromTo("#f-g1", {{scale: 0.2, rotation: -60, svgOrigin: "0 0"}}, {{scale: 1, rotation: 0, duration: 0.7, ease: "back.out(1.5)"}}, {tg});
tl.fromTo("#f-g2", {{scale: 0.2, rotation: 120, svgOrigin: "0 0"}}, {{scale: 1, rotation: 0, duration: 0.7, ease: "back.out(1.5)"}}, {tg + 0.06:.3f});
// giro constante (linear: é a velocidade que importa); o par engrena (12:6 dentes)
tl.to("#f-g1", {{rotation: {31.5 * spin_t:.1f}, duration: {spin_t:.3f}, ease: "none"}}, {tg + 0.7:.3f});
tl.to("#f-g2", {{rotation: {-63 * spin_t:.1f}, duration: {spin_t:.3f}, ease: "none"}}, {tg + 0.76:.3f});
{blur_words("f-m", 3, tg + 0.25)}
{blur_words("f-n", 2, tg + 0.45)}
// a moldura do sistema se desenha em volta do motor
gsap.set(".f-side", {{opacity: 0}});
tl.set(".f-side", {{opacity: 1}}, {tsis});
tl.fromTo("#f-top", {{scaleX: 0, transformOrigin: "0% 50%"}}, {{scaleX: 1, duration: 0.3, ease: "power2.inOut"}}, {tsis});
tl.fromTo("#f-rgt", {{scaleY: 0, transformOrigin: "50% 0%"}}, {{scaleY: 1, duration: 0.25, ease: "power2.inOut"}}, {tsis + 0.25:.3f});
tl.fromTo("#f-bot", {{scaleX: 0, transformOrigin: "100% 50%"}}, {{scaleX: 1, duration: 0.3, ease: "power2.inOut"}}, {tsis + 0.45:.3f});
tl.fromTo("#f-lft", {{scaleY: 0, transformOrigin: "50% 100%"}}, {{scaleY: 1, duration: 0.25, ease: "power2.inOut"}}, {tsis + 0.7:.3f});
tl.fromTo("#f-lab", {{opacity: 0, y: 10}}, {{opacity: 1, y: 0, duration: 0.35, ease: "expo.out"}}, {tsis + 0.6:.3f});
// íris azul a partir do centro da engrenagem leva à próxima cena
gsap.set("#f-iris", {{opacity: 0}});
tl.set("#f-iris", {{opacity: 1}}, {d - 0.42:.3f});
tl.fromTo("#f-iris", {{clipPath: "circle(0px at {c1[0]}px {c1[1]}px)"}}, {{clipPath: "circle(2200px at {c1[0]}px {c1[1]}px)", duration: 0.42, ease: "power3.in"}}, {d - 0.42:.3f});
"""
    return scene("sf", "#E8322E", css, body, js, k=5)


# ============================================================== G — na prática
def scene_g():
    k = 6
    d = S[7] - S[6]
    l1, l2 = "Rode junto do seu ERP", "e confira."
    sz = fit(["Rode junto do", "seu ERP e confira."], SX1 - SX0, 140)
    rtop = int(320 + 2 * 1.02 * sz + 40)
    ti, tr, tc = local(tl.ITEM_T, k), local(tl.RESULT_T, k), local(tl.SLAM["check"], k)
    css = f"""
#g-title {{ left: {SX0}px; top: 320px; color: #FFFFFF; font-size: {sz}px; font-weight: 700; letter-spacing: -0.03em; line-height: 1.02; }}
.g-rec {{ position: absolute; top: {rtop}px; width: 305px; height: {1100 - rtop}px; background: #F7F6F0; padding: 30px 26px; color: {INK}; }}
.g-h {{ font-size: 30px; font-weight: 700; line-height: 1.1; height: 74px; }}
.g-k {{ font-family: 'JB', monospace; font-size: 28px; color: #4A4A4A; margin-top: 30px; }}
.g-bar {{ height: 18px; border-radius: 9px; margin-top: 12px; }}
#g-eq {{ left: 0; width: {SX1_LOW + SX0}px; top: {rtop + 150}px; text-align: center; color: #FFFFFF; font-size: 92px; font-weight: 700; line-height: 1; }}
#g-chk {{ left: 380px; top: {1100 - 150}px; width: 140px; height: 140px; }}
#g-dip {{ left: 0; top: 0; width: {W}px; height: {H}px; background: {INK}; }}
"""
    recs = []
    for i, (x, head) in enumerate(((SX0, "Seu ERP"), (SX1_LOW - 305, "Calculadora oficial"))):
        recs.append(f'<div class="g-rec" id="g-r{i}" style="left:{x}px"><div class="g-h">{head}</div>'
                    f'<div class="g-k" id="g-ik{i}">Item</div><div class="g-bar" id="g-ib{i}" style="width:220px;background:#C9C7BD"></div>'
                    f'<div class="g-k" id="g-rk{i}">Resultado</div><div class="g-bar" id="g-rb{i}" style="width:180px;background:{INK}"></div></div>')
    body = f"""
<div id="g-title" class="abs"><div>{words_line("g-a", "Rode junto do")}</div><div>{words_line("g-b", "seu ERP e confira.")}</div></div>
{"".join(recs)}
<div id="g-eq" class="abs">=</div>
<svg id="g-chk" class="abs" viewBox="0 0 140 140"><circle id="g-cc" cx="70" cy="70" r="68" fill="#34C778"/>
<path id="g-ck" d="M40 73 L61 93 L101 50" fill="none" stroke="{INK}" stroke-width="14" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="100" stroke-dashoffset="100"/></svg>
<div id="g-dip" class="abs"></div>
"""
    js = f"""
{chr(10).join(f'tl.fromTo("#g-a{i}", {{color: "#9DB8FF", opacity: 0}}, {{color: "#FFFFFF", opacity: 1, duration: 0.12}}, {0.02 + i * 0.08:.3f});' for i in range(3))}
{chr(10).join(f'tl.fromTo("#g-b{i}", {{color: "#9DB8FF", opacity: 0}}, {{color: "#FFFFFF", opacity: 1, duration: 0.12}}, {0.26 + i * 0.08:.3f});' for i in range(4))}
// os dois recibos "imprimem" de cima para baixo
tl.fromTo("#g-r0", {{clipPath: "inset(0 0 100% 0)"}}, {{clipPath: "inset(0 0 0% 0)", duration: 0.8, ease: "power2.out"}}, 0.5);
tl.fromTo("#g-r1", {{clipPath: "inset(0 0 100% 0)"}}, {{clipPath: "inset(0 0 0% 0)", duration: 0.8, ease: "power2.out"}}, 0.65);
gsap.set(["#g-ik0", "#g-ib0", "#g-ik1", "#g-ib1", "#g-rk0", "#g-rb0", "#g-rk1", "#g-rb1", "#g-eq", "#g-chk"], {{opacity: 0}});
// mesmo item, ao mesmo tempo nos dois
tl.set(["#g-ik0", "#g-ik1", "#g-ib0", "#g-ib1"], {{opacity: 1}}, {ti});
tl.fromTo(["#g-ib0", "#g-ib1"], {{scaleX: 0, transformOrigin: "0% 50%"}}, {{scaleX: 1, duration: 0.45, ease: "expo.out"}}, {ti});
// mesmo resultado
tl.set(["#g-rk0", "#g-rk1", "#g-rb0", "#g-rb1"], {{opacity: 1}}, {tr});
tl.fromTo(["#g-rb0", "#g-rb1"], {{scaleX: 0, transformOrigin: "0% 50%"}}, {{scaleX: 1, duration: 0.6, ease: "expo.out"}}, {tr});
tl.set("#g-eq", {{opacity: 1}}, {tr + 0.4:.3f});
tl.fromTo("#g-eq", {{scale: 1.8}}, {{scale: 1, duration: 0.3, ease: "back.out(1.6)"}}, {tr + 0.4:.3f});
// check verde com mola + o traço se desenha
tl.set("#g-chk", {{opacity: 1}}, {tc});
tl.fromTo("#g-cc", {{scale: 0, transformOrigin: "70px 70px"}}, {{scale: 1, duration: 0.45, ease: "back.out(2.2)"}}, {tc});
tl.to("#g-ck", {{strokeDashoffset: 0, duration: 0.3, ease: "power2.out"}}, {tc + 0.12:.3f});
// corte com mergulho
gsap.set("#g-dip", {{opacity: 0}});
tl.to("#g-dip", {{opacity: 0.4, duration: 0.01}}, {d - 0.1:.3f});
"""
    return scene("sg", BLUE, css, body, js, k=6)


# ============================================================== H — assinatura
LOGO_POLYS = [
    ([(25.5, 10), (76.7, 10), (65.0, 25), (13.8, 25)], "#EBEEF5"),
    ([(12.8, 32.5), (77.0, 32.5), (64.2, 49), (16.5, 49), (1.8, 43.3)], "#48A3EA"),
    ([(26.5, 55.6), (77.0, 55.6), (65.5, 71), (14.0, 71)], "#EBEEF5"),
]


def scene_h():
    k = 7
    d = DUR - S[7]
    tlg = local(tl.SLAM["logo"], k)
    ttag = local(tl.TAG_T, k)
    tb = local(tl.BUTTON_T, k)
    cx = (SX0 + SX1_LOW) / 2
    name = "ENGRENZA"
    nsz = fit([name], SX1_LOW - SX0, 140, track=-0.01)
    tg1, tg2 = "Tecnologia aplicada à indústria,", "sem enrolação."
    tsz = fit([tg1], SX1_LOW - SX0, 44, wt=500, track=0)
    sc = 2.0
    polys = "".join(f'<polygon id="h-p{i}" fill="{c}" points="{" ".join(f"{(x - 1.5) * sc:.1f},{(y - 9.5) * sc:.1f}" for x, y in p)}"/>'
                    for i, (p, c) in enumerate(LOGO_POLYS))
    lw, lh = 76 * sc, 62 * sc
    css = f"""
#h-logo {{ left: {cx - lw / 2:.0f}px; top: 330px; width: {lw:.0f}px; height: {lh:.0f}px; overflow: visible; }}
#h-name {{ left: 0; width: {2 * cx:.0f}px; top: 500px; text-align: center; color: #FFFFFF; font-size: {nsz}px; font-weight: 700; letter-spacing: -0.01em; line-height: 1; }}
#h-sub {{ left: 0; width: {2 * cx:.0f}px; top: {500 + nsz + 18}px; text-align: center; color: #6E9BFF; font-size: 34px; font-weight: 500; }}
#h-tag {{ left: 0; width: {2 * cx:.0f}px; top: 760px; text-align: center; color: #E9EDF3; font-size: {tsz}px; font-weight: 500; line-height: 1.3; }}
#h-btn {{ left: {cx - 230:.0f}px; top: 920px; width: 460px; height: 100px; border-radius: 999px; background: {BLUE}; color: #FFFFFF; font-size: 42px; font-weight: 700; display: flex; align-items: center; justify-content: center; }}
#h-src {{ left: 0; width: {2 * cx:.0f}px; top: 1060px; text-align: center; color: #8A93A3; font-size: 28px; font-weight: 500; }}
#h-black {{ left: 0; top: 0; width: {W}px; height: {H}px; background: #000; }}
"""
    letters = "".join(f'<span class="w" id="h-c{i}">{c}</span>' for i, c in enumerate(name))
    body = f"""
<svg id="h-logo" class="abs" viewBox="0 0 {lw:.0f} {lh:.0f}">{polys}</svg>
<div id="h-name" class="abs">{letters}</div>
<div id="h-sub" class="abs">Marketing industrial</div>
<div id="h-tag" class="abs"><div>{tg1}</div><div>{tg2}</div></div>
<div id="h-btn" class="abs">engrenza.com.br</div>
<div id="h-src" class="abs">Fonte: Receita Federal, nov/2026.</div>
<div id="h-black" class="abs"></div>
"""
    js = f"""
gsap.set(["#h-p0", "#h-p1", "#h-p2"], {{opacity: 0}});
{chr(10).join(f'tl.set("#h-p{i}", {{opacity: 1}}, {tlg - 0.15 + i * 0.09:.3f});' + chr(10) + f'tl.fromTo("#h-p{i}", {{x: {(-1 if i != 1 else 1) * 260}}}, {{x: 0, duration: 0.7, ease: "expo.out"}}, {tlg - 0.15 + i * 0.09:.3f});' for i in range(3))}
// o nome entra letra a letra (a única entrada por letra do filme)
{chr(10).join(f'tl.fromTo("#h-c{i}", {{opacity: 0.0, filter: "blur(6px)"}}, {{opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power2.out"}}, {tlg + 0.2 + i * 0.06:.3f});' for i in range(len(name)))}
tl.fromTo("#h-sub", {{opacity: 0}}, {{opacity: 1, duration: 0.4, ease: "power2.out"}}, {tlg + 0.75:.3f});
tl.fromTo("#h-tag", {{opacity: 0, filter: "blur(8px)"}}, {{opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power2.out"}}, {ttag});
tl.fromTo("#h-btn", {{opacity: 0}}, {{opacity: 1, duration: 0.06}}, {tb});
tl.fromTo("#h-btn", {{scale: 0.6}}, {{scale: 1, duration: 0.5, ease: "back.out(1.6)"}}, {tb});
tl.fromTo("#h-src", {{opacity: 0}}, {{opacity: 1, duration: 0.4}}, {tb + 0.6:.3f});
// sai para o preto
tl.fromTo("#h-black", {{opacity: 0}}, {{opacity: 1, duration: 0.8, ease: "power2.in"}}, {d - 0.8:.3f});
"""
    return scene("sh", DARK, css, body, js, k=7)


# ============================================================== legendas
CAP_STYLE = {  # (texto, fundo da palavra ativa, texto da palavra ativa)
    0: ("#0A0A0A", "#0A0A0A", "#FF5A1F"), 1: ("#FFFFFF", BLUE, "#FFFFFF"),
    2: ("#0A0A0A", "#0A0A0A", "#F2F0EA"), 3: ("#0A0A0A", "#0A0A0A", "#FFD23F"),
    4: ("#E8FFE0", "#9BFF6A", "#0D1F14"), 5: ("#FFFFFF", "#0A0A0A", "#FFFFFF"),
    "5b": ("#FFFFFF", "#FFB020", "#0A0A0A"), 6: ("#FFFFFF", "#0A0A0A", "#FFFFFF"),
    7: ("#FFFFFF", BLUE, "#FFFFFF"),
}


def captions():
    size = 60
    maxw = SX1_LOW - SX0 - 40
    chunks = tl.build_chunks(lambda s: width(s, size))
    # garante no máximo 3 palavras e largura dentro da faixa segura
    body, js = [], []
    cyc = [("#FF3D8B", "#FFFFFF"), ("#FFD23F", "#0A0A0A"), ("#19D3C5", "#0A0A0A"), ("#9BFF6A", "#0A0A0A"),
           ("#2E6BFF", "#FFFFFF"), ("#FF5A1F", "#0A0A0A")]
    wn = 0
    for gi, (t0, t1, words) in enumerate(chunks):
        sc = tl.scene_at(t0)
        key = "5b" if sc == 5 and t0 >= tl.SLAM["gear"] - 0.05 else sc
        ink, abg, atx = CAP_STYLE[key]
        txt = " ".join(w[1] for w in words)
        fs = size
        while width(txt, fs) + 24 * len(words) > maxw and fs > 42:
            fs -= 2
        spans = " ".join(f'<span class="cw" id="cw{gi}_{j}">{w[1]}</span>' for j, w in enumerate(words))
        body.append(f'<div id="cg{gi}" class="clip cg" data-start="{t0:.3f}" data-duration="{t1 - t0:.3f}" '
                    f'data-track-index="0"><div class="cin" id="ci{gi}" style="color:{ink};font-size:{fs}px">{spans}</div></div>')
        js.append(f'tl.fromTo("#ci{gi}", {{y: 14, opacity: 0}}, {{y: 0, opacity: 1, duration: 0.12, ease: "power2.out"}}, {t0:.3f});')
        for j, (li, w, ws, we) in enumerate(words):
            nxt = words[j + 1][2] if j + 1 < len(words) else min(we + 0.25, t1 - 0.01)
            off = min(we + 0.05, nxt)
            js.append(f'tl.set("#cw{gi}_{j}", {{opacity: 0.5}}, {t0:.3f});')
            cbg, ctx = cyc[wn % len(cyc)]
            if cbg.lower() == {"#ff5a1f": "#ff5a1f"}.get(cbg.lower()) and sc == 0:
                cbg, ctx = "#0A0A0A", "#FF5A1F"
            if (sc == 6 and cbg == "#2E6BFF") or (sc in (1, 7) and cbg == "#2E6BFF" and False):
                cbg, ctx = "#0A0A0A", "#FFFFFF"
            if sc == 3 and cbg == "#FFD23F":
                cbg, ctx = "#0A0A0A", "#FFD23F"
            wn += 1
            js.append(f'tl.set("#cw{gi}_{j}", {{opacity: 1, backgroundColor: "{cbg}", color: "{ctx}"}}, {ws:.3f});')
            js.append(f'tl.fromTo("#cw{gi}_{j}", {{scale: 0.9}}, {{scale: 1, duration: 0.16, ease: "back.out(2)"}}, {ws:.3f});')
            if off < t1 - 0.01:
                js.append(f'tl.set("#cw{gi}_{j}", {{backgroundColor: "rgba(0,0,0,0)", color: "{ink}"}}, {off:.3f});')
    css = f"""
.cg {{ position: absolute; left: {SX0}px; width: {SX1_LOW - SX0}px; top: 1132px; height: 110px; }}
.cin {{ position: absolute; left: 0; right: 0; bottom: 0; text-align: center; font-weight: 700; letter-spacing: -0.01em; line-height: 1.25; overflow: visible; }}
.cw {{ display: inline-block; padding: 0 12px; border-radius: 14px; }}
"""
    return f"""<template>
<style>
{FONTFACE}
#root {{ position: absolute; inset: 0; font-family: 'SG', sans-serif; }}
{css}
</style>
<div id="root" data-composition-id="caps" data-width="{W}" data-height="{H}">
{chr(10).join(body)}
</div>
<script>
const tl = gsap.timeline({{ paused: true }});
{chr(10).join(js)}
window.__timelines["caps"] = tl;
</script>
</template>
"""


# ============================================================== cortinas coloridas
WIPE_CUTS = [2, 5, 7]


def wipes():
    body, js = [], []
    cols = ["#FF3D8B", "#FFD23F", "#19D3C5"]
    for ci, k in enumerate(WIPE_CUTS):
        c = S[k]
        for j, col in enumerate(cols):
            bid = f"wp{ci}_{j}"
            body.append(f'<div id="{bid}" style="position:absolute;left:-260px;top:0;width:1600px;height:2600px;background:{col}"></div>')
            t0 = c - 0.3 - (2 - j) * 0.07
            js.append(f'tl.fromTo("#{bid}", {{y: 2300, rotation: -12}}, {{y: -2900, rotation: -12, duration: 0.6, ease: "power2.inOut", immediateRender: false}}, {t0:.3f});')
            js.append(f'gsap.set("#{bid}", {{y: 2300, rotation: -12}});')
    return f"""<template>
<style>
#root {{ position: absolute; inset: 0; overflow: hidden; pointer-events: none; }}
</style>
<div id="root" data-composition-id="wipes" data-width="{W}" data-height="{H}" data-layout-ignore>
{chr(10).join(body)}
</div>
<script>
const tl = gsap.timeline({{ paused: true }});
{chr(10).join(js)}
window.__timelines["wipes"] = tl;
</script>
</template>
"""


# ============================================================== raiz
def index():
    hosts = []
    for i, cid in enumerate(["sa", "sb", "sc", "sd", "se", "sf", "sg", "sh"]):
        hosts.append(f'<div id="{cid}" data-composition-id="{cid}" data-composition-src="compositions/{cid}.html" '
                     f'data-start="{S[i]:.3f}" data-duration="{S[i + 1] - S[i]:.3f}" data-track-index="0" '
                     f'data-track-kind="graphics" data-width="{W}" data-height="{H}" style="z-index:1"></div>')
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width={W}, height={H}" />
<script src="assets/vendor/gsap.min.js"></script>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
html, body {{ margin: 0; width: {W}px; height: {H}px; overflow: hidden; background: {DARK}; }}
</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{DUR:.3f}" data-width="{W}" data-height="{H}">
{chr(10).join(hosts)}
<div id="caps" data-composition-id="caps" data-composition-src="compositions/caps.html" data-start="0" data-duration="{DUR:.3f}" data-track-index="1" data-track-kind="captions" data-width="{W}" data-height="{H}" style="z-index:5"></div>
<div id="wipes" data-composition-id="wipes" data-composition-src="compositions/wipes.html" data-start="0" data-duration="{DUR:.3f}" data-track-index="3" data-track-kind="graphics" data-width="{W}" data-height="{H}" style="z-index:4"></div>
<audio id="mix" class="clip" src="assets/mix.wav" data-start="0" data-duration="{DUR:.3f}" data-track-index="4" data-volume="1"></audio>
</div>
<script>
window.__timelines = window.__timelines || {{}};
window.__timelines["main"] = gsap.timeline({{ paused: true }});
</script>
</body>
</html>
"""


def main():
    os.makedirs(os.path.join(HERE, "compositions"), exist_ok=True)
    files = {"sa": scene_a(), "sb": scene_b(), "sc": scene_c(), "sd": scene_d(), "se": scene_e(),
             "sf": scene_f(), "sg": scene_g(), "sh": scene_h(), "caps": captions(), "wipes": wipes()}
    for k, v in files.items():
        with open(os.path.join(HERE, "compositions", f"{k}.html"), "w", encoding="utf-8") as f:
            f.write(v)
    with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8") as f:
        f.write(index())
    print("cenas:", S, "duração:", DUR)


if __name__ == "__main__":
    main()
