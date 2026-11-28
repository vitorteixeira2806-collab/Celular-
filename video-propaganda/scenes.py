"""Cenas do anúncio e composição do quadro. frame(t, n) -> np.uint8 (H, W, 3)."""
import math
import random
from functools import lru_cache

import numpy as np
from PIL import Image, ImageFilter

import fx
import gfx
import tl
from fx import (BLUE, BLUE_L, GREEN, INK, LINE, MUTED, PANEL, TEXT, W, H, X0, X1, Card, Layer,
                back_out, circle_mask, clamp, cubic_in, cubic_out, font, inout, prog, quint_out,
                rrect_mask, check_mask, text_mask, smooth)

FPS = tl.FPS


def rv(t, t0, d=0.7):
    return quint_out(prog(t, t0, d))


def shine_p(t, t0, d=0.8):
    p = (t - t0) / d
    return p if 0 < p < 1 else None


def label(L, t, t0, base, s, color=BLUE, dot=False, anchor="l", x=X0):
    f = ("jb", 500, 28)
    p = rv(t, t0, 0.55)
    if dot:
        fo = font(*f)
        asc, desc = fo.getmetrics()
        L.paste(color, circle_mask(16), x, base - 18 + (1 - p) * 40, 1.0, clip=(0, base - asc, W, base + desc))
        x += 30
    L.reveal(x, base, s, f, color, p, tracking=4, anchor=anchor)


def slam_scale(t, t0, s0=2.4, d=0.18):
    """Escala de uma pancada: vem grande e assenta com um leve rebote."""
    if t < t0:
        return None
    k = (t - t0) / d
    if k < 1:
        return s0 + (1 - s0) * cubic_in(k)
    k2 = (t - t0 - d) / 0.25
    return 1 + 0.04 * math.sin(clamp(k2) * math.pi) * (1 - clamp(k2))


# ============================================================== A: gancho
def sA(t, L, st):
    st["letterbox"] = 330 * (1 - inout(prog(t, 1.3, 0.9)))
    st["scale"] = 1.0 + 0.02 * t / 4.5
    st["beams"] = 0.16
    fp = prog(t, 0.05, 1.1)
    if 0 < fp < 1:
        st["flares"].append((-500 + 2100 * cubic_out(fp), 930, 1.6 * math.sin(fp * math.pi)))
    label(L, t, 0.9, 700, "NOVIDADE · NOV/2026", dot=True)
    f = ("sg", 700, 150)
    L.reveal(X0, 860, "A Receita", f, TEXT, rv(t, 1.0), shine=shine_p(t, 2.0))
    L.reveal(X0, 1010, "Federal", f, TEXT, rv(t, 1.16), shine=shine_p(t, 2.1))
    s = slam_scale(t, tl.SLAM["inedito"])
    if s:
        L.scaled_text(540, 1215, "fez algo inédito.", ("sg", 700, 92), TEXT, s, rot=-3,
                      box=(BLUE, 40, 34, 22), alpha=clamp((t - tl.SLAM["inedito"]) / 0.06))


# ============================================================== B: GitHub
@lru_cache(1)
def code_rows():
    rng = random.Random(4)
    rows = []
    for r in range(40):
        x = X0 + rng.choice([0, 0, 40, 80, 120])
        segs = []
        for _ in range(rng.randint(2, 5)):
            w = rng.randint(40, 200)
            segs.append((x, w, rng.choice([0, 0, 1, 2])))
            x += w + rng.randint(14, 30)
            if x > X1 - 60:
                break
        rows.append(segs)
    return rows


def code_wall(L, t, alpha):
    cols = [(60, 75, 100), (46, 107, 255), (110, 120, 140)]
    off = (t * 40) % 48
    for i, segs in enumerate(code_rows()):
        y = 260 + i * 48 - off
        if y < 180 or y > 1380:
            continue
        edge = min(clamp((y - 180) / 200), clamp((1380 - y) / 200))
        for x, w, c in segs:
            if x + w > X1:
                continue
            L.paste(cols[c], rrect_mask(w, 14, 7), x, y, alpha * edge)


