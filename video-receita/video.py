"""Cenas do vídeo. frame(t) -> np.ndarray RGB (1920×1080×3)."""
import random

import numpy as np
from PIL import Image

import gfx
from gfx import (BG, BLUE, GREEN, INK, INK_MUTED, LINE, MUTED, PANEL, TEXT, X0, X1,
                 Canvas, back_out, circle_mask, clamp, cubic_in, draw_logo, font,
                 prog, quint_out, ring_mask, rrect_mask, check_mask, text_mask, tlen)
import timeline as T
from timeline import H, W, FPS, SCENES

LBL = ("jb", 500, 26)        # rótulos
REV = 0.7                    # duração do reveal de linha


def rv(t, t0, d=REV):
    return quint_out(prog(t, t0, d))


def label(cv, t, t0, base, s, color=BLUE, dot=False):
    """Rótulo mono com tracking; '●' é desenhado como disco (não existe na fonte)."""
    p = rv(t, t0, 0.55)
    x = X0
    if dot:
        fo = font(*LBL)
        asc, desc = fo.getmetrics()
        clip = (0, base - asc, W, base + desc)
        off = (1 - p) * (asc + desc)
        d = 16
        cv.paste(color, circle_mask(d), x, base - 10 - d / 2 - 0 + off - 0, 1.0, clip)
        x += d + 14
    cv.reveal(x, base, s, LBL, color, p, tracking=3)


def title(cv, t, t0, x, bases, lines, f, colors=None, gap=0.18):
    for i, (b, s) in enumerate(zip(bases, lines)):
        c = colors[i] if colors else TEXT
        cv.reveal(x, b, s, f, c, rv(t, t0 + i * gap))


def blink(t):
    # pisca no tempo da música: aceso na primeira metade de cada batida
    return ((t / T.BEAT) % 1.0) < 0.5


def rise(t, t0, d=0.6, dist=80):
    p = quint_out(prog(t, t0, d))
    return (1 - p) * dist, clamp((t - t0) / (d * 0.5))


def card(cv, x0, y0, x1, y1, r, border, fill, th=2, alpha=1.0):
    w, h = int(x1 - x0), int(y1 - y0)
    cv.paste(fill, rrect_mask(w - 2 * th, h - 2 * th, max(r - th, 0)), x0 + th, y0 + th, alpha)
    cv.paste(border, ring_mask(w, h, r, th), x0, y0, alpha)


