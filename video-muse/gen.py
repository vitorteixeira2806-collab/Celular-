"""Gera o projeto HyperFrames do vídeo "O Muse chegou ao Brasil" (Engrenza, 30 s, 1080×1920).

Fatos: sala de imprensa da Meta (about.fb.com, set/2026 e 03/12/2026). Imagens e telas:
mídia oficial da Meta (ver prep.py). Tempo: tl.py (compartilhado com score.py).
"""
import math
import os
import random

from PIL import ImageFont

import tl
import phone

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = tl.W, tl.H
S, DUR = tl.S, tl.DUR
SX0, SX1, SX1_LOW, SY0, SY1 = 132, 876, 772, 300, 1240   # 12 px de folga p/ o soquinho de câmera

INK, CREAM, MBLUE, DARK = "#0A0A0A", "#F7F7F5", "#0064E0", "#080B10"
POP = ["#FF2E7E", "#FFD900", "#19D3C5", "#9BFF6A", MBLUE, "#FF5A1F", "#FFFFFF"]

FONT_FILES = {700: "space-grotesk-latin-700-normal.woff", 500: "space-grotesk-latin-500-normal.woff"}
_F = {}


def font(wt, size):
    if (wt, size) not in _F:
        _F[(wt, size)] = ImageFont.truetype(os.path.join(HERE, "assets", "fonts", FONT_FILES[wt]), size)
    return _F[(wt, size)]


def width(text, size, wt=700, track=-0.03):
    return font(wt, size).getlength(text) + track * size * max(len(text) - 1, 0)


def fit(lines, maxw, start, lo=34, wt=700):
    s = start
    while s > lo and max(width(l, s, wt) for l in lines) > maxw:
        s -= 2
    return s


FONTFACE = """
@font-face { font-family: 'SG'; font-weight: 700; src: url('assets/fonts/space-grotesk-latin-700-normal.woff') format('woff'); }
@font-face { font-family: 'SG'; font-weight: 500; src: url('assets/fonts/space-grotesk-latin-500-normal.woff') format('woff'); }
"""


def loc(t, k):
    return round(t - S[k], 3)


def words(prefix, text):
    return " ".join(f'<span class="w" id="{prefix}{i}">{w}</span>' for i, w in enumerate(text.split(" ")))


def blur_in(prefix, n, t0, gap=0.067):
    return "\n".join(f'tl.fromTo("#{prefix}{i}", {{opacity: 0, filter: "blur(6px)"}}, {{opacity: 1, filter: "blur(0px)", '
                     f'duration: 0.16, ease: "power2.out"}}, {t0 + i * gap:.3f});' for i in range(n))


# ------------------------------------------------------------------ energia
SHAKE = False   # versão fluida: sem tremidas nem soquinhos de câmera
def camera_js(k, cid, punches=True):
    s0, s1 = S[k], S[k + 1]
    out = []
    if punches:
        b = math.ceil((s0 + 0.4) / tl.BEAT)
        while b * tl.BEAT < s1 - 0.35:
            t = b * tl.BEAT
            amp = 0.018 if b % 4 == 0 else 0.009
            out.append(f'tl.fromTo("#{cid}-cam", {{scale: {1 + amp}}}, {{scale: 1, duration: 0.3, ease: "expo.out", '
                       f'transformOrigin: "50% 42%", immediateRender: false}}, {t - s0:.3f});')
            b += 1
    for name, t in (tl.HITS.items() if SHAKE else []):
        if s0 <= t < s1 - 0.3:
            r = random.Random(sum(map(ord, name)))
            sg = lambda: r.choice((-1, 1))
            kf = [f'{{x: {sg() * a}, y: {sg() * a * 0.6:.1f}, rotation: {sg() * a * 0.05:.2f}, scale: {sc}, duration: {du}}}'
                  for a, sc, du in ((11, 1.032, 0.04), (8, 1.025, 0.05), (5, 1.018, 0.06), (2, 1.008, 0.08))]
            kf.append('{x: 0, y: 0, rotation: 0, scale: 1, duration: 0.14, ease: "power2.out"}')
            out.append(f'tl.to("#{cid}-shk", {{keyframes: [{", ".join(kf)}]}}, {t - s0:.3f});')
    return "\n".join(out)


