"""Telas do Muse desenhadas em código, em português e em reais (camadas de texto reais, nada de texto
gerado em imagem). Substituem as demos oficiais da Meta, que estão em inglês e em dólar.
Cada tela é ilustrativa: o vídeo mostra "Tela ilustrativa" sob o celular.

screen(kind, cid, d, hits) -> (html, css, js); `hits` são tempos locais da cena (s)."""

import os

from PIL import ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SHOP_BEST = 1.85            # o selo verde do menor preço
FORM = {"tap": 1.5, "check": 1.6, "close": 2.05, "notif": 2.3}
BLUE, INK, GREEN, GREY, LINE = "#0064E0", "#0A0A0A", "#12A150", "#5C5C66", "#E6E6EC"
CHECK = ('<svg width="{s}" height="{s}" viewBox="0 0 40 40"><circle cx="20" cy="20" r="19" fill="' + GREEN + '"/>'
         '<path d="M11 21 L17.5 27 L29 14" fill="none" stroke="#FFFFFF" stroke-width="4.5" stroke-linecap="round" '
         'stroke-linejoin="round"/></svg>')


def _base_css(c):
    return f"""
#{c}-scr {{ position: absolute; left: 0; top: 0; width: 400px; height: 860px; padding: 26px 22px; box-sizing: border-box;
  display: flex; flex-direction: column; gap: 14px; color: {INK}; font-size: 28px; line-height: 1.2; }}
#{c}-hd {{ display: flex; align-items: center; gap: 12px; padding-bottom: 12px; border-bottom: 2px solid {LINE}; }}
#{c}-hd img {{ width: 58px; }}
#{c}-hd b {{ font-size: 32px; }}
.{c}-me {{ align-self: flex-end; max-width: 300px; background: {BLUE}; color: #FFFFFF; padding: 12px 18px 14px;
  border-radius: 26px 26px 6px 26px; font-weight: 500; }}
.{c}-ai {{ align-self: flex-start; max-width: 330px; background: #F1F1F5; padding: 12px 18px 14px;
  border-radius: 26px 26px 26px 6px; font-weight: 500; }}
.{c}-card {{ background: #FFFFFF; border: 2px solid {LINE}; border-radius: 22px; padding: 14px 18px; }}
"""


def _header(c):
    return f'<div id="{c}-hd"><img src="assets/media/muse_m_t.png" alt="Logo do Muse (imagem: Meta)"><b>Muse</b></div>'


def _in(sel, t, dy=18, dur=0.35):
    return (f'tl.fromTo("{sel}", {{opacity: 0, y: {dy}}}, {{opacity: 1, y: 0, duration: {dur}, ease: "expo.out"}}, {t:.3f});')


