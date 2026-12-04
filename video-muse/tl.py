"""Linha do tempo do vídeo do Muse, montada a partir da locução (vo/voN.wav) e dos tempos
de palavra do Whisper (vo/whisper/voN.json). Usada por prep.py, gen.py e score.py.

Cada cena dura o tempo da sua fala (+ respiro), na grade de 0,25 s (meio tempo a 120 BPM);
os destaques visuais caem na palavra falada correspondente."""
import json
import math
import os
import re
import unicodedata
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, W, H = 30, 1080, 1920
BPM, BEAT, BAR = 120, 0.5, 2.0
N_SCENES = 8
LEAD = 0.15          # fala começa 0,15 s depois do corte
TAIL = 0.3           # respiro depois da fala
END_HOLD = 0.9       # assinatura fica um pouco mais


def _speech(i):
    with wave.open(os.path.join(HERE, "vo", f"vo{i}.wav")) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float64) / 32768
    hop = 441
    e = np.array([np.sqrt((x[k:k + hop] ** 2).mean()) for k in range(0, len(x) - hop, hop)])
    db = 20 * np.log10(e + 1e-6)
    v = np.where(db > db.max() - 35)[0]
    return v[0] / 100, (v[-1] + 1) / 100, len(x) / 44100


SPEECH = [_speech(i) for i in range(N_SCENES)]      # (início, fim, duração do arquivo)


def _grid(x, step=0.25):
    return math.ceil(x / step - 1e-9) * step


S = [0.0]
VO_START = []
for k, (a, b, _) in enumerate(SPEECH):
    lead = LEAD if k else 0.2
    VO_START.append(S[k] + lead - a)
    extra = END_HOLD if k == N_SCENES - 1 else TAIL + (0.5 if k == 6 else 0.0)   # cena 'Em português' segura a leitura
    S.append(S[k] + _grid(lead + (b - a) + extra))
DUR = S[-1]


def _norm(w):
    w = unicodedata.normalize("NFD", w.lower())
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in w if unicodedata.category(c) != "Mn"))


def wt(k, word, nth=0, end=False):
    """Tempo absoluto da palavra `word` na fala k (Whisper), limitado à fala medida."""
    d = json.load(open(os.path.join(HERE, "vo", "whisper", f"vo{k}.json"), encoding="utf-8"))
    ws = d if isinstance(d, list) else d["words"]
    hits = [x for x in ws if _norm(x["text"]) == _norm(word)]
    x = hits[nth]
    a, b, _ = SPEECH[k]
    t = min(max(x["end"] if end else x["start"], a), b)
    return round(VO_START[k] + t, 3)


HITS = {
    "pill": S[0] + 0.6,
    "brasil": wt(0, "Brasil"),
    "agente": wt(1, "Você") - 0.15,
    "faz": wt(1, "faz"),
    "ok": wt(2, "aprovação"),
    "booked": wt(3, "jantar"),
    "fechado": wt(4, "fechado"),
    "vinte": wt(5, "20"),
    "pt": wt(6, "português"),
    "gratis": wt(6, "grátis"),
    "mark": S[7],
}
CHIPS = [wt(6, "WhatsApp"), wt(6, "celular"), wt(6, "celular") + 0.2, wt(6, "site")]   # WhatsApp, iOS, Android, muse.ai
PILL_ROWS = 3
WHOOSH = S[1:8]
RISER = (S[7] - 1.4, S[7])

if __name__ == "__main__":
    print("cenas", S, "duração", DUR)
    print("falas", [round(v, 2) for v in VO_START])
    print(HITS)
    print("chips", CHIPS)