def confetti(cid, tag, x, y, t, colors=POP, n=44, seed=1, spread=1.0):
    r = random.Random(seed)
    html, js = [], []
    for i in range(n):
        a = r.uniform(-math.pi * 0.95, -math.pi * 0.05)
        v = r.uniform(380, 860) * spread
        vx, vy = math.cos(a) * v, math.sin(a) * v
        w, h = r.choice(((14, 24), (18, 18), (10, 30), (20, 12)))
        pid = f"{cid}-{tag}{i}"
        html.append(f'<div id="{pid}" class="dz" data-layout-ignore style="left:{x - w / 2:.0f}px;top:{y - h / 2:.0f}px;'
                    f'width:{w}px;height:{h}px;background:{colors[i % len(colors)]};border-radius:{"50%" if i % 5 == 0 else "3px"};opacity:0"></div>')
        rot = r.uniform(240, 900) * r.choice((-1, 1))
        js.append(f'tl.set("#{pid}", {{opacity: 1}}, {t:.3f});')
        js.append(f'tl.fromTo("#{pid}", {{x: 0, y: 0, rotation: 0, scale: 0.4}}, {{keyframes: ['
                  f'{{x: {vx * 0.45:.0f}, y: {vy * 0.45:.0f}, rotation: {rot * 0.3:.0f}, scale: 1, duration: 0.32, ease: "power3.out"}}, '
                  f'{{x: {vx * 0.75:.0f}, y: {vy * 0.45 + 520:.0f}, rotation: {rot:.0f}, duration: 1.25, ease: "power1.in"}}]}}, {t:.3f});')
        js.append(f'tl.to("#{pid}", {{opacity: 0, duration: 0.3}}, {t + 1.3:.3f});')
    return "".join(html), "\n".join(js)


def flash(cid, tag, t, color, peak=0.6):
    fid = f"{cid}-{tag}"
    return (f'<div id="{fid}" class="dz" data-layout-ignore style="left:0;top:0;width:{W}px;height:{H}px;background:{color};opacity:0"></div>',
            f'tl.fromTo("#{fid}", {{opacity: {peak}}}, {{opacity: 0, duration: 0.18, ease: "power2.out", immediateRender: false}}, {t:.3f});')


def shapes(cid, k, items):
    """Formas coloridas nas áreas sem texto (topo e base): entram com mola, giram ou pulsam no compasso."""
    s0, s1 = S[k], S[k + 1]
    d = s1 - s0
    html, js = [], []
    for i, (kind, col, cx, cy, sz, t0, spin) in enumerate(items):
        sid = f"{cid}-sh{i}"
        st = {"circle": f"width:{sz}px;height:{sz}px;border-radius:50%;background:{col}",
              "ring": f"width:{sz}px;height:{sz}px;border-radius:50%;border:{max(sz // 9, 14)}px solid {col};box-sizing:border-box",
              "square": f"width:{sz}px;height:{sz}px;background:{col}",
              "pill": f"width:{sz}px;height:{sz // 3}px;border-radius:999px;background:{col}"}[kind]
        h = sz // 3 if kind == "pill" else sz
        html.append(f'<div id="{sid}" class="dz" data-layout-ignore style="left:{cx - sz / 2:.0f}px;top:{cy - h / 2:.0f}px;{st}"></div>')
        js.append(f'tl.fromTo("#{sid}", {{scale: 0}}, {{scale: 1, duration: 0.55, ease: "back.out(1.8)"}}, {t0});')
        if spin:
            js.append(f'tl.to("#{sid}", {{rotation: {spin * d:.0f}, duration: {d:.3f}, ease: "none"}}, 0);')
        else:
            b = math.ceil((s0 + t0 + 0.6) / tl.BAR) * tl.BAR
            while b < s1 - 0.4:
                js.append(f'tl.fromTo("#{sid}", {{scale: 1.05}}, {{scale: 1, duration: 0.6, ease: "sine.out", immediateRender: false}}, {b - s0:.3f});')
                b += tl.BAR
    return "".join(html), "\n".join(js)


PHONE_CX, PHONE_CY = SX0 + 210, 300 + 440   # centro do celular (fixo nas três demos)


def scene(cid, k, bg, css, body, js, deco="", deco_js="", front="", front_js="", punches=False, flood=None):
    """flood=(cor_anterior, x, y): a cena começa na cor anterior e a sua cor se abre num círculo
    a partir de (x, y) em 0,45 s (inundação de cor: o objeto fica, o chão muda)."""
    base = bg
    if flood:
        prev, fx, fy = flood
        base = prev
        deco = (f'<div id="{cid}-fl" class="dz" data-layout-ignore style="left:0;top:0;width:{W}px;height:{H}px;background:{bg}"></div>' + deco)
        deco_js = (f'tl.fromTo("#{cid}-fl", {{clipPath: "circle(0px at {fx}px {fy}px)"}}, '
                   f'{{clipPath: "circle(2300px at {fx}px {fy}px)", duration: 0.5, ease: "power2.inOut"}}, 0);\n' + deco_js)
    body = (f'<div id="{cid}-cam" class="abs" style="left:0;top:0;width:{W}px;height:{H}px">'
            f'<div id="{cid}-shk" class="abs" style="left:0;top:0;width:{W}px;height:{H}px;background:{base}">'
            f'{deco}{body}{front}</div></div>')
    js = "\n".join([js, deco_js, front_js, camera_js(k, cid, punches)])
    return f"""<template>
<style>
{FONTFACE}
#root {{ position: absolute; inset: 0; overflow: hidden; background: {bg}; font-family: 'SG', sans-serif; }}
.abs {{ position: absolute; }}
.w {{ display: inline-block; }}
.dz {{ position: absolute; }}
{css}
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


CHECK_SVG = ('<svg width="{s}" height="{s}" viewBox="0 0 40 40"><circle cx="20" cy="20" r="19" fill="#34C778"/>'
             '<path d="M11 21 L17.5 27 L29 14" fill="none" stroke="#0A0A0A" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/></svg>')


# ================================================================== cenas
def sA():
    k, cid = 0, "sa"
    d = S[1] - S[0]
    lines = ["O Muse", "chegou ao", "Brasil."]
    sz = fit(lines, SX1 - SX0 - 36, 170)
    lh = 1.0
    ptop = int(320 + len(lines) * (lh * sz + 16) + 20)
    css = f"""