def pill(cv, cx, cy, s, f, bg, fg, scale=1.0, alpha=1.0, pad=30, h=62):
    m, asc = text_mask(s, *f)
    tw = m.size[0] - 4
    w = int(tw + 2 * pad)
    if scale <= 0.01:
        return w
    pm = rrect_mask(w, h, h // 2)
    if abs(scale - 1) > 0.01:
        sw, sh = max(int(w * scale), 1), max(int(h * scale), 1)
        pm = pm.resize((sw, sh), Image.BILINEAR)
        tm = m.resize((max(int(m.size[0] * scale), 1), max(int(m.size[1] * scale), 1)), Image.BILINEAR)
    else:
        sw, sh, tm = w, h, m
    cv.paste(bg, pm, cx - sw / 2, cy - sh / 2, alpha)
    fo = font(*f)
    a, d = fo.getmetrics()
    # centraliza a altura de caixa-alta na pílula
    cap = fo.getbbox("H")
    capc = (cap[1] + cap[3]) / 2
    cv.paste(fg, tm, cx - tm.size[0] / 2 + 2 * scale, cy - capc * scale, alpha)
    if cv.log is not None:
        cv.log.append((s, cx - w / 2, cx + w / 2))
    return w


# ===================================================================== cena 1
SCRAMBLE = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789{}<>/=#*|!"


def scramble_pool(ch, f):
    """Glifos com largura próxima da letra final, para não encavalar."""
    fo = font(*f)
    w = fo.getlength(ch)
    pool = [c for c in SCRAMBLE if c != ch and abs(fo.getlength(c) - w) <= 0.12 * w + 2]
    return pool or ["/", "|"]


def s1(cv, t):
    f = ("sg", 700, 132)
    label(cv, t, 0.12, 680, "NOVIDADE · NOV/2026", dot=True)
    bases = [830, 962, 1094]
    title(cv, t, 0.32, X0, bases[:2], ["A Receita", "Federal abriu"], f)
    # "o código." em azul, com os caracteres se decodificando
    t0 = 0.68
    p = rv(t, t0)
    s = "o código."
    fo = font(*f)
    asc, desc = fo.getmetrics()
    b = bases[2]
    clip = (0, b - asc - 24, W, b + desc + 7)
    off = (1 - p) * (clip[3] - clip[1] + 4)
    rnd = random.Random(int(t * FPS / 2))
    x = X0
    for i, ch in enumerate(s):
        settle = t0 + 0.30 + i * 0.07
        c = ch
        if t < settle and ch not in " .":
            c = rnd.choice(scramble_pool(ch, f))
        cv.text(X0 + fo.getlength(s[:i]), b + off, c, f, BLUE, clip=clip, check=False)
    end = X0 + fo.getlength(s)
    cv.log.append((s, X0, end)) if cv.log is not None else None
    if t > t0 + 0.25 and (t < t0 + 1.2 or blink(t)):
        cap = fo.getbbox("H")
        cv.rect(end + 16, b - (cap[3] - cap[1]) + off, end + 16 + 62, b + 10 + off, BLUE)
    p = rv(t, 1.35)
    cv.reveal(X0, 1206, "E colocou no GitHub, de graça.", ("sg", 400, 48), MUTED, p)


# ===================================================================== cena 2
def doc_icon(cv, x, y, color, alpha):
    cv.paste(color, ring_mask(50, 64, 7, 3), x, y, alpha)
    for i, w in enumerate((28, 28, 18)):
        cv.rect(x + 11, y + 18 + i * 11, x + 11 + w, y + 21 + i * 11, BLUE if i == 0 else color, alpha)


def s2(cv, t):
    label(cv, t, 4.05, 470, "PELA PRIMEIRA VEZ")
    title(cv, t, 4.15, X0, [570, 662], ["Código-fonte oficial", "publicado no GitHub."], ("sg", 700, 84))
    # cartão de repositório
    off, a = rise(t, 5.0, 0.65, 90)
    if t < 5.0:
        return
    top = 730 + off
    card(cv, X0, top, X1, top + 520, 22, LINE, PANEL, 2, a)
    pad = 48
    doc_icon(cv, X0 + pad, top + 46 - 0, TEXT, a)
    nx = X0 + pad + 50 + 28
    cv.reveal(nx, top + 94, "Calculadora de Tributos", ("sg", 700, 50), TEXT, rv(t, 5.15))
    cv.reveal(nx, top + 138, "Receita Federal + Serpro", ("jb", 400, 26), MUTED, rv(t, 5.3))
    # selos: um por batida, com overshoot
    pf = ("sg", 500, 29)
    specs = [("Código aberto", BLUE, TEXT), ("Licença MIT", TEXT, BG), ("Gratuito", GREEN, BG)]
    x = X0 + pad
    cy = top + 222
    for (s, bgc, fgc), pt in zip(specs, T.PILL_TIMES):
        m, _ = text_mask(s, *pf)
        w = m.size[0] - 4 + 60
        if t >= pt:
            sc = back_out(prog(t, pt, 0.42), 1.7)
            pill(cv, x + w / 2, cy, s, pf, bgc, fgc, scale=sc, alpha=clamp((t - pt) / 0.08))
        x += w + 30
    # fio separador desenhado da esquerda para a direita
    sp = quint_out(prog(t, 7.4, 0.6))
    cv.rect(X0 + pad, top + 300, X0 + pad + (X1 - X0 - 2 * pad) * sp, top + 302, LINE)
    ff = ("sg", 400, 32)
    cv.reveal(X0 + pad, top + 362, "Antes: só para download na", ff, MUTED, rv(t, 7.5))
    cv.reveal(X0 + pad, top + 404, "Plataforma CBS, desde 2025.", ff, MUTED, rv(t, 7.65))
    fb = ("sg", 700, 38)
    w = cv.reveal(X0 + pad, top + 470, "Agora: aberto a qualquer dev.", fb, TEXT, rv(t, 8.0))
    up = quint_out(prog(t, 8.4, 0.5))
    cv.rect(X0 + pad, top + 482, X0 + pad + w * up, top + 486, BLUE)


# ===================================================================== cena 3
ROWS = [
    ("CBS", ["Contribuição sobre", "Bens e Serviços"], "FEDERAL"),
    ("IBS", ["Imposto sobre Bens", "e Serviços"], "ESTADOS E MUNICÍPIOS"),
    ("IS", ["Imposto Seletivo"], "SAÚDE E MEIO AMBIENTE"),
]
ROW_TOP = 700
ROW_H = 220


def s3(cv, t):
    label(cv, t, 10.05, 430, "O QUE ELA CALCULA")
    title(cv, t, 10.15, X0, [530, 622], ["Os novos tributos", "da reforma."], ("sg", 700, 84))
    jumping = t >= T.BAR_JUMP_START
    k = int((t - T.BAR_JUMP_START) / T.BEAT) if jumping else 0
    active = k % 3
    for i, ((sig, desc, tag), rt) in enumerate(zip(ROWS, T.ROW_TIMES)):
        top = ROW_TOP + i * ROW_H
        lp = quint_out(prog(t, rt, 0.55))
        cv.rect(X0, top, X0 + (X1 - X0) * lp, top + 2, LINE)
        col = BLUE if (i == active if jumping else i == 0) else TEXT
        cv.reveal(X0 + 40, top + 172, sig, ("sg", 700, 170), col, rv(t, rt + 0.08, 0.75), pad=0.05)
        dx = 528
        n = len(desc)
        b0 = top + (96 if n == 2 else 114)
        for j, line in enumerate(desc):
            cv.reveal(dx, b0 + j * 44, line, ("sg", 500, 36), TEXT, rv(t, rt + 0.18 + j * 0.1))
        cv.reveal(dx, b0 + n * 44 + 6, tag, ("jb", 500, 22), MUTED, rv(t, rt + 0.4), tracking=2)
    lp = quint_out(prog(t, 13.55, 0.55))
    yb = ROW_TOP + 3 * ROW_H
    cv.rect(X0, yb, X0 + (X1 - X0) * lp, yb + 2, LINE)
    # barra azul que salta entre as siglas a cada batida
    if jumping:
        prev = (k - 1) % 3 if k > 0 else 0
        jp = back_out(prog(t, T.BAR_JUMP_START + k * T.BEAT, 0.2), 1.4)
        y = ROW_TOP + (prev + (active - prev) * jp) * ROW_H if k > 0 else ROW_TOP
        grow = quint_out(prog(t, T.BAR_JUMP_START, 0.25))
        y0 = y + 52
        y1 = y + 52 + 124 * grow
        cv.rect(X0, y0, X0 + 12, y1, BLUE)


# ===================================================================== cena 4
TERM_TOP = 720
TERM_H = 560
TF = ("jb", 400, 34)


def s4(cv, t):
    label(cv, t, 16.05, 450, "3 REPOSITÓRIOS PÚBLICOS")
    title(cv, t, 16.15, X0, [550, 642], ["Uma calculadora", "para cada caso."], ("sg", 700, 84))
    off, a = rise(t, 16.3, 0.6, 80)
    if t < 16.3:
        return
    top = TERM_TOP + off
    card(cv, X0, top, X1, top + TERM_H, 16, LINE, PANEL, 2, a)
    for i in range(3):
        cv.paste(MUTED, circle_mask(18, 2), X0 + 32 + i * 30, top + 32 - 9, a)
    cv.text(W / 2, top + 41, "terminal", ("jb", 400, 24), MUTED, a, anchor="c")
    cv.rect(X0 + 2, top + 64, X1 - 2, top + 66, LINE, a)
    fo = font(*TF)
    cw = fo.getlength("a")
    gx = X0 + 40
    nx = gx + 4 * cw
    cur = None  # (x, base, sólido?)
    for i, (num, name, comment) in enumerate(T.REPOS):
        b = top + 140 + i * 150
        ls = T.line_start(i)
        if t >= ls:
            cv.text(gx, b, num, TF, MUTED, a)
            n = T.typed_chars(i, t)
            if n:
                cv.text(nx, b, name[:n], TF, TEXT, a, check=False)
            cv.log is not None and cv.log.append((name, nx, nx + fo.getlength(name)))
            done = ls + T.TYPE_DUR
            if t < done + 0.05:
                cur = (nx + n * cw, b, True)
            else:
                p = rv(t, done + 0.05, 0.45)
                cv.reveal(nx, b + 46, "//", TF, BLUE, p)
                cv.reveal(nx + 3 * cw, b + 46, comment[3:], TF, MUTED, p)
                if i == 2:
                    cur = (nx + len(comment) * cw + 6, b + 46, False)
                else:
                    cur = (nx, b + 150, False)
    if cur is None:
        cur = (nx, top + 140, False)
    x, b, solid = cur
    if solid or blink(t):
        cv.rect(x + 2, b - 27, x + 2 + cw, b + 8, BLUE, a)


# ===================================================================== cena 5
def curtain_y(t):
    return H * (1 - quint_out(prog(t, 22.0, 0.45)))


def s5(cv, t):
    f = ("sg", 700, 150)
    title(cv, t, 22.3, X0, [800, 950], ["Não é um", "aplicativo."], f, colors=[INK, INK])
    # tudo em quase-preto sobre o azul
    w = font(*f).getlength("aplicativo.")
    sp = quint_out(prog(t, 23.0, 0.4))
    cv.rect(X0, 950 - 50, X0 + w * sp, 950 - 50 + 20, INK)
    bf = ("sg", 500, 48)
    for i, s in enumerate(["É o motor oficial de cálculo,", "uma peça técnica para",
                           "embutir no sistema da empresa."]):
        cv.reveal(X0, 1110 + i * 64, s, bf, INK, rv(t, 24.0 + i * 0.16))


# ===================================================================== cena 6
BOX_TOP = 730
BOX_H = 210
BOX_W = 340


def s6(cv, t):
    label(cv, t, 26.05, 460, "NA PRÁTICA")
    title(cv, t, 26.15, X0, [560, 652], ["Rode junto do seu", "ERP e confira."], ("sg", 700, 84),
          colors=[TEXT, BLUE])
    boxes = [(X0, "SEU SISTEMA", "ERP / emissor", LINE, 2, MUTED, 26.8),
             (X1 - BOX_W, "CALCULADORA", "regra oficial", BLUE, 3, BLUE, 26.95)]
    for bx, lab, big, bc, th, lc, bt in boxes:
        off, a = rise(t, bt, 0.55, 70)
        if t < bt:
            continue
        top = BOX_TOP + off
        card(cv, bx, top, bx + BOX_W, top + BOX_H, 18, bc, PANEL, th, a)
        cv.text(bx + 32, top + 70, lab, ("jb", 500, 22), lc, a, tracking=2)
        cv.text(bx + 32, top + 148, big, ("sg", 700, 40), TEXT, a)
    # linha de ligação + 3 pontos azuis viajando
    cy = BOX_TOP + BOX_H / 2
    lx0, lx1 = X0 + BOX_W, X1 - BOX_W
    lp = quint_out(prog(t, 27.2, 0.4))
    if t >= 27.2:
        cv.rect(lx0, cy - 1, lx0 + (lx1 - lx0) * lp, cy + 1, LINE)
    if t >= 27.45:
        for j in range(3):
            ph = ((t - 27.45) / 1.0 + j / 3) % 1.0
            x = lx0 + 10 + (lx1 - lx0 - 20) * ph
            fade = clamp(min(ph, 1 - ph) * 8) * clamp((t - 27.45) / 0.2)
            cv.paste(BLUE, circle_mask(14), x - 7, cy - 7, fade)
    # check verde com overshoot
    if t >= T.CHECK_T:
        sc = back_out(prog(t, T.CHECK_T, 0.45), 2.4)
        d = 112
        ccx, ccy = W / 2, BOX_TOP + BOX_H + 100
        sd = max(int(d * sc), 1)
        cm = circle_mask(d).resize((sd, sd), Image.BILINEAR) if sd != d else circle_mask(d)
        cv.paste(GREEN, cm, ccx - sd / 2, ccy - sd / 2)
        km = check_mask(d, 9)
        kp = quint_out(prog(t, T.CHECK_T + 0.1, 0.35))
        if kp > 0:
            km = km.resize((sd, sd), Image.BILINEAR) if sd != d else km
            # o traço se desenha da esquerda para a direita
            cv.paste(BG, km, ccx - sd / 2, ccy - sd / 2, 1.0,
                     clip=(ccx - sd / 2, 0, ccx - sd / 2 + sd * (0.2 + 0.6 * kp), H))
    cv.reveal(X0, 1166, "Mesmo item, mesmo resultado.", ("sg", 700, 56), TEXT, rv(t, 28.0))
    cv.reveal(X0, 1230, "Não substitui o seu sistema: ajuda a conferir.", ("sg", 400, 34), MUTED,
              rv(t, 28.2))


# ===================================================================== cena 7
def s7(cv, t):
    lh = 116
    p = rv(t, 30.1, 0.8)
    clip = (0, 560, W, 560 + lh + 2)
    draw_logo(cv, X0, 560 + (1 - p) * (lh + 10), lh, clip=clip)
    cv.reveal(X0, 834, "ENGRENZA", ("sg", 700, 132), TEXT, rv(t, 30.3), pad=0.05)
    cv.reveal(X0, 892, "MARKETING INDUSTRIAL", ("jb", 500, 30), BLUE, rv(t, 30.48), tracking=6)
    lp = quint_out(prog(t, 30.8, 0.6))
    cv.rect(X0, 950, X0 + (X1 - X0) * lp, 952, LINE)
    for i, s in enumerate(["Tecnologia aplicada à indústria,", "sem enrolação."]):
        cv.reveal(X0, 1036 + i * 60, s, ("sg", 500, 46), TEXT, rv(t, 31.0 + i * 0.16))
    if t >= T.BUTTON_T:
        sc = back_out(prog(t, T.BUTTON_T, 0.5), 2.0)
        bf = ("sg", 700, 40)
        m, _ = text_mask("engrenza.com.br", *bf)
        bw = m.size[0] - 4 + 2 * 46
        pill(cv, X0 + bw / 2, 1210, "engrenza.com.br", bf, BLUE, TEXT, scale=sc,
             alpha=clamp((t - T.BUTTON_T) / 0.08), pad=46, h=96)
    for i, s in enumerate(["Siga para mais ferramentas que", "a sua empresa pode usar hoje."]):
        cv.reveal(X0, 1360 + i * 52, s, ("sg", 400, 38), MUTED, rv(t, 32.5 + i * 0.16))
    cv.reveal(X0, 1680, "Fonte: Receita Federal, nov/2026.", ("jb", 400, 22), MUTED, rv(t, 33.0))


SCENE_FN = [s1, s2, s3, s4, s5, s6, s7]


def scene_at(t):
    for i, (a, b) in enumerate(SCENES):
        if a <= t < b:
            return i
    return len(SCENES) - 1


def frame(t, n=None, log=None):
    if n is None:
        n = int(round(t * FPS))
    sc = scene_at(t)
    a, b = SCENES[sc]
    bg = gfx.background(t, "dark")
    cur = H + 1
    if sc == 4:
        cur = curtain_y(t)
        if cur < H:
            bg = bg.copy()
            c = int(max(cur, 0))
            bg[c:] = gfx.background(t, "blue")[c:]
    img = Image.fromarray(bg)
    # saída da cena: sobe ~56 px e some nos últimos 0,32 s
    dy, al = 0.0, 1.0
    if sc < len(SCENES) - 1:
        p = prog(t, b - T.EXIT, T.EXIT)
        dy = -56 * cubic_in(p)
        al = 1 - quint_out(p) if p > 0 else 1.0
    content = Canvas(img, dy, al, log)
    SCENE_FN[sc](content, t)
    fr = Canvas(img, 0, 1, log)
    gfx.chrome(fr, t, sc, top_dark=cur < 92, bottom_dark=cur < 1822, curtain=cur)
    fade = 0.0
    if t > T.DUR - T.FADE_BLACK:
        fade = clamp((t - (T.DUR - T.FADE_BLACK)) / T.FADE_BLACK)
    return gfx.finish(img, n, fade)


def check_margins(t):
    log = []
    frame(t, log=log)
    bad = [(s, round(x0, 1), round(x1, 1)) for s, x0, x1 in log if x0 < X0 - 0.5 or x1 > X1 + 0.5]
    return bad