def doc_icon(card, x, y):
    card.paste(TEXT, gfx.ring_mask(50, 64, 7, 3), x, y)
    for i, w in enumerate((28, 28, 18)):
        card.rect(x + 11, y + 18 + i * 11, x + 11 + w, y + 21 + i * 11, BLUE if i == 0 else TEXT)


@lru_cache(1)
def repo_card():
    c = Card(888, 270, 26, PANEL, (70, 82, 104), 2)
    doc_icon(c, 48, 52)
    c.text(126, 98, "Calculadora de Tributos", ("sg", 700, 52), TEXT)
    c.text(126, 144, "Receita Federal + Serpro", ("jb", 400, 28), MUTED)
    c.rect(48, 184, 840, 186, LINE)
    c.text(48, 236, "REPOSITÓRIO PÚBLICO", ("jb", 500, 24), BLUE, tracking=3)
    c.text(840, 236, "REFORMA TRIBUTÁRIA", ("jb", 500, 24), MUTED, anchor="r", tracking=3)
    return c


def sB(t, L, st):
    t0 = tl.SCENES[1]
    st["scale"] = 1.0 + 0.02 * (t - t0) / 6
    code_wall(L, t, 0.16 * clamp((t - t0) / 0.6))
    label(L, t, t0 + 0.2, 410, "PELA PRIMEIRA VEZ")
    f = ("sg", 700, 96)
    L.reveal(X0, 520, "Abriu o código", f, TEXT, rv(t, t0 + 0.35))
    L.reveal(X0, 622, "da calculadora.", f, BLUE, rv(t, t0 + 0.5))
    tc = t0 + 0.8
    if t >= tc:
        p = quint_out(prog(t, tc, 1.0))
        ry = 80 * (1 - p) + 5 * math.sin((t - tc) * 0.9) * p
        rx = 3 * math.sin((t - tc) * 0.7) * p
        card = repo_card()
        quad = fx.project_quad(card.w, card.h, 540, 860, ry=ry, rx=rx, z=900 * (1 - p))
        fx.warp_into(L, card.rgb, card.mask, quad, alpha=clamp((t - tc) / 0.25),
                     motion=18 * (1 - p) if p < 0.6 else 0)
    tg = tl.GITHUB_T
    L.reveal(X0, 1150, "No GitHub.", ("sg", 700, 120), TEXT, rv(t, tg, 0.5), shine=shine_p(t, tg + 0.4))
    s = slam_scale(t, tl.SLAM["gratis"])
    if s:
        L.scaled_text(735, 1265, "DE GRAÇA", ("sg", 700, 78), TEXT, s, rot=-6, box=(BLUE, 34, 30, 18),
                      alpha=clamp((t - tl.SLAM["gratis"]) / 0.06))


# ============================================================== C: aberto
TILES = [("01", "Código aberto"), ("02", "Licença MIT"), ("03", "Para qualquer dev")]


@lru_cache(3)
def tile_card(i):
    num, txt = TILES[i]
    c = Card(888, 200, 28, PANEL, (70, 82, 104), 2)
    c.paste(BLUE, rrect_mask(136, 136, 22), 32, 32)
    c.text(100, 125, num, ("jb", 700, 52), TEXT, anchor="c")
    c.text(206, 125, txt, ("sg", 700, 64), TEXT)
    return c


