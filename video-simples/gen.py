"""Gera o projeto HyperFrames do vídeo "Simples Nacional: o que muda em 2027" (Engrenza, Reels 1080×1920).

Visual: vidro líquido (cartões translúcidos com desfoque do fundo, borda especular e reflexo que
passa) sobre um papel de parede de manchas de cor que se movem devagar. O papel de parede é calculado
em tempo absoluto, então continua sem emenda de uma cena para a outra.
Dados: carrossel enviado pelo usuário, conferidos em notícias de out–dez/2026 (ver README.md).
Tempo: tl.py (compartilhado com score.py e legendas.py).
"""
import json
import math
import os

from PIL import ImageFont

import tl

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = tl.W, tl.H
S, DUR = tl.S, tl.DUR
X0, X1 = 130, 890            # área útil (fora dos botões do Reels à direita)
CW = X1 - X0
CX = (X0 + X1) // 2

BASE = "#04060C"
BLUE, GREEN, ORANGE, RED, YELLOW, TEAL, INDIGO, PURPLE = ("#0A84FF", "#30D158", "#FF9F0A", "#FF453A", "#FFD60A",
                                                           "#40C8E0", "#5E5CE6", "#BF5AF2")
SOFT = "rgba(255,255,255,0.72)"

FONT_FILES = {700: "InterDisplay-Bold.otf", 600: "InterDisplay-SemiBold.otf", 500: "Inter-Medium.otf"}
_F = {}


def font(wt, size):
    if (wt, size) not in _F:
        _F[(wt, size)] = ImageFont.truetype(os.path.join(HERE, "assets", "fonts", FONT_FILES[wt]), size)
    return _F[(wt, size)]


def width(text, size, wt=700, track=-0.02):
    return font(wt, size).getlength(text) + track * size * max(len(text) - 1, 0)


def fit(lines, maxw, start, lo=30, wt=700):
    s = start
    while s > lo and max(width(l, s, wt) for l in lines) > maxw:
        s -= 2
    return s


FONTFACE = """
@font-face { font-family: 'D'; font-weight: 700; src: url('assets/fonts/InterDisplay-Bold.otf') format('opentype'); }
@font-face { font-family: 'D'; font-weight: 600; src: url('assets/fonts/InterDisplay-SemiBold.otf') format('opentype'); }
@font-face { font-family: 'D'; font-weight: 500; src: url('assets/fonts/Inter-Medium.otf') format('opentype'); }
"""

SFX = []   # (tempo absoluto, tipo) — score.py lê sfx.json


def sfx(k, t, kind):
    SFX.append((round(S[k] + t, 3), kind))


# ------------------------------------------------------------------ peças
def words(prefix, text, cls="w"):
    return " ".join(f'<span class="{cls}" id="{prefix}{i}">{w}</span>' for i, w in enumerate(text.split(" ")))


def words_in(prefix, times):
    """Cada palavra entra no tempo em que é falada: sobe 24 px saindo do desfoque (nunca letra por letra)."""
    return "\n".join(f'tl.fromTo("#{prefix}{i}", {{opacity: 0, y: 24, filter: "blur(8px)"}}, {{opacity: 1, y: 0, '
                     f'filter: "blur(0px)", duration: 0.42, ease: "power3.out"}}, {t:.3f});' for i, t in enumerate(times))


def stagger(t0, n, gap=0.07):
    return [t0 + i * gap for i in range(n)]


def liquid(sel, t, sweep=None):
    """Entrada de vidro líquido: cresce do centro, estica e assenta como uma gota (squash & stretch)."""
    js = [f'tl.fromTo("{sel}", {{opacity: 0, scaleX: 0.6, scaleY: 0.6, y: 30}}, {{keyframes: ['
          f'{{opacity: 1, scaleX: 1.05, scaleY: 0.95, y: 0, duration: 0.3, ease: "power2.out"}}, '
          f'{{scaleX: 0.985, scaleY: 1.02, duration: 0.18, ease: "sine.inOut"}}, '
          f'{{scaleX: 1, scaleY: 1, duration: 0.24, ease: "sine.out"}}]}}, {t:.3f});']
    if sweep:   # reflexo que atravessa o vidro logo depois de assentar
        js.append(f'tl.fromTo("{sweep}", {{xPercent: -160, skewX: -18}}, {{xPercent: 460, skewX: -18, duration: 0.9, '
                  f'ease: "power2.inOut"}}, {t + 0.35:.3f});')
    return "\n".join(js)


def glass(gid, x, y, w, h, inner, r=44, tint="rgba(255,255,255,0.10)", extra=""):
    return (f'<div id="{gid}" class="gl" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;border-radius:{r}px;'
            f'--tint:{tint};{extra}"><div id="{gid}-sp" class="spec" data-layout-ignore></div>{inner}</div>')


def chip(gid, x, y, text, size=30, dot=None):
    w = width(text, size, 600) + 64 + (34 if dot else 0)
    d = f'<span class="dot" style="background:{dot}"></span>' if dot else ""
    return glass(gid, x, y, round(w), size + 40, f'<div class="chipt" style="font-size:{size}px">{d}{text}</div>', r=999), round(w)


def check_svg(s, col=GREEN):
    return (f'<svg width="{s}" height="{s}" viewBox="0 0 40 40"><circle cx="20" cy="20" r="19" fill="{col}"/>'
            '<path d="M11.5 20.5 L17.5 26.5 L28.5 14.5" fill="none" stroke="#FFFFFF" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/></svg>')


def warn_svg(s):
    return (f'<svg width="{s}" height="{s}" viewBox="0 0 40 40"><path d="M20 3 L38 35 H2 Z" fill="{ORANGE}" stroke="{ORANGE}" '
            'stroke-width="3" stroke-linejoin="round"/><path d="M20 14 V24" stroke="#1A1A1A" stroke-width="4" stroke-linecap="round"/>'
            '<circle cx="20" cy="30" r="2.4" fill="#1A1A1A"/></svg>')


def doc_svg(s):
    return (f'<svg width="{s}" height="{s}" viewBox="0 0 40 40"><rect x="7" y="3" width="26" height="34" rx="5" fill="{BLUE}"/>'
            '<path d="M13 13 H27 M13 19.5 H27 M13 26 H22" stroke="#FFFFFF" stroke-width="3" stroke-linecap="round"/></svg>')


def chart_svg(s):
    return (f'<svg width="{s}" height="{s}" viewBox="0 0 40 40"><rect x="2" y="2" width="36" height="36" rx="9" fill="{INDIGO}"/>'
            '<path d="M10 29 V21 M18 29 V14 M26 29 V18 M32 29 V10" stroke="#FFFFFF" stroke-width="4" stroke-linecap="round"/></svg>')


