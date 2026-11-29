"""Alinha o roteiro à locução, palavra por palavra.

1. Whisper (via `hyperframes transcribe`, modelo small, pt) dá o tempo de cada
   palavra falada; a transcrição fica em vo/whisper/voN.json (refeita só se faltar).
2. As palavras do roteiro são casadas com as do Whisper (difflib); siglas faladas
   letra a letra e palavras não reconhecidas são interpoladas pelas sílabas.
3. As pausas medidas no áudio refinam as bordas (o Whisper estica o fim das
   palavras para dentro das pausas).
Gera vo/align.json, lido por tl.py. Rodar sempre que a locução mudar."""
import json
import os
import difflib
import re
import subprocess
import unicodedata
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


CLI = os.path.join(HERE, "..", ".claude", "skills", "hyperframes", "scripts", "plugin-cli.mjs")


def whisper_words(i):
    path = os.path.join(HERE, "vo", "whisper", f"vo{i}.json")
    if not os.path.exists(path):
        env = dict(os.environ, HYPERFRAMES_NO_TELEMETRY="1", NODE_USE_ENV_PROXY="1", NODE_NO_WARNINGS="1")
        wav = os.path.join(HERE, "vo", f"vo{i}.wav")
        tmp = os.path.join(HERE, "out", "whisper")
        os.makedirs(tmp, exist_ok=True)
        r = subprocess.run(["node", CLI, "transcribe", wav, "--model", "small", "--language", "pt", "--json",
                            "--dir", tmp], check=True, env=env, capture_output=True, text=True)
        res = json.loads(r.stdout.strip().splitlines()[-1])
        os.replace(res["transcriptPath"], path)
    d = json.load(open(path, encoding="utf-8"))
    return d if isinstance(d, list) else d["words"]


def norm(w):
    w = unicodedata.normalize("NFD", w.lower())
    w = "".join(c for c in w if unicodedata.category(c) != "Mn")
    w = re.sub(r"[^a-z0-9]", "", w)
    return {"pro": "para", "pra": "para"}.get(w, w)


EXPAND = {"MIT": ["m", "i", "te"], "CBS": ["cbs"], "IBS": ["ibs"], "ERP": ["erp"]}


def match_whisper(phrases, ww):
    """Casa cada palavra do roteiro com palavras do Whisper (aproximado; siglas
    expandidas nas letras faladas). Retorna [(palavra, frase, início|None, fim|None)]."""
    words = [(w, pi) for pi, p in enumerate(phrases) for w in p.split()]
    toks, owner = [], []
    for si, (w, _) in enumerate(words):
        core = re.sub(r"[^\wÀ-ÿ]", "", w)
        for tkn in EXPAND.get(core, [norm(w)]):
            toks.append(tkn)
            owner.append(si)
    wn = [norm(x["text"]) for x in ww]
    # grafias parecidas contam como iguais (ex.: "Ingrenza" ouvido para "Engrenza")
    for k, t in enumerate(wn):
        for s_ in set(toks):
            if t != s_ and len(t) > 4 and difflib.SequenceMatcher(None, t, s_).ratio() >= 0.8:
                wn[k] = s_
    span = [[None, None] for _ in words]
    for a, b, n in difflib.SequenceMatcher(None, toks, wn, autojunk=False).get_matching_blocks():
        for k in range(n):
            si, x = owner[a + k], ww[b + k]
            span[si][0] = x["start"] if span[si][0] is None else min(span[si][0], x["start"])
            span[si][1] = x["end"] if span[si][1] is None else max(span[si][1], x["end"])
    return [(w, pi, s0, s1) for (w, pi), (s0, s1) in zip(words, span)]


def fit_guided(phrases, ivs, guess):
    """Escolhe as pausas reais que separam as frases, guiado pelo palpite do Whisper."""
    import itertools
    t0, t1 = ivs[0][0], ivs[-1][1]
    gaps = [(a[1], b[0]) for a, b in zip(ivs, ivs[1:])]
    nb = len(guess)
    w = [syl(p) for p in phrases]
    cum = np.cumsum(w)[:-1]
    tot = sum(w)
    best = (None, {})
    k = min(nb, len(gaps))
    for bsel in itertools.combinations(range(nb), k):
        for gsel in itertools.combinations(range(len(gaps)), k):
            cost = 0.0
            for bi, gi in zip(bsel, gsel):
                ga, gb = gaps[gi]
                d = abs((ga + gb) / 2 - guess[bi])
                cost += (d if d < 0.6 else 5 + d) - 0.5 * (gb - ga)
            if best[0] is None or cost < best[0]:
                best = (cost, dict(zip(bsel, gsel)))
    bounds = [None] * nb
    for bi, gi in best[1].items():
        ga, gb = gaps[gi]
        if abs((ga + gb) / 2 - guess[bi]) < 0.6:
            bounds[bi] = (ga, gb)
    for bi in range(nb):  # sem pausa por perto: usa o palpite do Whisper
        if bounds[bi] is None:
            bounds[bi] = (guess[bi], guess[bi])
    spans, a = [], t0
    for (ea, eb), p in zip(bounds, phrases):
        spans.append([p, round(a, 3), round(ea, 3)])
        a = eb
    spans.append([phrases[-1], round(a, 3), round(t1, 3)])
    return spans


def words_in(spans):
    out = []
    for p, a, b in spans:
        ws = p.split()
        wts = [syl(w) + 0.6 for w in ws]
        t = a
        for w, k in zip(ws, wts):
            d = (b - a) * k / sum(wts)
            out.append([w, round(t, 3), round(t + d, 3)])
            t += d
    return out


def main():
    out = []
    for i, phrases in enumerate(SCRIPT):
        ivs, dur = voiced(os.path.join(HERE, "vo", f"vo{i}.wav"))
        ww = whisper_words(i)
        mw = match_whisper(phrases, ww)
        t0, t1 = ivs[0][0], ivs[-1][1]
        w = [syl(p) for p in phrases]
        cum = np.cumsum(w)[:-1]
        guess = []
        for k in range(len(phrases) - 1):
            ok = lambda x: x[2] is not None and 0.02 <= (x[3] - x[2]) / syl(x[0]) <= 0.45
            last = [x for x in mw if x[1] == k]
            first = [x for x in mw if x[1] == k + 1]
            if ok(last[-1]) and ok(first[0]):
                guess.append((last[-1][3] + first[0][2]) / 2)   # palpite do Whisper
            else:
                guess.append(t0 + (t1 - t0) * cum[k] / sum(w))
        spans = fit_guided(phrases, ivs, guess)
        missing = [x[0] for x in mw if x[2] is None]
        out.append({"dur": round(dur, 3), "phrases": spans, "words": words_in(spans),
                    "heard": " ".join(x["text"] for x in ww), "not_heard": missing})
        print(i, f"{dur:.2f}s | ouvido: {out[-1]['heard']}")
        print("    frases:", [(p[:22], a, b) for p, a, b in spans], "| sem par no Whisper:", missing)
    with open(os.path.join(HERE, "vo", "align.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