def _shopping(c, d, h):
    ok = h["ok"]
    rows = [("Loja A", "R$ 589,00"), ("Loja B", "R$ 512,90"), ("Loja C", "R$ 479,90")]
    rhtml = "".join(f'<div id="{c}-r{i}" class="{c}-card {c}-row"><span>{n}</span><b>{p}</b>{(f"<span id=\"{c}-ck\">" + CHECK.format(s=40) + "</span>") if i == 2 else ""}</div>' for i, (n, p) in enumerate(rows))
    html = f"""
<div id="{c}-scr">
{_header(c)}
<div id="{c}-q" class="{c}-me">Acha um carrinho de bebê até R$ 600</div>
<div id="{c}-st">Comparei 3 lojas:</div>
{rhtml}
</div>
<div id="{c}-dim"></div>
<div id="{c}-sh">
<div id="{c}-sh-h"></div>
<b id="{c}-sh-t">Posso finalizar a compra?</b>
<div id="{c}-sh-p">Carrinho dobrável<br><b>Total: R$ 479,90</b></div>
<div id="{c}-sh-b"><span id="{c}-no">Recusar</span><span id="{c}-yes"><i id="{c}-y1">Aprovar</i><i id="{c}-y2">Aprovado</i></span></div>
<div id="{c}-tap"></div>
</div>
"""
    css = _base_css(c) + f"""
.{c}-row {{ display: flex; align-items: center; gap: 14px; padding: 10px 18px; }}
.{c}-row b {{ margin-left: auto; }}
#{c}-st {{ font-weight: 500; color: {GREY}; }}
#{c}-ck {{ display: flex; margin-right: -6px; }}
#{c}-r2 {{ border-color: {GREEN}; }}
#{c}-dim {{ position: absolute; left: 0; top: 0; width: 400px; height: 860px; background: rgba(10, 10, 10, 0.35); }}
#{c}-sh {{ position: absolute; left: 0; top: 560px; width: 400px; height: 300px; font-size: 28px; line-height: 1.2; color: {INK}; background: #FFFFFF; border-radius: 36px 36px 0 0;
  padding: 18px 24px; box-sizing: border-box; display: flex; flex-direction: column; gap: 14px; }}
#{c}-sh-h {{ align-self: center; width: 70px; height: 8px; border-radius: 4px; background: {LINE}; }}
#{c}-sh-t {{ font-size: 32px; line-height: 1.1; }}
#{c}-sh-p {{ font-weight: 500; }}
#{c}-sh-b {{ display: flex; gap: 14px; margin-top: 6px; }}
#{c}-sh-b span {{ flex: 1; height: 72px; border-radius: 999px; display: flex; align-items: center; justify-content: center; font-weight: 700; position: relative; }}
#{c}-no {{ background: #ECECF0; }}
#{c}-yes {{ background: {BLUE}; color: #FFFFFF; }}
#{c}-yes i {{ position: absolute; font-style: normal; }}
#{c}-tap {{ position: absolute; left: 270px; top: 228px; width: 80px; height: 80px; margin: -40px 0 0 -40px; border-radius: 50%; background: rgba(255, 255, 255, 0.7); }}
"""
    js = [_in(f"#{c}-q", 0.55), _in(f"#{c}-st", 1.0)]
    js += [f'tl.fromTo("#{c}-r{i}", {{opacity: 0, x: 120}}, {{opacity: 1, x: 0, duration: 0.45, ease: "back.out(1.6)"}}, {1.2 + i * 0.18:.2f});' for i in range(3)]
    js.append(f'tl.fromTo("#{c}-ck", {{opacity: 0, scale: 0.3}}, {{opacity: 1, scale: 1, duration: 0.35, ease: "back.out(2.2)"}}, {SHOP_BEST});')
    js.append(f'tl.fromTo("#{c}-dim", {{opacity: 0}}, {{opacity: 1, duration: 0.3}}, 2.45);')
    js.append(f'gsap.set("#{c}-sh", {{opacity: 0}});')
    js.append(f'tl.set("#{c}-sh", {{opacity: 1}}, 2.45);')
    js.append(f'tl.fromTo("#{c}-sh", {{y: 360}}, {{y: 0, duration: 0.5, ease: "expo.out"}}, 2.45);')
    js.append(f'gsap.set(["#{c}-tap", "#{c}-y2"], {{opacity: 0}});')
    js.append(f'tl.fromTo("#{c}-tap", {{opacity: 1, scale: 0.2}}, {{opacity: 0, scale: 1.8, duration: 0.45, ease: "power2.out"}}, {ok - 0.1:.3f});')
    js.append(f'tl.fromTo("#{c}-yes", {{backgroundColor: "{BLUE}"}}, {{backgroundColor: "{GREEN}", duration: 0.25}}, {ok:.3f});')
    js.append(f'tl.to("#{c}-y1", {{opacity: 0, duration: 0.15}}, {ok:.3f});')
    js.append(f'tl.to("#{c}-y2", {{opacity: 1, duration: 0.2}}, {ok + 0.1:.3f});')
    js.append(f'tl.fromTo("#{c}-yes", {{scale: 1, boxShadow: "0 0 0px 0px rgba(18,161,80,0)"}}, {{scale: 1.07, boxShadow: "0 0 26px 6px rgba(18,161,80,0.6)", '
              f'duration: 0.22, ease: "sine.inOut", yoyo: true, repeat: 3}}, {ok + 0.3:.3f});')
    js.append(f'gsap.set("#{c}-sh", {{y: 360}}); gsap.set("#{c}-dim", {{opacity: 0}});')
    return html, css, js


