"""Linha do tempo do anúncio: cenas, locução, palavras temporizadas (legendas)
e eventos de efeito (pancadas, whooshes, flares). Usada por vídeo, trilha e SRT."""
import re

FPS = 30
W, H = 1080, 1920
BPM = 120
BEAT = 0.5
BAR = 2.0

import json
import math
import os

_ALIGN = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "vo", "align.json"),
                        encoding="utf-8"))
# Falas: (texto exibido, início, fim) relativos ao início do clipe, medidos nas pausas
# reais de cada arquivo por align.py.
VO_LINES = [[tuple(p) for p in item["phrases"]] for item in _ALIGN]
VO_DUR = [item["dur"] for item in _ALIGN]


def _grid(x, step=0.5):
    return math.ceil(x / step - 1e-9) * step


# Cenas e falas montadas a partir da locução: cada cena começa ~0,45 s depois do fim
# da fala anterior (na grade de 0,5 s = 1 tempo a 120 BPM); a fala entra 0,3 s depois do
# corte (0,6 s na assinatura, depois do silêncio).
SCENES, VO_START = [0.0], [0.5]
for _i in range(1, len(VO_LINES)):
    _end = VO_START[-1] + VO_LINES[_i - 1][-1][2]
    SCENES.append(_grid(_end + 0.45))
    VO_START.append(SCENES[-1] + (0.6 if _i == len(VO_LINES) - 1 else 0.3))
DUR = _grid(VO_START[-1] + VO_LINES[-1][-1][2] + 2.6)

# como cada sigla foi falada (para pesar a duração das palavras)
SPOKEN = {"MIT": "ême í tê", "CBS": "cê bê ésse", "IBS": "í bê ésse", "ERP": "ê érre pê",
          "GitHub": "guit rab"}


def syllables(word):
    core = re.sub(r"[^\wÀ-ÿ]", "", word)
    sp = SPOKEN.get(core, word).lower()
    return max(len(re.findall(r"[aeiouáéíóúâêôãõàü]+", sp)), 1)


def build_words():
    """[(linha, palavra exibida, início, fim)] em tempo absoluto."""
    out = []
    for li, phrases in enumerate(VO_LINES):
        for text, a, b in phrases:
            ws = text.split()
            wts = [syllables(w) + 0.6 for w in ws]
            tot = sum(wts)
            t = a
            for w, k in zip(ws, wts):
                d = (b - a) * k / tot
                out.append((li, w, VO_START[li] + t, VO_START[li] + t + d))
                t += d
    return out


WORDS = build_words()


def word_t(line, word, nth=0, end=False):
    """Tempo absoluto da palavra (comparação sem pontuação)."""
    clean = lambda s: re.sub(r"[^\wÀ-ÿ]", "", s).lower()
    hits = [w for w in WORDS if w[0] == line and clean(w[1]) == clean(word)]
    w = hits[nth]
    return w[3] if end else w[2]


def phrase_t(line, k):
    text, a, b = VO_LINES[line][k]
    return VO_START[line] + a, VO_START[line] + b


# --------------------------------------------------------------- legendas
CAP_MAXW = 860


def build_chunks(measure):
    """Agrupa palavras em blocos curtos (até ~3 palavras / largura máx) sem cruzar
    frases. measure(texto) -> largura em px."""
    chunks = []
    for li, phrases in enumerate(VO_LINES):
        ws = [w for w in WORDS if w[0] == li]
        k = 0
        for text, a, b in phrases:
            n = len(text.split())
            pw = ws[k:k + n]
            k += n
            cur = []
            for w in pw:
                trial = cur + [w]
                if cur and (len(trial) > 3 or measure(" ".join(x[1] for x in trial)) > CAP_MAXW):
                    chunks.append(cur)
                    cur = [w]
                else:
                    cur = trial
            if cur:
                chunks.append(cur)
    out = []
    for i, c in enumerate(chunks):
        t0 = c[0][2] - 0.06
        t1 = c[-1][3] + 0.35
        if i + 1 < len(chunks):
            nxt = chunks[i + 1][0][2] - 0.06
            # mesma fala e perto: o próximo bloco entra no lugar, sem piscar
            t1 = nxt if (chunks[i + 1][0][0] == c[0][0] and nxt - c[-1][3] < 0.6) else min(t1, nxt)
        out.append((t0, t1, c))
    return out


# --------------------------------------------------------------- eventos
L = lambda line, k: phrase_t(line, k)[0]

SLAM = {  # pancadas visuais (som de impacto + tremida + onda de choque)
    "inedito": word_t(0, "inédita!"),
    "gratis": L(1, 2),
    "tile1": L(2, 0), "tile2": L(2, 1), "tile3": L(2, 2),
    "cbs": L(3, 1), "ibs": L(3, 2), "is": word_t(3, "Imposto"),
    "strike": word_t(5, "aplicativo!") + 0.35,
    "gear": L(5, 2),
    "check": phrase_t(6, 3)[1] - 0.3,
    "logo": VO_START[7],
}
GITHUB_T = L(1, 1)
NAO_T = L(5, 1)
SISTEMA_T = word_t(5, "dentro")
TYPE_T = [L(4, 1), L(4, 2), L(4, 3)]
TYPE_DUR = 0.75
ITEM_T = L(6, 2)
RESULT_T = L(6, 3)
TAG_T = L(7, 1)
BUTTON_T = L(7, 3)
FLARES = [0.15, SCENES[1], SCENES[7] + 0.45]
WHOOSH = [SCENES[k] for k in (1, 2, 3, 4, 6)]  # cortes com whoosh (F e H têm braam)
BRAAMS = [0.0, SCENES[5]]
DINGS = [SLAM["check"]]
FLASH = [0.15, SCENES[1], SCENES[5], SLAM["gear"], VO_START[7]]
CONFETTI = [SLAM["gratis"], SLAM["check"], VO_START[7] + 0.3]

REPOS = [
    ("01", "calculadora-rtc-regime-regular", "// empresas do regime regular"),
    ("02", "calculadora-rtc-simples-nacional", "// empresas do Simples Nacional"),
    ("03", "calculadora-rtc-gerador-danfse", "// gera o DANFSe, a nota de serviço"),
]


def keystrokes():
    out = []
    for i, (_, name, _) in enumerate(REPOS):
        n = len(name)
        for k in range(n):
            out.append((TYPE_T[i] + k * TYPE_DUR / n, i, k + 1))
    return out


KEYS = keystrokes()


def typed(i, t):
    c = 0
    for kt, li, n in KEYS:
        if li == i and kt <= t:
            c = n
    return c


def scene_at(t):
    i = 0
    for k, s in enumerate(SCENES):
        if t >= s:
            i = k
    return i


if __name__ == "__main__":
    for w in WORDS:
        print(f"{w[0]} {w[2]:6.2f}-{w[3]:6.2f} {w[1]}")
    print(SLAM)