def calendar(cid, x, y, mon, day, wd):
    inner = (f'<div class="cal-m">{mon}</div><div class="cal-d">{day}</div><div class="cal-w">{wd}</div>')
    return glass(f"{cid}-cal", x, y, 220, 220, inner, r=50, tint="rgba(255,255,255,0.78)", extra="color:#111318")


# ------------------------------------------------------------------ papel de parede contínuo
BLOBS = [  # cor, diâmetro, x0, y0, ax, ay, período (s), fase
    (BLUE, 1150, 220, 520, 170, 230, 17.0, 0.0),
    (INDIGO, 1050, 880, 330, 190, 170, 21.0, 1.3),
    (TEAL, 950, 860, 1480, 210, 190, 19.0, 2.1),
    (ORANGE, 760, 160, 1640, 150, 130, 23.0, 0.7),
    (PURPLE, 860, 560, 1040, 230, 270, 25.0, 3.0),
]


def blob_pos(b, T):
    _, _, x0, y0, ax, ay, per, ph = b
    return x0 + ax * math.sin(2 * math.pi * T / per + ph), y0 + ay * math.cos(2 * math.pi * T / (per * 1.3) + ph * 0.7)


def wallpaper(cid, k, intro=False):
    s0, s1 = S[k], S[k + 1]
    html, js = [], []
    for i, b in enumerate(BLOBS):
        col, dia = b[0], b[1]
        bid = f"{cid}-bl{i}"
        html.append(f'<div id="{bid}" class="blob" data-layout-ignore style="left:{-dia / 2:.0f}px;top:{-dia / 2:.0f}px;'
                    f'width:{dia}px;height:{dia}px;background:radial-gradient(circle at 50% 50%, {col} 0%, {col}CC 22%, {col}55 45%, {col}00 70%)"></div>')
        x, y = blob_pos(b, s0)
        js.append(f'tl.set("#{bid}", {{x: {x:.1f}, y: {y:.1f}}}, 0);')
        t, step = s0, 0.6
        while t < s1 - 1e-6:
            t2 = min(t + step, s1)
            x, y = blob_pos(b, t2)
            js.append(f'tl.to("#{bid}", {{x: {x:.1f}, y: {y:.1f}, duration: {t2 - t:.3f}, ease: "none"}}, {t - s0:.3f});')
            t = t2
    if intro:   # o papel de parede acende no começo do vídeo
        js.append(f'tl.fromTo(".blob", {{opacity: 0.45, scale: 0.85}}, {{opacity: 1, scale: 1, duration: 1.1, ease: "power2.out", stagger: 0.08}}, 0);')
    html.append(f'<div id="{cid}-vig" class="vig" data-layout-ignore></div>')
    return "".join(html), "\n".join(js)


# ------------------------------------------------------------------ cena
def scene(cid, k, body, js, tops, css="", intro=False, exit_=True, defs=""):
    d = S[k + 1] - S[k]
    wp_html, wp_js = wallpaper(cid, k, intro)
    out = []
    if exit_:   # saída: cada peça sobe, encolhe e desfoca nos últimos 0,3 s (o fundo continua)
        for i, sel in enumerate(tops):
            out.append(f'tl.to("{sel}", {{opacity: 0, y: -26, scale: 0.95, filter: "blur(8px)", duration: 0.28, '
                       f'ease: "power2.in"}}, {d - 0.3 + i * 0.012:.3f});')
        sfx(k + 1, -0.25, "swish")
    return f"""<template>
<style>
{FONTFACE}
#root {{ position: absolute; inset: 0; overflow: hidden; background: {BASE}; font-family: 'D', sans-serif; color: #FFFFFF; }}
.abs {{ position: absolute; }}
.w {{ display: inline-block; }}
.blob {{ position: absolute; border-radius: 50%; opacity: 0.92; }}
.vig {{ position: absolute; left: 0; top: 0; width: {W}px; height: {H}px;
  background: radial-gradient(120% 80% at 50% 45%, rgba(4,6,12,0) 40%, rgba(4,6,12,0.55) 100%), rgba(4,6,12,0.18); }}
.gl {{ position: absolute; overflow: hidden;
  background: linear-gradient(160deg, rgba(255,255,255,0.22) 0%, rgba(255,255,255,0.07) 42%, rgba(255,255,255,0.12) 100%), var(--tint);
  backdrop-filter: blur(26px) saturate(175%);
  box-shadow: 0 26px 60px rgba(0,0,0,0.34), inset 0 1.5px 0 rgba(255,255,255,0.62), inset 0 -1px 1px rgba(255,255,255,0.2),
    inset 0 0 26px rgba(255,255,255,0.07); }}
.gl::before {{ content: ""; position: absolute; inset: 0; border-radius: inherit; padding: 1.6px; pointer-events: none;
  background: linear-gradient(135deg, rgba(255,255,255,0.85), rgba(255,255,255,0.1) 32%, rgba(255,255,255,0.03) 62%, rgba(255,255,255,0.5));
  -webkit-mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0); -webkit-mask-composite: xor; mask-composite: exclude; }}
.spec {{ position: absolute; top: -30%; left: 0; width: 26%; height: 160%; pointer-events: none;
  background: linear-gradient(90deg, rgba(255,255,255,0), rgba(255,255,255,0.28), rgba(255,255,255,0)); }}
.chipt {{ position: absolute; left: 0; right: 0; top: 0; bottom: 0; display: flex; align-items: center; justify-content: center;
  gap: 14px; font-weight: 600; letter-spacing: -0.01em; color: #FFFFFF; }}
.dot {{ display: inline-block; width: 18px; height: 18px; border-radius: 50%; }}
.title {{ font-weight: 700; letter-spacing: -0.025em; line-height: 1.04; }}
.body {{ font-weight: 500; color: {SOFT}; letter-spacing: -0.005em; line-height: 1.25; }}
.cal-m {{ position: absolute; left: 0; right: 0; top: 26px; text-align: center; font-size: 32px; font-weight: 700; color: {RED}; letter-spacing: 0.04em; }}
.cal-d {{ position: absolute; left: 0; right: 0; top: 58px; text-align: center; font-size: 112px; font-weight: 700; letter-spacing: -0.04em; line-height: 1.05; }}
.cal-w {{ position: absolute; left: 0; right: 0; top: 170px; text-align: center; font-size: 28px; font-weight: 500; color: #5A5F6A; }}
.row {{ position: absolute; display: flex; align-items: center; gap: 24px; }}
{css}
</style>
<div id="root" data-composition-id="{cid}" data-width="{W}" data-height="{H}">
{defs}
{wp_html}
{body}
</div>
<script>
const tl = gsap.timeline({{ paused: true }});
{wp_js}
{js}
{chr(10).join(out)}
window.__timelines["{cid}"] = tl;
</script>
</template>
"""