def sC(t, L, st):
    t0 = tl.SCENES[2]
    st["scale"] = 1.0 + 0.02 * (t - t0) / 6
    st["rot"] = -1.2 + 2.4 * (t - t0) / 6
    label(L, t, t0 + 0.15, 420, "CÓDIGO-FONTE OFICIAL")
    times = [tl.SLAM["tile1"], tl.SLAM["tile2"], tl.SLAM["tile3"]]
    for i, ts in enumerate(times):
        if t < ts:
            continue
        k = prog(t, ts, 0.24)
        sc = 1.45 + (1 - 1.45) * cubic_in(k) if k < 1 else 1.0
        rx = 28 * (1 - k)
        card = tile_card(i)
        rgb = card.rgb
        sp = shine_p(t, ts + 0.3, 0.9)
        if sp:
            rgb = rgb.copy()
            band = fx.shine_mask(Image.new("L", rgb.size, 255), sp)
            rgb.paste((255, 255, 255), (0, 0), gfx.scale_mask(band, 0.10))
            m, asc = text_mask(TILES[i][1], "sg", 700, 64)
            rgb.paste((255, 255, 255), (206, 125 - asc), fx.shine_mask(m, sp))
        cy = 640 + i * 240
        quad = fx.project_quad(card.w, card.h, 540, cy, rx=rx, scale=sc)
        fx.warp_into(L, rgb, card.mask, quad, alpha=clamp((t - ts) / 0.08))


# ============================================================== D: tributos
ROWS = [
    ("CBS", ["Contribuição sobre", "Bens e Serviços"], "FEDERAL"),
    ("IBS", ["Imposto sobre Bens", "e Serviços"], "ESTADOS E MUNICÍPIOS"),
    ("IS", ["Imposto Seletivo"], "SAÚDE E MEIO AMBIENTE"),
]
ROW_TOP = 590
ROW_H = 240


def sD(t, L, st):
    t0 = tl.SCENES[3]
    st["scale"] = 1.0 + 0.02 * (t - t0) / 6.5
    label(L, t, t0 + 0.2, 400, "O QUE ELA CALCULA")
    L.reveal(X0, 505, "Os novos tributos", ("sg", 700, 90), TEXT, rv(t, t0 + 0.35), shine=shine_p(t, t0 + 1.1))
    times = [tl.SLAM["cbs"], tl.SLAM["ibs"], tl.SLAM["is"]]
    active = max([i for i, ts in enumerate(times) if t >= ts], default=-1)
    for i, ((sig, desc, tag), ts) in enumerate(zip(ROWS, times)):
        top = ROW_TOP + i * ROW_H
        lp = quint_out(prog(t, t0 + 0.6 + i * 0.12, 0.6))
        L.rect(X0, top, X0 + (X1 - X0) * lp, top + 2, LINE)
        s = slam_scale(t, ts, 2.8, 0.17)
        if s:
            f = ("sg", 700, 190)
            fo = font(*f)
            w = fo.getlength(sig)
            col = BLUE if i == active else TEXT
            L.scaled_text(X0 + w / 2, top + 125, sig, f, col, s, alpha=clamp((t - ts) / 0.05))
            dx = 520
            n = len(desc)
            b0 = top + (100 if n == 2 else 118)
            for j, line in enumerate(desc):
                L.reveal(dx, b0 + j * 46, line, ("sg", 500, 38), TEXT, rv(t, ts + 0.18 + j * 0.08))
            L.reveal(dx, b0 + n * 46 + 8, tag, ("jb", 500, 24), MUTED, rv(t, ts + 0.35), tracking=2)
    L.rect(X0, ROW_TOP + 3 * ROW_H, X0 + (X1 - X0) * quint_out(prog(t, t0 + 1.0, 0.6)),
           ROW_TOP + 3 * ROW_H + 2, LINE)


# ============================================================== E: terminal
TF = ("jb", 400, 34)


