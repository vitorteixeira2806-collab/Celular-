"""Mede as pausas reais de cada fala (vo/voN.wav) e encaixa as frases do roteiro
nelas. Gera vo/align.json, lido por tl.py. Rodar sempre que a locução mudar."""
import json
import os
import re
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 44100

SCRIPT = [
    ["A Receita Federal acabou de fazer uma coisa", "inédita!"],
    ["Ela abriu o código da calculadora da reforma tributária.", "No GitHub.", "E de graça!"],
    ["É código aberto,", "licença MIT,", "e qualquer desenvolvedor pode usar."],
    ["Ela calcula os novos tributos:", "a CBS,", "o IBS", "e o Imposto Seletivo."],
    ["São três repositórios:", "um pro regime regular,", "um pro Simples Nacional,",
     "e um que gera o documento da nota de serviço."],
    ["Mas atenção:", "não é um aplicativo!", "É o motor oficial de cálculo,",
     "feito pra rodar dentro do sistema da sua empresa."],
    ["Rode junto do seu ERP", "e confira:", "mesmo item,", "mesmo resultado."],
    ["Engrenza.", "Tecnologia aplicada à indústria,", "sem enrolação.", "Segue a gente pra mais!"],
]
SPOKEN = {"MIT": "ême í tê", "CBS": "cê bê ésse", "IBS": "í bê ésse", "ERP": "ê érre pê", "GitHub": "guit rab"}


def syl(text):
    n = 0
    for w in text.split():
        core = re.sub(r"[^\wÀ-ÿ]", "", w)
        n += max(len(re.findall(r"[aeiouáéíóúâêôãõàü]+", SPOKEN.get(core, w).lower())), 1)
    return n


def voiced(path):
    with wave.open(path) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float64) / 32768
    hop = 441
    e = np.array([np.sqrt((x[k:k + hop] ** 2).mean()) for k in range(0, len(x) - hop, hop)])
    db = 20 * np.log10(e + 1e-6)
    v = db > db.max() - 32
    iv, s = [], None
    for k, b in enumerate(v):
        if b and s is None:
            s = k
        if not b and s is not None:
            iv.append((s, k))
            s = None
    if s is not None:
        iv.append((s, len(v)))
    m = []
    for a, b in iv:
        if m and a - m[-1][1] < 10:
            m[-1] = (m[-1][0], b)
        else:
            m.append((a, b))
    return [(a / 100, b / 100) for a, b in m if b - a > 3], len(x) / SR


def fit(phrases, ivs):
    """Escolhe, respeitando a ordem, quais pausas medidas separam as frases
    (perto do palpite silábico, preferindo pausas longas). Fronteiras sem pausa
    ficam no ponto proporcional às sílabas entre as vizinhas."""
    import itertools
    t0, t1 = ivs[0][0], ivs[-1][1]
    gaps = [(a[1], b[0]) for a, b in zip(ivs, ivs[1:])]
    w = [syl(p) for p in phrases]
    tot = sum(w)
    cum = np.cumsum(w)[:-1]
    guess = [t0 + (t1 - t0) * c / tot for c in cum]
    nb = len(guess)
    best = None
    k = min(nb, len(gaps))
    for bsel in itertools.combinations(range(nb), k):          # fronteiras que ganham pausa
        for gsel in itertools.combinations(range(len(gaps)), k):  # pausas usadas, em ordem
            cost = 0.0
            for bi, gi in zip(bsel, gsel):
                ga, gb = gaps[gi]
                cost += abs((ga + gb) / 2 - guess[bi]) - 0.8 * (gb - ga)
            if best is None or cost < best[0]:
                best = (cost, dict(zip(bsel, gsel)))
    assign = best[1] if best else {}
    bounds = [None] * nb
    for bi, gi in assign.items():
        bounds[bi] = gaps[gi]
    for bi in range(nb):          # fronteiras sem pausa: proporcional entre vizinhas
        if bounds[bi] is None:
            lo_i = max([j for j in range(bi) if bounds[j]], default=None)
            hi_i = min([j for j in range(bi + 1, nb) if bounds[j]], default=None)
            lo_t = bounds[lo_i][1] if lo_i is not None else t0
            hi_t = bounds[hi_i][0] if hi_i is not None else t1
            c0 = cum[lo_i] if lo_i is not None else 0
            c1 = cum[hi_i] if hi_i is not None else tot
            g = lo_t + (hi_t - lo_t) * (cum[bi] - c0) / (c1 - c0)
            bounds[bi] = (g, g)
    spans, a = [], t0
    for (ea, eb), p in zip(bounds, phrases):
        spans.append([p, round(a, 3), round(ea, 3)])
        a = eb
    spans.append([phrases[-1], round(a, 3), round(t1, 3)])
    return spans


def main():
    out = []
    for i, phrases in enumerate(SCRIPT):
        ivs, dur = voiced(os.path.join(HERE, "vo", f"vo{i}.wav"))
        spans = fit(phrases, ivs)
        out.append({"dur": round(dur, 3), "phrases": spans})
        print(i, f"{dur:.2f}s", [(p[:18], a, b) for p, a, b in spans])
    with open(os.path.join(HERE, "vo", "align.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