def _travel(c, d, h):
    items = [("voo", "Voo", "De São Paulo a Salvador", BLUE), ("hotel", "Hotel", "3 noites na Barra", "#FFB800"),
             ("roteiro", "Roteiro", "Pelourinho e Itapuã", "#FF2E7E"), ("jantar", "Jantar", "Sábado, 20h30", GREEN)]
    rows = "".join(f'<div id="{c}-i{i}" class="{c}-card {c}-it"><span class="{c}-ic" style="background:{col}"></span>'
                   f'<div><b>{t}</b><div>{s}</div></div><span id="{c}-ok{i}" class="{c}-ok">{CHECK.format(s=44)}</span></div>'
                   for i, (key, t, s, col) in enumerate(items))
    html = f"""
<div id="{c}-scr">
{_header(c)}
<div id="{c}-q" class="{c}-me">Planeja 4 dias em Salvador em dezembro</div>
<div id="{c}-a" class="{c}-ai">Pronto! Montei tudo:</div>
{rows}
</div>
"""
    css = _base_css(c) + f"""
.{c}-it {{ display: flex; align-items: center; gap: 16px; font-weight: 500; }}
.{c}-it b {{ font-weight: 700; }}
.{c}-ic {{ flex: none; width: 22px; height: 64px; border-radius: 11px; }}
.{c}-ok {{ margin-left: auto; display: flex; }}
"""
    js = [_in(f"#{c}-scr", 0.0, 30, 0.3), _in(f"#{c}-q", 0.25), _in(f"#{c}-a", 0.8)]
    t_in = travel_in(h)
    js += [_in(f"#{c}-i{i}", t_in[key]) for i, (key, *_r) in enumerate(items)]
    for i, (key, *_r) in enumerate(items):
        js.append(f'tl.fromTo("#{c}-ok{i}", {{opacity: 0, scale: 2.2, rotation: -25}}, {{opacity: 1, scale: 1, rotation: 0, duration: 0.3, ease: "back.out(2.5)"}}, {stamp_times(h)[i]:.3f});')
    return html, css, js


def travel_in(h):
    return {"voo": h["voo"] - 0.15, "hotel": h["hotel"] - 0.15, "roteiro": h["roteiro"] - 0.15, "jantar": h["roteiro"] + 0.35}


def stamp_times(h):
    t = travel_in(h)
    return [t["voo"] + 0.3, t["hotel"] + 0.3, t["roteiro"] + 0.3, h["jantar"] + 0.05]


_FB = ImageFont.truetype(os.path.join(HERE, "assets", "fonts", "Inter-ExtraBold.otf"), 28)


def _wpx(s):
    return _FB.getlength(s)


FIELD_T = [0.65, 0.9, 1.2]