# ================================================================== cenas
def s0():
    """Gancho: 'Quem está no Simples Nacional, calma: o Simples não acabou.'"""
    k, cid = 0, "s0"
    L = lambda w, n=0: tl.lt(k, w, n)
    cw = chip("x", 0, 0, "Reforma tributária · 2027", dot=YELLOW)[1]
    c_html, cw = chip("a-chip", CX - cw // 2, 330, "Reforma tributária · 2027", dot=YELLOW)
    tsz = fit(["Simples Nacional"], CW, 112)
    css = f"""
#a-q {{ left: {X0}px; width: {CW}px; top: 450px; text-align: center; font-size: 44px; }}
#a-t {{ left: {X0 - 40}px; width: {CW + 80}px; top: 520px; text-align: center; font-size: {tsz}px; }}
#a-c1 {{ position: absolute; left: 0; right: 0; top: 70px; text-align: center; font-size: 120px; }}
#a-c2 {{ position: absolute; left: 0; right: 0; top: 250px; display: flex; justify-content: center; align-items: center; gap: 22px; font-size: 56px; }}
"""
    card = glass("a-card", X0, 760, CW, 420,
                 f'<div id="a-c1" class="title">{words("a-cw", "Calma.")}</div>'
                 f'<div id="a-c2" class="title"><span id="a-ck" class="w">{check_svg(64)}</span>'
                 f'<span>{words("a-n", "O Simples não acabou.")}</span></div>', r=56)
    body = f"""{c_html}
<div id="a-q" class="abs body">{words("a-qw", "Quem está no")}</div>
<div id="a-t" class="abs title">{words("a-tw", "Simples Nacional")}</div>
{card}"""
    # quadro 0 já mostra o tema (é a capa do Reels): selo e título parados, depois respiram com a fala
    js = [f'tl.fromTo("#a-chip-sp", {{xPercent: -160, skewX: -18}}, {{xPercent: 460, skewX: -18, duration: 0.9, ease: "power2.inOut"}}, 0.2);',
          words_in("a-qw", [L("quem"), L("está"), L("no")]),
          f'tl.fromTo("#a-t", {{scale: 1}}, {{scale: 1.04, duration: 0.25, yoyo: true, repeat: 1, ease: "sine.inOut"}}, {L("simples"):.3f});',
          liquid("#a-card", L("calma") - 0.25, "#a-card-sp"),
          words_in("a-cw", [L("calma")]),
          words_in("a-n", [L("o", 0), L("simples", 1), L("não"), L("acabou")]),
          f'tl.fromTo("#a-ck", {{opacity: 0, scale: 0, rotation: -90}}, {{opacity: 1, scale: 1, rotation: 0, duration: 0.5, ease: "back.out(2.4)"}}, {L("acabou") + 0.15:.3f});']
    for t, kd in ((0.12, "glass"), (L("calma") - 0.25, "glass"), (L("acabou") + 0.15, "ding")):
        sfx(k, t, kd)
    return scene(cid, k, body, "\n".join(js), ["#a-chip", "#a-q", "#a-t", "#a-card"], css, intro=True)


def s1():
    """'A guia única e o limite de 4,8 milhões por ano continuam.'"""
    k, cid = 1, "s1"
    L = lambda w, n=0: tl.lt(k, w, n)
    ww = (CW - 24) // 2
    css = f"""
#b-h {{ left: {X0}px; width: {CW}px; top: 340px; text-align: center; font-size: 42px; }}
.wid-ic {{ position: absolute; left: 36px; top: 36px; }}
.wid-l {{ position: absolute; left: 36px; right: 30px; top: 150px; font-size: 34px; }}
.wid-v {{ position: absolute; left: 36px; right: 20px; top: 205px; font-size: 64px; }}
.wid-s {{ position: absolute; left: 36px; right: 20px; top: 290px; font-size: 28px; }}
.badge {{ position: absolute; right: 26px; top: 28px; }}
#b-p {{ display: flex; align-items: center; justify-content: center; gap: 22px; }}
#b-pt {{ font-size: 48px; }}
"""
    wa = glass("b-wa", X0, 440, ww, 370,
               f'<div class="wid-ic">{doc_svg(84)}</div><div class="wid-l body">Guia única</div>'
               f'<div class="wid-v title">DAS</div><div class="wid-s body">um boleto só</div>'
               f'<div id="b-ka" class="badge">{check_svg(56)}</div>', r=52)
    wb = glass("b-wb", X0 + ww + 24, 440, ww, 370,
               f'<div class="wid-ic">{chart_svg(84)}</div><div class="wid-l body">Limite por ano</div>'
               f'<div class="wid-v title"><span id="b-num">R$ 0,0</span> mi</div><div class="wid-s body">de faturamento</div>'
               f'<div id="b-kb" class="badge">{check_svg(56)}</div>', r=52)
    pill = glass("b-p", X0, 860, CW, 130, f'<div id="b-pin" class="abs" style="inset:0;display:flex;align-items:center;justify-content:center;gap:22px">'
                 f'{check_svg(62)}<span id="b-pt" class="title">{words("b-pw", "Continuam em 2027")}</span></div>', r=999)
    body = f"""<div id="b-h" class="abs body">{words("b-hw", "O que não muda")}</div>
{wa}{wb}{pill}"""
    tc = L("continuam")
    js = [words_in("b-hw", stagger(0.05, 3)),
          liquid("#b-wa", L("guia") - 0.1, "#b-wa-sp"),
          liquid("#b-wb", L("limite") - 0.15, "#b-wb-sp"),
          f'const nb = {{v: 0}}; tl.to(nb, {{v: 4.8, duration: 0.8, ease: "power2.out", onUpdate: () => {{ '
          f'document.querySelector("#b-num").textContent = "R$ " + nb.v.toFixed(1).replace(".", ","); }} }}, {L("4,8"):.3f});',
          f'tl.fromTo(["#b-ka", "#b-kb"], {{opacity: 0, scale: 0}}, {{opacity: 1, scale: 1, duration: 0.45, ease: "back.out(2.6)", stagger: 0.1}}, {tc:.3f});',
          liquid("#b-p", tc - 0.1, "#b-p-sp"),
          words_in("b-pw", [tc, tc + 0.08, tc + 0.16])]
    for t, kd in ((L("guia") - 0.1, "glass"), (L("limite") - 0.15, "glass"), (L("4,8"), "count"), (tc, "ding"), (tc + 0.1, "pop")):
        sfx(k, t, kd)
    return scene(cid, k, body, "\n".join(js), ["#b-h", "#b-wa", "#b-wb", "#b-p"], css)


def s2():
    """'Mas três mudanças chegam em menos de um mês.'"""
    k, cid = 2, "s2"
    L = lambda w, n=0: tl.lt(k, w, n)
    tw = (CW - 2 * 22) // 3
    css = f"""
#c-orb {{ left: {CX - 190}px; top: 330px; }}
#c-3 {{ position: absolute; left: 0; right: 0; top: 40px; text-align: center; font-size: 260px; line-height: 1; letter-spacing: -0.05em; }}
#c-t {{ left: {X0}px; width: {CW}px; top: 750px; text-align: center; font-size: 92px; }}
#c-s {{ left: {X0}px; width: {CW}px; top: 862px; text-align: center; font-size: 46px; }}
.tile-d {{ position: absolute; left: 0; right: 0; top: 22px; text-align: center; font-size: 40px; }}
.tile-l {{ position: absolute; left: 0; right: 0; top: 76px; text-align: center; font-size: 28px; }}
"""
    orb = glass("c-orb", CX - 190, 330, 380, 380, '<div id="c-3" class="title">3</div>', r=190,
                tint="rgba(10,132,255,0.14)")
    tiles = "".join(glass(f"c-tl{i}", X0 + i * (tw + 22), 1000, tw, 130,
                          f'<div class="tile-d title" style="color:{c}">{d}</div><div class="tile-l body">{l}</div>', r=36)
                    for i, (d, l, c) in enumerate((("16 dez", "Jornada", "#FFFFFF"), ("1º jan", "Impostos", "#FFFFFF"),
                                                   ("1º jan", "Caixa", "#FFFFFF"))))
    body = f"""{orb}
<div id="c-t" class="abs title">{words("c-tw", "mudanças")}</div>
<div id="c-s" class="abs body">{words("c-sw", "em menos de 1 mês")}</div>
{tiles}"""
    js = [liquid("#c-orb", L("três") - 0.2, "#c-orb-sp"),
          f'tl.fromTo("#c-3", {{opacity: 0, scale: 0.4}}, {{opacity: 1, scale: 1, duration: 0.6, ease: "back.out(2)"}}, {L("três"):.3f});',
          words_in("c-tw", [L("mudanças")]),
          words_in("c-sw", [L("em"), L("menos"), L("de"), L("um")]),
          "\n".join(liquid(f"#c-tl{i}", L("chegam") + i * 0.16, f"#c-tl{i}-sp") for i in range(3))]
    for t, kd in ((L("três") - 0.2, "glass"), (L("três"), "pop")) + tuple((L("chegam") + i * 0.16, "tap") for i in range(3)):
        sfx(k, t, kd)
    return scene(cid, k, body, "\n".join(js), ["#c-orb", "#c-t", "#c-s", "#c-tl0", "#c-tl1", "#c-tl2"], css)


def header(cid, k, n, label, mon, day, wd, title_lines, t_chip, t_cal):
    """Linha de topo das três mudanças: selo 'n de 3', calendário e título."""
    c_html, cw = chip(f"{cid}-chip", X0, 320, f"{n} de 3 · {label}", dot=BLUE)
    tx = X0 + 220 + 34
    tsz = fit(title_lines, X1 - tx, 66)
    css = f"""
#{cid}-cal {{ }}
#{cid}-tt {{ left: {tx}px; width: {X1 - tx}px; top: {400 + 110 - tsz * 1.04:.0f}px; font-size: {tsz}px; }}
"""
    html = c_html + calendar(cid, X0, 400, mon, day, wd)
    js = [liquid(f"#{cid}-chip", t_chip, f"#{cid}-chip-sp"), liquid(f"#{cid}-cal", t_cal, f"#{cid}-cal-sp")]
    sfx(k, t_chip, "glass")
    sfx(k, t_cal, "pop")
    return html, css, js, tsz


def s3():
    """Mudança 1: fim da escala 6x1."""
    k, cid = 3, "s3"
    L = lambda w, n=0: tl.lt(k, w, n)
    h_html, h_css, js, tsz = header(cid, k, 1, "Trabalho", "DEZ", "16", "quarta", ["Fim da", "escala 6x1"], L("1."), L("16") - 0.1)
    days = ["S", "T", "Q", "Q", "S", "S", "D"]
    dz, gap = 82, (CW - 72 - 7 * 82) // 6
    css = h_css + f"""
.day {{ position: absolute; top: 96px; width: {dz}px; height: {dz}px; border-radius: 50%; display: flex; align-items: center; justify-content: center;
  font-size: 32px; font-weight: 700; background: rgba(255,255,255,0.10); box-shadow: inset 0 0 0 1.5px rgba(255,255,255,0.25); }}
.dayf {{ position: absolute; inset: 0; border-radius: 50%; }}
.dayt {{ position: relative; }}
.lbl {{ position: absolute; left: 36px; top: 30px; font-size: 30px; }}
.lblr {{ position: absolute; right: 36px; top: 26px; font-size: 36px; text-align: right; }}
#d-hv {{ position: absolute; left: 36px; top: 70px; font-size: 92px; letter-spacing: -0.04em; }}
#d-bar {{ position: absolute; left: 36px; right: 36px; top: 186px; height: 18px; border-radius: 9px; background: rgba(255,255,255,0.14); overflow: hidden; }}
#d-fill {{ position: absolute; left: 0; top: 0; bottom: 0; width: 100%; border-radius: 9px; background: linear-gradient(90deg, {TEAL}, {BLUE}); }}
#d-40 {{ position: absolute; right: 36px; top: 100px; font-size: 30px; text-align: right; }}
#d-sal {{ display: flex; align-items: center; justify-content: center; gap: 22px; }}
"""
    dhtml = "".join(f'<div id="d-d{i}" class="day" style="left:{36 + i * (dz + gap)}px"><div id="d-f{i}" class="dayf" '
                    f'style="background:{GREEN if i >= 5 else BLUE};opacity:0"></div><span class="dayt">{d}</span></div>' for i, d in enumerate(days))
    week = glass("d-wk", X0, 670, CW, 210, f'<div class="lbl body">Semana</div>'
                 f'<div class="lblr title"><span id="d-61">6x1</span></div>{dhtml}', r=44)
    hours = glass("d-hr", X0, 904, CW, 230, '<div class="lbl body">Jornada por semana</div>'
                  '<div id="d-hv" class="title">44h</div><div id="d-40" class="body">40h em<br>dez/2027</div>'
                  '<div id="d-bar"><div id="d-fill"></div></div>', r=44)
    sal = glass("d-sal", X0, 1158, CW, 110, f'<div class="abs" style="inset:0;display:flex;align-items:center;justify-content:center;gap:20px">'
                f'{check_svg(56)}<span class="title" style="font-size:42px">{words("d-sw", "Sem reduzir o salário")}</span></div>', r=999)
    body = f"""{h_html}
<div id="{cid}-tt" class="abs title">{words("d-tw", "Fim da")}<br>{words("d-tx", "escala 6x1")}</div>
{week}{hours}{sal}"""
    t6 = L("6")
    t2 = L("duas")
    js += [words_in("d-tw", [L("fim"), L("da")]), words_in("d-tx", [L("escala"), t6]),
           liquid("#d-wk", L("escala") - 0.1, "#d-wk-sp"),
           # 6 dias de trabalho acendem em azul e o domingo em verde
           f'tl.to([{", ".join(f"{chr(34)}#d-f{i}{chr(34)}" for i in range(5))}, "#d-f6"], {{opacity: 1, duration: 0.2, stagger: 0.06}}, {t6:.3f});',
           f'tl.fromTo("#d-f5", {{opacity: 0}}, {{opacity: 1, duration: 0.2}}, {t6 + 0.3:.3f});',
           f'tl.set("#d-f5", {{background: "{BLUE}"}}, {t6 + 0.29:.3f});',
           # 'duas folgas': o sábado vira folga (verde) com um pulo
           f'tl.to("#d-f5", {{background: "{GREEN}", duration: 0.25}}, {t2:.3f});',
           f'tl.fromTo(["#d-d5", "#d-d6"], {{scale: 1}}, {{scale: 1.18, duration: 0.18, yoyo: true, repeat: 1, ease: "sine.inOut"}}, {t2:.3f});',
           f'tl.to("#d-61", {{opacity: 0, y: -16, duration: 0.15}}, {t2 - 0.1:.3f});',
           f'tl.set("#d-61", {{textContent: "2 folgas", color: "{GREEN}"}}, {t2 + 0.05:.3f});',
           f'tl.fromTo("#d-61", {{opacity: 0, y: 16}}, {{opacity: 1, y: 0, duration: 0.25, immediateRender: false}}, {t2 + 0.05:.3f});',
           liquid("#d-hr", L("jornada") - 0.1, "#d-hr-sp"),
           f'const hh = {{v: 44}}; tl.to(hh, {{v: 42, duration: 0.45, ease: "power2.inOut", onUpdate: () => {{ '
           f'document.querySelector("#d-hv").textContent = Math.round(hh.v) + "h"; }} }}, {L("42") - 0.1:.3f});',
           f'tl.fromTo("#d-fill", {{scaleX: 1, transformOrigin: "0% 50%"}}, {{scaleX: {42 / 44:.4f}, duration: 0.45, ease: "power2.inOut"}}, {L("42") - 0.1:.3f});',
           f'tl.fromTo("#d-40", {{opacity: 0, x: 20}}, {{opacity: 1, x: 0, duration: 0.4, ease: "power3.out"}}, {L("horas"):.3f});',
           liquid("#d-sal", L("sem") - 0.15, "#d-sal-sp"),
           words_in("d-sw", [L("sem"), L("reduzir"), L("o", 1), L("salário")])]
    for t, kd in ((L("escala") - 0.1, "glass"), (t6, "tick"), (t6 + 0.06, "tick"), (t6 + 0.12, "tick"), (t6 + 0.18, "tick"),
                  (t6 + 0.24, "tick"), (t6 + 0.3, "tick"), (t6 + 0.36, "tick"), (t2, "ding"), (L("jornada") - 0.1, "glass"),
                  (L("42") - 0.1, "count"), (L("sem") - 0.15, "glass"), (L("salário"), "ding")):
        sfx(k, t, kd)
    tops = [f"#{cid}-chip", f"#{cid}-cal", f"#{cid}-tt", "#d-wk", "#d-hr", "#d-sal"]
    return scene(cid, k, body, "\n".join(js), tops, css)


def s4():
    """Mudança 2: PIS e Cofins viram CBS (as duas gotas se fundem numa só)."""
    k, cid = 4, "s4"
    L = lambda w, n=0: tl.lt(k, w, n)
    h_html, h_css, js, tsz = header(cid, k, 2, "Impostos", "JAN", "1º", "2027", ["PIS e Cofins", "viram CBS"], L("2."), L("1") - 0.1)
    yc = 940
    css = h_css + f"""
#e-goo {{ position: absolute; left: 0; top: 0; width: {W}px; height: {H}px; filter: url(#e-gf); }}
.drop {{ position: absolute; border-radius: 50%; }}
.dl {{ position: absolute; text-align: center; font-weight: 700; letter-spacing: -0.02em; }}
#e-cbs {{ left: {CX - 200}px; width: 400px; top: {yc - 70}px; font-size: 128px; line-height: 1.1; }}
#e-sub {{ left: {X0}px; width: {CW}px; top: {yc + 230}px; text-align: center; font-size: 32px; }}
#e-hl {{ position: absolute; left: {CX - 110}px; top: {yc - 172}px; width: 220px; height: 90px; border-radius: 50%;
  background: radial-gradient(ellipse at 50% 40%, rgba(255,255,255,0.55), rgba(255,255,255,0) 70%); }}
"""
    defs = ('<svg width="0" height="0" style="position:absolute"><defs><filter id="e-gf" x="0" y="0" width="100%" height="100%">'
            '<feGaussianBlur in="SourceGraphic" stdDeviation="22" result="b"/>'
            '<feColorMatrix in="b" mode="matrix" values="1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 30 -12" result="g"/>'
            '<feComposite in="SourceGraphic" in2="g" operator="atop"/></filter></defs></svg>')
    r0, r1 = 135, 195
    grad = f"radial-gradient(circle at 35% 30%, #7FB8FF 0%, {BLUE} 45%, {INDIGO} 100%)"
    drops = (f'<div id="e-goo" data-layout-ignore>'
             f'<div id="e-a" class="drop" style="left:{300 - r0}px;top:{yc - r0}px;width:{2 * r0}px;height:{2 * r0}px;background:{grad}"></div>'
             f'<div id="e-b" class="drop" style="left:{720 - r0}px;top:{yc - r0}px;width:{2 * r0}px;height:{2 * r0}px;background:{grad}"></div>'
             f'<div id="e-c" class="drop" style="left:{CX - r1}px;top:{yc - r1}px;width:{2 * r1}px;height:{2 * r1}px;background:{grad};opacity:0"></div>'
             f'</div>')
    labels = (f'<div id="e-la" class="abs dl" style="left:{300 - r0}px;width:{2 * r0}px;top:{yc - 38}px;font-size:64px">PIS</div>'
              f'<div id="e-lb" class="abs dl" style="left:{720 - r0}px;width:{2 * r0}px;top:{yc - 32}px;font-size:54px">Cofins</div>'
              f'<div id="e-hl" class="abs" data-layout-ignore></div>'
              f'<div id="e-cbs" class="abs dl">CBS</div>'
              f'<div id="e-sub" class="abs body">{words("e-sw", "Contribuição sobre Bens e Serviços")}</div>')
    body = f"""{h_html}
<div id="{cid}-tt" class="abs title">{words("e-tw", "PIS e Cofins")}<br>{words("e-tx", "viram")} <span id="e-tc" class="w" style="color:#64B5FF">CBS</span></div>
{drops}{labels}"""
    tp, tcf, tv, tcb = L("pis"), L("cofins"), L("viram"), L("cb.")
    tm = tv + 0.15
    js += [words_in("e-tw", [tp, L("e"), tcf]), words_in("e-tx", [tv]),
           f'tl.fromTo("#e-tc", {{opacity: 0, y: 24, filter: "blur(8px)"}}, {{opacity: 1, y: 0, filter: "blur(0px)", duration: 0.42, ease: "power3.out"}}, {tcb:.3f});',
           f'tl.fromTo(["#e-a", "#e-la"], {{opacity: 0, scale: 0.3}}, {{opacity: 1, scale: 1, duration: 0.55, ease: "back.out(2)"}}, {tp - 0.05:.3f});',
           f'tl.fromTo(["#e-b", "#e-lb"], {{opacity: 0, scale: 0.3}}, {{opacity: 1, scale: 1, duration: 0.55, ease: "back.out(2)"}}, {tcf - 0.05:.3f});',
           # as gotas se atraem e se fundem (o filtro de 'goo' cria a ponte líquida entre elas)
           f'tl.to(["#e-la", "#e-lb"], {{opacity: 0, scale: 0.7, duration: 0.3}}, {tm + 0.3:.3f});',
           f'tl.to("#e-a", {{x: {CX - 300}, duration: 1.0, ease: "power2.in"}}, {tm:.3f});',
           f'tl.to("#e-b", {{x: {CX - 720}, duration: 1.0, ease: "power2.in"}}, {tm:.3f});',
           f'tl.fromTo("#e-c", {{opacity: 0, scale: 0.6}}, {{opacity: 1, scale: 1, duration: 0.7, ease: "elastic.out(1, 0.45)"}}, {tm + 0.85:.3f});',
           f'tl.set(["#e-a", "#e-b"], {{opacity: 0}}, {tm + 1.1:.3f});',
           f'tl.fromTo("#e-hl", {{opacity: 0}}, {{opacity: 1, duration: 0.4}}, {tm + 1.0:.3f});',
           f'tl.fromTo("#e-cbs", {{opacity: 0, scale: 0.5}}, {{opacity: 1, scale: 1, duration: 0.55, ease: "back.out(2.2)"}}, {tcb:.3f});',
           words_in("e-sw", stagger(tcb + 0.35, 5, 0.06))]
    for t, kd in ((tp - 0.05, "pop"), (tcf - 0.05, "pop"), (tm + 0.1, "swish"), (tm + 0.95, "blob"), (tcb, "ding")):
        sfx(k, t, kd)
    tops = [f"#{cid}-chip", f"#{cid}-cal", f"#{cid}-tt", "#e-goo", "#e-hl", "#e-cbs", "#e-sub"]
    return scene(cid, k, body, "\n".join(js), tops, css, defs=defs)


def s5():
    """'No Simples, a sua guia não muda, mas a empresa que compra de você abate menos crédito.'"""
    k, cid = 5, "s5"
    L = lambda w, n=0: tl.lt(k, w, n)
    css = f"""
.rw {{ position: absolute; left: 36px; right: 30px; top: 0; bottom: 0; display: flex; align-items: center; gap: 26px; }}
.rwt {{ font-size: 40px; }}
.cmp-h {{ position: absolute; left: 40px; right: 40px; top: 34px; font-size: 32px; }}
.cl {{ position: absolute; left: 40px; font-size: 32px; font-weight: 600; }}
.cs {{ position: absolute; left: 40px; font-size: 28px; }}
.trk {{ position: absolute; left: 40px; right: 40px; height: 44px; border-radius: 22px; background: rgba(255,255,255,0.12); overflow: hidden; }}
.bar {{ position: absolute; left: 0; top: 0; bottom: 0; width: 100%; border-radius: 22px; }}
.bv {{ position: absolute; right: 40px; font-size: 32px; font-weight: 700; text-align: right; }}
"""
    r1 = glass("f-r1", X0, 330, CW, 130, f'<div class="rw">{check_svg(64)}<span class="rwt title">{words("f-aw", "Sua guia do Simples não muda")}</span></div>', r=40)
    r2 = glass("f-r2", X0, 484, CW, 170, f'<div class="rw">{warn_svg(64)}<span class="rwt title">{words("f-bw", "Quem compra de você")}<br>'
               f'{words("f-bx", "abate menos crédito")}</span></div>', r=40, tint="rgba(255,159,10,0.10)")
    cmp_ = glass("f-cmp", X0, 690, CW, 500,
                 '<div class="cmp-h body">Crédito de CBS para o seu cliente</div>'
                 '<div class="cl" style="top:140px">Comprando de você</div><div class="cs body" style="top:182px">empresa do Simples</div>'
                 f'<div class="bv" style="top:146px;color:{ORANGE}">só o da guia</div>'
                 f'<div class="trk" style="top:232px"><div id="f-b1" class="bar" style="background:linear-gradient(90deg,{ORANGE},#FFC56B)"></div></div>'
                 '<div class="cl" style="top:316px">Comprando do concorrente</div><div class="cs body" style="top:358px">fora do Simples</div>'
                 f'<div class="bv" style="top:322px;color:#64B5FF">valor cheio</div>'
                 f'<div class="trk" style="top:408px"><div id="f-b2" class="bar" style="background:linear-gradient(90deg,{TEAL},{BLUE})"></div></div>', r=48)
    body = f"{r1}{r2}{cmp_}"
    ta = L("abate")
    js = [liquid("#f-r1", 0.05, "#f-r1-sp"),
          words_in("f-aw", [L("sua"), L("guia"), L("guia") + 0.1, L("guia") + 0.2, L("não"), L("muda")]),
          liquid("#f-r2", L("empresa") - 0.15, "#f-r2-sp"),
          words_in("f-bw", [L("que"), L("compra"), L("de"), L("você")]),
          words_in("f-bx", [ta, L("menos"), L("crédito")]),
          liquid("#f-cmp", L("compra") + 0.1, "#f-cmp-sp"),
          f'tl.fromTo("#f-b2", {{scaleX: 0, transformOrigin: "0% 50%"}}, {{scaleX: 1, duration: 0.7, ease: "power3.out"}}, {ta:.3f});',
          f'tl.fromTo("#f-b1", {{scaleX: 0, transformOrigin: "0% 50%"}}, {{scaleX: 0.36, duration: 0.6, ease: "power3.out"}}, {L("menos"):.3f});']
    for t, kd in ((0.05, "glass"), (L("muda"), "ding"), (L("empresa") - 0.15, "glass"), (L("compra") + 0.1, "glass"),
                  (ta, "swish"), (L("menos"), "pop")):
        sfx(k, t, kd)
    return scene(cid, k, body, "\n".join(js), ["#f-r1", "#f-r2", "#f-cmp"], css)


def s6():
    """Mudança 3: imposto cobrado na emissão da nota; venda em 10x paga tudo no mês da venda."""
    k, cid = 6, "s6"
    L = lambda w, n=0: tl.lt(k, w, n)
    h_html, h_css, js, tsz = header(cid, k, 3, "Caixa", "JAN", "1º", "2027", ["Cobrado na", "emissão da nota"], L("3.") + 0.1, L("o") - 0.1)
    n, pw = 10, 60
    gap = (CW - 80 - n * pw) / (n - 1)
    css = h_css + f"""
#g-nt {{ }}
.ni {{ position: absolute; left: 26px; top: 28px; width: 76px; height: 76px; border-radius: 20px; background: linear-gradient(160deg, #5AC8FA, {BLUE});
  display: flex; align-items: center; justify-content: center; }}
.nh {{ position: absolute; left: 124px; top: 26px; font-size: 30px; font-weight: 700; }}
.nb {{ position: absolute; left: 124px; top: 66px; font-size: 30px; }}
.nt {{ position: absolute; right: 30px; top: 28px; font-size: 28px; color: rgba(255,255,255,0.6); font-weight: 500; }}
.ih {{ position: absolute; left: 40px; top: 32px; font-size: 40px; }}
.cap {{ position: absolute; top: 120px; width: {pw}px; height: 120px; border-radius: 18px; background: rgba(255,255,255,0.14);
  box-shadow: inset 0 0 0 1.5px rgba(255,255,255,0.22); display: flex; align-items: flex-end; justify-content: center; padding-bottom: 10px;
  font-size: 28px; font-weight: 600; overflow: hidden; }}
.capf {{ position: absolute; left: 0; right: 0; bottom: 0; height: 100%; background: linear-gradient(180deg, {GREEN}, #1E9E47); }}
.capt {{ position: relative; }}
#g-tax {{ position: absolute; left: 40px; top: 262px; width: {pw}px; height: 64px; border-radius: 16px; background: {RED}; }}
#g-taxl {{ position: absolute; left: {40 + pw + 24}px; top: 258px; font-size: 32px; line-height: 1.2; }}
#g-rec {{ position: absolute; left: 40px; top: 354px; font-size: 28px; }}
"""
    receipt = ('<svg width="44" height="44" viewBox="0 0 40 40"><path d="M9 4 H31 V36 L27 33 L23 36 L20 33 L17 36 L13 33 L9 36 Z" fill="#FFFFFF"/>'
               f'<path d="M14 13 H26 M14 19 H26 M14 25 H21" stroke="{BLUE}" stroke-width="3" stroke-linecap="round"/></svg>')
    notif = glass("g-nt", X0, 650, CW, 130, f'<div class="ni">{receipt}</div><div class="nh">Nota fiscal emitida</div>'
                  '<div class="nb body">Imposto da venda inteira: neste mês</div><div class="nt">agora</div>', r=40)
    caps = "".join(f'<div id="g-c{i}" class="cap" style="left:{40 + i * (pw + gap):.1f}px"><div id="g-cf{i}" class="capf"></div>'
                   f'<span class="capt">{i + 1}</span></div>' for i in range(n))
    inst = glass("g-in", X0, 810, CW, 410,
                 f'<div class="ih title">{words("g-iw", "Vendeu em 10x?")}</div>{caps}<div id="g-tax"></div>'
                 f'<div id="g-taxl" class="title">{words("g-tw", "Imposto inteiro")}<br>{words("g-tx", "no mês da venda")}</div>'
                 f'<div id="g-rec" class="abs body"><span style="color:{GREEN}">●</span> parcelas: você recebe aos poucos</div>', r=48)
    body = f"""{h_html}
<div id="{cid}-tt" class="abs title">{words("g-hw", "Cobrado na")}<br>{words("g-hx", "emissão da nota")}</div>
{notif}{inst}"""
    tv = L("vendeu")
    js += [words_in("g-hw", [L("cobrado"), L("quando")]), words_in("g-hx", [L("a", 1), L("nota"), L("emitida")]),
           f'tl.fromTo("#g-nt", {{y: -520, opacity: 0, scaleX: 0.7, scaleY: 0.85}}, {{keyframes: [{{y: 0, opacity: 1, scaleX: 1.03, scaleY: 0.97, duration: 0.42, ease: "power3.out"}}, '
           f'{{scaleX: 1, scaleY: 1, duration: 0.3, ease: "elastic.out(1, 0.5)"}}]}}, {L("nota") - 0.1:.3f});',
           f'tl.fromTo("#g-nt-sp", {{xPercent: -160, skewX: -18}}, {{xPercent: 460, skewX: -18, duration: 0.9, ease: "power2.inOut"}}, {L("nota") + 0.3:.3f});',
           liquid("#g-in", tv - 0.15, "#g-in-sp"),
           words_in("g-iw", [tv, L("em", 0), L("dez")]),
           f'tl.fromTo([{", ".join(f"{chr(34)}#g-c{i}{chr(34)}" for i in range(n))}], {{opacity: 0, y: 40, scale: 0.6}}, '
           f'{{opacity: 1, y: 0, scale: 1, duration: 0.4, ease: "back.out(2)", stagger: 0.04}}, {L("dez"):.3f});',
           # as parcelas vão sendo recebidas (verde sobe), mas o imposto inteiro cai no mês 1
           f'tl.fromTo([{", ".join(f"{chr(34)}#g-cf{i}{chr(34)}" for i in range(n))}], {{scaleY: 0, transformOrigin: "50% 100%"}}, '
           f'{{scaleY: 1, duration: 0.25, ease: "power2.out", stagger: 0.16}}, {L("paga"):.3f});',
           f'tl.fromTo("#g-tax", {{scaleY: 0, transformOrigin: "50% 0%"}}, {{scaleY: 1, duration: 0.45, ease: "back.out(2.4)"}}, {L("imposto", 1):.3f});',
           words_in("g-tw", [L("imposto", 1), L("inteiro")]), words_in("g-tx", [L("no"), L("mês"), L("da"), L("venda")]),
           f'tl.fromTo("#g-rec", {{opacity: 0}}, {{opacity: 1, duration: 0.4}}, {L("paga") + 0.2:.3f});']
    for t, kd in ((L("nota") - 0.1, "notif"), (tv - 0.15, "glass"), (L("dez"), "tap"), (L("imposto", 1), "stamp"), (L("venda"), "pop")):
        sfx(k, t, kd)
    for i in range(0, n, 2):
        sfx(k, L("paga") + i * 0.16, "tick")
    tops = [f"#{cid}-chip", f"#{cid}-cal", f"#{cid}-tt", "#g-nt", "#g-in"]
    return scene(cid, k, body, "\n".join(js), tops, css)


LOGO_POLYS = [([(25.5, 10), (76.7, 10), (65.0, 25), (13.8, 25)], "#EBEEF5"),
              ([(12.8, 32.5), (77.0, 32.5), (64.2, 49), (16.5, 49), (1.8, 43.3)], "#48A3EA"),
              ([(26.5, 55.6), (77.0, 55.6), (65.5, 71), (14.0, 71)], "#EBEEF5")]


def s7():
    """CTA: 'Siga a Engrenza e prepare a sua empresa para 2027.'"""
    k, cid = 7, "s7"
    L = lambda w, n=0: tl.lt(k, w, n)
    sc = 1.9
    lw, lh = 76 * sc, 62 * sc
    polys = "".join(f'<polygon id="h-p{i}" fill="{c}" points="{" ".join(f"{(x - 1.5) * sc:.1f},{(y - 9.5) * sc:.1f}" for x, y in p)}"/>'
                    for i, (p, c) in enumerate(LOGO_POLYS))
    nsz = fit(["ENGRENZA"], CW, 120)
    css = f"""
#h-logo {{ position: absolute; left: {(240 - lw) / 2:.0f}px; top: {(240 - lh) / 2 + 4:.0f}px; width: {lw:.0f}px; height: {lh:.0f}px; overflow: visible; }}
#h-name {{ left: {X0}px; width: {CW}px; top: 640px; text-align: center; font-size: {nsz}px; letter-spacing: 0.02em; }}
#h-cta {{ left: {X0}px; width: {CW}px; top: {640 + nsz + 40}px; text-align: center; font-size: 50px; }}
#h-btn {{ display: flex; align-items: center; justify-content: center; }}
#h-btnt {{ font-size: 42px; font-weight: 700; }}
#h-src {{ left: {X0}px; width: {CW}px; top: 1100px; text-align: center; font-size: 28px; color: rgba(255,255,255,0.6); }}
"""
    icon = glass("h-ic", CX - 120, 360, 240, 240, f'<svg id="h-logo" viewBox="0 0 {lw:.0f} {lh:.0f}">{polys}</svg>', r=62,
                 tint="rgba(72,163,234,0.12)")
    btn = glass("h-btn", CX - 260, 950, 520, 116, '<span id="h-btnt">Siga a Engrenza</span>', r=999, tint="rgba(10,132,255,0.30)")
    body = f"""{icon}
<div id="h-name" class="abs title">ENGRENZA</div>
<div id="h-cta" class="abs title">{words("h-cw", "Prepare a sua empresa")}<br>{words("h-cx", "para")} <span id="h-27" class="w" style="color:#64B5FF">2027</span></div>
{btn}
<div id="h-src" class="abs body">Informativo: confirme com o seu contador.<br>Fontes: EC da jornada (2026), LC 214/2025 e CGSN.</div>"""
    t0 = L("siga")
    js = [liquid("#h-ic", t0 - 0.1, "#h-ic-sp"),
          "\n".join(f'tl.fromTo("#h-p{i}", {{opacity: 0, x: {(-1 if i != 1 else 1) * 120}}}, {{opacity: 1, x: 0, duration: 0.55, ease: "expo.out"}}, {t0 + 0.15 + i * 0.08:.3f});' for i in range(3)),
          f'tl.fromTo("#h-name", {{opacity: 0, y: 30, filter: "blur(10px)", scale: 1.12}}, {{opacity: 1, y: 0, filter: "blur(0px)", scale: 1, duration: 0.7, ease: "power3.out"}}, {L("ingrenza"):.3f});',
          words_in("h-cw", [L("prepare"), L("a", 1), L("sua"), L("empresa")]),
          words_in("h-cx", [L("para")]),
          f'tl.fromTo("#h-27", {{opacity: 0, y: 24, scale: 0.6}}, {{opacity: 1, y: 0, scale: 1, duration: 0.5, ease: "back.out(2.4)"}}, {L("2027."):.3f});',
          liquid("#h-btn", L("2027.") + 0.35, "#h-btn-sp"),
          f'tl.fromTo("#h-btn", {{scale: 1}}, {{scale: 1.05, duration: 0.22, yoyo: true, repeat: 3, ease: "sine.inOut", immediateRender: false}}, {L("2027.") + 1.2:.3f});',
          f'tl.fromTo("#h-btn-sp", {{xPercent: -160, skewX: -18}}, {{xPercent: 460, skewX: -18, duration: 0.9, ease: "power2.inOut", immediateRender: false}}, {L("2027.") + 1.9:.3f});',
          f'tl.fromTo("#h-src", {{opacity: 0}}, {{opacity: 1, duration: 0.5}}, {t0 + 0.3:.3f});']
    for t, kd in ((t0 - 0.1, "glass"), (L("ingrenza"), "shine"), (L("2027."), "pop"), (L("2027.") + 0.35, "glass")):
        sfx(k, t, kd)
    return scene(cid, k, body, "\n".join(js), [], css, exit_=False)


# ================================================================== raiz
IDS = ["s0", "s1", "s2", "s3", "s4", "s5", "s6", "s7"]


def index():
    hosts = "\n".join(
        f'<div id="{c}" data-composition-id="{c}" data-composition-src="compositions/{c}.html" data-start="{S[i]:.3f}" '
        f'data-duration="{S[i + 1] - S[i]:.3f}" data-track-index="0" data-track-kind="graphics" data-width="{W}" data-height="{H}" style="z-index:1"></div>'
        for i, c in enumerate(IDS))
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width={W}, height={H}" />
<script src="assets/vendor/gsap.min.js"></script>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
html, body {{ margin: 0; width: {W}px; height: {H}px; overflow: hidden; background: {BASE}; }}
</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{DUR:.3f}" data-width="{W}" data-height="{H}">
{hosts}
<audio id="music" class="clip" src="assets/music.wav" data-start="0" data-duration="{DUR:.3f}" data-track-index="2" data-volume="1"></audio>
</div>
<script>
window.__timelines = window.__timelines || {{}};
window.__timelines["main"] = gsap.timeline({{ paused: true }});
</script>
</body>
</html>
"""


def main():
    fns = [s0, s1, s2, s3, s4, s5, s6, s7]
    os.makedirs(os.path.join(HERE, "compositions"), exist_ok=True)
    for c, fn in zip(IDS, fns):
        with open(os.path.join(HERE, "compositions", f"{c}.html"), "w", encoding="utf-8") as f:
            f.write(fn())
    with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8") as f:
        f.write(index())
    with open(os.path.join(HERE, "sfx.json"), "w") as f:
        json.dump(sorted(SFX), f)
    print("ok", S)


if __name__ == "__main__":
    main()