def terminal_card(t):
    c = Card(888, 560, 20, PANEL, (70, 82, 104), 2)
    for i in range(3):
        c.paste(MUTED, gfx.circle_mask(18, 2), 32 + i * 30, 23)
    c.text(444, 41, "terminal", ("jb", 400, 24), MUTED, anchor="c")
    c.rect(2, 64, 886, 66, LINE)
    fo = font(*TF)
    cw = fo.getlength("a")
    gx, nx = 40, 40 + 4 * cw
    cur = (nx, 140, False)
    for i, (num, name, comment) in enumerate(tl.REPOS):
        b = 140 + i * 150
        ts = tl.TYPE_T[i]
        if t < ts:
            continue
        c.text(gx, b, num, TF, MUTED)
        n = tl.typed(i, t)
        c.text(nx, b, name[:n], TF, TEXT)
        done = ts + tl.TYPE_DUR
        if t < done + 0.05:
            cur = (nx + n * cw, b, True)
        else:
            p = rv(t, done + 0.05, 0.4)
            clip = (0, b + 46 - 34, 888, b + 46 + 10)
            off = (1 - p) * 44
            c.text(nx, b + 46 + off, "//", TF, BLUE, clip=clip)
            c.text(nx + 3 * cw, b + 46 + off, comment[3:], TF, MUTED, clip=clip)
            cur = (nx + len(comment) * cw + 6, b + 46, False) if i == 2 else (nx, b + 150, False)
    x, b, solid = cur
    if solid or ((t / 0.5) % 1) < 0.5:
        c.rect(x + 2, b - 28, x + 2 + cw, b + 8, BLUE)
    return c


def sE(t, L, st):
    t0 = tl.SCENES[4]
    st["scale"] = 1.0 + 0.02 * (t - t0) / 9
    label(L, t, t0 + 0.2, 400, "3 REPOSITÓRIOS PÚBLICOS")
    f = ("sg", 700, 88)
    L.reveal(X0, 505, "Uma calculadora", f, TEXT, rv(t, t0 + 0.35))
    L.reveal(X0, 600, "para cada caso.", f, BLUE, rv(t, t0 + 0.5))
    tc = t0 + 0.9
    if t >= tc:
        p = quint_out(prog(t, tc, 1.0))
        ry = -70 * (1 - p) - 9 + 5 * smooth(prog(t, tc, 8))
        card = terminal_card(t)
        quad = fx.project_quad(card.w, card.h, 540, 960, ry=ry, rx=5, scale=0.96, z=700 * (1 - p))
        fx.warp_into(L, card.rgb, card.mask, quad, alpha=clamp((t - tc) / 0.25))


# ============================================================== F: não é app / motor
GEAR1 = (540, 860, 500, 12)       # cx, cy, tamanho, dentes
GEAR2_T = 6


def gear_layout():
    cx, cy, size, _ = GEAR1
    r1 = 0.84 * size / 2
    size2 = int(round(size * 0.5185))
    r2 = 0.84 * size2 / 2
    th = math.radians(-42)
    d = r1 + r2
    return (cx + d * math.cos(th), cy + d * math.sin(th), size2, th)


def draw_gear(L, cx, cy, size, angle, teeth, alpha, scale=1.0):
    s = max(int(size * scale), 8)
    m = fx.gear_mask(s, angle, teeth)
    L.paste(BLUE, m, cx - s / 2, cy - s / 2, alpha)
    # luz de cima: realce claro no topo da engrenagem
    g = np.linspace(1, 0, s, dtype=np.float32)[:, None] ** 2.2
    hl = Image.fromarray((np.asarray(m, np.float32) * g * 0.55).astype(np.uint8))
    L.paste(BLUE_L, hl, cx - s / 2, cy - s / 2, alpha)