def _form(c, d, h):
    fields = [("Aluno", "Lucas Silva"), ("Data", "12 de dezembro"), ("Assinatura", "Assinada")]
    fhtml = "".join(f'<div class="{c}-f"><span>{k}</span><b class="{c}-typ"><em id="{c}-v{i}">{v}</em><i id="{c}-cur{i}" class="{c}-cur"></i></b></div>'
                    for i, (k, v) in enumerate(fields))
    html = f"""
<div id="{c}-scr">
{_header(c)}
<div id="{c}-a" class="{c}-ai">Já preenchi para você:</div>
<div id="{c}-fm" class="{c}-card"><b id="{c}-ft">Autorização de passeio</b>{fhtml}</div>
<div id="{c}-send">Enviar</div>
</div>
<div id="{c}-big">{CHECK.format(s=210)}</div>
<div id="{c}-lock">
<div id="{c}-hr">9:41</div>
<div id="{c}-nt"><div id="{c}-nh"><i id="{c}-ni"></i><b>Muse</b><span>agora</span></div>
<div>Autorização enviada para a escola.</div></div>
</div>
"""
    css = _base_css(c) + f"""
#{c}-fm {{ display: flex; flex-direction: column; gap: 10px; }}
#{c}-ft {{ font-size: 30px; }}
.{c}-f {{ display: flex; flex-direction: column; border-top: 2px solid {LINE}; padding-top: 8px; }}
.{c}-f span {{ color: {GREY}; font-weight: 500; }}
.{c}-typ {{ position: relative; display: block; height: 34px; }}
.{c}-typ em {{ position: absolute; left: 0; top: 0; font-style: normal; white-space: nowrap; }}
.{c}-cur {{ position: absolute; left: 0; top: 2px; width: 3px; height: 32px; background: {BLUE}; }}
#{c}-big {{ position: absolute; left: 95px; top: 300px; width: 210px; height: 210px; filter: drop-shadow(0 10px 18px rgba(0,0,0,0.25)); }}
#{c}-send {{ align-self: stretch; height: 72px; border-radius: 999px; background: {BLUE}; color: #FFFFFF; font-weight: 700;
  display: flex; align-items: center; justify-content: center; }}
#{c}-lock {{ position: absolute; left: 0; top: 0; width: 400px; height: 860px; background: linear-gradient(180deg, #1D3B73 0%, #0A0F1C 100%);
  color: #FFFFFF; font-size: 28px; line-height: 1.2; }}
#{c}-hr {{ position: absolute; left: 0; top: 110px; width: 400px; text-align: center; font-size: 120px; font-weight: 500; letter-spacing: -0.04em; }}
#{c}-nt {{ position: absolute; left: 20px; top: 330px; width: 360px; box-sizing: border-box; background: rgba(255, 255, 255, 0.95);
  color: {INK}; border-radius: 28px; padding: 16px 20px 20px; font-weight: 500; }}
#{c}-nh {{ display: flex; align-items: center; gap: 10px; margin-bottom: 6px; }}
#{c}-ni {{ width: 44px; height: 32px; background: url(assets/media/muse_m_t.png) center / contain no-repeat; }}
#{c}-nh span {{ margin-left: auto; color: {GREY}; }}
"""
    js = [_in(f"#{c}-scr", 0.0, 30, 0.3), _in(f"#{c}-a", 0.25), _in(f"#{c}-fm", 0.6)]
    # cada campo "digita" rápido, uma palavra inteira por vez (nunca meia palavra), com cursor piscando
    for i, (_k, v) in enumerate(fields):
        ws = v.split(" ")
        full = _wpx(v)
        t0 = FIELD_T[i]
        js.append(f'gsap.set("#{c}-v{i}", {{clipPath: "inset(0 {full + 4:.0f}px 0 0)"}}); gsap.set("#{c}-cur{i}", {{opacity: 0}});')
        js.append(f'tl.set("#{c}-cur{i}", {{opacity: 1, x: 0}}, {t0 - 0.05:.3f});')
        for j in range(len(ws)):
            w = _wpx(" ".join(ws[:j + 1]))
            js.append(f'tl.set("#{c}-v{i}", {{clipPath: "inset(0 {max(full - w, 0):.0f}px 0 0)"}}, {t0 + j * 0.08:.3f});')
            js.append(f'tl.set("#{c}-cur{i}", {{x: {w + 3:.0f}}}, {t0 + j * 0.08:.3f});')
        te = t0 + len(ws) * 0.08
        nxt = FIELD_T[i + 1] - 0.05 if i + 1 < len(FIELD_T) else FORM["check"]
        tt, on = te + 0.06, False
        while tt < nxt:
            js.append(f'tl.set("#{c}-cur{i}", {{opacity: {1 if on else 0}}}, {tt:.3f});')
            tt += 0.12
            on = not on
        js.append(f'tl.set("#{c}-cur{i}", {{opacity: 0}}, {nxt:.3f});')
    js.append(_in(f"#{c}-send", 1.3))
    js.append(f'tl.fromTo("#{c}-send", {{scale: 1}}, {{scale: 0.94, duration: 0.08, yoyo: true, repeat: 1, ease: "power1.inOut"}}, {FORM["tap"]});')
    js.append(f'tl.fromTo("#{c}-big", {{opacity: 0, scale: 0, rotation: -30}}, {{opacity: 1, scale: 1, rotation: 0, duration: 0.4, ease: "back.out(2.4)"}}, {FORM["check"]});')
    # o app fecha e o Muse continua: a notificação chega na tela de bloqueio
    js.append(f'tl.to(["#{c}-scr", "#{c}-big"], {{scale: 0.86, opacity: 0, duration: 0.3, ease: "power2.in"}}, {FORM["close"]});')
    js.append(f'gsap.set("#{c}-lock", {{opacity: 0}});')
    js.append(f'tl.to("#{c}-lock", {{opacity: 1, duration: 0.3, ease: "power2.out"}}, {FORM["close"] + 0.05});')
    js.append(f'tl.fromTo("#{c}-nt", {{opacity: 0, y: -60}}, {{opacity: 1, y: 0, duration: 0.45, ease: "back.out(1.6)"}}, {FORM["notif"]});')
    return html, css, js


KINDS = {"shopping": _shopping, "travel": _travel, "form": _form}


def screen(kind, c, d, hits):
    return KINDS[kind](c, d, hits)
