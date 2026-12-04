"""Linha do tempo do vídeo do Muse a partir da locução contínua (vo_single/take.wav, um único
take, entonação natural) e dos tempos de palavra do Whisper (vo_single/take.json).

Cada cena começa quando a sua frase começa: o corte cai na pausa real que precede a frase
(o Whisper indica onde, as pausas medidas no áudio dizem exatamente quando)."""
import json
import os
import re
import unicodedata
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, W, H = 30, 1080, 1920
BPM, BEAT, BAR = 120, 0.5, 2.0
VO_FILE = os.path.join(HERE, "vo_single", "take.wav")
VO_START = 0.0
END_HOLD = 1.1

# primeiras palavras de cada cena (na ordem), como o Whisper escreve
SCENE_STARTS = [None, ("e", "ele", "nao"), ("ele", "compara"), ("planeja",), ("preenche",), ("no", "brasil"),
                ("funciona",), ("siga",)]


def _norm(w):
    w = unicodedata.normalize("NFD", w.lower())
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in w if unicodedata.category(c) != "Mn"))


_d = json.load(open(os.path.join(HERE, "vo_single", "take.json"), encoding="utf-8"))
WORDS = _d if isinstance(_d, list) else _d["words"]
_TOK = [_norm(x["text"]) for x in WORDS]


def _pauses():
    with wave.open(VO_FILE) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float64) / 32768
    hop = 441
    e = np.array([np.sqrt((x[k:k + hop] ** 2).mean()) for k in range(0, len(x) - hop, hop)])
    v = 20 * np.log10(e + 1e-6) > (20 * np.log10(e.max() + 1e-9) - 35)
    out, s = [], None
    for k, b in enumerate(v):
        if not b and s is None:
            s = k
        if b and s is not None:
            if k - s >= 10:
                out.append((s / 100, k / 100))
            s = None
    on = np.where(v)[0]
    return out, on[0] / 100, (on[-1] + 1) / 100


PAUSES, SPEECH_ON, SPEECH_OFF = _pauses()

# índice da 1ª palavra de cada cena
IDX = [0]
for pat in SCENE_STARTS[1:]:
    i = IDX[-1] + 1
    while tuple(_TOK[i:i + len(pat)]) != pat:
        i += 1
    IDX.append(i)

S = [0.0]
for i in IDX[1:]:
    guess = WORDS[i]["start"]
    near = [p for p in PAUSES if abs((p[0] + p[1]) / 2 - guess) < 0.7]
    if near:
        p = min(near, key=lambda p: abs((p[0] + p[1]) / 2 - guess))
        cut = max(p[0] + 0.04, p[1] - 0.12)       # corte logo antes da frase voltar
    else:
        cut = guess - 0.1
    S.append(round(VO_START + cut, 3))
S.append(VO_START + SPEECH_OFF + END_HOLD)
S = [round(round(float(x) * FPS) / FPS, 4) for x in S]     # cortes no quadro exato

# respiros: silêncio extra inserido no corte da cena k (a cena anterior fica mais longa), para cada
# frase ficar legível 1,2 s depois de completa. O corte já cai numa pausa da fala, então não há emenda.
GAPS = {2: 0.8}
S_SRC = S[:]
_add = [sum(g for kk, g in GAPS.items() if kk <= k) for k in range(len(S))]
S = [round(s + a, 4) for s, a in zip(S, _add)]
# trechos da locução: (início na fonte, fim na fonte, início no vídeo)
VO_SEGMENTS = []
for k in range(len(S) - 1):
    if k == 0 or k in GAPS:
        VO_SEGMENTS.append([S_SRC[k], None, S[k]])
for i in range(len(VO_SEGMENTS) - 1):
    VO_SEGMENTS[i][1] = VO_SEGMENTS[i + 1][0]
DUR = S[-1]
SCENE_OF_WORD = []
for k in range(len(IDX)):
    end = IDX[k + 1] if k + 1 < len(IDX) else len(WORDS)
    SCENE_OF_WORD += [k] * (end - IDX[k])
WORDS = [dict(w, start=w["start"] + _add[SCENE_OF_WORD[i]], end=w["end"] + _add[SCENE_OF_WORD[i]]) for i, w in enumerate(WORDS)]


def wt(k, word, nth=0, end=False):
    """Tempo absoluto da palavra `word` dentro da cena k."""
    hits = [i for i, t in enumerate(_TOK) if SCENE_OF_WORD[i] == k and t == _norm(word)]
    x = WORDS[hits[nth]]
    return round(VO_START + (x["end"] if end else x["start"]), 3)


HITS = {
    "pill": S[0] + 0.6,
    "brasil": wt(0, "Brasil"),
    "agente": wt(1, "você") - 0.15,
    "faz": wt(1, "faz"),
    "ok": wt(2, "aprovação"),
    "booked": wt(3, "jantar"),
    "fechado": wt(4, "fechado"),
    "vinte": wt(5, "20"),
    "pt": wt(6, "português"),
    "gratis": wt(6, "grátis"),
    "mark": S[7],
}
CHIPS = [wt(6, "WhatsApp"), wt(6, "celular"), wt(6, "celular") + 0.2, wt(6, "site")]
PILL_ROWS = 3
WHOOSH = [S[1], S[5]]            # só onde há movimento rápido (whip e saída das demos)
RISER = (S[7] - 1.2, S[7])

if __name__ == "__main__":
    print("cenas", S, "duração", DUR)
    print("trechos de voz", VO_SEGMENTS)
    print("durações", [round(b - a, 2) for a, b in zip(S, S[1:])])
    print({k: round(v, 2) for k, v in HITS.items()})