def sF(t, L, st):
    t0 = tl.SCENES[5]
    tg = tl.SLAM["gear"]
    if t < tg - 0.02:
        st["bg"] = "blue"
        st["beams"] = 0
        st["dust"] = 0.5
        st["mark_ink"] = True
        st["scale"] = 1.0 + 0.02 * (t - t0) / 2.8
        label(L, t, t0 + 0.3, 690, "ATENÇÃO", color=INK)
        f = ("sg", 700, 150)
        L.reveal(X0, 860, "Não é um", f, INK, rv(t, tl.NAO_T - 0.05))
        L.reveal(X0, 1010, "aplicativo.", f, INK, rv(t, tl.NAO_T + 0.12))
        ts = tl.SLAM["strike"]
        if t >= ts:
            w = font(*f).getlength("aplicativo.")
            sp = cubic_out(prog(t, ts, 0.12))
            L.rect(X0 - 6, 1010 - 58, X0 - 6 + (w + 12) * sp, 1010 - 58 + 24, INK)
        return
    # --- motor oficial: engrenagens
    st["scale"] = 1.0 + 0.02 * (t - tg) / 5.7
    st["beams"] = 0.18
    st["bloom"] = 0.75
    p = prog(t, tg, 0.7)
    sc = back_out(p, 1.6) if p < 1 else 1.0
    spin = 0.55 * (t - tg) + 2.2 * (1 - quint_out(p))
    cx, cy, size, teeth = GEAR1
    g2x, g2y, size2, th = gear_layout()
    a1 = th - 2 * math.pi * 3.5 / 48 + spin
    a2 = th + math.pi - 2 * math.pi * 1.5 / 24 - 2 * spin
    al = clamp((t - tg) / 0.12)
    draw_gear(L, g2x, g2y, size2, a2, GEAR2_T, al, sc)
    draw_gear(L, cx, cy, size, a1, teeth, al, sc)
    f = ("sg", 700, 92)
    L.reveal(X0, 1262, "Motor oficial", f, TEXT, rv(t, tg + 0.25), shine=shine_p(t, tg + 1.0))
    L.reveal(X0, 1358, "de cálculo.", f, BLUE, rv(t, tg + 0.4))
    # moldura "sistema da sua empresa" desenhada em volta
    ts = tl.SISTEMA_T
    if t >= ts:
        bx0, by0, bx1, by1 = X0, 440, X1, 1150
        per = 2 * (bx1 - bx0) + 2 * (by1 - by0)
        d = per * inout(prog(t, ts, 1.0))
        th_ = 3
        segs = [(bx0, by0, bx1, by0), (bx1, by0, bx1, by1), (bx1, by1, bx0, by1), (bx0, by1, bx0, by0)]
        for xa, ya, xb, yb in segs:
            ln = abs(xb - xa) + abs(yb - ya)
            k = clamp(d / ln)
            d -= ln
            if k <= 0:
                break
            xe, ye = xa + (xb - xa) * k, ya + (yb - ya) * k
            L.rect(min(xa, xe) - 1, min(ya, ye) - 1, max(xa, xe) + th_, max(ya, ye) + th_, BLUE_L)
        lp = rv(t, ts + 0.5, 0.5)
        L.paste(fx.BG, rrect_mask(420, 46, 4), bx0 + 24, by0 - 23, lp)
        L.reveal(bx0 + 40, by0 + 10, "SISTEMA DA SUA EMPRESA", ("jb", 500, 26), BLUE_L, lp, tracking=3)


# ============================================================== G: na prática
BOX_W, BOX_H = 380, 330
BOX_Y = 900


def box_card(i, t):
    lab, big, bc = [("SEU SISTEMA", "ERP / emissor", (70, 82, 104)),
                    ("CALCULADORA", "Regra oficial", BLUE)][i]
    c = Card(BOX_W, BOX_H, 24, PANEL, bc, 3 if i else 2)
    c.text(32, 62, lab, ("jb", 500, 24), BLUE if i else MUTED, tracking=3)
    c.text(32, 122, big, ("sg", 700, 46), TEXT)
    c.rect(32, 150, BOX_W - 32, 152, LINE)
    ip = rv(t, tl.ITEM_T, 0.45)
    if ip > 0:
        c.text(32, 198, "ITEM", ("jb", 500, 22), MUTED, alpha=ip, tracking=2)
        c.paste((58, 66, 80), rrect_mask(int(220 * ip) + 1, 16, 8), 130, 184)
    rp = prog(t, tl.RESULT_T, 0.7)
    if rp > 0:
        c.text(32, 262, "RESULTADO", ("jb", 500, 22), MUTED, alpha=clamp(rp * 3), tracking=2)
        c.paste(BLUE, rrect_mask(int(150 * quint_out(rp)) + 1, 16, 8), 190, 248)
    return c