#a-img {{ left: 0; top: 0; width: {W}px; height: {H}px; object-fit: cover; }}
#a-title {{ left: {SX0 - 18}px; top: 320px; color: {INK}; font-size: {sz}px; font-weight: 700; line-height: {lh}; letter-spacing: -0.045em; }}
.a-st {{ display: inline-block; background: #FFFFFF; padding: 0 18px 8px; margin-bottom: 8px; }}
#a-br {{ background: #FFDF00; }}
#a-pill {{ left: {SX0}px; top: {ptop}px; background: {MBLUE}; color: #FFFFFF; font-size: 40px; font-weight: 700; padding: 14px 30px 18px; border-radius: 999px; }}
#a-all {{ left: 0; top: 0; width: {W}px; height: {H}px; }}
"""
    body = f"""
<div id="a-all" class="abs">
<img id="a-img" class="abs" src="assets/media/hero_rio.jpg" alt="Mascote do Muse na praia de Ipanema com a bandeira do Brasil (imagem: Meta)">
<div id="a-title" class="abs"><div><span class="a-st" id="a-l0">{lines[0]}</span></div><div><span class="a-st" id="a-l1">{lines[1]}</span></div><div><span class="a-st" id="a-br">{lines[2]}</span></div></div>
<div id="a-pill" class="abs">Novo agente de IA da Meta</div>
</div>
"""
    js = f"""
// quadro 0 é a capa: manchete já na tela; a foto aproxima devagar (Ken Burns)
tl.fromTo("#a-img", {{scale: 1.12, transformOrigin: "50% 70%"}}, {{scale: 1.0, duration: {d}, ease: "power1.out"}}, 0);
tl.fromTo("#a-br", {{backgroundColor: "#FFFFFF"}}, {{backgroundColor: "#FFDF00", duration: 0.25, ease: "power2.out"}}, 0.25);
tl.fromTo(["#a-l0", "#a-l1", "#a-br"], {{rotation: 0}}, {{rotation: (i) => [-2, 1.5, -2.5][i], duration: 0.5, ease: "back.out(2)", stagger: 0.06}}, 0.1);
tl.fromTo("#a-pill", {{opacity: 0}}, {{opacity: 1, duration: 0.05}}, {tl.HITS["pill"]});
tl.fromTo("#a-pill", {{scale: 0.5, transformOrigin: "0% 50%"}}, {{scale: 1, duration: 0.45, ease: "back.out(1.7)"}}, {tl.HITS["pill"]});
// saída em whip para cima
tl.to("#a-all", {{y: -320, filter: "blur(16px)", duration: 0.3, ease: "power3.in"}}, {d - 0.3:.3f});
"""
    ch, cj = confetti(cid, "cf", 900, 1040, tl.HITS["brasil"], colors=["#009C3B", "#FFDF00", "#002776", "#FFFFFF"], seed=7)
    return scene(cid, k, "#7DB8E8", css, body, js, front=ch, front_js=cj, punches=False)


def sB():
    k, cid = 1, "sb"
    d = S[2] - S[1]
    l1, l2 = "Não é só", "um chatbot."
    sz = fit([l1, l2], SX1 - SX0, 120)
    ag = "É um agente:"
    asz = fit([ag], SX1_LOW - SX0, 110)
    f1, f2 = "você pede,", "ele faz."
    fsz = fit([f1, f2], SX1_LOW - SX0 - 64, 110)
    t_ag, t_faz = loc(tl.HITS["agente"], k), loc(tl.HITS["faz"], k)
    mw = 330
    css = f"""
#b-m {{ left: {SX0 - 8}px; top: 300px; width: {mw}px; }}
#b-t {{ left: {SX0}px; top: 560px; color: {INK}; font-size: {sz}px; font-weight: 700; line-height: 1.0; letter-spacing: -0.04em; }}
#b-ag {{ left: {SX0}px; top: {560 + int(2 * sz) + 10}px; color: {MBLUE}; font-size: {asz}px; font-weight: 700; letter-spacing: -0.04em; }}
#b-faz {{ left: {SX0}px; top: {560 + int(2 * sz) + 30 + asz}px; background: {MBLUE}; color: #FFFFFF; font-size: {fsz}px; font-weight: 700; line-height: 1.02; letter-spacing: -0.04em; padding: 16px 32px 26px; }}
#b-flood {{ left: 0; top: 0; width: {W}px; height: {H}px; background: {MBLUE}; }}
"""
    body = f"""
<img id="b-m" class="abs" src="assets/media/muse_m_t.png" alt="Logo do Muse (imagem: Meta)">
<div id="b-t" class="abs"><div>{words("b-a", l1)}</div><div>{words("b-b", l2)}</div></div>
<div id="b-ag" class="abs">{ag}</div>
<div id="b-faz" class="abs"><div>{f1}</div><div>{f2}</div></div>
<div id="b-flood" class="abs"></div>
"""
    js = f"""
// chega do whip: tudo sobe borrado e assenta; o "M" se desenha da esquerda para a direita
tl.fromTo("#b-m", {{clipPath: "inset(0 100% 0 0)", y: 120, filter: "blur(10px)"}}, {{clipPath: "inset(0 0% 0 0)", y: 0, filter: "blur(0px)", duration: 0.6, ease: "expo.out"}}, 0.0);
{blur_in("b-a", 3, 0.25)}
{blur_in("b-b", 2, 0.45)}
tl.fromTo("#b-ag", {{opacity: 0, x: 40}}, {{opacity: 1, x: 0, duration: 0.35, ease: "expo.out"}}, {t_ag});
tl.fromTo("#b-faz", {{opacity: 0}}, {{opacity: 1, duration: 0.05}}, {t_faz});
tl.fromTo("#b-faz", {{scale: 1.6, rotation: -6, transformOrigin: "30% 50%"}}, {{scale: 1, rotation: -2, duration: 0.45, ease: "back.out(1.5)"}}, {t_faz});
// o azul do "M" vira o mundo seguinte
gsap.set("#b-flood", {{opacity: 0}});
tl.set("#b-flood", {{opacity: 1}}, {d - 0.46:.3f});
tl.fromTo("#b-flood", {{clipPath: "circle(0px at 285px 430px)"}}, {{clipPath: "circle(2300px at 285px 430px)", duration: 0.45, ease: "power3.in"}}, {d - 0.45:.3f});
"""
    dh, dj = shapes(cid, k, [("circle", "#FF2E7E", 900, 1560, 260, 0.2, 0), ("square", "#FFD900", 220, 1500, 190, 0.35, 24),
                             ("ring", MBLUE, 620, 1760, 190, 0.5, 0), ("circle", "#19D3C5", 940, 190, 110, 0.6, 0)])
    return scene(cid, k, CREAM, css, body, js, deco=dh, deco_js=dj)


def demo(k, cid, bg, ink, clip, title, sub, first=False, last=False, prev_bg=None, extra_html="", extra_js="", shapes_items=(),
         screen_hits=None):
    """Cena de demonstração: a tela real do Muse fica fixa à esquerda nas três demos; só a tela,
    o texto e a cor do chão mudam (inundação de cor a partir do celular)."""
    d = S[k + 1] - S[k]
    pw = 420
    ph = int(pw * 1342 / 640)
    px = SX0
    tx0 = px + pw + 46
    tw = SX1 - tx0
    tsz = fit(title, tw, 72)
    shtml, scss, sjs = phone.screen(clip, cid, d, screen_hits or {})
    css = scss + f"""
#{cid}-ph {{ left: {px}px; top: 300px; width: {pw}px; height: {ph}px; border-radius: {int(pw * 0.15)}px; overflow: hidden; background: #FFFFFF;
  border: 10px solid #0A0A0A; box-sizing: border-box; }}
#{cid}-lbl {{ left: {px}px; top: {300 + ph + 12}px; width: {pw}px; text-align: center; color: {ink}; opacity: 0.8; font-size: 28px; font-weight: 500; }}
#{cid}-t {{ left: {tx0}px; top: 320px; width: {tw}px; color: {ink}; font-size: {tsz}px; font-weight: 700; line-height: 1.02; letter-spacing: -0.04em; }}
#{cid}-s {{ left: {tx0}px; width: {tw}px; color: {ink}; font-size: 34px; font-weight: 500; line-height: 1.22; }}
"""
    tlines = "".join(f'<div>{words(f"{cid}-w{i}_", l)}</div>' for i, l in enumerate(title))
    body = f"""
<div id="{cid}-ph" class="abs">{shtml}</div>
<div id="{cid}-lbl" class="abs">Tela ilustrativa</div>
<div id="{cid}-txt" class="abs" style="left:0;top:0;width:{W}px;height:{H}px">
<div id="{cid}-t" class="abs">{tlines}</div>
<div id="{cid}-s" class="abs" style="top:{320 + int(len(title) * 1.02 * tsz) + 26}px">{sub}</div>
{extra_html}
</div>
"""
    js = []
    if first:
        js.append(f'tl.fromTo("#{cid}-ph", {{y: 280, opacity: 0, filter: "blur(14px)"}}, {{y: 0, opacity: 1, filter: "blur(0px)", duration: 0.6, ease: "expo.out"}}, 0.05);')
    n = 0
    t0 = 0.25 if first else 0.12
    for i, l in enumerate(title):
        js.append(blur_in(f"{cid}-w{i}_", len(l.split()), t0 + n * 0.08))
        n += len(l.split())
    js.append(f'tl.fromTo("#{cid}-s", {{opacity: 0, y: 16}}, {{opacity: 1, y: 0, duration: 0.45, ease: "expo.out"}}, {t0 + n * 0.08 + 0.25:.2f});')
    js.append(extra_js)
    js += sjs
    # saída suave do texto (o celular fica; na última demo ele também sai)
    js.append(f'tl.to("#{cid}-txt", {{opacity: 0, filter: "blur(8px)", duration: 0.2, ease: "power2.in"}}, {d - 0.22:.3f});')
    if last:
        js.append(f'tl.to(["#{cid}-ph", "#{cid}-lbl"], {{opacity: 0, scale: 0.9, filter: "blur(8px)", duration: 0.25, ease: "power2.in"}}, {d - 0.25:.3f});')
    dh, dj = shapes(cid, k, list(shapes_items))
    flood = None if first else (prev_bg, PHONE_CX, PHONE_CY)
    return scene(cid, k, bg, css, body, "\n".join(js), deco=dh, deco_js=dj, flood=flood)


def sC():
    k, cid = 2, "sc"
    d = S[3] - S[2]
    tok = loc(tl.HITS["ok"], k)
    extra = (f'<div id="sc-ok" class="abs" style="left:586px;top:760px;display:flex;align-items:center;gap:14px;background:#FFFFFF;'
             f'color:{INK};font-size:40px;font-weight:700;padding:14px 26px 16px 16px;border-radius:999px">{CHECK_SVG.format(s=52)}<span>com o seu OK</span></div>')
    ej = f"""
tl.fromTo("#sc-ok", {{opacity: 0}}, {{opacity: 1, duration: 0.05}}, {tok});
tl.fromTo("#sc-ok", {{scale: 0.4, transformOrigin: "10% 50%"}}, {{scale: 1, duration: 0.45, ease: "back.out(1.8)"}}, {tok});
// aproxima a tela no momento da confirmação da compra
tl.to("#sc-ph", {{scale: 1.06, transformOrigin: "0% 100%", duration: 0.5, ease: "power2.inOut"}}, {tok - 0.35:.2f});
tl.to("#sc-ph", {{scale: 1, duration: 0.4, ease: "power2.inOut"}}, {d - 0.42:.3f});
// faixas coloridas levam à próxima cena
"""
    return demo(k, cid, MBLUE, "#FFFFFF", "shopping", ["Compara", "preços e", "compra."],
                'Antes de pagar ou mandar um <span style="white-space:nowrap">e-mail</span>, ele pede a sua aprovação.',
                first=True, extra_html=extra, extra_js=ej, screen_hits={"ok": tok},
                shapes_items=[("circle", "#FFD900", 880, 1580, 260, 0.2, 0), ("square", "#FF2E7E", 220, 1520, 180, 0.35, -22),
                              ("ring", "#FFFFFF", 600, 1760, 180, 0.5, 0), ("circle", "#FFD900", 960, 190, 90, 0.6, 0)])


def sD():
    k, cid = 3, "sd"
    tb = loc(tl.HITS["booked"], k)
    ej = f'tl.fromTo("#sd-s", {{backgroundColor: "rgba(255,255,255,0)"}}, {{backgroundColor: "rgba(255,255,255,1)", duration: 0.25}}, {tb});'
    hs = {key: loc(tl.wt(k, w), k) for key, w in (("voo", "voo"), ("hotel", "hotel"), ("roteiro", "roteiro"), ("jantar", "jantar"))}
    return demo(k, cid, "#FFD900", INK, "travel", ["Planeja", "viagens."],
                "Voo, hotel, roteiro e até a reserva do jantar.",
                prev_bg=MBLUE, extra_js=ej, screen_hits=hs,
                shapes_items=[("circle", INK, 860, 1580, 250, 0.2, 0), ("square", "#E8322E", 220, 1520, 190, 0.35, 26),
                              ("ring", "#FFFFFF", 580, 1770, 190, 0.5, 0), ("circle", "#E8322E", 960, 200, 90, 0.6, 0)])


def sE():
    k, cid = 4, "se"
    tf = loc(tl.HITS["fechado"], k)
    ej = f'tl.fromTo("#se-s", {{backgroundColor: "rgba(255,255,255,0)"}}, {{backgroundColor: "rgba(255,255,255,1)", duration: 0.25}}, {tf});'
    return demo(k, cid, "#FF2E7E", INK, "form", ["Preenche", "formulários."],
                "E segue trabalhando mesmo com o app fechado.",
                prev_bg="#FFD900", last=True, extra_js=ej,
                shapes_items=[("circle", "#FFD900", 880, 1580, 260, 0.2, 0), ("square", MBLUE, 220, 1520, 190, 0.35, -20),
                              ("ring", INK, 600, 1760, 190, 0.5, 0), ("circle", MBLUE, 960, 190, 90, 0.6, 0)])


PARTNERS = ["Magalu", "Shopee", "Renner", "Boticário", "Natura", "Avon", "Carrefour", "Rappi", "Decolar", "CVC",
            "Localiza", "Movida", "Kavak", "Ticketmaster", "Riachuelo", "Arezzo&Co", "VTEX", "RD Saúde", "Grupo Soma", "Gocase"]


def sF():
    """+20 parceiros: conta de 0 a 20 em 1 s e para; os nomes ficam todos inteiros na tela (grade, sem
    letreiro cortado nas bordas) e seguram parados até o fim da cena."""
    k, cid = 5, "sf"
    d = S[6] - S[5]
    t_land = 1.3
    sub = "parceiros no Brasil"
    ssz = fit([sub], SX1 - SX0, 80)
    css = f"""
#f-n {{ left: {SX0}px; top: 300px; color: #FFFFFF; font-size: 240px; font-weight: 700; line-height: 0.95; letter-spacing: -0.06em; }}
#f-s {{ left: {SX0}px; top: 540px; color: #FFD900; font-size: {ssz}px; font-weight: 700; letter-spacing: -0.03em; }}
#f-grid {{ left: {SX0}px; top: 670px; width: {SX1_LOW - SX0}px; display: flex; flex-wrap: wrap; gap: 12px; }}
.f-p {{ padding: 8px 20px 12px; border-radius: 999px; font-size: 30px; font-weight: 700; }}
#f-more {{ left: {SX0}px; top: 1120px; width: {SX1_LOW - SX0}px; color: #C9D2E3; font-size: 34px; font-weight: 500; }}
"""
    pal = [("#FF2E7E", "#FFFFFF"), ("#FFD900", INK), ("#19D3C5", INK), ("#9BFF6A", INK), (MBLUE, "#FFFFFF"), ("#FF5A1F", INK)]
    pills = "".join(f'<span class="f-p" id="f-p{i}" style="background:{pal[i % len(pal)][0]};color:{pal[i % len(pal)][1]}">{n}</span>'
                    for i, n in enumerate(PARTNERS))
    body = f"""
<div id="f-n" class="abs">+<span id="f-cnt">20</span></div>
<div id="f-s" class="abs">{sub}</div>
<div id="f-grid" class="abs">{pills}</div>
<div id="f-more" class="abs">E mais marcas em breve.</div>
"""
    js = [f"""
tl.fromTo("#f-n", {{opacity: 0, y: 30}}, {{opacity: 1, y: 0, duration: 0.35, ease: "expo.out"}}, 0.3);
tl.fromTo("#f-n", {{scale: 1.12, transformOrigin: "0% 50%"}}, {{scale: 1, duration: 0.35, ease: "back.out(2)", immediateRender: false}}, {t_land});
tl.fromTo("#f-s", {{opacity: 0, y: 20}}, {{opacity: 1, y: 0, duration: 0.4, ease: "expo.out"}}, {t_land});
tl.fromTo("#f-more", {{opacity: 0}}, {{opacity: 1, duration: 0.4}}, 1.0);
"""]
    for i in range(len(PARTNERS)):
        js.append(f'tl.fromTo("#f-p{i}", {{opacity: 0, scale: 0.6}}, {{opacity: 1, scale: 1, duration: 0.3, ease: "back.out(1.8)"}}, {0.5 + i * 0.04:.3f});')
    # contador 0 → 20 em 1 s (texto trocado por quadro, determinístico) e para
    for i in range(0, 21):
        js.append(f'tl.set("#f-cnt", {{textContent: "{i}"}}, {0.3 + (t_land - 0.3) * (i / 20) ** 0.8:.3f});')
    dh, dj = shapes(cid, k, [("circle", "#FF2E7E", 900, 1600, 240, 0.2, 0), ("square", "#19D3C5", 230, 1560, 170, 0.35, 20),
                             ("ring", "#FFD900", 600, 1780, 170, 0.5, 0)])
    return scene(cid, k, "#0B1020", css, body, "\n".join(js), deco=dh, deco_js=dj, flood=("#FF2E7E", PHONE_CX, PHONE_CY))


def sG():
    k, cid = 6, "sg"
    d = S[7] - S[6]
    t1 = "Em português."
    tsz = fit([t1], SX1 - SX0, 140)
    tg = loc(tl.HITS["gratis"], k)
    chips = ["WhatsApp", "iOS", "Android", "muse.ai"]
    css = f"""
#g-t {{ left: {SX0}px; top: 320px; color: {INK}; font-size: {tsz}px; font-weight: 700; letter-spacing: -0.045em; }}
.g-c {{ position: absolute; padding: 16px 34px 20px; border-radius: 999px; background: {MBLUE}; color: #FFFFFF; font-size: 50px; font-weight: 700; }}
#g-free {{ left: {SX0}px; top: 760px; width: {SX1_LOW - SX0}px; color: {INK}; font-size: 66px; font-weight: 700; line-height: 1.02; letter-spacing: -0.03em; }}
#g-free b {{ color: {MBLUE}; }}
#g-age {{ left: {SX0}px; top: 1000px; width: {SX1_LOW - SX0}px; color: #3B3A36; font-size: 34px; font-weight: 500; line-height: 1.25; }}
#g-dip {{ left: 0; top: 0; width: {W}px; height: {H}px; background: {DARK}; }}
"""
    pos = [(SX0, 520), (SX0 + 300, 520), (SX0, 630), (SX0 + 290, 630)]
    body = [f'<div id="g-t" class="abs">{words("g-w", t1)}</div>']
    for i, (c, (x, y)) in enumerate(zip(chips, pos)):
        body.append(f'<div id="g-c{i}" class="g-c" style="left:{x}px;top:{y}px">{c}</div>')
    body.append('<div id="g-free" class="abs">Grátis para o<br><b>dia a dia.</b></div>')
    body.append('<div id="g-age" class="abs">Para maiores de 18 anos.</div>')
    body.append('<div id="g-dip" class="abs"></div>')
    js = [blur_in("g-w", 2, 0.1)]
    for i, t in enumerate(tl.CHIPS):
        js.append(f'tl.fromTo("#g-c{i}", {{opacity: 0}}, {{opacity: 1, duration: 0.05}}, {loc(t, k)});')
        js.append(f'tl.fromTo("#g-c{i}", {{scale: 0.3}}, {{scale: 1, duration: 0.4, ease: "back.out(2)"}}, {loc(t, k)});')
    js.append(f'tl.fromTo("#g-free", {{opacity: 0, x: 40}}, {{opacity: 1, x: 0, duration: 0.4, ease: "expo.out"}}, {tg - 0.46:.2f});')
    js.append(f'tl.fromTo("#g-age", {{opacity: 0}}, {{opacity: 1, duration: 0.3}}, {tg - 0.22:.2f});')
    js.append('gsap.set("#g-dip", {opacity: 0});')
    dh, dj = shapes(cid, k, [("circle", "#FF2E7E", 900, 1580, 250, 0.2, 0), ("square", "#FFD900", 220, 1520, 180, 0.35, 22),
                             ("ring", MBLUE, 600, 1760, 180, 0.5, 0), ("circle", "#19D3C5", 960, 190, 100, 0.6, 0)])
    return scene(cid, k, CREAM, css, "\n".join(body), "\n".join(js), deco=dh, deco_js=dj, flood=("#0B1020", 540, 700))


LOGO_POLYS = [([(25.5, 10), (76.7, 10), (65.0, 25), (13.8, 25)], "#EBEEF5"),
              ([(12.8, 32.5), (77.0, 32.5), (64.2, 49), (16.5, 49), (1.8, 43.3)], "#48A3EA"),
              ([(26.5, 55.6), (77.0, 55.6), (65.5, 71), (14.0, 71)], "#EBEEF5")]


def sH():
    k, cid = 7, "sh"
    d = S[8] - S[7]
    cx = (SX0 + SX1_LOW) / 2
    name = "ENGRENZA"
    nsz = fit([name], SX1_LOW - SX0, 140)
    sc = 2.0
    lw, lh = 76 * sc, 62 * sc
    polys = "".join(f'<polygon id="h-p{i}" fill="{c}" points="{" ".join(f"{(x - 1.5) * sc:.1f},{(y - 9.5) * sc:.1f}" for x, y in p)}"/>'
                    for i, (p, c) in enumerate(LOGO_POLYS))
    css = f"""
#h-logo {{ left: {cx - lw / 2:.0f}px; top: 360px; width: {lw:.0f}px; height: {lh:.0f}px; overflow: visible; }}
#h-name {{ left: 0; width: {2 * cx:.0f}px; top: 530px; text-align: center; color: #FFFFFF; font-size: {nsz}px; font-weight: 700; line-height: 1; }}
#h-cta {{ left: 0; width: {2 * cx:.0f}px; top: {530 + nsz + 50}px; text-align: center; color: #FFFFFF; font-size: 48px; font-weight: 700; line-height: 1.12; }}
#h-cta b {{ color: #6E9BFF; }}
#h-go {{ left: 0; width: {2 * cx:.0f}px; top: {530 + nsz + 200}px; text-align: center; }}
#h-go span {{ display: inline-block; background: {MBLUE}; color: #FFFFFF; font-size: 44px; font-weight: 700; padding: 18px 40px 22px; border-radius: 999px; }}
#h-src {{ left: 0; width: {2 * cx:.0f}px; top: 1120px; text-align: center; color: #8A93A3; font-size: 28px; font-weight: 500; }}
#h-black {{ left: 0; top: 0; width: {W}px; height: {H}px; background: #000; }}
"""
    letters = name
    body = f"""
<svg id="h-logo" class="abs" viewBox="0 0 {lw:.0f} {lh:.0f}">{polys}</svg>
<div id="h-name" class="abs">{letters}</div>
<div id="h-cta" class="abs">Siga a Engrenza:<br><b>IA aplicada ao seu negócio.</b></div>
<div id="h-go" class="abs"><span>Use grátis em <b>muse.ai</b></span></div>
<div id="h-src" class="abs">Fonte e imagens: Meta, dez/2026.</div>
<div id="h-black" class="abs"></div>
"""
    js = ['gsap.set(["#h-p0", "#h-p1", "#h-p2"], {opacity: 0});']
    for i in range(3):
        js.append(f'tl.set("#h-p{i}", {{opacity: 1}}, {0.32 + i * 0.08:.2f});')
        js.append(f'tl.fromTo("#h-p{i}", {{x: {(-1 if i != 1 else 1) * 260}}}, {{x: 0, duration: 0.6, ease: "expo.out"}}, {0.32 + i * 0.08:.2f});')
    js.append('tl.fromTo("#h-name", {opacity: 0, y: 30, filter: "blur(8px)"}, {opacity: 1, y: 0, filter: "blur(0px)", duration: 0.45, ease: "expo.out"}, 0.5);')
    js.append('tl.fromTo("#h-go", {opacity: 0, scale: 0.7}, {opacity: 1, scale: 1, duration: 0.45, ease: "back.out(1.8)"}, 1.15);')
    js.append('tl.fromTo("#h-cta", {opacity: 0, y: 24}, {opacity: 1, y: 0, duration: 0.45, ease: "expo.out"}, 0.85);')
    js.append('tl.fromTo("#h-src", {opacity: 0}, {opacity: 1, duration: 0.3}, 1.0);')
    js.append('gsap.set("#h-black", {opacity: 0});')
    js.append(f'tl.to("#h-black", {{opacity: 1, duration: 0.3, ease: "power2.in"}}, {d - 0.3:.2f});')
    ch, cj = confetti(cid, "cf", cx, 450, 0.38, seed=9, spread=1.1)
    return scene(cid, k, DARK, css, body, "\n".join(js), front=ch, front_js=cj, flood=(CREAM, 540, 520))


# ================================================================== cortinas
WIPE_CUTS = [3, 6]


def wipes():
    body, js = [], []
    cols = ["#FF2E7E", "#FFD900", "#19D3C5"]
    for ci, k in enumerate(WIPE_CUTS):
        c = S[k]
        for j, col in enumerate(cols):
            bid = f"wp{ci}_{j}"
            body.append(f'<div id="{bid}" style="position:absolute;left:-260px;top:0;width:1600px;height:2600px;background:{col}"></div>')
            js.append(f'gsap.set("#{bid}", {{y: 2300, rotation: -12}});')
            js.append(f'tl.fromTo("#{bid}", {{y: 2300, rotation: -12}}, {{y: -2900, rotation: -12, duration: 0.6, ease: "power2.inOut", immediateRender: false}}, {c - 0.3 - (2 - j) * 0.07:.3f});')
    return f"""<template>
<style>#root {{ position: absolute; inset: 0; overflow: hidden; }}</style>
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


def index():
    ids = ["sa", "sb", "sc", "sd", "se", "sf", "sg", "sh"]
    hosts = "\n".join(
        f'<div id="{c}" data-composition-id="{c}" data-composition-src="compositions/{c}.html" data-start="{S[i]:.2f}" '
        f'data-duration="{S[i + 1] - S[i]:.2f}" data-track-index="0" data-track-kind="graphics" data-width="{W}" data-height="{H}" style="z-index:1"></div>'
        for i, c in enumerate(ids))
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
<div id="root" data-composition-id="main" data-start="0" data-duration="{DUR:.2f}" data-width="{W}" data-height="{H}">
{hosts}
<audio id="music" class="clip" src="assets/music.wav" data-start="0" data-duration="{DUR:.2f}" data-track-index="2" data-volume="1"></audio>
</div>
<script>
window.__timelines = window.__timelines || {{}};
window.__timelines["main"] = gsap.timeline({{ paused: true }});
</script>
</body>
</html>
"""


def main():
    files = {"sa": sA(), "sb": sB(), "sc": sC(), "sd": sD(), "se": sE(), "sf": sF(), "sg": sG(), "sh": sH()}
    for k, v in files.items():
        with open(os.path.join(HERE, "compositions", f"{k}.html"), "w", encoding="utf-8") as f:
            f.write(v)
    with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8") as f:
        f.write(index())
    print("ok", S)


if __name__ == "__main__":
    main()