def sG(t, L, st):
    t0 = tl.SCENES[6]
    st["scale"] = 1.0 + 0.02 * (t - t0) / 6.5
    label(L, t, t0 + 0.15, 400, "NA PRÁTICA")
    f = ("sg", 700, 88)
    L.reveal(X0, 505, "Rode junto do seu", f, TEXT, rv(t, t0 + 0.3))
    L.reveal(X0, 600, "ERP e confira.", f, BLUE, rv(t, t0 + 0.45))
    for i in range(2):
        tb = t0 + 0.7 + i * 0.15
        if t < tb:
            continue
        p = quint_out(prog(t, tb, 0.8))
        cx = (X0 + BOX_W / 2) if i == 0 else (X1 - BOX_W / 2)
        cx += (-1 if i == 0 else 1) * 500 * (1 - p)
        ry = (16 if i == 0 else -16)
        card = box_card(i, t)
        quad = fx.project_quad(card.w, card.h, cx, BOX_Y, ry=ry)
        fx.warp_into(L, card.rgb, card.mask, quad, alpha=clamp((t - tb) / 0.2))
    # feixe entre as caixas com pulsos de luz
    tb = t0 + 1.3
    lx0, lx1 = X0 + BOX_W - 6, X1 - BOX_W + 6
    if t >= tb:
        lp = quint_out(prog(t, tb, 0.5))
        L.rect(lx0, BOX_Y - 1, lx0 + (lx1 - lx0) * lp, BOX_Y + 2, (90, 120, 190))
        for j in range(4):
            ph = ((t - tb) / 0.9 + j / 4) % 1.0
            d = 1 if j % 2 == 0 else -1
            x = lx0 + (lx1 - lx0) * (ph if d > 0 else 1 - ph)
            a = clamp(min(ph, 1 - ph) * 6) * lp
            L.paste((200, 220, 255), circle_mask(14), x - 7, BOX_Y - 7, a)
    # "=" entre os resultados
    tr = tl.RESULT_T + 0.5
    if t >= tr:
        s = slam_scale(t, tr, 2.0, 0.15)
        L.scaled_text(540, BOX_Y + 108, "=", ("sg", 700, 90), TEXT, s, alpha=clamp((t - tr) / 0.06))
    tc = tl.SLAM["check"]
    if t >= tc:
        k = back_out(prog(t, tc, 0.45), 2.4)
        d = 150
        sd = max(int(d * k), 2)
        cm = circle_mask(d).resize((sd, sd), Image.BILINEAR)
        cy = 1235
        L.paste(GREEN, cm, 540 - sd / 2, cy - sd / 2)
        kp = quint_out(prog(t, tc + 0.08, 0.35))
        if kp > 0:
            km = check_mask(d, 12).resize((sd, sd), Image.BILINEAR)
            L.paste(INK, km, 540 - sd / 2, cy - sd / 2, 1.0,
                    clip=(540 - sd / 2, 0, 540 - sd / 2 + sd * (0.2 + 0.6 * kp), H))


# ============================================================== H: assinatura
def sH(t, L, st):
    t0 = tl.SCENES[7]
    st["floor"] = t > tl.SLAM["logo"]
    st["floor_strength"] = 0.10 * clamp((t - tl.SLAM["logo"]) / 1.5)
    st["beams"] = 0.12 * clamp((t - tl.SLAM["logo"]) / 1.0)
    st["dust"] = 0.6
    st["mark"] = False
    st["bloom"] = 0.7
    st["scale"] = 1.0 + 0.02 * (t - t0) / 9
    fp = prog(t, 47.25, 0.9)
    if 0 < fp < 1:
        st["flares"].append((-500 + 2100 * cubic_out(fp), 640, 2.0 * math.sin(fp * math.pi)))
    st["letterbox"] = 330 * inout(prog(t, 54.6, 0.8))
    tlg = tl.SLAM["logo"]
    if t >= tlg - 0.2:
        lh = 150
        parts = gfx.logo_mark(lh)
        lw = parts[0][1].size[0]
        x = 540 - lw / 2
        for k, (col, m) in enumerate(parts):
            p = quint_out(prog(t, tlg - 0.15 + k * 0.1, 0.7))
            dirx = -1 if k != 1 else 1
            L.paste(col, m, x + dirx * 420 * (1 - p), 520, clamp(p * 2))
    f = ("sg", 700, 132)
    L.reveal(540, 830, "ENGRENZA", f, TEXT, rv(t, tlg + 0.15, 0.8), anchor="c", shine=shine_p(t, tlg + 0.9, 0.9))
    L.reveal(540, 892, "MARKETING INDUSTRIAL", ("jb", 500, 30), BLUE_L, rv(t, tlg + 0.35), anchor="c",
             tracking=6)
    lp = quint_out(prog(t, tlg + 0.6, 0.8))
    L.rect(540 - 300 * lp, 946, 540 + 300 * lp, 948, LINE)
    ta = tl.TAG_T
    L.reveal(540, 1030, "Tecnologia aplicada à indústria,", ("sg", 500, 46), TEXT, rv(t, ta), anchor="c")
    L.reveal(540, 1090, "sem enrolação.", ("sg", 500, 46), TEXT, rv(t, ta + 0.16), anchor="c")
    tb = tl.BUTTON_T
    if t >= tb:
        s = back_out(prog(t, tb, 0.5), 2.0)
        L.scaled_text(540, 1215, "engrenza.com.br", ("sg", 700, 44), TEXT, s, box=(BLUE, 52, 32, 48),
                      alpha=clamp((t - tb) / 0.08))
    L.reveal(540, 1330, "Fonte: Receita Federal, nov/2026.", ("jb", 400, 24), MUTED, rv(t, tb + 0.6),
             anchor="c")


SCENE_FN = [sA, sB, sC, sD, sE, sF, sG, sH]


# ============================================================== legendas
CAP_F = ("sg", 700, 60)
CAP_BASE = 1505


def cap_measure(s):
    return font(*CAP_F).getlength(s)


CHUNKS = tl.build_chunks(cap_measure)


@lru_cache(64)
def chunk_shadow(text):
    m, asc = text_mask(text, *CAP_F)
    pad = 30
    big = Image.new("L", (m.size[0] + 2 * pad, m.size[1] + 2 * pad), 0)
    big.paste(m, (pad, pad))
    big = big.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(12))
    return big, asc, pad


def captions(img, t):
    cv = gfx.Canvas(img)
    for t0, t1, words in CHUNKS:
        if not (t0 <= t < t1):
            continue
        texts = [w[1] for w in words]
        full = " ".join(texts)
        fo = font(*CAP_F)
        tw = fo.getlength(full)
        x = 540 - tw / 2
        p = quint_out(prog(t, t0, 0.14))
        a_out = 1 - clamp((t - (t1 - 0.08)) / 0.08)
        al = p * a_out
        dy = (1 - p) * 16
        sh, asc, pad = chunk_shadow(full)
        cv.paste((0, 0, 0), sh, x - pad, CAP_BASE - asc - pad + 6 + dy, 0.85 * al)
        space = fo.getlength(" ")
        for (li, w, ws, we), s in zip(words, texts):
            ww = fo.getlength(s)
            if ws <= t < we + 0.05:
                bb = fo.getbbox("Hg")
                k = back_out(prog(t, ws, 0.18), 2.0)
                bw, bh = int((ww + 28) * (0.9 + 0.1 * k)), int((bb[3] - bb[1] + 26) * (0.9 + 0.1 * k))
                cv.paste(BLUE, rrect_mask(bw, bh, 14), x + ww / 2 - bw / 2,
                         CAP_BASE - asc + bb[1] + (bb[3] - bb[1]) / 2 - bh / 2 + dy, al)
            col = TEXT
            wa = al if t >= ws else al * 0.55
            cv.text(x, CAP_BASE + dy, s, CAP_F, col, wa, check=False)
            x += ww + space


def watermark(img, t, ink=False):
    cv = gfx.Canvas(img)
    a = 0.85
    if ink:
        parts = gfx.logo_mark(30)
        for col, m in parts:
            cv.paste(INK, m, X0, 82, a)
    else:
        gfx.draw_logo(cv, X0, 82, 30, a)
    cv.text(X0 + 52, 108, "ENGRENZA", ("jb", 500, 22), INK if ink else TEXT, a, tracking=3, check=False)


# ============================================================== quadro
def frame(t, n=None, log=None):
    if n is None:
        n = int(round(t * FPS))
    sc = tl.scene_at(t)
    s0 = tl.SCENES[sc]
    s1 = tl.SCENES[sc + 1] if sc + 1 < len(tl.SCENES) else tl.DUR
    st = dict(bg="dark", floor=True, beams=0.10, dust=1.0, floor_strength=0.16, scale=1.0, rot=0.0,
              dx=0.0, dy=0.0, flares=[], bloom=0.55, letterbox=0.0, mark=True, mark_ink=False)
    L = Layer()
    L.log = log
    SCENE_FN[sc](t, L, st)

    # entrada (assenta) e saída (zoom através) de cada cena
    ent = quint_out(prog(t, s0, 0.45))
    scale = st["scale"] * (1.04 - 0.04 * ent) if sc > 0 else st["scale"]
    if sc < len(tl.SCENES) - 1:
        xp = prog(t, s1 - 0.22, 0.22)
        if xp > 0:
            scale *= 1 + 0.22 * cubic_in(xp)
            k = 1 - cubic_in(xp)
            lut = [int(v * k + 0.5) for v in range(256)]
            L.C = L.C.point(lut * 3)
            L.A = L.A.point(lut)
    dx, dy = st["dx"], st["dy"]
    ca = 0.0
    for name, ts in tl.SLAM.items():
        if name in ("check",):
            amp = 8
        elif name in ("logo", "gear"):
            amp = 14
        else:
            amp = 20
        sx, sy = fx.shake(t, ts + 0.12 if name not in ("logo", "gear") else ts, amp, 0.4, hash(name) % 7)
        dx += sx
        dy += sy
        if ts <= t < ts + 0.4:
            ca = max(ca, 10 * math.exp(-(t - ts) / 0.10))
    for c in tl.SCENES[1:]:
        if c - 0.1 <= t < c + 0.25:
            ca = max(ca, 8 * math.exp(-abs(t - c) / 0.07))
    C, A = fx.apply_camera(L, scale, st["rot"], dx, dy)
    bg = fx.background(t, st["bg"], st["floor"], st["beams"], st["dust"], st["floor_strength"])
    img = fx.composite(bg, C, A)
    for x, y, s in st["flares"]:
        fx.flare(img, x, y, s)
    img = fx.bloom(img, strength=st["bloom"])
    flash = 0.0
    for ft in tl.FLASH:
        if ft <= t < ft + 0.5:
            flash = max(flash, 0.55 * math.exp(-(t - ft) / 0.07))
    fade = clamp((t - (tl.DUR - 0.8)) / 0.8)
    arr = fx.finish(img, n, flash, fade, st["letterbox"], ca)
    im = Image.fromarray(arr)
    if st["mark"] and sc > 0:
        watermark(im, t, st["mark_ink"])
    captions(im, t)
    return np.asarray(im)
